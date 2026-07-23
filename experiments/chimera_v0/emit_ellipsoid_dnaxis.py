"""Emit a FULL DNAxiS ellipsoid (prolate spheroid, curved surface-of-revolution)
as oxDNA files.

Generalizes emit_sphere_dnaxis.py from a sphere to an ellipsoid of revolution:
equatorial radius a (x,y) and polar semi-axis c (z). For semi-axes 40,20,20 nm
the prolate spheroid is a=20, c=40 (long axis along z; bbox 40x40x80 nm).

Two things matter for crossover survival on a curved SoR:

  1. Rings are stepped by CONSTANT ARC LENGTH along the meridian (~INTERHELICAL
     in 3D between neighbours) instead of constant dz or constant dtheta. On a
     prolate spheroid the meridian speed ds/dtheta = sqrt(a^2 sin^2 t + c^2 cos^2 t)
     is largest at the equator (=c) and smallest at the poles (=a); constant
     dtheta would fling equatorial rings apart (> crossover bond length ->
     auto_connections drops the link). Arc-length stepping keeps the 3D gap
     between neighbouring rings ~= INTERHELICAL at EVERY latitude.

  2. Latitude runs symmetric about the equator; the tiny polar caps
     (circumference < 84 bp after 21-alignment) are left open -- the standard
     DNAxiS SoR has two small polar holes (still genus 0). The scaffold pathway
     threads every ring south->north so the loop closes through the whole shell.

Usage (CWD may be repo root; the driver chdirs into .repos/dnaxis itself):
    python experiments/chimera_v0/emit_ellipsoid_dnaxis.py --a 20 --c 40 \
        --out experiments/ab_test/fable/ellip_40_20_20/_dnaxis
"""

import argparse
import math
import os
import sys


def build_ellipsoid_rings(a, c, interhelical, axial_rise):
    """Rings for a full prolate/oblate ellipsoid of revolution, ordered
    south pole -> north pole (increasing z).

    Meridian parametrized by theta (latitude from equator, -pi/2..pi/2):
        r(theta) = a*cos(theta)   (ring radius, in x-y plane)
        z(theta) = c*sin(theta)   (height along revolution axis)
    Rings are placed at equal MERIDIAN ARC-LENGTH spacing = interhelical.
    """
    # Numerically walk the meridian from equator (theta=0) outward in tiny
    # dtheta steps, accumulating arc length; drop a ring every `interhelical`.
    def ring_at(theta):
        r = a * math.cos(theta)
        z = c * math.sin(theta)
        bp = int(round(2 * math.pi * r / axial_rise))
        bp = (bp // 21) * 21            # align to DNAxiS crossover period (2 turns)
        return bp, z

    # collect latitudes (theta>0) at arc-length multiples of interhelical
    thetas_pos = []
    dt = 1e-4
    theta = 0.0
    arc = 0.0
    next_mark = interhelical
    theta_cap = math.pi / 2 - 1e-3
    while theta < theta_cap:
        speed = math.sqrt((a * math.sin(theta)) ** 2 + (c * math.cos(theta)) ** 2)
        arc += speed * dt
        theta += dt
        if arc >= next_mark:
            thetas_pos.append(theta)
            next_mark += interhelical

    # symmetric ladder: equator (theta=0) plus +/- marks
    thetas = [0.0]
    for t in thetas_pos:
        thetas.append(t)
        thetas.insert(0, -t)

    rings = []
    dirbit = True
    for theta in thetas:
        bp, z = ring_at(theta)
        # DNAxiS fitarc needs bp/8 >= 9 -> bp >= 72; smallest aligned value is 84.
        # Rings below that are the tiny polar caps -- leave open (genus 0).
        if bp < 84:
            continue
        rings.append([bp, round(z, 6), dirbit])
        dirbit = not dirbit
    return rings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", type=float, default=20.0, help="equatorial semi-axis a (nm), x-y radius")
    ap.add_argument("--c", type=float, default=40.0, help="polar semi-axis c (nm), along z")
    ap.add_argument("--out", type=str, required=True, help="output dir")
    ap.add_argument("--scaf", type=str, default="p8064", help="scaffold (m13mp18 / p8064)")
    ap.add_argument("--conn-thresh", type=float, default=4.5,
                    help="auto_connections distance threshold in nm")
    args = ap.parse_args()

    out_abs = os.path.abspath(args.out)
    os.makedirs(out_abs, exist_ok=True)

    dnaxis_dir = os.path.dirname(os.path.abspath(__file__))
    dnaxis_dir = os.path.abspath(os.path.join(dnaxis_dir, "../../.repos/dnaxis"))
    if not os.path.exists(os.path.join(dnaxis_dir, "config.ini")):
        sys.stderr.write(f"dnaxis dir not found: {dnaxis_dir}\n")
        sys.exit(1)
    os.chdir(dnaxis_dir)
    sys.path.insert(0, dnaxis_dir)

    from app import config

    rings = build_ellipsoid_rings(args.a, args.c, config.INTERHELICAL, config.AXIAL_RISE)
    total_bp = sum(r[0] for r in rings)
    print(f"ellipsoid a={args.a} c={args.c} (bbox {2*args.a}x{2*args.a}x{2*args.c} nm): "
          f"{len(rings)} rings, scaffold bp = {total_bp}, total nt ~ {2*total_bp}")
    for r in rings:
        print(f"  ring: bp={r[0]:4d}  z={r[1]:7.2f}  dir={r[2]}")

    from app.routing import sym_origami, modules, noncyclic
    from app.routing.helper import dnaconnector, log
    from app.routing.filehandler import connfile, pathfile, symfile
    from app.routing.sequence import setscafs, setscafsdir
    import numpy as np

    # ---- PERF PATCH: vectorized findclosestpoints ----------------------------
    # DNAxiS's makeshape.findclosestpoints is an O(bp1*bp2) Python double loop
    # with a per-iteration np.linalg.norm. For a 33-ring / ~378-bp SoR that is
    # ~30M norm() calls in auto_connections (C(33,2)=528 pairs) -> ~10 min. This
    # replaces it with a broadcasted cdist argmin: identical result (global
    # closest pair over graph[5:-5]), ~1000x faster. path.py calls it as
    # makeshape.findclosestpoints(...) at runtime, so patching the module
    # attribute here takes effect for auto_connections and pathway edges.
    from app.routing import makeshape as _mk

    def _fcp_fast(shape1, shape2):
        g1 = shape1.graph[5:-5] or shape1.graph
        g2 = shape2.graph[5:-5] or shape2.graph
        A = np.array([p.coordinates for p in g1])
        B = np.array([p.coordinates for p in g2])
        d = np.linalg.norm(A[:, None, :] - B[None, :, :], axis=2)
        i, j = np.unravel_index(int(np.argmin(d)), d.shape)
        return (g1[i], g2[j])

    _mk.findclosestpoints = _fcp_fast
    # --------------------------------------------------------------------------

    setscafsdir(os.path.join('app', 'sequences'))
    # setscafs() only accepts names already in config.AVAIL_SEQUENCES (from
    # config.ini). Auto-register any scaffold whose .txt exists in app/sequences
    # (e.g. p13000/p18500 for large shells whose scaffold bp exceeds p8064) so a
    # single long scaffold can cover the whole loop instead of multi-scaffolding.
    if args.scaf not in config.AVAIL_SEQUENCES and \
            os.path.exists(os.path.join('app', 'sequences', args.scaf + '.txt')):
        config.AVAIL_SEQUENCES = [args.scaf] + list(config.AVAIL_SEQUENCES)
    setscafs(args.scaf)

    log.new('ellipsoid', out_abs, console=True, debug=False,
            developermode=False, log=True)

    blank_dir = os.path.join("app", "static", "blanks")
    blank_rings = symfile.getfile(os.path.join(blank_dir, "blank.csv"))
    blank_path = pathfile.getfile(os.path.join(blank_dir, "blankp.csv"))
    blank_conn = connfile.getfile(os.path.join(blank_dir, "blankc.csv"))
    dnaorigami = sym_origami.Origami(blank_rings, blank_path, blank_conn,
                                     "ellipsoid", out_abs)
    dnaorigami.planes = []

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

    for m in all_modules:
        dnaorigami.parse_strands(m)
    for p in all_planes:
        dnaorigami.add_plane(p)

    dnaorigami.label_module_indices()
    log.system(f"Created ellipsoid with {len(all_modules)} rings, "
               f"scaffold = {dnaorigami.get_scaf_size()} bp")

    dnaorigami.init_protected()
    print("Computing auto_connections...")
    connections = dnaorigami.auto_connections(args.conn_thresh)
    dnaorigami.man_connections = connections
    dnaorigami.apply_asym_connections(connections)
    dnaorigami.apply_strand_connections(connections)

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
    import glob as _glob
    import shutil as _sh
    for _src in _glob.glob(os.path.join(out_abs, "prova.*")):
        _ext = os.path.splitext(_src)[1]
        _sh.move(_src, os.path.join(out_abs, "ellipsoid" + _ext))
    _hc = os.path.join(out_abs, "ellipsoid.conf")
    _ho = os.path.join(out_abs, "ellipsoid.oxdna")
    if os.path.exists(_hc) and not os.path.exists(_ho):
        _sh.copy(_hc, _ho)
    print(f"Done. Outputs in {out_abs}")


if __name__ == "__main__":
    main()
