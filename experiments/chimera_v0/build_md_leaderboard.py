#!/usr/bin/env python3
"""AFK62-T6: MD-disassociation leaderboard for all chimera designs.

Energy-min is NOT a stability proxy (lesson #197, O41/O42): the flagship looked
great at energy-min but shed 64% of staples under full 1e7 MD. So the only
trustworthy ranking is by staple-disassociation fraction under MD. This scans
every iterations/*/md*/disassoc.json, dedups by design (keeping the run with
the MOST steps = authoritative; e.g. flagship's 1e7 md_runpod 64% over its stale
1e6-ish md_pi 25%), sorts by frac-shed, and renders a horizontal bar chart with
the new hemi+dome splice highlighted.

Usage: python build_md_leaderboard.py [--out fig.png] [--highlight SUBSTR]
"""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

EXP = Path(__file__).resolve().parent
ITER = EXP / "iterations"
REPO = EXP.parent.parent

VERDICT_COLOR = {"STABLE": "#2ca02c", "MARGINAL": "#ff7f0e",
                 "UNSTABLE": "#d62728", "UNKNOWN": "#999999"}


def scan():
    """design_name -> best (most-steps) disassoc record."""
    best = {}
    for dj in [*ITER.rglob("disassoc.json"), *ITER.rglob("disassoc_*.json")]:
        try:
            d = json.loads(dj.read_text())
        except Exception:
            continue
        # design dir = parent of the md*/ dir
        design = dj.parent.parent.name
        final = d.get("final", {})
        frac = final.get("frac")
        if frac is None:
            continue
        steps = final.get("t", 0) or 0
        rec = {
            "design": design,
            "frac": float(frac),
            "verdict": d.get("verdict", "UNKNOWN"),
            "n_nt": d.get("n_nt"),
            "n_staples": d.get("n_staples"),
            "shed": f"{final.get('disassociated','?')}/{final.get('of','?')}",
            "steps": float(steps),
            "md_dir": dj.parent.name,
        }
        # keep the run with the most steps (authoritative over short/stale runs)
        if design not in best or rec["steps"] > best[design]["steps"]:
            best[design] = rec
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(REPO / "figures" / "md_ranked_leaderboard_2026-05-27.png"))
    ap.add_argument("--highlight", default="hemiR13", help="substring to highlight")
    args = ap.parse_args()

    best = scan()
    if not best:
        print("no disassoc.json found")
        return
    rows = sorted(best.values(), key=lambda r: r["frac"])

    print(f"{'design':42s} {'shed':>7s} {'frac':>6s} {'steps':>8s}  verdict")
    print("=" * 80)
    for r in rows:
        mark = "  <-- hemi+dome" if args.highlight in r["design"] else ""
        print(f"{r['design'][:42]:42s} {r['shed']:>7s} {r['frac']:6.2f} "
              f"{r['steps']:8.0e}  {r['verdict']}{mark}")

    labels = [r["design"].replace("chimera_", "").replace("_equator", "")[:34]
              for r in rows]
    fracs = [100 * r["frac"] for r in rows]
    colors = [VERDICT_COLOR.get(r["verdict"], "#999999") for r in rows]
    edge = ["blue" if args.highlight in r["design"] else "none" for r in rows]
    lw = [2.5 if args.highlight in r["design"] else 0 for r in rows]

    fig, ax = plt.subplots(figsize=(9.5, max(3.5, 0.5 * len(rows) + 1.5)))
    y = range(len(rows))
    ax.barh(list(y), fracs, color=colors, edgecolor=edge, linewidth=lw)
    ax.set_yticks(list(y))
    ax.set_yticklabels(labels, fontsize=9)
    ax.invert_yaxis()   # most stable (lowest frac) on top
    ax.set_xlabel("% staples disassociated under MD (lower = more stable)", fontsize=10)
    ax.set_title("MD-disassociation leaderboard (chimera designs)\n"
                 "ranked by staples shed — NOT energy-min (lesson #197). "
                 "blue edge = hemi+DOME splice", fontsize=11)
    for i, r in enumerate(rows):
        ax.text(fracs[i] + 1, i, f"{fracs[i]:.0f}% ({r['shed']}) "
                f"{r['steps']:.0e}st", va="center", fontsize=8)
    # verdict legend
    handles = [Rectangle((0, 0), 1, 1, color=c) for c in
               [VERDICT_COLOR["STABLE"], VERDICT_COLOR["MARGINAL"], VERDICT_COLOR["UNSTABLE"]]]
    ax.legend(handles, ["STABLE", "MARGINAL", "UNSTABLE"], fontsize=8, loc="lower right")
    ax.set_xlim(0, max(fracs) * 1.25 + 5)
    # honesty caveat: step counts differ; short runs under-report disassociation
    fig.text(0.5, 0.005,
             "⚠ step counts differ (shown per bar). Only the two 1e7-step runs are directly comparable; "
             "shorter runs UNDER-report shedding (a 7e4-step 'STABLE' is preliminary, not a clean bill).",
             ha="center", fontsize=7.5, style="italic", color="#555555")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=150)
    print(f"\nfigure -> {args.out}")


if __name__ == "__main__":
    main()
