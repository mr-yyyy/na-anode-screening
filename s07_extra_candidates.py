"""7단계: 스크리닝에서 빠졌던 후보 추가 계산 -> data/stage2_extra.csv

1) Na2Ti3O7: MP 에 Na 전극 항목이 없어(소듐화상 Na4Ti3O7 구조가 MP 에 없음) 처음 후보에 들어오지 못했다.
   MP 의 Na2Ti3O7(mp-3488)을 최적화하고, 빈 자리에 Na 를 넣어 Na3Ti3O7, Na4Ti3O7 구조를 만든 뒤
   여러 배치를 M3GNet 으로 최적화해 가장 낮은 에너지 구조를 고른다 -> 볼록 껍질 전압, 용량, 부피 변화.
2) 아슬아슬하게 탈락한 두 후보는 이미 계산된 값에 Ti 산화물 계통 오차(+0.40 V, 6쪽 검증)를 빼서 다시 판정한다.
   - Ti3NbO8 -> Na2Ti3NbO8 (용량 147 mAh/g, N3 기준 150 에 3 모자람)
   - TiO2(mp-9173) -> NaTi2O4 (평균 1.10 V, N1 상한 1.0 V 초과)

사용법:  python s07_extra_candidates.py
"""

from __future__ import annotations

import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd
from pymatgen.core import Composition, Structure

import config
from common import HC_ENERGY, capacity_mAh_g, energy_density_proxy, framework_and_x, per_framework, voltage_profile
from s02_relax_voltage import relax_all

DATA = Path(__file__).parent / "data"
EXTRA = DATA / "extra"
TI_OXIDE_BIAS = 0.40  # V, M3GNet 이 Ti 산화물 전압을 MP DFT 보다 평균 이만큼 높게 계산 (deck_data parity_by_cat)
N_CONFIGS = {1: 6, 2: 13, 3: 12, 4: 15}  # 셀(Na4Ti6O14, 2 f.u.)에 넣는 Na 개수 -> 최적화할 배치 수 (4 개 = Na4Ti3O7)


def interstitial_sites(s: Structure, step: float = 0.25, d_o: float = 1.8, d_na: float = 2.2, d_ti: float = 2.6,
                       sep: float = 1.0):
    """격자 점 탐색으로 Na 가 들어갈 빈 자리 후보를 찾는다 (O 1.8, Na 2.2, Ti 2.6 Å 이상; 좁은 층간이라 기준을 낮추고
    최적화로 격자가 벌어지게 둔다)."""
    n = [max(4, int(round(L / step))) for L in s.lattice.abc]
    g = np.stack(np.meshgrid(*[np.arange(k) / k for k in n], indexing="ij"), -1).reshape(-1, 3)
    dist = s.lattice.get_all_distances(g, s.frac_coords)  # (grid, atoms)
    sym = np.array([x.specie.symbol for x in s])
    dmin_o = dist[:, sym == "O"].min(1)
    dmin_na = dist[:, sym == "Na"].min(1)
    dmin_ti = dist[:, sym == "Ti"].min(1)
    ok = (dmin_o >= d_o) & (dmin_na >= d_na) & (dmin_ti >= d_ti)
    pts, score = g[ok], np.minimum(dmin_o, dmin_na - 0.4)[ok]
    chosen = []
    for i in np.argsort(-score):
        p = pts[i]
        if all(s.lattice.get_all_distances(p, q)[0, 0] > sep for q in chosen):
            chosen.append(p)
        if len(chosen) >= 14:
            break
    return np.array(chosen)


def insertion_configs(s: Structure, sites: np.ndarray, k: int, n_max: int, min_sep: float = 2.4):
    """빈 자리 k 개를 골라 Na 를 넣은 구조들. Na 끼리 2.4 Å 이상 떨어진 조합 중 서로 다른 것 n_max 개."""
    out = []
    for combo in itertools.combinations(range(len(sites)), k):
        fr = sites[list(combo)]
        if k > 1 and s.lattice.get_all_distances(fr, fr)[np.triu_indices(k, 1)].min() < min_sep:
            continue
        t = s.copy()
        for f in fr:
            t.append("Na", f)
        out.append(t)
        if len(out) >= n_max:
            break
    return out


def na2ti3o7_profile(mu_na: float) -> dict:
    mp = json.loads((EXTRA / "mp_Na2Ti3O7.json").read_text())["mp-3488"]
    host0 = Structure.from_dict(mp["structure"])
    res = relax_all({"extra-Na2Ti3O7": host0})
    host = res["extra-Na2Ti3O7"][0]
    sites = interstitial_sites(host)
    print(f"Na2Ti3O7 빈 자리 후보 {len(sites)}개")
    structs = {}
    for k, nmax in N_CONFIGS.items():
        for j, t in enumerate(insertion_configs(host, sites, k, nmax)):
            structs[f"extra-Na{2 + k}Ti3O7-c{j:02d}"] = t
    res |= relax_all(structs)
    # 조성마다 가장 낮은 에너지 구조만 볼록 껍질에 넣는다
    best = {}
    for i, (s, e, c) in res.items():
        ef, vf, x = per_framework(e, s.volume, s.composition)
        if x not in best or ef < best[x]["e"]:
            best[x] = {"id": i, "e": ef, "v": vf, "x": x, "converged": c, "formula": s.composition.reduced_formula}
    pts = sorted(best.values(), key=lambda q: q["x"])
    for q in pts:
        print(f"  x={q['x']:.1f} {q['formula']:<10} 최저 배치 {q['id']}  E/fu={q['e']:.4f} eV  V/fu={q['v']:.2f} Å3")
    prof = voltage_profile(pts, mu_na)
    fw = Composition("Ti3O7")
    by_id = {q["id"]: q for q in pts}
    lo, hi = by_id[prof["usable"][0]["id_charge"]], by_id[prof["usable"][-1]["id_discharge"]]
    q_cap = capacity_mAh_g(prof["dx"], fw, prof["x_lo"])
    e_cell = energy_density_proxy(prof["avg_V"], q_cap)
    return {
        "id": "extra_Na2Ti3O7_mp-3488", "kind": "extra (MP 전극 DB 누락)", "framework": "Ti3O7",
        "charged": lo["formula"], "discharged": hi["formula"], "id_charged": lo["id"], "id_discharged": hi["id"],
        "x_range": f"{prof['x_lo']:.2f}-{prof['x_hi']:.2f}", "avg_V": round(prof["avg_V"], 3),
        "min_step_V": round(min(s["V"] for s in prof["usable"]), 3), "capacity_mAh_g": round(q_cap, 1),
        "dV_percent": round(100 * (hi["v"] - lo["v"]) / lo["v"], 1), "E_vs_HC": round(e_cell / HC_ENERGY, 3),
        "steps": json.dumps([{k: (round(v, 3) if isinstance(v, float) else v) for k, v in s.items()}
                             for s in prof["steps"]]),
        "u_sensitive": False,
    }


def judge(r: dict) -> dict:
    v_corr = r["avg_V"] - TI_OXIDE_BIAS
    checks = {
        "N1 (보정 전)": config.V_MIN <= r["avg_V"] <= config.V_MAX,
        "N1 (Ti 산화물 보정 후)": config.V_MIN <= v_corr <= config.V_MAX,
        "N2": r["min_step_V"] > config.MIN_STEP_V,
        "N3": r["capacity_mAh_g"] >= config.MIN_CAPACITY,
        "N4": r["dV_percent"] <= config.MAX_DV_PERCENT,
        "N5": not r.get("u_sensitive", False),
    }
    e_corr = energy_density_proxy(v_corr, r["capacity_mAh_g"]) / HC_ENERGY
    return r | {"avg_V_corrected": round(v_corr, 3), "E_vs_HC_corrected": round(e_corr, 3)} | \
        {k: bool(v) for k, v in checks.items()}


def main():
    na = json.loads((DATA / "relaxed" / "__Na_bcc__.json").read_text())
    mu_na = na["energy"] / len(Structure.from_dict(na["structure"]))
    rows = [na2ti3o7_profile(mu_na)]
    st2 = pd.read_csv(DATA / "stage2.csv")
    for i in ["sub_Ti3NbO8_mp-776082_mp-775796", "sub_TiO2_mp-9173_mp-755615"]:
        r = st2[st2.id == i].iloc[0].to_dict()
        r["kind"] = "near-miss (" + r["kind"] + ")"
        rows.append(r)
    keep = ["id", "kind", "charged", "discharged", "id_charged", "id_discharged", "x_range", "avg_V", "min_step_V",
            "capacity_mAh_g", "dV_percent", "E_vs_HC", "u_sensitive", "steps"]
    df = pd.DataFrame([judge({k: r.get(k) for k in keep}) for r in rows])
    df.to_csv(DATA / "stage2_extra.csv", index=False)
    pd.set_option("display.width", 250)
    print(df.drop(columns=["steps", "id_charged", "id_discharged"]).to_string())


if __name__ == "__main__":
    main()
