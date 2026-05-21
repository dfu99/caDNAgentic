#!/usr/bin/env python3
"""AFK57-T2: visualization of lessons codified — 17 lessons #180-196."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path("/home/dan/Documents/code/caDNAgentic")


def main():
    fig = plt.figure(figsize=(16, 11))
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 1.2])

    # Lessons accumulation
    ax = fig.add_subplot(gs[0, 0])
    dates = ['2024-Q4', '2025-Q1', '2025-Q2', '2026-04', '2026-05-15',
             '2026-05-19', '2026-05-20', '2026-05-21']
    lesson_counts = [50, 100, 130, 160, 170, 175, 179, 196]
    ax.plot(range(len(dates)), lesson_counts, 'o-', c='darkblue',
             markersize=12, lw=2, markeredgecolor='black')
    ax.scatter([7], [196], s=400, c='gold', edgecolor='black',
                marker='*', zorder=5, label='Today: +17')
    for x, y in zip(range(len(dates)), lesson_counts):
        ax.annotate(str(y), (x, y), xytext=(0, 10),
                     textcoords='offset points', ha='center', fontsize=10,
                     fontweight='bold')
    ax.set_xticks(range(len(dates)))
    ax.set_xticklabels(dates, rotation=30, ha='right', fontsize=9)
    ax.set_ylabel("Cumulative lessons", fontsize=11)
    ax.set_title("Lessons.md growth — codified knowledge accretion",
                  fontsize=11, fontweight="bold")
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3)

    # Lessons by category (this session)
    ax = fig.add_subplot(gs[0, 1])
    cats = ['SAWTOOTH\nphysics', 'CUDA MD\npipeline', 'NESTED\nbonus',
            'Symmetry\nhierarchy', 'Library\ngrowth', 'Misc/\nworkflow']
    counts = [4, 4, 2, 1, 2, 4]  # 17 total
    colors = ['darkred', 'darkblue', 'darkgreen', 'darkviolet', 'goldenrod', 'gray']
    ax.bar(cats, counts, color=colors, edgecolor='black')
    for i, c in enumerate(counts):
        ax.annotate(str(c), (i, c), xytext=(0, 3), textcoords='offset points',
                     ha='center', fontsize=11, fontweight='bold')
    ax.set_ylabel("Lessons added")
    ax.set_title("17 new lessons by category (this session)",
                  fontsize=11, fontweight='bold')
    ax.grid(alpha=0.3, axis='y')

    # 5 key findings text
    ax = fig.add_subplot(gs[1, :])
    ax.axis("off")
    findings = (
        f"AFK57-T2 — LESSONS #180-196: 17 codified findings from 2026-05-21 session\n"
        f"\n"
        f"⚡ SAWTOOTH PHYSICS (4 lessons):\n"
        f"  #184 — Discovered SAWTOOTH structure in nested_cube R-curve (period 2nm in R)\n"
        f"  #185 — Origin: dnaxis ring quantization (INTERHELICAL = 2.6 nm)\n"
        f"  #186 — SAWTOOTH SURVIVES CUDA MD (R13→R16 slope preserved 98% under thermal)\n"
        f"  #188 — Model 4 emerges as PERIOD-AVERAGED R-trend (sawtooth oscillates around M4)\n"
        f"\n"
        f"⚡ CUDA MD VALIDATION PIPELINE (4 lessons):\n"
        f"  #180 — V12b auto-NN splicer eliminates manual splice-xy (PI Slack ask)\n"
        f"  #181 — V16 must enforce BOTH bond bounds (added LOWER bound, expand compressed)\n"
        f"  #182 — Pipeline: V16(0.55-0.85) → CPU min stage 1 → CPU min stage 2 → CUDA MD 50k\n"
        f"  #183 — MD validity test: strand-COM drift < 5 nm and no >10 nm outliers\n"
        f"\n"
        f"⚡ NESTED BONUS MECHANISM (2 lessons):\n"
        f"  #189 — NESTED bonus = INNER-OUTER concentric shell (not face density)\n"
        f"          cube → nested_cube:        +260 mU (true inner shell)\n"
        f"          cube → reinforced_cube:    +41 mU  (face triangulation only)\n"
        f"  #195 — DESIGN RULE: prefer concentric-shell polyhedra for scale-up\n"
        f"\n"
        f"⚡ SYMMETRY HIERARCHY (1 lesson):\n"
        f"  #190 — D_9d 9-fold SUB-M4 by 40 mU/nt (worst tested symmetry class)\n"
        f"          Hierarchy: O_h ≥ I_h > T_d > D_5h > D_5d > D_3h > D_9d (worst)\n"
        f"\n"
        f"⚡ LIBRARY GROWTH (2 lessons):\n"
        f"  #187 — OCTA sawtooth PHASE-SHIFTED 1 nm from CUBE — topology-dependent jumps\n"
        f"  #194 — Library 63+ chimeras with measurements, R range 9-20 nm\n"
        f"\n"
        f"⚡ MISC/WORKFLOW (4 lessons):\n"
        f"  #191 — dnaxis crashes at R=17 (ring adjacency KeyError quirk; workaround = skip)\n"
        f"  #192 — TIGHTEST splice ever R20+nested_cube at 0.277 nm V12b pair distance\n"
        f"  #193 — DNA-origami validity confirmed: ONE continuous closed scaffold for R9+nested_cube\n"
        f"  #196 — Torus chimera FAILED (62 nm splice gap; topology incompatible with hemi-splice arch)\n"
        f"\n"
        f"IMPACT:\n"
        f"  Future chimera work has actionable rules now codified instead of in memory:\n"
        f"  ▸ Design rule: ODD R for nested_cube, any R for nested_octa\n"
        f"  ▸ Splice strategy: V12b auto (no manual xy needed)\n"
        f"  ▸ Validation: CUDA MD pipeline available, ~30 sec per chimera\n"
        f"  ▸ Topology choice: prefer concentric-shell nested forms over triangulated\n"
        f"  ▸ Symmetry choice: O_h/I_h good; avoid D_9d 9-fold\n"
        f"\n"
        f"NEXT (AFK57 T3-T8):\n"
        f"  T3: R22+nested_cube (extend R-curve beyond R=20)\n"
        f"  T4: CUDA MD validate R20+nested_cube (highest-R MD test)\n"
        f"  T5: Confirm octa jump location via R11/R12+nested_octa fill\n"
        f"  T6: Test R19 dnaxis quirk\n"
        f"  T7: Codify pipeline as run_validate_chimera.sh\n"
        f"  T8: Update CLAUDE.md with chimera spec sheet\n"
    )
    ax.text(0.005, 0.99, findings, transform=ax.transAxes, fontsize=8.5,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="darkblue", linewidth=2))

    plt.suptitle("AFK57-T2: 17 lessons codified (#180-196) — chimera science crystallized",
                  fontsize=14, fontweight="bold")
    plt.tight_layout()
    out = ROOT / "figures/AFK57T2_lessons_codified_2026-05-21.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
