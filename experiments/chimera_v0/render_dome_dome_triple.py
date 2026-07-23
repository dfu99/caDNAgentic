#!/usr/bin/env python3
"""AFK64-T2/T3: dome+dome 1e7 triple comparison.

All three dome+dome equator splices at full 1e7 CUDA DNA2 on RunPod (RTX 2000 Ada):
  cube_dome + octa_dome    (AFK63-T1)
  cube_dome + dodeca_dome  (AFK64-T2a)
  dodeca_dome + octa_dome  (AFK64-T2b)

Same-class (faceted+faceted) splices hold marginally regardless of polyhedron pair.
Compare to hemi+dome (curved+faceted) equator splices at 45-68% UNSTABLE.
"""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt

REPO = Path(__file__).resolve().parent.parent.parent
FIG = REPO / "figures"
ITER = REPO / "experiments" / "chimera_v0" / "iterations"


SPECS = [
    {
        "design": "cron_chimera_cube_dome__chimera_octa_dome",
        "panel_png": "dome_dome_md_1e7_2026-05-28_initial_vs_final.png",
        "label_prefix": "(a) cube_dome + octa_dome",
    },
    {
        "design": "cron_chimera_cube_dome__chimera_dodeca_dome",
        "panel_png": "dome_dome_cube_dodeca_md_1e7_2026-05-28_initial_vs_final.png",
        "label_prefix": "(b) cube_dome + dodeca_dome",
    },
    {
        "design": "cron_chimera_dodeca_dome__chimera_octa_dome",
        "panel_png": "dome_dome_dodeca_octa_md_1e7_2026-05-28_initial_vs_final.png",
        "label_prefix": "(c) dodeca_dome + octa_dome",
    },
]


def read_disassoc(design):
    for fname in ("disassoc_1e7.json", "disassoc.json"):
        p = ITER / design / "md_pi" / fname
        if p.exists():
            d = json.loads(p.read_text())
            f = d.get("final", {})
            return {
                "frac": float(f.get("frac", 0)),
                "shed": f"{f.get('disassociated','?')}/{f.get('of','?')}",
                "verdict": d.get("verdict", "?"),
                "t": int(f.get("t", 0)),
                "n_nt": d.get("n_nt"),
                "n_staples": d.get("n_staples"),
            }
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(FIG / "dome_dome_1e7_triple_2026-05-28.png"))
    args = ap.parse_args()

    fig, axes = plt.subplots(1, 3, figsize=(18, 7.2))
    fig.suptitle(
        "AFK64 — dome+dome (faceted+faceted) equator splices, full 1e7 CUDA DNA2 MD (RunPod RTX 2000 Ada)\n"
        "Same-class splices hold MARGINAL across polyhedron pairs — the curved↔faceted FAILURE MODE is class-specific, not splicing-specific.",
        fontsize=12.5, fontweight="bold")

    for ax, spec in zip(axes, SPECS):
        d = read_disassoc(spec["design"]) or {}
        frac = d.get("frac")
        verdict = d.get("verdict", "?")
        shed = d.get("shed", "?")
        steps = d.get("t", 0)
        n_nt = d.get("n_nt", "?")
        label = (f"{spec['label_prefix']}\n"
                 f"{int(frac*100)}% {verdict} ({shed}) at {steps:.0e} steps, {n_nt} nt"
                 if frac is not None else f"{spec['label_prefix']}\n(no data)")
        p = FIG / spec["panel_png"]
        if p.exists():
            ax.imshow(mpimg.imread(p))
        else:
            ax.text(0.5, 0.5, f"missing\n{spec['panel_png']}",
                    ha="center", va="center", fontsize=10)
        ax.set_title(label, fontsize=10.5)
        ax.axis("off")

    fig.tight_layout(rect=(0, 0, 1, 0.90))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=130)
    print(f"figure -> {args.out}")


if __name__ == "__main__":
    main()
