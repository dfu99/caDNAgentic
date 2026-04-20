"""
sweep.py — Parameter sweep over (hemisphere radius, dodecahedron edge length).

Sweeps both full-dodecahedron and open-dome (half-dodecahedron) modes.
Produces a side-by-side comparison render of the best candidate from each mode.
"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "evaluators"))
sys.path.insert(0, str(ROOT / "experiments" / "chimera_v0"))

from eval_chimera import evaluate  # noqa
from geom_v0 import render, render_comparison  # noqa


RADII = (15, 20, 25, 30, 35, 40)
EDGES = (8, 10, 12, 14, 16, 18, 21, 24)


def sweep(open_dome: bool = False):
    results = []
    for R in RADII:
        for L in EDGES:
            r = evaluate(R, L, open_dome=open_dome)
            results.append(r)
    results.sort(key=lambda r: -r["score"])
    return results


def _print_table(results, title):
    print(f"\n{title}")
    print(f"{'R(nm)':>7} {'L(nm)':>7} {'mismatch':>10} {'V':>4} {'E':>4} "
          f"{'bp':>6} {'fits':>5} {'topo':>5} {'score':>6}")
    for r in results[:5]:
        print(
            f"{r['radius_nm']:>7.1f} {r['edge_nm']:>7.1f} "
            f"{r['radial_interface_mismatch_nm']:>10.2f} "
            f"{r['dodecahedron_vertices']:>4} {r['dodecahedron_edges']:>4} "
            f"{r['total_bp_estimate']:>6} "
            f"{'Y' if r['scaffold_fits_m13'] else 'N':>5} "
            f"{'Y' if r['topology_correct'] else 'N':>5} "
            f"{r['score']:>6.3f}"
        )


def main():
    full_results = sweep(open_dome=False)
    dome_results = sweep(open_dome=True)

    out_dir = ROOT / "experiments" / "chimera_v0" / "sweep_results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "all_results_full.json").write_text(json.dumps(full_results, indent=2))
    (out_dir / "all_results_dome.json").write_text(json.dumps(dome_results, indent=2))

    _print_table(full_results, "Top 5 — Full dodecahedron:")
    _print_table(dome_results, "Top 5 — Open dome (half-dodecahedron):")

    best_full = full_results[0]
    best_dome = dome_results[0]
    print(f"\nBest full: R={best_full['radius_nm']}nm  L={best_full['edge_nm']}nm  "
          f"score={best_full['score']}")
    print(f"Best dome: R={best_dome['radius_nm']}nm  L={best_dome['edge_nm']}nm  "
          f"score={best_dome['score']}")

    import datetime as dt
    ts = dt.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    iter_dir = ROOT / "experiments" / "chimera_v0" / "iterations"
    iter_dir.mkdir(parents=True, exist_ok=True)
    out_png = iter_dir / f"iter_{ts}_best.png"

    render_comparison(out_png, best_full, best_dome)
    print(f"Rendered comparison: {out_png}")
    return best_full, best_dome, str(out_png)


if __name__ == "__main__":
    main()
