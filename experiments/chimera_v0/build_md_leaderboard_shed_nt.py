#!/usr/bin/env python3
"""AFK64-AB-followup: MD-disassociation leaderboard by SHED-NT FRACTION.

Lesson #206: the % staples metric is denominator-dependent under interventions
that alter the staple-graph topology (autobreak, splicing, simplification).
shed-NT fraction = (Σ n_nt over disassociated staples) / (Σ n_nt over all staples)
is invariant under such interventions.

This script rebuilds the existing build_md_leaderboard.py figure but with
shed-NT fraction as the primary metric, computed from each disassoc_*.json's
per_staple table. Designs without per_staple data are skipped.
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


def shed_nt_verdict(frac_nt):
    return "STABLE" if frac_nt <= 0.10 else "MARGINAL" if frac_nt <= 0.30 else "UNSTABLE"


def scan():
    """design_name -> best (most-steps) shed-NT record."""
    best = {}
    for dj in [*ITER.rglob("disassoc.json"), *ITER.rglob("disassoc_*.json")]:
        try:
            d = json.loads(dj.read_text())
        except Exception:
            continue
        per = d.get("final", {}).get("per_staple")
        if not per:
            continue
        total_nt = sum(v.get("n_nt", 0) for v in per.values())
        shed_nt = sum(v.get("n_nt", 0) for v in per.values() if v.get("disassociated"))
        if total_nt == 0:
            continue
        frac_nt = shed_nt / total_nt
        n_off = sum(1 for v in per.values() if v.get("disassociated"))
        n_st = len(per)
        steps = d.get("final", {}).get("t", 0) or 0
        design = dj.parent.parent.name
        rec = {
            "design": design,
            "frac_nt": frac_nt,
            "frac_staples": n_off / n_st if n_st else 0,
            "verdict": shed_nt_verdict(frac_nt),
            "shed_nt": shed_nt,
            "total_nt": total_nt,
            "shed_staples": f"{n_off}/{n_st}",
            "steps": float(steps),
            "md_dir": dj.parent.name,
        }
        if design not in best or rec["steps"] > best[design]["steps"]:
            best[design] = rec
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(REPO / "figures" /
                                          "md_ranked_leaderboard_shed_nt_2026-05-29.png"))
    ap.add_argument("--highlight", default="nested")
    args = ap.parse_args()

    best = scan()
    rows = sorted(best.values(), key=lambda r: r["frac_nt"])
    print(f"{'design':42s} {'shed_nt':>10s} {'%nt':>5s} {'%stap':>6s} {'steps':>8s}  verdict")
    print("=" * 88)
    for r in rows:
        mark = "  <-- nested (non-eq)" if args.highlight in r["design"] else ""
        print(f"{r['design'][:42]:42s} "
              f"{r['shed_nt']:>5d}/{r['total_nt']:<4d} "
              f"{100*r['frac_nt']:5.1f} {100*r['frac_staples']:5.1f} "
              f"{r['steps']:8.0e}  {r['verdict']}{mark}")

    labels = [r["design"].replace("chimera_", "").replace("_equator", "")[:34]
              for r in rows]
    fracs = [100 * r["frac_nt"] for r in rows]
    colors = [VERDICT_COLOR.get(r["verdict"], "#999999") for r in rows]
    edge = ["blue" if args.highlight in r["design"] else "none" for r in rows]
    lw = [2.5 if args.highlight in r["design"] else 0 for r in rows]

    fig, ax = plt.subplots(figsize=(10.5, max(3.5, 0.5 * len(rows) + 1.5)))
    y = range(len(rows))
    ax.barh(list(y), fracs, color=colors, edgecolor=edge, linewidth=lw)
    ax.set_yticks(list(y))
    ax.set_yticklabels(labels, fontsize=9)
    ax.invert_yaxis()
    ax.set_xlabel("% of staple-NT MASS shed under MD (lower = more stable; topology-invariant)", fontsize=10)
    ax.set_title("MD-disassociation leaderboard — shed-NT FRACTION metric (lesson #206)\n"
                 "primary verdict, invariant under autobreak / splicing topology changes. "
                 "blue edge = non-equator nested chimera.", fontsize=11)
    for i, r in enumerate(rows):
        ax.text(fracs[i] + 0.5, i,
                f"{fracs[i]:.1f}% nt ({r['shed_nt']}/{r['total_nt']}) "
                f"· {100*r['frac_staples']:.0f}% stap "
                f"· {r['steps']:.0e}st",
                va="center", fontsize=8)
    handles = [Rectangle((0, 0), 1, 1, color=c) for c in
               [VERDICT_COLOR["STABLE"], VERDICT_COLOR["MARGINAL"], VERDICT_COLOR["UNSTABLE"]]]
    ax.legend(handles, ["STABLE", "MARGINAL", "UNSTABLE"], fontsize=8, loc="lower right")
    ax.set_xlim(0, max(fracs) * 1.30 + 5)
    fig.text(0.5, 0.005,
             "shed-NT fraction = (Σ n_nt over disassociated staples) / (Σ n_nt over all staples). "
             "Topology-invariant (lesson #206). Step counts differ per row.",
             ha="center", fontsize=7.5, style="italic", color="#555555")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=150)
    print(f"\nfigure -> {args.out}")


if __name__ == "__main__":
    main()
