"""Parameter sweep over (hemisphere radius, dodecahedron edge length) — full + open-dome modes."""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "evaluators"))
sys.path.insert(0, str(ROOT / "experiments" / "chimera_v0"))

from eval_chimera import evaluate, evaluate_geodesic_v1, evaluate_geodesic_v2, evaluate_geodesic_v3, evaluate_geodesic_v4, evaluate_geodesic_v5, evaluate_geodesic_v6, evaluate_geodesic_v6_extended_1, evaluate_geodesic_v7, evaluate_geodesic_v8  # noqa
from geom_v0 import DECAGON_CIRCUMRADIUS_FACTOR, PENTAGON_CIRCUMRADIUS_FACTOR, render_top3  # noqa


# Sweet-spot radii: R*2π/2.6 = n_hel divisible by 5 (clean pentagon alignment).
RADII = (
    4.14, 6.21, 8.28, 10.0, 10.35,
    12, 12.4, 12.5, 14, 14.5, 15, 16.5,
    18.62, 20, 25, 28.97, 30, 33.11, 35, 37.25, 40,
)
EDGES = (8, 10, 12, 14, 16, 18, 21, 24)


def _optimal_L(radius_nm: float) -> float:
    """Edge length (nm) with exactly zero radial mismatch for this radius."""
    return round(radius_nm / PENTAGON_CIRCUMRADIUS_FACTOR, 2)


def sweep(open_dome: bool = False):
    results = []
    seen = set()

    for R in RADII:
        for L in EDGES:
            if (R, L) in seen:
                continue
            seen.add((R, L))
            r = evaluate(R, L, open_dome=open_dome)
            r["radially_optimal"] = False
            results.append(r)

        # Add the analytically optimal L for this R (zero radial mismatch).
        L_opt = _optimal_L(R)
        if (R, L_opt) not in seen:
            seen.add((R, L_opt))
            r = evaluate(R, L_opt, open_dome=open_dome)
            r["radially_optimal"] = True
            results.append(r)

    results.sort(key=lambda r: -r["score"])
    return results


def _print_table(results, title):
    print(f"\n{title}")
    print(f"{'R(nm)':>7} {'L(nm)':>7} {'nHel':>5} {'gap':>5} {'ifEff':>6} "
          f"{'radΔ':>7} {'angΔ':>7} {'zGap':>6} "
          f"{'edgeV':>5} "
          f"{'total':>6} {'util':>5} {'fits':>5} {'topo':>5} {'optL':>5} {'score':>6}")
    for r in results[:12]:
        util = r.get('scaffold_utilization', r['total_bp_estimate'] / 7249)
        print(
            f"{r['radius_nm']:>7.2f} {r['edge_nm']:>7.2f} "
            f"{r['top_ring_n_hel']:>5} "
            f"{r.get('helix_connection_gap', r['top_ring_n_hel'] / 5.0 - 1):>5.1f} "
            f"{r.get('interface_helix_efficiency', 5.0 / max(5, r['top_ring_n_hel'])):>6.3f} "
            f"{r['radial_interface_mismatch_nm']:>7.3f} "
            f"{r['vertex_alignment_rms_nm']:>7.3f} "
            f"{r.get('z_gap_to_pentagon_nm', 0.0):>6.2f} "
            f"{'Y' if r.get('edge_bp_viable', True) else 'N':>5} "
            f"{r['total_bp_estimate']:>6} "
            f"{util:>5.2f} "
            f"{'Y' if r['scaffold_fits_m13'] else 'N':>5} "
            f"{'Y' if r['topology_correct'] else 'N':>5} "
            f"{'*' if r.get('radially_optimal') else ' ':>5} "
            f"{r['score']:>6.3f}"
        )


def sweep_geodesic():
    """Sweep the V1 geodesic dome (pentagonal pyramid) top-structure variant."""
    results = []
    seen = set()
    for R in RADII:
        for L in EDGES:
            if (R, L) in seen:
                continue
            seen.add((R, L))
            r = evaluate_geodesic_v1(R, L)
            r["radially_optimal"] = False
            results.append(r)
        L_opt = _optimal_L(R)
        if (R, L_opt) not in seen:
            seen.add((R, L_opt))
            r = evaluate_geodesic_v1(R, L_opt)
            r["radially_optimal"] = True
            results.append(r)
    results.sort(key=lambda r: -r["score"])
    return results


def sweep_geodesic_v2():
    """Sweep the V2 geodesic dome (pentagonal antiprism + apex) top-structure variant."""
    results = []
    seen = set()
    for R in RADII:
        for L in EDGES:
            if (R, L) in seen:
                continue
            seen.add((R, L))
            r = evaluate_geodesic_v2(R, L)
            r["radially_optimal"] = False
            results.append(r)
        L_opt = _optimal_L(R)
        if (R, L_opt) not in seen:
            seen.add((R, L_opt))
            r = evaluate_geodesic_v2(R, L_opt)
            r["radially_optimal"] = True
            results.append(r)
    results.sort(key=lambda r: -r["score"])
    return results


def _optimal_L_v3(radius_nm: float) -> float:
    """Optimal edge length (nm) for V3 decagonal base — zero radial mismatch."""
    return round(radius_nm / DECAGON_CIRCUMRADIUS_FACTOR, 2)


def sweep_geodesic_v3():
    """Sweep the V3 geodesic dome (decagonal antiprism + apex, 10-fold interface)."""
    results = []
    seen = set()
    for R in RADII:
        for L in EDGES:
            if (R, L) in seen:
                continue
            seen.add((R, L))
            r = evaluate_geodesic_v3(R, L)
            r["radially_optimal"] = False
            results.append(r)
        L_opt = _optimal_L_v3(R)
        if (R, L_opt) not in seen:
            seen.add((R, L_opt))
            r = evaluate_geodesic_v3(R, L_opt)
            r["radially_optimal"] = True
            results.append(r)
    results.sort(key=lambda r: -r["score"])
    return results


def sweep_geodesic_v4():
    """Sweep the V4 pentagonal cupola (J5 Johnson solid) top-structure variant.

    Uses the same 10-fold decagonal interface as V3 but only 25+5 = 30 total
    scaffold traversals vs 55 for V3.  New sweet-spot radii added to RADII
    (28.97, 33.11, 37.25 nm) target n_hel divisible by 10 for this interface.
    """
    results = []
    seen = set()
    for R in RADII:
        for L in EDGES:
            if (R, L) in seen:
                continue
            seen.add((R, L))
            r = evaluate_geodesic_v4(R, L)
            r["radially_optimal"] = False
            results.append(r)
        L_opt = _optimal_L_v3(R)  # same decagon circumradius formula as V3
        if (R, L_opt) not in seen:
            seen.add((R, L_opt))
            r = evaluate_geodesic_v4(R, L_opt)
            r["radially_optimal"] = True
            results.append(r)
    results.sort(key=lambda r: -r["score"])
    return results


def sweep_geodesic_v5():
    """Sweep the V5 elongated pentagonal cupola (J20) top-structure variant.

    J20 = J5 pentagonal cupola + pentagonal prism on top.
    Uses the same 10-fold decagonal interface as V3/V4, with 35 edges and
    45 total scaffold traversals — between V4 (25E/30T) and V3 (50E/55T).
    """
    results = []
    seen = set()
    for R in RADII:
        for L in EDGES:
            if (R, L) in seen:
                continue
            seen.add((R, L))
            r = evaluate_geodesic_v5(R, L)
            r["radially_optimal"] = False
            results.append(r)
        L_opt = _optimal_L_v3(R)  # same decagon circumradius formula as V3/V4
        if (R, L_opt) not in seen:
            seen.add((R, L_opt))
            r = evaluate_geodesic_v5(R, L_opt)
            r["radially_optimal"] = True
            results.append(r)
    results.sort(key=lambda r: -r["score"])
    return results


def sweep_geodesic_v6():
    """Sweep the V6 pentagonal rotunda (J6) top-structure variant.

    J6 = lower half of icosidodecahedron cut at the equatorial decagon.
    20V, 35E, 10-fold decagonal base interface (same as V3/V4/V5).
    5 CP extra traversals → 40 total traversals (saves 5 vs V5's 45).
    Rounded dome profile vs flat-topped cupola/prism of V4/V5.
    """
    results = []
    seen = set()
    for R in RADII:
        for L in EDGES:
            if (R, L) in seen:
                continue
            seen.add((R, L))
            r = evaluate_geodesic_v6(R, L)
            r["radially_optimal"] = False
            results.append(r)
        L_opt = _optimal_L_v3(R)  # same decagon circumradius formula as V3/V4/V5
        if (R, L_opt) not in seen:
            seen.add((R, L_opt))
            r = evaluate_geodesic_v6(R, L_opt)
            r["radially_optimal"] = True
            results.append(r)
    results.sort(key=lambda r: -r["score"])
    return results


def sweep_geodesic_v7():
    """Sweep the V7 decagonal antiprism band (20V/40E, 10-fold, 0 CP extra traversals).

    The pure decagonal antiprism is the only top-structure in V1–V7 whose
    scaffold graph is already Eulerian (all vertices even-degree).  Zero Chinese-
    Postman extra traversals means the scaffold visits each DX-tile edge exactly
    once.  Total traversals = 40 (same as V6 J6 rotunda), but with cleaner
    scaffold routing and no repeated-edge bubbles.

    Uses the same decagon circumradius formula as V3/V4/V5/V6.
    """
    results = []
    seen = set()
    for R in RADII:
        for L in EDGES:
            if (R, L) in seen:
                continue
            seen.add((R, L))
            r = evaluate_geodesic_v7(R, L)
            r["radially_optimal"] = False
            results.append(r)
        L_opt = _optimal_L_v3(R)  # same decagon circumradius formula as V3/V4/V5/V6
        if (R, L_opt) not in seen:
            seen.add((R, L_opt))
            r = evaluate_geodesic_v7(R, L_opt)
            r["radially_optimal"] = True
            results.append(r)
    results.sort(key=lambda r: -r["score"])
    return results


def sweep_geodesic_v8():
    """Sweep the V8 pentagonal antiprism band (10V/20E, 5-fold, 0 CP extra).

    5-fold analogue of V7 (decagonal antiprism band). Every vertex has degree 4
    (even) → the graph is ALREADY EULERIAN, euler_quality = 1.000.

    Completes the 2×2 matrix of {5-fold, 10-fold} × {with apex, without apex}:
      V2 (5-fold + apex):  euler_quality=0.893   V8 (5-fold, band): euler_quality=1.000
      V3 (10-fold + apex): euler_quality=0.909   V7 (10-fold, band): euler_quality=1.000

    Sweet spots: R≈12.5nm where L_opt=14.69nm sits just above DAEDALUS minimum
    (14.28nm), giving zero radial mismatch + zero angular alignment error + viable
    edge length — all while saving 5*L bp of scaffold vs V2's extra CP traversals.
    Uses the same 5-fold pentagon circumradius formula as V1/V2.
    """
    results = []
    seen = set()
    for R in RADII:
        for L in EDGES:
            if (R, L) in seen:
                continue
            seen.add((R, L))
            r = evaluate_geodesic_v8(R, L)
            r["radially_optimal"] = False
            results.append(r)
        L_opt = _optimal_L(R)  # same pentagon circumradius formula as V1/V2
        if (R, L_opt) not in seen:
            seen.add((R, L_opt))
            r = evaluate_geodesic_v8(R, L_opt)
            r["radially_optimal"] = True
            results.append(r)
    results.sort(key=lambda r: -r["score"])
    return results


def sweep_geodesic_v6_extended_1():
    """Sweep the V6-extended-1 capped rotunda (21V, 40E, 10-fold, 8 CP extra → 48 traversals).

    V6-extended-1 = J6 pentagonal rotunda + pentagonal pyramid apex cap.
    The apex closes the open top pentagon into five equilateral triangles,
    making the dome visually spherical.  All 21 edges including the 5 new apex
    laterals are exactly edge_nm long.

    Compared to V6 (40 traversals, 5 CP extra):
      - 3 extra CP pairs (16 odd vertices vs 10) → 8 CP total
      - 5 additional apex structure edges
      - Total: 48 traversals (+8 vs V6), ~334 bp extra for L=14.28nm
      - Still fits M13 comfortably for R ≤ 22nm

    Uses the same 10-fold decagonal base as V6 → same _optimal_L_v3 formula.
    """
    results = []
    seen = set()
    for R in RADII:
        for L in EDGES:
            if (R, L) in seen:
                continue
            seen.add((R, L))
            r = evaluate_geodesic_v6_extended_1(R, L)
            r["radially_optimal"] = False
            results.append(r)
        L_opt = _optimal_L_v3(R)  # same decagon circumradius formula as V3/V4/V5/V6
        if (R, L_opt) not in seen:
            seen.add((R, L_opt))
            r = evaluate_geodesic_v6_extended_1(R, L_opt)
            r["radially_optimal"] = True
            results.append(r)
    results.sort(key=lambda r: -r["score"])
    return results


def main():
    full_results = sweep(open_dome=False)
    dome_results = sweep(open_dome=True)
    geo_results = sweep_geodesic()
    geo2_results = sweep_geodesic_v2()
    geo3_results = sweep_geodesic_v3()
    geo4_results = sweep_geodesic_v4()
    geo5_results = sweep_geodesic_v5()
    geo6_results = sweep_geodesic_v6()
    geo6e1_results = sweep_geodesic_v6_extended_1()
    geo7_results = sweep_geodesic_v7()
    geo8_results = sweep_geodesic_v8()

    out_dir = ROOT / "experiments" / "chimera_v0" / "sweep_results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "all_results_full.json").write_text(json.dumps(full_results, indent=2))
    (out_dir / "all_results_dome.json").write_text(json.dumps(dome_results, indent=2))
    (out_dir / "all_results_geodesic_v1.json").write_text(json.dumps(geo_results, indent=2))
    (out_dir / "all_results_geodesic_v2.json").write_text(json.dumps(geo2_results, indent=2))
    (out_dir / "all_results_geodesic_v3.json").write_text(json.dumps(geo3_results, indent=2))
    (out_dir / "all_results_geodesic_v4.json").write_text(json.dumps(geo4_results, indent=2))
    (out_dir / "all_results_geodesic_v5.json").write_text(json.dumps(geo5_results, indent=2))
    (out_dir / "all_results_geodesic_v6.json").write_text(json.dumps(geo6_results, indent=2))
    (out_dir / "all_results_geodesic_v6_extended_1.json").write_text(json.dumps(geo6e1_results, indent=2))
    (out_dir / "all_results_geodesic_v7.json").write_text(json.dumps(geo7_results, indent=2))
    (out_dir / "all_results_geodesic_v8.json").write_text(json.dumps(geo8_results, indent=2))

    _print_table(full_results, "Top 10 — Full dodecahedron (* = radially optimal L):")
    _print_table(dome_results, "Top 10 — Open dome (* = radially optimal L):")
    _print_table(geo_results, "Top 10 — Geodesic V1 dome (pyramid, 6V/10E):")
    _print_table(geo2_results, "Top 10 — Geodesic V2 dome (antiprism, 11V/25E):")
    _print_table(geo3_results, "Top 10 — Geodesic V3 dome (decagonal antiprism, 21V/50E):")
    _print_table(geo4_results, "Top 10 — Geodesic V4 cupola/J5 (15V/25E, 10-fold, 30 traversals):")
    _print_table(geo5_results, "Top 10 — Geodesic V5 J20 elongated cupola (20V/35E, 10-fold, 45 traversals):")
    _print_table(geo6_results, "Top 10 — Geodesic V6 J6 rotunda (20V/35E, 10-fold, 40 traversals, dome):")
    _print_table(geo6e1_results, "Top 10 — Geodesic V6-ext1 capped rotunda (21V/40E, 10-fold, 48 traversals):")
    _print_table(geo7_results, "Top 10 — Geodesic V7 decagonal antiprism band (20V/40E, 10-fold, 0 CP):")
    _print_table(geo8_results, "Top 10 — Geodesic V8 pentagonal antiprism band (10V/20E, 5-fold, 0 CP):")

    best_full = full_results[0]
    best_dome = dome_results[0]
    best_geo = geo_results[0]
    best_geo2 = geo2_results[0]
    best_geo3 = geo3_results[0]
    best_geo4 = geo4_results[0]
    best_geo5 = geo5_results[0]
    best_geo6 = geo6_results[0]
    best_geo6e1 = geo6e1_results[0]
    best_geo7 = geo7_results[0]
    best_geo8 = geo8_results[0]
    print(f"\nBest full:           R={best_full['radius_nm']}nm  L={best_full['edge_nm']}nm  "
          f"score={best_full['score']}  opt={best_full.get('radially_optimal')}")
    print(f"Best open dome:      R={best_dome['radius_nm']}nm  L={best_dome['edge_nm']}nm  "
          f"score={best_dome['score']}  opt={best_dome.get('radially_optimal')}")
    print(f"Best geodesic V1:    R={best_geo['radius_nm']}nm  L={best_geo['edge_nm']}nm  "
          f"score={best_geo['score']}  opt={best_geo.get('radially_optimal')}")
    print(f"Best geodesic V2:    R={best_geo2['radius_nm']}nm  L={best_geo2['edge_nm']}nm  "
          f"score={best_geo2['score']}  opt={best_geo2.get('radially_optimal')}")
    print(f"Best geodesic V3:    R={best_geo3['radius_nm']}nm  L={best_geo3['edge_nm']}nm  "
          f"score={best_geo3['score']}  opt={best_geo3.get('radially_optimal')}")
    print(f"Best geodesic V4:    R={best_geo4['radius_nm']}nm  L={best_geo4['edge_nm']}nm  "
          f"score={best_geo4['score']}  opt={best_geo4.get('radially_optimal')}")
    print(f"Best geodesic V5:    R={best_geo5['radius_nm']}nm  L={best_geo5['edge_nm']}nm  "
          f"score={best_geo5['score']}  opt={best_geo5.get('radially_optimal')}")
    print(f"Best geodesic V6:    R={best_geo6['radius_nm']}nm  L={best_geo6['edge_nm']}nm  "
          f"score={best_geo6['score']}  opt={best_geo6.get('radially_optimal')}")
    print(f"Best geodesic V6e1:  R={best_geo6e1['radius_nm']}nm  L={best_geo6e1['edge_nm']}nm  "
          f"score={best_geo6e1['score']}  opt={best_geo6e1.get('radially_optimal')}")
    print(f"Best geodesic V7:    R={best_geo7['radius_nm']}nm  L={best_geo7['edge_nm']}nm  "
          f"score={best_geo7['score']}  opt={best_geo7.get('radially_optimal')}")
    print(f"Best geodesic V8:    R={best_geo8['radius_nm']}nm  L={best_geo8['edge_nm']}nm  "
          f"score={best_geo8['score']}  opt={best_geo8.get('radially_optimal')}")

    # 4-panel render: top 4 unique structures by score across all variants
    all_best = sorted(
        [best_full, best_dome, best_geo, best_geo2, best_geo3, best_geo4,
         best_geo5, best_geo6, best_geo6e1, best_geo7, best_geo8],
        key=lambda r: -r["score"],
    )
    top4 = all_best[:4]

    import datetime as dt
    ts = dt.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    iter_dir = ROOT / "experiments" / "chimera_v0" / "iterations"
    iter_dir.mkdir(parents=True, exist_ok=True)
    out_png = iter_dir / f"iter_{ts}_best.png"

    render_top3(out_png, top4)
    print(f"Rendered top-4 + score-breakdown comparison: {out_png}")
    return (best_full, best_dome, best_geo, best_geo2, best_geo3,
            best_geo4, best_geo5, best_geo6, best_geo6e1, best_geo7, best_geo8, str(out_png))


if __name__ == "__main__":
    main()
