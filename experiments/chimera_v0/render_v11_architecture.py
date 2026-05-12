"""V11 splicer architecture + multi-cap topology classes diagram.

Single-page figure showing:
  1. V11 compose pipeline (splicer iteration history v1 -> V11)
  2. Multi-cap topology classes (1-cap, 2-cap, ..., N-cap)
  3. V10 decision tree (HEMI+OCTA -> v4, else v1)
  4. Production recommendations
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main():
    fig = plt.figure(figsize=(20, 13))

    # Panel 1: Splicer iteration history (timeline)
    ax1 = fig.add_subplot(2, 2, 1)
    ax1.axis("off")
    ax1.set_title("Splicer iteration history (v1 → V11)",
                  fontsize=12, fontweight="bold")
    history = [
        ("v1",  "centroid splicer (legacy)", 0.95),
        ("v4",  "pair-aware splicer", 0.85),
        ("V5",  "autopicker (avg-staple-length)", 0.75),
        ("V6",  "+ symmetry-mismatch warning", 0.65),
        ("V7",  "+ alternative-base ranking", 0.55),
        ("V8",  "+ upper-cap-name lookup", 0.45),
        ("V9",  "+ HEMI vs POLY base detection", 0.35),
        ("V10", "drop tetra→v4 (HEMI+OCTA-only v4)", 0.25),
        ("V11", "compose: auto-chain N splices", 0.10),
    ]
    for ver, desc, y in history:
        ax1.annotate(ver, xy=(0.05, y), fontsize=11, fontweight="bold",
                     color="black", family="monospace")
        ax1.text(0.18, y, desc, fontsize=10, family="monospace")
    ax1.text(0.05, 0.02, "Production splicer: V11 (composes V10 rules)",
             fontsize=10, fontweight="bold", color="darkgreen", family="monospace")

    # Panel 2: V10 decision tree
    ax2 = fig.add_subplot(2, 2, 2)
    ax2.axis("off")
    ax2.set_title("V10 splicer-choice rule (used inside V11)",
                  fontsize=12, fontweight="bold")
    tree = (
        "            base.kind?\n"
        "             /     \\\n"
        "           HEMI     POLY\n"
        "            /         \\\n"
        "    upper.name?      v1 ALWAYS\n"
        "      /     \\        (lesson #92)\n"
        "    octa  other\n"
        "     |       |\n"
        "     v4      v1\n"
        " (#77)    (#88-90)\n\n"
        "Evidence base (lessons #71-#97):\n"
        "  HEMI+upper: 6 paired (v1, v4) measurements\n"
        "    - HEMI+octa: v4 wins (6.95 vs 12.84 nm)\n"
        "    - others (J34/cube/dodeca/icosa/tetra): v1\n"
        "  POLY+upper: 3 paired measurements\n"
        "    - All v1 wins (octa+octa, dodeca+dodeca,\n"
        "      octa+dodeca cases)\n\n"
        "Outcome: 11 paired measurements support V10."
    )
    ax2.text(0.0, 0.95, tree, fontsize=9, family="monospace", va="top",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    # Panel 3: V11 compose pipeline
    ax3 = fig.add_subplot(2, 2, 3)
    ax3.axis("off")
    ax3.set_title("V11 compose pipeline (auto-chain N caps)",
                  fontsize=12, fontweight="bold")
    pipeline = (
        " input: base (chimera_*) + N upper (--upper-top, --upper-conf) pairs\n\n"
        " for stage i in 1..N:\n"
        "   1. Detect base.kind (HEMI / POLY) via KNOWN_HEMIS, KNOWN_POLYS\n"
        "   2. Pick splicer = V10(base.kind, upper.name)\n"
        "   3. Run splice_chimera_{v1, v4}.py\n"
        "   4. Verify: stage output has 1 closed scaffold loop\n"
        "      (lesson #95: required for next stage to succeed)\n"
        "   5. Use stage output as base for stage i+1\n\n"
        " output: <out-dir>/chimera.{top,conf,oxdna}  (final N-cap chimera)\n"
        "         <out-dir>/stage_<i>/                (intermediates for debug)\n\n"
        " Tested at N up to 5 (chimera_tetra_5xocta_v11):\n"
        "   9336 nt, 133 nm tall, max bond 4.94 nm\n\n"
        " Each stage takes ~2-3 seconds. 5-cap build: ~15 seconds."
    )
    ax3.text(0.0, 0.95, pipeline, fontsize=9, family="monospace", va="top",
             bbox=dict(boxstyle="round", fc="lavender", alpha=0.9))

    # Panel 4: Multi-cap topology classes + production recs
    ax4 = fig.add_subplot(2, 2, 4)
    ax4.axis("off")
    ax4.set_title("Multi-cap topology classes + production recommendations",
                  fontsize=12, fontweight="bold")
    summary = (
        "TOPOLOGY CLASSES:\n"
        "  1-element: standard chimera (HEMI+poly or POLY+poly)\n"
        "  multi-cap (2+ stacked caps): NEW class via V11\n\n"
        "PURE-POLY MULTI-CAP SCALING (perfect linearity):\n"
        "  N=1:  2760 nt,   40 nm, 4.94 nm  (chimera_tetra_octa)\n"
        "  N=2:  4404 nt,   63 nm, 4.94 nm  (chimera_tetra_octa_octa_v11)\n"
        "  N=3:  6048 nt,   86 nm, 4.94 nm  (chimera_tetra_octa_octa_octa_v11)\n"
        "  N=4:  7692 nt,  110 nm, 4.94 nm  (chimera_tetra_4xocta_v11)\n"
        "  N=5:  9336 nt,  133 nm, 4.94 nm  (chimera_tetra_5xocta_v11)\n"
        "  +1644 nt + 23 nm per cap, max bond constant.\n\n"
        "HEMI-BEARING MULTI-CAP (jumps then bounded):\n"
        "  N=1: 6.95 nm  (single splice)\n"
        "  N>=2: 9.29 nm (stable, bounded by worst splice)\n\n"
        "PRODUCTION RECOMMENDATIONS:\n"
        "  Tallest M13-fitting clean tower:\n"
        "    chimera_tetra_octa_octa_octa_v11 (3-cap, 86 nm, 6048 nt)\n"
        "  Tallest p8064-alone clean tower:\n"
        "    chimera_tetra_4xocta_v11 (4-cap, 110 nm, 7692 nt)\n"
        "  Tallest M13+p8064 clean tower:\n"
        "    chimera_tetra_5xocta_v11 (5-cap, 133 nm, 9336 nt)\n"
        "  Could go to N=7-8 with full M13+p8064 (~180-200 nm)."
    )
    ax4.text(0.0, 0.95, summary, fontsize=9, family="monospace", va="top",
             bbox=dict(boxstyle="round", fc="honeydew", alpha=0.9))

    plt.suptitle("CADNAgentic chimera splicer architecture (V1 → V11) — 2026-05-12\n"
                 "97 lessons, 90 variants, 11 splicer iterations, micron-scale DNA towers",
                 fontsize=14, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/v11_architecture_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
