"""6단계: 발표용 그림 -> data/fig_*.png  (s05 이후)

사용법:  python s06_figures.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import config
from common import HC_ENERGY, energy_density_proxy

DATA = Path(__file__).parent / "data"
FINAL_ID = "sub_TiO2_mp-390_mp-38280"
KB = 8.617333262e-5

from matplotlib import font_manager

for _f in ("arial.ttf", "arialbd.ttf", "malgun.ttf", "malgunbd.ttf"):  # WSL 에서는 Windows 글꼴을 직접 등록
    for _d in (Path("/mnt/c/Windows/Fonts"), Path("C:/Windows/Fonts")):
        if (_d / _f).exists():
            font_manager.fontManager.addfont(str(_d / _f))
            break

NAVY, BLUE, LBLUE, ORANGE, RED, GRAY = "#1F3864", "#2E6DB4", "#8FB3DE", "#E46C0A", "#C00000", "#9AA3AD"
plt.rcParams.update({
    "font.family": ["Arial", "Malgun Gothic", "DejaVu Sans"], "font.size": 9, "axes.linewidth": 0.9, "axes.labelsize": 10,
    "xtick.labelsize": 9, "ytick.labelsize": 9, "legend.fontsize": 8, "legend.frameon": False,
    "xtick.direction": "out", "ytick.direction": "out", "savefig.dpi": 300,
})


def callout(ax, x0, y0, x1, y1, text, tx, ty, ha="left"):
    """레퍼런스 발표처럼 빨간 점선 상자 + 테두리 있는 설명 상자."""
    from matplotlib.patches import Rectangle

    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec=RED, ls=(0, (2, 1.5)), lw=1.0, zorder=6))
    ax.annotate(text, xy=((x0 + x1) / 2 if tx < x0 or tx > x1 else tx, y0 if ty < y0 else y1), xytext=(tx, ty),
                fontsize=8.5, color="black", ha=ha, va="center", zorder=7,
                bbox=dict(boxstyle="square,pad=0.35", fc="white", ec=RED, lw=0.8),
                arrowprops=dict(arrowstyle="-", color=RED, lw=0.8, ls=(0, (2, 1.5))))


def sub(f: str) -> str:
    return re.sub(r"(\d+)", lambda m: "$_{" + m.group(1) + "}$", f)


PANEL = (4.2, 3.25)  # 슬라이드 그림 칸(인치)과 같은 크기
AX_FULL = dict(left=0.155, right=0.955, bottom=0.165, top=0.965)
AX_LEGR = dict(left=0.155, right=0.66, bottom=0.165, top=0.965)  # 범례를 오른쪽 밖에 둘 때


def save(fig, name, rect=None):
    """rect 를 주면 축 위치를 고정하고 그림 크기 그대로 저장(짝 그림끼리 크기·축이 일치)."""
    if rect is not None:
        fig.subplots_adjust(**rect)
        fig.savefig(DATA / name, facecolor="white")
    else:
        fig.savefig(DATA / name, bbox_inches="tight", pad_inches=0.03, facecolor="white")
    plt.close(fig)
    print("saved", name)


def fig_energy_map(d):
    """음극 전압 x 용량 -> 셀 에너지밀도 (하드카본 = 1) 등고선."""
    q = np.logspace(np.log10(100), np.log10(3000), 300)
    v = np.linspace(0, 1.3, 300)
    Q, V = np.meshgrid(q, v)
    E = np.vectorize(energy_density_proxy)(V, Q) / HC_ENERGY
    fig, ax = plt.subplots(figsize=PANEL)
    cs = ax.contour(Q, V, E, levels=[0.6, 0.8, 1.0, 1.2], colors=LBLUE, linestyles="--", linewidths=1)
    spots = []  # 등고선 라벨은 y≈0.75 부근(빈 곳)에
    for segs in cs.allsegs:
        pts = np.vstack(segs) if segs else np.empty((0, 2))
        pts = pts[(pts[:, 0] > 105) & (pts[:, 0] < 2500)]
        if len(pts):
            spots.append(tuple(pts[np.argmin(abs(pts[:, 1] - 0.75))]))
    ax.clabel(cs, fmt=lambda x: f"{x:.1f}×", fontsize=8, colors=BLUE, manual=spots)
    ax.axhspan(0, config.V_MIN, color=RED, alpha=0.15, lw=0)
    ax.axhspan(config.V_MAX, 1.3, color=GRAY, alpha=0.15, lw=0)
    ax.text(2900, 0.012, "Na plating risk (< 0.05 V)", color=RED, fontsize=8, ha="right")
    ax.text(110, 1.2, "cell voltage loss", color="#555555", fontsize=8)
    hc = config.HARD_CARBON
    ax.scatter(hc["capacity"], hc["voltage"], s=60, c="#555555", edgecolor="k", lw=0.6, zorder=5)
    ax.annotate("Hard carbon", (hc["capacity"], hc["voltage"]), (-8, -3), textcoords="offset points",
                fontsize=8, fontweight="bold", ha="right")
    f = d["final"]
    ax.scatter(f["capacity_mAh_g"], f["avg_V"], s=60, c=ORANGE, edgecolor="k", lw=0.6, zorder=5)
    ax.annotate("TiO$_{2}$ (this work)", (f["capacity_mAh_g"], f["avg_V"]), (6, 5), textcoords="offset points", zorder=7,
                bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none", alpha=0.85),
                fontsize=8, fontweight="bold", color=ORANGE)
    for a in d["alloys"]:
        ax.scatter(a["Q"], a["V"], s=40, c=NAVY, edgecolor="k", lw=0.5, zorder=5)
        ax.annotate(sub(a["discharged"]), (a["Q"], a["V"]), (-6, -14) if a["Q"] > 2000 else (5, 4), textcoords="offset points", fontsize=8.5, ha="right" if a["Q"] > 2000 else "left",
                    color=NAVY)
    ax.set_xscale("log")
    ax.set_xlim(100, 3000)
    ax.set_ylim(0, 1.3)
    ax.set_xticks([100, 200, 500, 1000, 2000])
    ax.set_xticklabels(["100", "200", "500", "1000", "2000"])
    ax.set_xlabel("Anode capacity (mAh g$^{-1}$)")
    ax.set_ylabel("Anode voltage (V vs Na/Na$^+$)")
    ax.text(0.98, 0.97, f"vs {config.CATHODE['name']} ({config.CATHODE['voltage']} V)\ncontour: E$_{{cell}}$ / E$_{{HC}}$",
            transform=ax.transAxes, ha="right", va="top", fontsize=8, color=BLUE, zorder=8,
            bbox=dict(boxstyle="square,pad=0.25", fc="white", ec="none", alpha=0.9))
    save(fig, "fig_energy_map.png", rect=AX_FULL)


def fig_candidate_map(s2):
    """후보 133개: 전압 x 용량, 출처별 색, 조건 창."""
    fig, ax = plt.subplots(figsize=(3.4, 3.4))
    ok = s2.dropna(subset=["avg_V", "capacity_mAh_g"])
    # 모양은 전부 원, 색으로만 구분
    isu = ok["u_sensitive"] == True  # noqa: E712
    styles = {"insertion": ("#3A9A5B", "MP Na insertion"), "alloy": (NAVY, "Na–M alloy"),
              "substituted": (LBLUE, "Li→Na substituted")}
    for k, (c, lab) in styles.items():
        g = ok[(ok["kind"] == k) & ~isu]
        ax.scatter(g["capacity_mAh_g"], g["avg_V"], s=16, c=c, edgecolor="none", alpha=0.9, label=f"{lab} ({len(g)})")
    u = ok[isu]
    ax.scatter(u["capacity_mAh_g"], u["avg_V"], s=16, c=RED, edgecolor="none", alpha=0.9,
               label=f"+U oxide/fluoride ({len(u)})")
    f = ok[ok["id"] == FINAL_ID].iloc[0]
    ax.scatter(f["capacity_mAh_g"], f["avg_V"], s=45, c=ORANGE, edgecolor="k", lw=0.6, zorder=6,
               label="final: TiO$_{2}$")
    ax.axhspan(config.V_MIN, config.V_MAX, xmin=0, xmax=1, color="#D9EAD3", alpha=0.5, lw=0, zorder=0)
    ax.axvline(config.MIN_CAPACITY, color=RED, ls=":", lw=1)
    ax.axhline(config.V_MIN, color=RED, ls=":", lw=1)
    ax.axhline(config.V_MAX, color=RED, ls=":", lw=1)
    ax.text(160, 2.72, "Q ≥ 150", color=RED, fontsize=8, va="center")
    ax.text(10.5, 0.55, "window\n0.05–1.0 V", color="#38761D", fontsize=8, va="center")
    ax.set_xscale("log")
    ax.set_xlim(10, 4000)
    ax.set_ylim(0, 2.9)
    ax.set_xlabel("Capacity (mAh g$^{-1}$)")
    ax.set_ylabel("Avg. voltage, M3GNet (V vs Na/Na$^+$)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2, handletextpad=0.3, columnspacing=1.0)
    ax.text(0.02, 0.97, f"n = {len(ok)}", transform=ax.transAxes, va="top", fontsize=8)
    save(fig, "fig_candidate_map.png")


CAT_EN = {"+U 산화물": ("+U oxide", RED), "Ti 산화물": ("Ti oxide", ORANGE),
          "그 외 (황화물 등)": ("others", BLUE)}


def fig_parity(d):
    fig, ax = plt.subplots(figsize=PANEL)
    lim = (0, 2.0)
    ax.plot(lim, lim, color="k", lw=0.8, ls="--")
    ax.fill_between(lim, [lim[0] - 0.3, lim[1] - 0.3], [lim[0] + 0.3, lim[1] + 0.3], color=GRAY, alpha=0.15, lw=0)
    for cat, (lab, c) in CAT_EN.items():
        pts = [p for p in d["parity"] if p["cat"] == cat]
        if not pts:
            continue
        err = d["parity_by_cat"][cat]["mean_err"]
        ax.scatter([p["x"] for p in pts], [p["y"] for p in pts], s=22, c=c, edgecolor="k", lw=0.4,
                   label=f"{lab} ({len(pts)})\n{err:+.2f} V")
    ax.set_xlim(lim)
    ax.set_ylim(lim)
    ax.set_xlabel("MP DFT avg. voltage (V)")
    ax.set_ylabel("M3GNet avg. voltage (V)")
    ax.legend(loc="center left", bbox_to_anchor=(1.03, 0.5), title="class (n)\nmean error", title_fontsize=8.5,
              handletextpad=0.2, labelspacing=1.0)
    callout(ax, 1.05, 0.25, 1.58, 0.7, "+U 산화물: 0.85 V 낮게", 1.5, 0.1, ha="center")
    ax.text(0.03, 0.97, f"MAE {d['parity_mae']:.2f} V\nn = {len(d['parity'])}\nband ±0.3 V",
            transform=ax.transAxes, ha="left", va="top", fontsize=8)
    save(fig, "fig_parity.png", rect=AX_LEGR)


def fig_tradeoff(d):
    fig, ax = plt.subplots(figsize=PANEL)
    t = [p for p in d["tradeoff"] if not p["u"] or p["group"] == "최종 후보"]
    sty = {"삽입형": (LBLUE, "insertion"), "합금": (NAVY, "alloy"), "최종 후보": (ORANGE, "final: TiO$_{2}$")}
    for g, (c, lab) in sty.items():
        pts = [p for p in t if p["group"] == g]
        big = g == "최종 후보"
        ax.scatter([p["dV"] for p in pts], [p["E"] for p in pts], s=45 if big else 24, c=c,
                   edgecolor="k", lw=0.4, label=f"{lab} ({len(pts)})", zorder=4 if big else 3)
    ax.scatter([config.HARD_CARBON["dV_percent"]], [1.0], s=45, c="#555555", edgecolor="k", lw=0.4,
               label="hard carbon", zorder=4)
    ax.axvspan(0, config.MAX_DV_PERCENT, color="#D9EAD3", alpha=0.6, lw=0, zorder=0)
    ax.axhline(1.0, color=GRAY, ls="--", lw=0.8)
    ax.text(config.MAX_DV_PERCENT + 6, 0.1, "ΔV ≤ 30 %", color="#38761D", fontsize=8)
    for p in t:
        if p["group"] == "합금" and p["E"] > 0.9:
            off = {"Na3P": (0, -12), "Na15Sn4": (0, 6), "Na3Sn": (-5, 3), "NaSi": (6, -3), "Na3Bi": (7, -5)}.get(p["label"], (4, 3))
            ax.annotate(sub(p["label"]), (p["dV"], p["E"]), off, textcoords="offset points", fontsize=8,
                        color=NAVY, ha="right" if off[0] < 0 else "center" if off[0] == 0 else "left")
    callout(ax, 110, 1.0, 450, 1.4, "에너지 > hard carbon\n= 모두 합금, 부피 2.3~5배", 300, 0.72, ha="center")
    ax.set_xlim(0, 460)
    ax.set_ylim(0, 1.45)
    ax.set_xlabel("Volume change ΔV (%)")
    ax.set_ylabel("E$_{cell}$ / E$_{hard\\ carbon}$")
    ax.legend(loc="lower right", handletextpad=0.2)
    save(fig, "fig_tradeoff.png", rect=AX_FULL)


def fig_arrhenius(d):
    fig, ax = plt.subplots(figsize=PANEL)
    names = {FINAL_ID: ("NaTi$_{2}$O$_{4}$ (TiO$_{2}$)", ORANGE, "o"), "Na-Sb": ("Na$_{3}$Sb", NAVY, "o"),
             "Na-P": ("Na$_{3}$P", "#3A9A5B", "o"), "Na-Sn": ("Na$_{15}$Sn$_{4}$", GRAY, "o")}
    summ = {r["id"]: r for r in d["md_summary"]}
    for k, (lab, c, m) in names.items():
        rows = [r for r in d["md"] if r["id"] == k and r["D_cm2_s"] and r["D_cm2_s"] > 0]
        used = [r for r in rows if r["framework_stable"] and r["na_diffusive"]]
        excl = [r for r in rows if r not in used]
        s = summ.get(k, {})
        ea = s.get("Ea_eV")
        tag = f"{lab}: E$_a$ {ea:.2f} eV" if ea else f"{lab}: E$_a$ n/a"
        ax.scatter([1000 / r["T"] for r in used], [np.log10(r["D_cm2_s"]) for r in used], s=24, c=c, marker=m,
                   edgecolor="k", lw=0.4, label=tag, zorder=4)
        ax.scatter([1000 / r["T"] for r in excl], [np.log10(r["D_cm2_s"]) for r in excl], s=24, c=c,
                   edgecolor="none", alpha=0.3, zorder=4)
        if ea:
            d300 = s["D300_cm2_s"]
            inv = np.linspace(1000 / max(r["T"] for r in used), 1000 / 300, 50)
            ax.plot(inv, np.log10(d300) - ea / KB * (inv / 1000 - 1 / 300) / np.log(10), color=c, ls="--", lw=0.9)
            ax.scatter([1000 / 300], [np.log10(d300)], s=36, c=c, edgecolor="k", lw=0.8, zorder=5)
            e = int(np.floor(np.log10(d300)))
            ax.annotate(f"{d300 / 10 ** e:.1f}×10$^{{{e}}}$", (1000 / 300, np.log10(d300)),
                        (-16, -13) if k == "Na-Sb" else (-8, -13),
                        textcoords="offset points", fontsize=8, color=c, ha="right")
    s_ti, s_sb = summ.get(FINAL_ID, {}), summ.get("Na-Sb", {})
    if s_ti.get("D300_cm2_s") and s_sb.get("D300_cm2_s"):
        y1, y2 = np.log10(s_sb["D300_cm2_s"]), np.log10(s_ti["D300_cm2_s"])
        ax.annotate("", xy=(3.2, y2 + 0.15), xytext=(3.2, y1 - 0.15),
                    arrowprops=dict(arrowstyle="<->", color=RED, lw=1))
        ax.text(3.12, (y1 + y2) / 2 + 0.3, f"약 {s_sb['D300_cm2_s'] / s_ti['D300_cm2_s'] / 1e4:.0f}만 배", color=RED,
                fontsize=8, ha="right", va="center", bbox=dict(boxstyle="square,pad=0.3", fc="white", ec=RED, lw=0.8))
    ax.axvline(1000 / 300, color=GRAY, lw=0.6, ls=":")
    ax.text(1000 / 300 - 0.04, -3.7, "300 K", ha="right", va="top", fontsize=8, color="#555555")
    ax.set_xlim(0.6, 3.55)
    ax.set_ylim(-13, -3.5)
    ax.set_xlabel("1000 / T (K$^{-1}$)")
    ax.set_ylabel("log$_{10}$ D$_{Na}$ (cm$^2$ s$^{-1}$)")
    ax.scatter([], [], s=24, c="#555555", alpha=0.3, edgecolor="none", label="faded: excluded")
    ax.legend(loc="lower left", handletextpad=0.2, borderaxespad=0.3, fontsize=8.5)
    save(fig, "fig_arrhenius.png", rect=AX_FULL)


# Materials Studio 기본 색: Ti 회색, O 빨강, Na/Li 보라
ATOM_COLOR = {"Na": (171, 92, 242), "Li": (204, 128, 255), "Ti": (191, 194, 199), "O": (255, 13, 13)}
# 화면 표시 반지름 (Å): 레퍼런스처럼 양이온은 크게, O 는 작게. 실제 최단거리(Ti-O 1.80, Na-O 2.17, Ti-Ti 2.88 Å)보다
# 두 반지름 합이 작아서 3차원에서 원자끼리 겹치지 않는다.
ATOM_RADIUS = {"Na": 1.00, "Li": 0.88, "Ti": 0.86, "O": 0.50}


def draw_structure(struct, name, rep=(1, 1, 1), view=(1, 0, 0), up=(0, 0, 1), px=1400, cell=True):
    """MS 풍 공 모형: z-buffer 로 무광 구를 그리고, 단위격자 선은 깊이를 비교해 원자에 가려지게 그린다."""
    from itertools import product

    from PIL import Image

    sc = struct.copy()
    sc.make_supercell(rep)
    fr = np.mod(np.array([x.frac_coords for x in sc]) + 1e-6, 1.0) - 1e-6
    fr = np.clip(fr, 0, None)
    sym = [x.specie.symbol for x in sc]
    M = sc.lattice.matrix
    cart = fr @ M
    corners = np.array(list(product([0, 1], repeat=3)), float) @ M
    center = corners.mean(axis=0)
    cart, corners = cart - center, corners - center
    v = np.array(view, float); v /= np.linalg.norm(v)
    u = np.array(up, float); u -= u.dot(v) * v; u /= np.linalg.norm(u)
    r = np.cross(u, v)
    X, Y, Z = cart @ r, cart @ u, cart @ v
    CX, CY, CZ = corners @ r, corners @ u, corners @ v
    R = np.array([ATOM_RADIUS.get(e, 0.9) for e in sym])
    pad = 0.25
    xmin, xmax = min((X - R).min(), CX.min()) - pad, max((X + R).max(), CX.max()) + pad
    ymin, ymax = min((Y - R).min(), CY.min()) - pad, max((Y + R).max(), CY.max()) + pad
    ss = 3
    scale = px * ss / max(xmax - xmin, ymax - ymin)
    W, H = int((xmax - xmin) * scale) + 1, int((ymax - ymin) * scale) + 1
    img = np.ones((H, W, 3))
    zbuf = np.full((H, W), -np.inf)
    L = np.array([-0.35, 0.40, 0.85]); L /= np.linalg.norm(L)
    Hv = L + np.array([0, 0, 1.0]); Hv /= np.linalg.norm(Hv)
    for k in np.argsort(Z):
        cx, cy, rr = (X[k] - xmin) * scale, (ymax - Y[k]) * scale, R[k] * scale
        x0, x1 = int(max(cx - rr, 0)), int(min(cx + rr + 1, W))
        y0, y1 = int(max(cy - rr, 0)), int(min(cy + rr + 1, H))
        gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        dx, dy = (gx - cx) / rr, (cy - gy) / rr
        d2 = dx ** 2 + dy ** 2
        dz = np.sqrt(np.clip(1 - d2, 0, 1))
        z = Z[k] + dz * R[k]
        win = (d2 <= 1) & (z > zbuf[y0:y1, x0:x1])
        n = np.stack([dx, dy, dz], -1)
        diff = np.clip(n @ L, 0, 1)
        spec = np.clip(n @ Hv, 0, 1) ** 25
        base = np.array(ATOM_COLOR.get(sym[k], (150, 150, 150))) / 255
        # 레퍼런스처럼 무광: 가운데 밝고 가장자리로 갈수록 약 0.55 까지 어두워짐, 반사광은 아주 약하게
        col = base * ((0.50 + 0.50 * diff) * (0.80 + 0.20 * dz))[..., None] + 0.06 * spec[..., None]
        img[y0:y1, x0:x1][win] = np.clip(col[win], 0, 1)
        zbuf[y0:y1, x0:x1][win] = z[win]
    if cell:  # 격자선: 선 위 점마다 깊이를 비교해 앞에 있는 원자에 가려지게
        hw = 1.6 * ss
        for i in range(8):
            for j in range(i + 1, 8):
                if bin(i ^ j).count("1") != 1:
                    continue
                p0 = np.array([(CX[i] - xmin) * scale, (ymax - CY[i]) * scale, CZ[i]])
                p1 = np.array([(CX[j] - xmin) * scale, (ymax - CY[j]) * scale, CZ[j]])
                nseg = int(np.hypot(*(p1[:2] - p0[:2]))) + 2
                for t in np.linspace(0, 1, nseg):
                    q = p0 + t * (p1 - p0)
                    xa, xb = int(max(q[0] - hw, 0)), int(min(q[0] + hw + 1, W))
                    ya, yb = int(max(q[1] - hw, 0)), int(min(q[1] + hw + 1, H))
                    vis = zbuf[ya:yb, xa:xb] < q[2] + 0.05
                    img[ya:yb, xa:xb][vis] = 0.1
    im = Image.fromarray((img * 255).astype(np.uint8)).resize((W // ss, H // ss), Image.LANCZOS)
    im.save(DATA / name)
    print("saved", name, im.size)


def fig_structures():
    from pymatgen.core import Structure
    from pymatgen.symmetry.analyzer import SpacegroupAnalyzer

    rel = lambda i: Structure.from_dict(json.loads((DATA / "relaxed" / f"{i}.json").read_text())["structure"])
    ana = SpacegroupAnalyzer(rel("sub-mp-390")).get_conventional_standard_structure()
    # a 축 방향에서 약간 비스듬히: 층이 겹쳐 보이지 않으면서 입체감만 준다
    tilt = (1, 0.10, 0.07)
    draw_structure(ana, "fig_struct_TiO2.png", rep=(1, 3, 1), view=tilt)
    draw_structure(rel("sub-mp-1192813"), "fig_struct_NaTi2O4.png", rep=(1, 1, 1), view=tilt)
    # Li 원형 = MP 의 LiTi2O4 (mp-1192813). s01b 는 Li->Na 로 바꾼 뒤 부피를 (1 + 0.6 x_Li) 배 키웠으므로
    # 그 배율을 정확히 되돌려 원래 MP 구조를 복원한다.
    cand = json.loads((DATA / "candidates.json").read_text(encoding="utf-8"))
    li = Structure.from_dict(cand["structures"]["sub-mp-1192813"]["structure"])
    x_na = li.composition.get_atomic_fraction("Na")
    li.replace_species({"Na": "Li"})
    li.scale_lattice(li.volume / (1.0 + 0.6 * x_na))
    draw_structure(li, "fig_struct_LiTi2O4.png", rep=(1, 1, 1), view=tilt)


def fig_voltage_profile(d):
    """TiO2 계산 전압 계단 vs hard carbon 전형적 곡선(개략도)."""
    fig, ax = plt.subplots(figsize=PANEL)
    q = np.linspace(0, 300, 200)
    hc = np.where(q < 120, 1.0 - 0.75 * q / 120, 0.25 - 0.17 * (q - 120) / 180)  # 기울기 구간 + 0 V 근처 평탄
    ax.plot(q, hc, color="#555555", lw=1.6, ls="--", label="hard carbon (schematic)")
    f = d["final"]
    ax.plot([0, f["capacity_mAh_g"], f["capacity_mAh_g"]], [f["avg_V"], f["avg_V"], 0.0], color=ORANGE, lw=2,
            label="TiO$_2$ (M3GNet)")
    ax.axhspan(0, config.V_MIN, color=RED, alpha=0.15, lw=0)
    ax.text(295, 0.012, "Na plating risk", color=RED, fontsize=8, ha="right")
    ax.annotate("", xy=(260, 0.12), xytext=(260, 0.5), arrowprops=dict(arrowstyle="->", color=RED, lw=1))
    ax.text(255, 0.52, "plateau\nnear 0 V", color=RED, fontsize=8, ha="right")
    ax.set_xlim(0, 310)
    ax.set_ylim(0, 1.2)
    ax.set_xlabel("Capacity (mAh g$^{-1}$)")
    ax.set_ylabel("Anode voltage (V vs Na/Na$^+$)")
    ax.legend(loc="upper right")
    save(fig, "fig_voltage_profile.png", rect=AX_FULL)


def fig_funnel(d):
    """후보 깔때기: 단계별 폭 = 후보 수 (log 아님, 비율 그대로)."""
    fn = d["funnel"]
    lab = ["Electrode systems", "Voltage 0.05–1.0 V", "No plating", "Capacity ≥ 150 mAh/g",
           "ΔV ≤ 30 %", "Reliability (no +U oxide)"]
    cols = ["#C9DAF0", "#A9C4E6", "#8BAFDC", "#5B8FC9", "#2E6DB4", ORANGE]
    fig, ax = plt.subplots(figsize=(3.6, 3.2))
    n0 = fn[0]["n"]
    h, gap = 1.0, 0.18
    for i, f in enumerate(fn):
        w = max(0.08, f["n"] / n0)
        w2 = max(0.08, fn[min(i + 1, len(fn) - 1)]["n"] / n0) if i < len(fn) - 1 else w
        y = -i * (h + gap)
        ax.fill([-w / 2, w / 2, w2 / 2, -w2 / 2], [y, y, y - h, y - h], color=cols[i], lw=0)
        ax.text(0.62, y - h / 2, f"{f['n']}", fontsize=10, fontweight="bold", va="center",
                color=ORANGE if i == len(fn) - 1 else NAVY)
        ax.text(-0.62, y - h / 2, f"{f['step']}  {lab[i]}", fontsize=8.5, va="center", ha="right", color="#333333")
    ax.set_xlim(-1.9, 0.85)
    ax.set_ylim(-len(fn) * (h + gap), 0.1)
    ax.set_axis_off()
    save(fig, "fig_funnel.png")


def fig_msd():
    """MSD 곡선: (a) TiO2 Na MSD 온도별, (b) 골격 MSD 로 본 붕괴 판정."""
    def load(folder, tag):
        return pd.read_csv(DATA / folder / f"{tag}_msd.csv")

    fig, (a1, a2) = plt.subplots(2, 1, figsize=PANEL, sharex=False)
    for T, c in [(1000, "#F4B183"), (1150, "#ED7D31"), (1300, "#C55A11")]:
        m = load("md_long", f"{FINAL_ID}_{T}K")
        a1.plot(m["t_ps"], m["msd_na"], color=c, lw=1.2, label=f"TiO$_2$ {T} K")
    m = load("md", "Na-Sb_1000K")
    a1.plot(m["t_ps"], m["msd_na"], color=NAVY, lw=1.2, ls="--", label="Na$_3$Sb 1000 K")
    a1.axhline(config.NA_MSD_MIN, color=GRAY, lw=0.8, ls=":")
    a1.set_ylabel("Na MSD (Å$^2$)")
    a1.set_xlabel("t (ps)")
    a1.set_ylim(-1, 26)
    a1.legend(loc="center left", bbox_to_anchor=(1.02, 0.5), fontsize=8, handlelength=1.4)
    a1.set_title("(a) Na MSD", fontsize=8, loc="left")
    for tag, folder, c, lab in [(f"{FINAL_ID}_1300K", "md_long", ORANGE, "TiO$_2$ 1300 K"),
                                ("Na-Sb_1000K", "md", NAVY, "Na$_3$Sb 1000 K"),
                                ("Na-Sn_800K", "md", RED, "Na$_{15}$Sn$_4$ 800 K")]:
        m = load(folder, tag)
        a2.plot(m["t_ps"], m["msd_framework"], color=c, lw=1.2, label=lab)
    a2.axhline(config.FRAMEWORK_MSD_LIMIT, color=GRAY, lw=0.8, ls=":")
    a2.text(49, config.FRAMEWORK_MSD_LIMIT * 1.2, "collapse limit 1 Å$^2$", fontsize=8, color="#555555", ha="right")
    a2.set_yscale("log")
    a2.set_ylim(0.1, 20)
    a2.set_ylabel("Framework MSD (Å$^2$)")
    a2.set_xlabel("t (ps)")
    a2.legend(loc="center left", bbox_to_anchor=(1.02, 0.5), fontsize=8, handlelength=1.4)
    a2.set_title("(b) framework stability", fontsize=8, loc="left")
    save(fig, "fig_msd.png", rect=dict(left=0.155, right=0.66, bottom=0.155, top=0.93, hspace=0.85))


def fig_md_thumb():
    """Workflow 용 작은 MD 그림: 글자 최소, 선 끝에 이름."""
    fig, ax = plt.subplots(figsize=(2.2, 1.7))
    m = pd.read_csv(DATA / "md_long" / f"{FINAL_ID}_1300K_msd.csv")
    ax.plot(m["t_ps"], m["msd_na"], color=ORANGE, lw=1.8)
    ax.text(50, m["msd_na"].iloc[-1] + 1.5, "TiO$_2$", color=ORANGE, fontsize=9, ha="right", fontweight="bold")
    m = pd.read_csv(DATA / "md" / "Na-Sb_1000K_msd.csv")
    ax.plot(m["t_ps"], m["msd_na"], color=NAVY, lw=1.8, ls="--")
    ax.text(m["t_ps"].iloc[-1] + 2, m["msd_na"].iloc[-1], "Na$_3$Sb", color=NAVY, fontsize=9, va="center",
            fontweight="bold")
    ax.set_xlim(0, 52)
    ax.set_ylim(0, 28)
    ax.set_xlabel("t (ps)", fontsize=9)
    ax.set_ylabel("Na MSD (Å$^2$)", fontsize=9)
    ax.tick_params(labelsize=8)
    save(fig, "fig_md_thumb.png")


def main():
    d = json.loads((DATA / "deck_data.json").read_text(encoding="utf-8"))
    fig_msd()
    fig_md_thumb()
    s2 = pd.read_csv(DATA / "stage2.csv")
    fig_energy_map(d)
    fig_candidate_map(s2)
    fig_parity(d)
    fig_tradeoff(d)
    fig_arrhenius(d)
    fig_voltage_profile(d)
    fig_funnel(d)
    fig_structures()


if __name__ == "__main__":
    main()
