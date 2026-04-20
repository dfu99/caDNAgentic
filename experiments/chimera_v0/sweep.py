"""
sweep.py — Parameter sweep over (hemisphere radius, dodecahedron edge length).

Finds the (R, L) combinations that minimize equator interface mismatch while
keeping total scaffold under M13 budget (7249 bp).
"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "evaluators"))
sys.path.insert(0, str(ROOT / "experiments" / "chimera_v0"))

from eval_chimera import evaluate  # noqa
from geom_v0 import render  # noqa


def sweep(radii=(15, 20, 25, 30, 35, 40), edges=(8, 10, 12, 14, 16, 18, 21, 24)):
    results = []
    for R in radii:
        for L in edges:
            r = evaluate(R, L)
            results.append(r)
    results.sort(key=lambda r: -r["score"])
    return results


def main():
    results = sweep()
    out_dir = ROOT / "experiments" / "chimera_v0" / "sweep_results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "all_results.json").write_text(json.dumps(results, indent=2))

    print(f"Top 5 candidates (by score):")
    print(f"{'R(nm)':>7} {'L(nm)':>7} {'mismatch':>10} {'bp':>6} {'fits':>5} {'score':>6}")
    for r in results[:5]:
        print(
            f"{r['radius_nm']:>7.1f} {r['edge_nm']:>7.1f} "
            f"{r['radial_interface_mismatch_nm']:>10.2f} "
            f"{r['total_bp_estimate']:>6} "
            f"{'Y' if r['scaffold_fits_m13'] else 'N':>5} "
            f"{r['score']:>6.3f}"
        )

    best = results[0]
    print(f"\nBest: R={best['radius_nm']} nm, L={best['edge_nm']} nm")

    # Render to tracked iterations/ dir (renders/ is gitignored)
    import datetime as dt
    ts = dt.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    iter_dir = ROOT / "experiments" / "chimera_v0" / "iterations"
    iter_dir.mkdir(parents=True, exist_ok=True)
    out_png = iter_dir / f"iter_{ts}_best.png"
    render(out_png, best["radius_nm"], best["edge_nm"])
    print(f"Rendered: {out_png}")
    return best, str(out_png)


if __name__ == "__main__":
    main()
