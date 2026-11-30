"""7-b단계: 추가 후보 MD -> data/stage3_extra.csv

s03b(anatase TiO2)와 같은 조건(1000/1150/1300 K, Na 공공 2개)으로 돌리되 시간은 50 ps 로 줄였다.
대상: s07 에서 Ti 산화물 오차 보정 후 통과한 TiO2(mp-9173) -> NaTi2O4, 용량 3 mAh/g 차로 빠진 Ti3NbO8 -> Na2Ti3NbO8.

사용법:  python s07b_extra_md.py
"""

from __future__ import annotations

import json

import pandas as pd
from pymatgen.core import Structure

import config
import s03_md_diffusion as md

TEMPS = [1000, 1150, 1300]
TARGETS = {"sub_TiO2_mp-9173_mp-755615": "sub-mp-755615", "sub_Ti3NbO8_mp-776082_mp-775796": "sub-mp-775796"}

config.MD_PROD_STEPS = 25000  # 50 ps
config.MD_NA_VACANCIES = 2
md.MD_DIR = md.DATA / "md_extra"


def main():
    calc = md.get_calculator()
    recs = []
    for name, sid in TARGETS.items():
        d = json.loads((md.DATA / "relaxed" / f"{sid}.json").read_text())
        sc = md.make_supercell(Structure.from_dict(d["structure"]))
        jobs = [{"name": name, "T": T, "structure": sc} for T in TEMPS]
        print(f"{name}: {sc.composition.reduced_formula} ({len(sc)} atoms), {TEMPS} K, "
              f"{config.MD_PROD_STEPS * config.MD_TIMESTEP_PS:.0f} ps")
        for j in jobs:
            md.run_md(j, calc)
        rec = {"id": name, "md_formula": sc.composition.reduced_formula, "md_atoms": len(sc)}
        for j in jobs:
            rec[f"D_{j['T']}K"] = j["D_cm2_s"]
            rec[f"fw_stable_{j['T']}K"] = j["framework_stable"]
            rec[f"msdNa_{j['T']}K"] = round(j["msd_na_final"], 2)
            rec[f"msdFw_{j['T']}K"] = round(j["msd_fw_final"], 2)
        rec |= md.arrhenius(jobs)
        recs.append(rec)
        pd.DataFrame(recs).to_csv(md.DATA / "stage3_extra.csv", index=False)
        print(rec)


if __name__ == "__main__":
    main()
