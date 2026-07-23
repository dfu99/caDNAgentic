#!/usr/bin/env python3
"""Visualize the strand-decomposed eval (V13 iteration of lesson #100 eval).

Two-axis scatter: scaffold-max-bond (splicer attribution) vs staple-max-bond
(upper-cap pyDAEDALUS attribution). Quadrants:
  - bottom-left: splicer good AND upper-cap clean (the win zone)
  - bottom-right: splicer good, but upper-cap has staple anomaly
  - top: splicer left scaffold gap (bad splice)
"""

from pathlib import Path
import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


CSV_PATH = "/tmp/chimera_strand_decomp_2nm.csv"


def parse_class(name):
    n = name.lower()
    if "j34" in n: return "J34"
    if "icosa" in n: return "icosa"
    if "dodeca" in n: return "dodeca"
    if "octa" in n: return "octa"
    if "cube" in n: return "cube"
    if "tetra" in n: return "tetra"
    if "_v" in n or n.startswith("chimera_v"): return "legacy_v2-v6"
    return "other"


COLORS = {
    "tetra": "red",
    "cube": "purple",
    "octa": "tab:blue",
    "dodeca": "tab:orange",
    "icosa": "tab:green",
    "J34": "tab:brown",
    "legacy_v2-v6": "gray",
    "other": "lightgray",
}


def main():
    rows = []
    with open(CSV_PATH) as f:
        r = csv.DictReader(f)
        for row in r:
            rows.append(row)

    _, axes = plt.subplots(1, 2, figsize=(14, 6))

    # LEFT: zoomed in to splicer-success zone
    ax = axes[0]
    for r in rows:
        cls = parse_class(r["dir"])
        scaf = float(r["scaffold_max_bond_nm"])
        stap = float(r["staple_max_bond_nm"])
        if scaf > 8 or stap > 8:
            continue
        marker = "*" if scaf <= 2.0 else "o"
        size = 250 if scaf <= 2.0 else 80
        ax.scatter(scaf, stap, s=size, color=COLORS.get(cls, "gray"),
                   marker=marker, edgecolor="black", linewidth=0.6,
                   label=cls if cls not in {x.get_label() for x in ax.collections} else None)
        if scaf <= 2.0:
            short = r["dir"].replace("chimera_", "")
            ax.annotate(short, (scaf, stap), xytext=(scaf + 0.05, stap + 0.05),
                        fontsize=8, fontweight="bold")

    ax.axvline(1.0, ls=":", c="gray", alpha=0.4, label="PI eval (1 nm)")
    ax.axvline(2.0, ls="--", c="red", alpha=0.6, label="splicer-success (2 nm)")
    ax.axhline(5.0, ls="--", c="gray", alpha=0.5, label="5 nm bond floor")
    ax.set_xlabel("scaffold max bond (nm) — splicer attribution", fontsize=11)
    ax.set_ylabel("staple max bond (nm) — pyDAEDALUS attribution", fontsize=11)
    ax.set_title("Splice quality decomposed by strand\n"
                 "★ = splicer-clean variant (scaffold ≤ 2 nm)",
                 fontsize=11)
    ax.set_xlim(0, 8)
    ax.set_ylim(0, 8)
    ax.grid(alpha=0.3)
    # dedupe legend
    handles, labels = ax.get_legend_handles_labels()
    seen = set()
    keep_h, keep_l = [], []
    for h, l in zip(handles, labels):
        if l not in seen:
            seen.add(l)
            keep_h.append(h)
            keep_l.append(l)
    ax.legend(keep_h, keep_l, fontsize=8, loc="upper left")

    # RIGHT: histogram of scaffold max bonds
    ax = axes[1]
    scaf_vals = [float(r["scaffold_max_bond_nm"]) for r in rows]
    scaf_clean_vals = [v for v in scaf_vals if v <= 2.0]
    scaf_warn_vals = [v for v in scaf_vals if 2.0 < v <= 10.0]
    scaf_bad_vals = [v for v in scaf_vals if v > 10.0]

    ax.hist(scaf_clean_vals, bins=[0, 0.5, 1.0, 1.5, 2.0], color="green",
            alpha=0.7, edgecolor="black", label=f"splicer-clean (≤2 nm): {len(scaf_clean_vals)}")
    ax.hist(scaf_warn_vals, bins=[2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0],
            color="orange", alpha=0.7, edgecolor="black",
            label=f"marginal (2-10 nm): {len(scaf_warn_vals)}")
    ax.hist(scaf_bad_vals, bins=[10, 15, 20, 25, 30, 35, 40], color="red",
            alpha=0.7, edgecolor="black",
            label=f"broken (>10 nm): {len(scaf_bad_vals)}")
    ax.axvline(2.0, ls="--", c="red", alpha=0.6)
    ax.axvline(1.0, ls=":", c="gray", alpha=0.4)
    ax.set_xlabel("scaffold max bond (nm)", fontsize=11)
    ax.set_ylabel("variants", fontsize=11)
    ax.set_title(f"Library scaffold-max-bond distribution\n"
                 f"{len(scaf_clean_vals)}/{len(rows)} variants splicer-clean",
                 fontsize=11)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3, axis="y")
    ax.set_xlim(0, 42)

    plt.suptitle("Strand-decomposed eval (V13 iteration of lesson #100)\n"
                 "Splicer attribution isolated from pyDAEDALUS baseline — 8/123 fully splicer-clean",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "strand_decomposed_eval_2026-05-13.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
