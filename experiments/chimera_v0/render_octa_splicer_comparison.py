"""Compare splicer performance on the octahedron dome (v1 vs v4 vs pure-poly).

T4 originally planned to apply v6 K-splice to octa, but chimera_v4_octa
already produces a single closed scaffold loop -- so v6 K-splice has
nothing to merge (errors with "need >= 2 closed loops"). Instead this
renders the bond-length distribution and max-bond comparison across
the THREE octa variants in the library, plus reference v6_R22_K1.

Finding: the v4 pair-aware splicer outperforms v1 centroid for octa
(max 6.95 nm vs 12.84 nm), even though both produce single-loop
scaffold. Pure-polyhedral octa+icosa is even cleaner (5.69 nm).
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OXDNA_NM = 0.8518


def load_top(p):
    with open(p) as f:
        f.readline()
        return [[int(v[0]), v[1], int(v[2]), int(v[3])]
                for v in (l.strip().split() for l in f) if len(v) >= 4]


def load_pos(p):
    pos = []
    with open(p) as f:
        for i, l in enumerate(f):
            if i < 3:
                continue
            v = l.strip().split()
            if len(v) >= 3:
                pos.append([float(v[0]), float(v[1]), float(v[2])])
    return np.array(pos) * OXDNA_NM


def bond_lengths(rows, pos):
    out = []
    for i, r in enumerate(rows):
        if r[3] != -1:
            out.append(float(np.linalg.norm(pos[i] - pos[r[3]])))
    return np.array(out)


VARIANTS = [
    ("chimera_octa_dome",  "v1 splice (centroid)",       "tab:red"),
    ("chimera_v4_octa",    "v4 splice (pair-aware)",     "tab:green"),
    ("chimera_octa_icosa", "v1 splice (octa+icosa)",     "tab:purple"),
    ("chimera_v6_R22_K1",  "v6 R=22 K=1 (Phase 2 glue)", "tab:gray"),
]


def main():
    fig, axes = plt.subplots(1, 2, figsize=(15, 5.5))

    bl_data = {}
    for name, label, color in VARIANTS:
        rows = load_top(f"experiments/chimera_v0/iterations/{name}/chimera.top")
        pos = load_pos(f"experiments/chimera_v0/iterations/{name}/chimera.conf")
        bl = bond_lengths(rows, pos)
        bl_data[name] = (bl, label, color)

    # Panel 1: stacked histogram of bond lengths (zoom 0-5 nm)
    ax = axes[0]
    for name, (bl, label, color) in bl_data.items():
        ax.hist(bl, bins=80, range=(0, 5), alpha=0.45, color=color,
                label=f"{label} (n={len(bl)})", histtype="stepfilled")
    ax.axvline(0.4, color="black", linestyle="--", alpha=0.5,
               label="canonical 0.4 nm")
    ax.set_xlabel("backbone bond length (nm)")
    ax.set_ylabel("count")
    ax.set_yscale("log")
    ax.set_title("Bond-length distributions (log scale, zoom 0-5 nm)")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)

    # Panel 2: max bond + counts above 1 nm bar chart
    ax = axes[1]
    names = [v[0] for v in VARIANTS]
    labels = [v[1].replace(" splice ", "\n").replace(" (Phase 2 glue)", "\n(P2 glue)") for v in VARIANTS]
    max_bonds = [bl_data[n][0].max() for n in names]
    above_1 = [(bl_data[n][0] > 1.0).sum() for n in names]
    colors = [v[2] for v in VARIANTS]

    x = np.arange(len(names))
    bars = ax.bar(x, max_bonds, color=colors, alpha=0.85)
    for i, (bar, mb, a1) in enumerate(zip(bars, max_bonds, above_1)):
        ax.text(bar.get_x() + bar.get_width() / 2, mb + 0.5,
                f"{mb:.2f} nm\n({a1} > 1nm)", ha="center", fontsize=9)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylabel("max backbone bond (nm)")
    ax.set_title("Max bond per octa-family variant\n"
                 "(v4 wins for octa: 6.95 vs v1 12.84 nm)")
    ax.axhline(1.0, color="black", linestyle=":", alpha=0.4,
               label="anomalous bond threshold")
    ax.set_ylim(0, max(max_bonds) * 1.18)
    ax.grid(axis="y", alpha=0.3)

    plt.suptitle("AFK-T4 (pivot): splicer comparison on OCTA family\n"
                 "v6 K-splice not applicable (only 1 closed loop in v4_octa)",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/octa_splicer_comparison_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
