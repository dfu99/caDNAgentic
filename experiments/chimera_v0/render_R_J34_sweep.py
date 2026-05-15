#!/usr/bin/env python3
"""AFK14-T3: complete R+J34 V12b sweep — 7 datapoints from R9 to R22.

J34 (pentagonal orthobirotunda) base radius ~16.21 nm. Naive prediction:
R18 (eq 15.63 nm) should be near-optimal. Empirical reality: pair distance
grows MONOTONICALLY with R from R9 (0.88) to R22 (6.63) — the J34 base's
inner-ring scaffold nucleotides cluster near the SMALL-R end of the
vertex polygon, so small hemis "snap into" the inner ring.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# All R+J34 V12b results 2026-05-13/15
# (R label, hemi_eq_nm, pair_nm, scaffold_max_nm, total_nt)
RESULTS = [
    ("R9",  8.07,  0.88, 1.75, 7122),   # CLEAN
    ("R10", 9.02,  1.46, 1.75, 7248),   # CLEAN
    ("R12", 9.96,  1.91, 2.04, 7794),   # marginal (sub-2 by V12 — close)
    ("R15", 12.80, 3.04, 3.20, 8676),
    ("R18", 15.63, 4.75, 4.87, 9810),
    ("R20", 17.52, 6.01, 6.14, 10923),
    ("R22", 18.47, 6.63, 6.80, 11486),
]


def main():
    _, axes = plt.subplots(1, 2, figsize=(14, 6))

    rs = [r[1] for r in RESULTS]
    pairs = [r[2] for r in RESULTS]
    scafs = [r[3] for r in RESULTS]
    labels = [r[0] for r in RESULTS]
    nts = [r[4] for r in RESULTS]

    # LEFT: pair + scaffold vs R
    ax = axes[0]
    ax.plot(rs, scafs, "o-", color="tab:purple", lw=2, markersize=11,
            label="scaffold max bond")
    ax.plot(rs, pairs, "s--", color="black", lw=1.5, markersize=9,
            label="NN pair distance")
    for r, p, s, lbl in zip(rs, pairs, scafs, labels):
        ax.annotate(lbl, (r, s), xytext=(0, 12),
                    textcoords="offset points", ha="center", fontsize=9)
    ax.axhline(2.0, ls="--", c="red", alpha=0.5, label="splicer-clean threshold")
    ax.axhline(4.77, ls=":", c="orange", alpha=0.5, label="J34 staple floor")
    ax.axvline(16.21, ls=":", c="green", alpha=0.5, label="J34 base radius")
    ax.set_xlabel("hemi equator R (nm)", fontsize=11)
    ax.set_ylabel("nm", fontsize=11)
    ax.set_title("R + J34 (pentagonal orthobirotunda) V12b sweep\n"
                 "Pair distance grows monotonically — small hemi snaps to inner ring",
                 fontsize=11)
    ax.legend(fontsize=9, loc="upper left")
    ax.grid(alpha=0.3)

    # RIGHT: nt vs scaffold quality
    ax = axes[1]
    colors = ["green" if s <= 2 else "orange" if s <= 5 else "red" for s in scafs]
    ax.scatter(nts, scafs, c=colors, s=180, edgecolor="black", zorder=5)
    for nt, s, lbl in zip(nts, scafs, labels):
        ax.annotate(f"{lbl}+J34", (nt, s), xytext=(8, 5),
                    textcoords="offset points", fontsize=9)
    ax.axhline(2.0, ls="--", c="red", alpha=0.5, label="splicer-clean")
    ax.axvline(7249, ls="--", c="tab:red", alpha=0.5, label="M13")
    ax.axvline(8064, ls=":", c="tab:green", alpha=0.5, label="p8064")
    ax.set_xlabel("total nt", fontsize=11)
    ax.set_ylabel("scaffold max bond (nm)", fontsize=11)
    ax.set_title("R+J34 family — sizes 7122-11486 nt, M13-fittable up to R10\n"
                 "Only R9, R10 are scaffold-clean (1.75 nm); R12 marginal at 2.04",
                 fontsize=11)
    ax.legend(fontsize=9, loc="upper left")
    ax.grid(alpha=0.3)

    plt.suptitle("AFK14-T3 NEW: R + J34 V12b family — 4 NEW variants R15-R22 documented\n"
                 "Best clean R9/R10+J34 @ 1.75 nm scaffold (4.77 nm J34 staple floor)",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "R_J34_sweep_2026-05-15.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
