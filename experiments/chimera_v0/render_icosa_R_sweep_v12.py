#!/usr/bin/env python3
"""Render: R-sweep for icosa upper-cap via V12 splicer.

Shows that for icosa, smaller hemi gives smaller V12 pair distance, even
when |delta R| isn't minimized. Tests the lesson #102 prediction.
"""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# From measurements during this session.
DATA = [
    # (R label, hemi_eq_r_nm, pair_dist_nm, max_bond_nm, delta_R_nm, n_nt)
    ("R10",  9.02,  None, None, 9.02 - 16.21, 1008),
    ("R12",  9.96,  None, None, 9.96 - 16.21, 1554),
    ("R15",  12.80, None, None, 12.80 - 16.21, 2436),
    ("R16",  13.74, 6.31, 6.47, 13.74 - 16.21, 2982),  # NEW
    ("R18",  15.63, 8.11, 8.18, 15.63 - 16.21, 3570),
    ("R20",  17.52, 9.93, 10.04, 17.52 - 16.21, 4494),
    ("R22",  18.47, None, None, 18.47 - 16.21, 5124),
    ("R25",  21.31, None, None, 21.31 - 16.21, 6636),
]

ICOSA_BASE_R = 16.21


def main():
    measured = [d for d in DATA if d[2] is not None]
    rs = [d[1] for d in measured]
    pds = [d[2] for d in measured]
    mbs = [d[3] for d in measured]
    drs = [d[4] for d in measured]

    _, axes = plt.subplots(1, 2, figsize=(13, 5.5))

    ax = axes[0]
    ax.plot(rs, pds, "o-", color="tab:blue", lw=2, label="V12 pair distance", markersize=10)
    ax.plot(rs, mbs, "s--", color="tab:red", lw=1.5, label="max scaffold bond", markersize=8)
    ax.axvline(ICOSA_BASE_R, ls=":", c="green", lw=2, label=f"icosa base R = {ICOSA_BASE_R} nm")
    ax.axhline(5.0, ls="--", c="gray", alpha=0.5, label="5 nm splice quality floor")
    for r, pd, _, dr in zip(rs, pds, mbs, drs):
        ax.annotate(f"|ΔR|={abs(dr):.1f}", (r, pd), xytext=(r+0.2, pd+0.3), fontsize=9)
    ax.set_xlabel("hemi equator radius (nm)", fontsize=11)
    ax.set_ylabel("nm", fontsize=11)
    ax.set_title("Icosa-upper splice quality vs hemi R\n(V12 NN-pair search, splice_chimera_v12_auto.py)", fontsize=11)
    ax.legend(fontsize=9, loc="upper left")
    ax.grid(alpha=0.3)

    ax = axes[1]
    measured_mask = [d[2] is not None for d in DATA]
    colors = ["tab:blue" if m else "lightgray" for m in measured_mask]
    sizes = [200 if m else 80 for m in measured_mask]
    for i, d in enumerate(DATA):
        ax.scatter(d[1], d[4], s=sizes[i], c=colors[i],
                   edgecolor="black", linewidth=1.2 if measured_mask[i] else 0.5)
        ax.annotate(d[0], (d[1], d[4]), xytext=(d[1]+0.2, d[4]+0.15), fontsize=9,
                    color="black" if measured_mask[i] else "gray")
    ax.axhline(0.0, ls="--", c="green", alpha=0.6, label="ΔR = 0 (perfect R-match)")
    ax.axvline(ICOSA_BASE_R, ls=":", c="green", lw=2, alpha=0.6,
               label=f"icosa base R = {ICOSA_BASE_R} nm")
    ax.set_xlabel("hemi equator radius (nm)", fontsize=11)
    ax.set_ylabel("ΔR = R_hemi - R_icosa  (nm)", fontsize=11)
    ax.set_title("R-alignment space for icosa upper\n(blue = measured with V12; gray = untested)", fontsize=11)
    ax.legend(fontsize=9, loc="lower right")
    ax.grid(alpha=0.3)

    plt.suptitle("Icosa upper-cap: V12 R-sweep — NEW chimera_R16_icosa_v12\nSmaller R beats |ΔR|-minimized R20 — lesson #103",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "icosa_R_sweep_v12_2026-05-13.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
