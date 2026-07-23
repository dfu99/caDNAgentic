"""Render audit-2026-05-05.png — project status overview."""

import os
from datetime import date
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mp
import numpy as np


def main():
    fig = plt.figure(figsize=(16, 10))
    gs = fig.add_gridspec(2, 2, hspace=0.4, wspace=0.3)

    # ---- Panel 1: Milestone timeline ----
    ax1 = fig.add_subplot(gs[0, :])
    milestones = [
        ("2026-04-19", "Initial repo + GitHub", "infra"),
        ("2026-04-20", "Cron loop launched (3h cadence)", "infra"),
        ("2026-04-22", "23 iters / 8 variants / score plateau", "geom"),
        ("2026-04-23", "AFK pipeline: scaffold_v14 .oxdna emitted (5 caveats)", "scaffold"),
        ("2026-04-24", "PIVOT 1: drop cadnano substrate, go 3D-native", "pivot"),
        ("2026-05-02", "FIRST REAL .oxdna: pyDAEDALUS tetra + icosa", "milestone"),
        ("2026-05-03", "J34 dome .oxdna (8520 nt)", "milestone"),
        ("2026-05-03", "dnaxis hemisphere .oxdna (4494 nt)", "milestone"),
        ("2026-05-05", "Hemisphere flipped + 10 splice candidates <0.30nm", "milestone"),
    ]
    cmap = {"infra": "tab:gray", "geom": "tab:cyan", "scaffold": "tab:olive",
            "pivot": "tab:red", "milestone": "tab:green"}
    xs = list(range(len(milestones)))
    for i, (d, label, cat) in enumerate(milestones):
        ax1.scatter(i, 0, s=350, c=cmap[cat], edgecolor="black", zorder=3)
        ax1.annotate(f"{d}\n{label}", (i, 0),
                     xytext=(0, 25 if i % 2 == 0 else -65), textcoords="offset points",
                     ha="center", fontsize=8, fontweight="bold" if cat == "milestone" else "normal")
    ax1.plot(xs, [0] * len(xs), "k-", lw=2, alpha=0.5, zorder=1)
    ax1.set_xlim(-0.5, len(milestones) - 0.5)
    ax1.set_ylim(-1.5, 1.5)
    ax1.set_yticks([])
    ax1.set_xticks([])
    ax1.spines[["top", "left", "right", "bottom"]].set_visible(False)
    ax1.set_title("Project milestone timeline (2026-04-19 → 2026-05-05)", fontsize=13, pad=10)
    legend_handles = [mp.Patch(color=v, label=k) for k, v in cmap.items()]
    ax1.legend(handles=legend_handles, loc="upper right", fontsize=9, ncol=5)

    # ---- Panel 2: oxDNA artifact rollup ----
    ax2 = fig.add_subplot(gs[1, 0])
    artifacts = [
        ("scaffold_v14 (cadnano)", 3199, "placeholder"),
        ("tetrahedron (pyD)", 1116, "real"),
        ("icosahedron (pyD)", 5579, "real"),
        ("J34 dome (pyD)", 8520, "real"),
        ("hemisphere R=20nm (dnaxis)", 4494, "real"),
        ("CHIMERA SPLICE", 0, "pending"),
    ]
    names = [a[0] for a in artifacts]
    counts = [a[1] for a in artifacts]
    colors = ["lightgray" if a[2] == "placeholder" else
              ("tab:green" if a[2] == "real" else "tab:red") for a in artifacts]
    y = np.arange(len(names))
    ax2.barh(y, counts, color=colors, edgecolor="black")
    for i, c in enumerate(counts):
        if c > 0:
            ax2.text(c + 100, i, f"{c} nt", va="center", fontsize=9)
        else:
            ax2.text(100, i, "NOT YET BUILT", va="center", fontsize=9,
                     color="white", fontweight="bold")
    ax2.set_yticks(y)
    ax2.set_yticklabels(names, fontsize=9)
    ax2.invert_yaxis()
    ax2.set_xlabel("nucleotides")
    ax2.set_title("oxDNA artifact rollup", fontsize=12)
    ax2.axvline(8064, color="orange", linestyle="--", alpha=0.6, label="p8064 limit")
    ax2.axvline(7249, color="purple", linestyle="--", alpha=0.6, label="M13 limit")
    ax2.legend(loc="lower right", fontsize=8)

    # ---- Panel 3: Iteration coverage matrix ----
    ax3 = fig.add_subplot(gs[1, 1])
    iter_dirs = [
        ("pydaedalus_first_runs", True, True, True, False),
        ("j34_singleXO", True, True, True, False),
        ("dnaxis_hemi", True, True, True, False),
        ("j34_pyd", False, True, False, False),
        ("trunc_icosa_pyd", False, False, False, False),
        ("v14_dome_pyd", False, False, False, True),
        ("v14_full_pyd", False, False, False, True),
    ]
    cols = ["oxDNA", "topology", "render", "PLY only"]
    M = np.array([[c for c in row[1:]] for row in iter_dirs], dtype=float)
    ax3.imshow(M, aspect="auto", cmap="RdYlGn", vmin=0, vmax=1)
    ax3.set_xticks(range(len(cols)))
    ax3.set_xticklabels(cols, rotation=20, ha="right", fontsize=9)
    ax3.set_yticks(range(len(iter_dirs)))
    ax3.set_yticklabels([r[0] for r in iter_dirs], fontsize=9)
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            txt = "✓" if M[i, j] else ""
            ax3.text(j, i, txt, ha="center", va="center", color="black",
                     fontsize=14, fontweight="bold")
    ax3.set_title("Iteration directory coverage", fontsize=12)

    plt.suptitle(f"caDNAgentic AUDIT — {date.today().isoformat()}\n"
                 f"3 of 7 iteration dirs have real .oxdna · 4 working oxDNA artifacts · 1 splice pending",
                 fontsize=14, y=0.99)
    plt.tight_layout(rect=(0, 0, 1, 0.96))
    out = "figures/audit-2026-05-05.png"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    plt.savefig(out, dpi=120, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
