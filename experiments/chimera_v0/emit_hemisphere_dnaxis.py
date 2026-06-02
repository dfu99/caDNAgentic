"""Emit a hemisphere oxDNA structure via dnaxis (cadaxisdna).

Sidesteps the Flask app/__init__.py path by NOT importing top-level `app`.
Imports app.config + app.routing.* directly while CWD = .repos/dnaxis/ so
config.ini is found.

For R=20nm, INTERHELICAL=2.6nm, AXIAL_RISE=0.34nm:
- ~8 rings stacked from z=0 (equator) to z<R (top)
- bp(z) ~= round(2*pi*sqrt(R^2 - z^2) / AXIAL_RISE)
- total scaffold ~ pi*R^2/0.34 ~= 3697 bp -> 7395 nt (close to J34's 8520)

Usage:
    cd .repos/dnaxis
    python <this script> --radius 20 --out ../../experiments/chimera_v0/iterations/dnaxis_hemi
"""

import argparse
import math
import os
import sys


def build_hemisphere_rings(radius_nm: float, interhelical: float, axial_rise: float,
                            min_ring_radius: float = 12.0):
    """Returns list of [bp, height, dirbit] rows for hemisphere of given radius.

    Rings stacked from z=0 (equator) upward. Truncated at the height where
    ring radius drops below `min_ring_radius`, because beyond that point the
    horizontal jump between adjacent rings exceeds the DNA crossover bond
    length (~3 nm) so dnaxis auto_connections drops the link.

    A real DNAxiS sphere caps the apex with a small top ring + nicks; here
    we leave the apex open since the chimera will splice the equator (z=0)
    to the J34 dome and the apex doesn't matter for verification.
    """
    rings = []
    z = 0.0
    dirbit = True
    while z < radius_nm - interhelical * 0.5:
        r = math.sqrt(radius_nm * radius_nm - z * z)
        if r < min_ring_radius:
            break
        bp = int(round(2 * math.pi * r / axial_rise))
        # round to multiple of XOVER_FACTOR (e.g. 21) for better routing alignment
        bp = (bp // 21) * 21
        if bp < 42:
            break
        rings.append([bp, round(z, 6), dirbit])
        z += interhelical
        dirbit = not dirbit
    return rings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--radius", type=float, default=20.0)
    ap.add_argument("--out", type=str, required=True, help="output dir")
    ap.add_argument("--scaf", type=str, default="p8064", help="scaffold (m13mp18 / p8064)")
    ap.add_argument("--min-r", type=float, default=None,
                    help="min ring radius before truncating apex (default: max(8, R*0.5))")
    ap.add_argument("--conn-thresh", type=float, default=4.0,
                    help="auto_connections distance threshold in nm")
    args = ap.parse_args()

    out_abs = os.path.abspath(args.out)
    os.makedirs(out_abs, exist_ok=True)

    # Must run with CWD = dnaxis repo so config.ini parses
    dnaxis_dir = os.path.dirname(os.path.abspath(__file__))
    dnaxis_dir = os.path.abspath(os.path.join(dnaxis_dir, "../../.repos/dnaxis"))
    if not os.path.exists(os.path.join(dnaxis_dir, "config.ini")):
        sys.stderr.write(f"dnaxis dir not found: {dnaxis_dir}\n")
        sys.exit(1)
    os.chdir(dnaxis_dir)
    sys.path.insert(0, dnaxis_dir)

    # Import config first (needs config.ini in CWD)
    from app import config

    # Build hemisphere ring data (bp, height, dirbit)
    min_r = args.min_r if args.min_r is not None else max(8.0, args.radius * 0.5)
    rings = build_hemisphere_rings(args.radius, config.INTERHELICAL, config.AXIAL_RISE,
                                    min_ring_radius=min_r)
    total_bp = sum(r[0] for r in rings)
    print(f"Built {len(rings)} rings, total scaffold bp = {total_bp}")
    for r in rings:
        print(f"  ring: bp={r[0]:4d}  z={r[1]:6.2f}  dir={r[2]}")

    # Build origami via the asym driver (works for any rings)
    from app.routing import sym_origami, modules, noncyclic
    from app.routing.helper import dnaconnector, log
    from app.routing.filehandler import connfile, pathfile, symfile
    from app.routing.sequence import setscafs, setscafsdir
    import numpy as np

    # Set scaffold sequence dir
    setscafsdir(os.path.join('app', 'sequences'))
    setscafs(args.scaf)

    log.new('hemisphere', out_abs,
            console=True, debug=False,
            developermode=False, log=True)

    # Bootstrap empty Origami
    blank_dir = os.path.join("app", "static", "blanks")
    blank_rings = symfile.getfile(os.path.join(blank_dir, "blank.csv"))
    blank_path = pathfile.getfile(os.path.join(blank_dir, "blankp.csv"))
    blank_conn = connfile.getfile(os.path.join(blank_dir, "blankc.csv"))
    dnaorigami = sym_origami.Origami(blank_rings, blank_path, blank_conn,
                                      "hemisphere", out_abs)
    dnaorigami.planes = []

    # Add hemisphere modules using CustomInput-style construction
    idx = 0
    all_planes = []
    all_modules = []
    for line in rings:
        bps = line[0]
        height = line[1]
        dirbit = line[2]
        p = modules.Plane(np.array([0.0, 0.0, height]), pitch=0, yaw=0)
        (dnaobj, idx) = p.add_circle(idx, bps, dirbit)
        all_planes.append(p)
        all_modules.append(p.modules[0])
        _ = modules.JoinedStrand([p.modules[0]])

    # Use planes-and-modules-simultaneously path (avoids buggy add_module
    # which incorrectly calls Plane(scalar_height) instead of Plane(np.array))
    for m in all_modules:
        dnaorigami.parse_strands(m)
    for p in all_planes:
        dnaorigami.add_plane(p)

    dnaorigami.label_module_indices()
    log.system(f"Created hemisphere with {len(all_modules)} rings, scaffold = {dnaorigami.get_scaf_size()} bp")

    # Auto connections (nearest-neighbor). Threshold=4.0 because rings on a
    # curved hemisphere drift apart in 3D as r decreases; default 3.0 misses
    # upper rings whose horizontal jump+vertical spacing exceeds 3 nm.
    dnaorigami.init_protected()
    print("Computing auto_connections...")
    connections = dnaorigami.auto_connections(args.conn_thresh)
    dnaorigami.man_connections = connections
    dnaorigami.apply_asym_connections(connections)
    dnaorigami.apply_strand_connections(connections)

    # Default pathway: connect adjacent rings sequentially
    pathway = []
    for i in range(len(all_modules) - 1):
        pathway.append(((i, 0), (i + 1, 0)))
    dnaorigami.man_path = pathway
    dnaorigami.pathway = pathway
    dnaorigami.pathway_edges = dnaorigami.apply_asym_pathway_edges(pathway)
    dnaorigami.pathway_strands = dnaorigami.apply_strand_pathway(pathway)
    dnaorigami.extensions = []

    print(f"Non-cyclic segments: {noncyclic.verify(dnaorigami)}")
    print("Routing scaffold...")
    dnaorigami.route_asym_scaffold()
    for m in dnaorigami.get_modules():
        m.clean()
    print("Routing staples...")
    dnaorigami.route_asym_staples()

    print("Applying nicks...")
    dnaorigami.nick_all()
    for gnp in dnaorigami.gapnuclpairs:
        dnaconnector.nuclbreak(gnp.n3.Comp)

    print("Applying scaffold sequence...")
    dnaorigami.apply_scaf_seq()

    print("Saving outputs...")
    dnaorigami.save()
    # DNAxiS save() writes with its default project name "prova"; the chimera
    # splicer and explore_runpod_cron.discover_components() expect
    # hemisphere.{top,conf,oxdna}. Rename so every emitted hemisphere is
    # discoverable with no manual step (this is why earlier radii needed a
    # hand mv prova.* hemisphere.*).
    import glob as _glob
    import shutil as _sh
    for _src in _glob.glob(os.path.join(out_abs, "prova.*")):
        _ext = os.path.splitext(_src)[1]
        _sh.move(_src, os.path.join(out_abs, "hemisphere" + _ext))
    _hc = os.path.join(out_abs, "hemisphere.conf")
    _ho = os.path.join(out_abs, "hemisphere.oxdna")
    if os.path.exists(_hc) and not os.path.exists(_ho):
        _sh.copy(_hc, _ho)  # byte-identical .oxdna copy discover_components prefers
    print(f"Done. Outputs in {out_abs}")


if __name__ == "__main__":
    main()
