#!/usr/bin/env python3
"""R+J34 V18 family — highly stable across all R."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# All R+J34 V18-pipeline results
RESULTS = [
    ("R9+J34",   8.07,  -1.16, "validated via V18 init via V12b path"),
    ("R10+J34",  9.02,  -1.16, "validated via V18 init via V12b path"),
    ("R12+J34",  9.96,  -1.128, "V18 NEW THIS TURN"),
    ("R18+J34",  15.63, None, "V12b only (~4.87 scaffold, not V18)"),
    ("R20+J34",  17.52, -0.98, "V18 MAY 5 RESCUE"),
]


def main():
    _, ax = plt.subplots(figsize=(12, 6))
    rs = [r[1] for r in RESULTS if r[2] is not None]
    es = [r[2] for r in RESULTS if r[2] is not None]
    labels = [r[0] for r in RESULTS if r[2] is not None]
    annotations = [r[3] for r in RESULTS if r[2] is not None]
    colors = ["tab:green" if "NEW THIS TURN" in a else "tab:blue" if "RESCUE" in a else "tab:cyan" for a in annotations]
    ax.scatter(rs, es, c=colors, s=300, edgecolor="black", zorder=5)
    for r, e, lbl, anno in zip(rs, es, labels, annotations):
        ax.annotate(f"{lbl}\n{e:.2f}/nt", (r, e),
                    xytext=(0, 14), textcoords="offset points",
                    ha="center", fontsize=10, fontweight="bold")
    ax.axhline(-1.0, ls="--", c="gray", alpha=0.5, label="canonical dsDNA")
    ax.set_xlabel("hemi equator radius R_eq (nm)", fontsize=11)
    ax.set_ylabel("oxDNA final energy per nt", fontsize=11)
    ax.set_title("R+J34 V18 family — highly stable across R (lesson #151)\n"
                 "R12+J34 NEW @ -1.13/nt joins R10+J34 (-1.16) as top stability",
                 fontsize=11)
    ax.legend(fontsize=10, loc="upper right")
    ax.grid(alpha=0.3)
    ax.set_ylim(-1.3, -0.7)
    plt.tight_layout()
    out = Path("figures/R_J34_v18_family_2026-05-20.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
