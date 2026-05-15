#!/usr/bin/env python3
"""AFK14-T2: library Pareto front — size vs cleanliness, colored by era.

Reads /tmp/lib_pareto_2026-05-15.csv (output of validate_by_strand.py --all
--threshold 2.0 --csv). 166 variants total.

Pareto-optimal variants are those where no other variant has BOTH smaller
nt count AND smaller scaffold max bond.
"""

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


CSV_PATH = "/tmp/lib_pareto_2026-05-15.csv"


def classify_era(name):
    n = name.lower()
    # Pure-poly V12b (no R prefix, _v12b suffix, contains poly name)
    if "_v12b" in n and not n.startswith("chimera_r"):
        return "pure-poly V12b"
    # Dual-hemi sphere or asym
    if "_r" in n and ("sphere" in n or "ovoid" in n or "asym" in n or "domecap" in n) and "_v12b" in n:
        return "dnaxis-only"
    # Hemi+poly V12b
    if "_v12b" in n or "_v12" in n:
        return "hemi+poly V12b"
    # Multi-cap v11
    if "_v11" in n or "_v10" in n or "multi" in n:
        return "multi-cap V11"
    # Default: legacy
    return "legacy v1/v4"


COLORS = {
    "dnaxis-only":     "tab:blue",
    "pure-poly V12b":  "tab:green",
    "hemi+poly V12b":  "tab:orange",
    "multi-cap V11":   "tab:purple",
    "legacy v1/v4":    "lightgray",
}


def main():
    rows = []
    with open(CSV_PATH) as f:
        r = csv.DictReader(f)
        for row in r:
            try:
                rows.append({
                    "dir": row["dir"],
                    "n_nt": int(row["n_nt"]),
                    "scaffold_max": float(row["scaffold_max_bond_nm"]),
                    "staple_max": float(row["staple_max_bond_nm"]),
                    "era": classify_era(row["dir"]),
                })
            except (ValueError, KeyError):
                continue

    # Compute Pareto front
    # Sort by nt ascending, then check if scaffold_max is strictly less than any prior
    sorted_rows = sorted(rows, key=lambda r: r["n_nt"])
    pareto = []
    cur_min = float("inf")
    for r in sorted_rows:
        if r["scaffold_max"] < cur_min:
            pareto.append(r)
            cur_min = r["scaffold_max"]

    print(f"Total variants: {len(rows)}")
    print(f"Pareto-optimal: {len(pareto)}")

    _, ax = plt.subplots(figsize=(15, 8))

    # Plot all variants
    for era_name, color in COLORS.items():
        era_rows = [r for r in rows if r["era"] == era_name]
        if not era_rows:
            continue
        xs = [r["n_nt"] for r in era_rows]
        ys = [r["scaffold_max"] for r in era_rows]
        ax.scatter(xs, ys, c=color, s=40, alpha=0.6, edgecolor="black",
                   linewidths=0.4, label=f"{era_name} ({len(era_rows)})")

    # Highlight Pareto front
    p_xs = [r["n_nt"] for r in pareto]
    p_ys = [r["scaffold_max"] for r in pareto]
    ax.plot(p_xs, p_ys, "-", color="red", lw=2, alpha=0.7, zorder=4,
            label=f"Pareto front ({len(pareto)} variants)")
    ax.scatter(p_xs, p_ys, s=180, marker="*", color="red", edgecolor="black",
               linewidth=1, zorder=5)

    # Annotate Pareto front
    for r in pareto:
        short = r["dir"].replace("chimera_", "")
        ax.annotate(short, (r["n_nt"], r["scaffold_max"]),
                    xytext=(5, 5), textcoords="offset points",
                    fontsize=7.5, color="darkred", alpha=0.7)

    ax.axhline(2.0, ls="--", c="red", alpha=0.4, label="splicer-clean (2 nm)")
    ax.axvline(7249, ls="--", c="orange", alpha=0.4, label="M13 (7249 nt)")
    ax.axvline(8064, ls=":", c="green", alpha=0.4, label="p8064")
    ax.set_xlabel("total nucleotides", fontsize=12)
    ax.set_ylabel("scaffold max bond (nm)", fontsize=12)
    ax.set_title(f"AFK14-T2: caDNAgentic library Pareto — size vs scaffold cleanliness\n"
                 f"{len(rows)} variants across 5 eras; {len(pareto)} Pareto-optimal "
                 f"(R12+R12 sphere LEADER at 1.69 nm, 3006 nt)",
                 fontsize=12, fontweight="bold")
    ax.legend(fontsize=9, loc="upper right")
    ax.grid(alpha=0.3)
    ax.set_yscale("log")

    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "library_pareto_2026-05-15.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")

    print("\nPareto-optimal variants (smallest nt → cleanest):")
    for r in pareto:
        era_label = r["era"]
        print(f"  {r['n_nt']:6d} nt | scaffold {r['scaffold_max']:.2f} nm | "
              f"{Path(r['dir']).name} ({era_label})")


if __name__ == "__main__":
    main()
