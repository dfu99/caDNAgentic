"""Emit a FULL DNAxiS sphere (curved surface-of-revolution) as oxDNA files.

emit_hemisphere_dnaxis.py only stacks rings from z=0 upward (a dome). A real
sphere needs rings covering BOTH hemispheres, so this driver stacks coaxial DNA
rings from the south pole to the north pole. Two changes vs the hemisphere:

  1. Rings are stepped by CONSTANT ARC LENGTH along the meridian (dtheta =
     INTERHELICAL / R) instead of constant dz. On a sphere the constant-dz
     stepping bunches rings near the equator and flings them apart near the
     poles (horizontal jump > crossover bond length -> auto_connections drops
     the link). Constant-arc-length keeps the 3D gap between neighbouring rings
     ~= INTERHELICAL at EVERY latitude, so crossovers survive pole-to-pole.

  2. Latitude runs theta in [-theta_max, +theta_max]; the tiny polar caps
     (circumference < ~42 bp) are left open -- the standard DNAxiS sphere has
     two small polar holes (still genus 0). The scaffold pathway threads every
     ring south->north so the loop closes through the whole shell.

For diameter D -> R = D/2. D=20nm -> R=10nm -> ~11 rings, ~1300 bp scaffold.

Usage (CWD must be repo root; the driver chdirs into .repos/dnaxis itself):
    python experiments/chimera_v0/emit_sphere_dnaxis.py --radius 10 \
        --out experiments/ab_test/fable/sphere_20nm/_dnaxis
"""

import argparse
import math
import os
import sys


def build_sphere_rings(radius, interhelical, axial_rise, xover_factor, neck_frac=0.0):
    """Rings for a full sphere, ordered south pole -> north pole.

    theta = latitude (polar angle from equator). Ring at theta has
    radius r = R*cos(theta), height z = R*sin(theta). Step dtheta so the
    meridian arc between rings == interhelical.
    """
    dtheta = interhelical / radius
    # highest latitude whose ring still has >= 42 bp of circumference
    # 2*pi*R*cos(theta)/axial_rise >= 42
    cos_min = 42.0 * axial_rise / (2.0 * math.pi * radius)
    cos_min = min(cos_min, 0.999)
    theta_max = math.acos(cos_min)
    # symmetric ladder of latitudes centred on the equator (theta=0 included)
    n_up = int(math.floor(theta_max / dtheta))
    thetas = [i * dtheta for i in range(-n_up, n_up + 1)]
    # PEANUT LOBE (opus 2026-07-17): keep only latitudes at/above the neck
    # (theta >= theta_neck = -asin(neck_frac)); shift z so the neck ring sits at
    # z=0 and the belly (theta=0) is ABOVE it. Two such lobes spliced at their
    # z=0 necks form a concave-waisted PEANUT (two full domes joined at their
    # equators would give a convex sphere). Arc-length stepping keeps adjacent
    # ring bp within one crossover period, so the neck routes (constant-dz did
    # not -- 147->210 bp jump broke scaffold crossovers).
    theta_neck = -math.asin(neck_frac) if neck_frac > 0 else -theta_max
    z_shift = -radius * math.sin(theta_neck)   # = radius*neck_frac, puts neck at z=0
    thetas = [t for t in thetas if t >= theta_neck - 1e-9]

    rings = []
    dirbit = True
    for theta in thetas:
        r = radius * math.cos(theta)
        z = radius * math.sin(theta) + z_shift
        bp = int(round(2 * math.pi * r / axial_rise))
        bp = (bp // 21) * 21          # align to DNAxiS crossover period (2 turns)
        # DNAxiS fitarc needs bp/8 >= 9  ->  bp >= 72; smallest aligned value is 84.
        # Rings below that are the tiny polar caps -- leave them open (standard
        # DNAxiS sphere has two small polar holes; still genus 0).
        if bp < 84:
            continue
        rings.append([bp, round(z, 6), dirbit])
        dirbit = not dirbit
    return rings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--radius", type=float, default=10.0, help="sphere radius R (nm); D=2R")
    ap.add_argument("--out", type=str, required=True, help="output dir")
    ap.add_argument("--scaf", type=str, default="p8064", help="scaffold (m13mp18 / p8064)")
    ap.add_argument("--conn-thresh", type=float, default=4.5,
                    help="auto_connections distance threshold in nm")
    ap.add_argument("--neck-frac", type=float, default=0.0,
                    help="peanut-lobe neck offset c/a in (0,1): truncate sphere "
                         "below latitude asin(neck_frac) and put that neck ring at "
                         "z=0. 0 = full symmetric sphere.")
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

    rings = build_sphere_rings(args.radius, config.INTERHELICAL, config.AXIAL_RISE,
                               config.XOVER_FACTOR, neck_frac=args.neck_frac)
    total_bp = sum(r[0] for r in rings)
    print(f"sphere R={args.radius} (D={2*args.radius}nm): {len(rings)} rings, "
          f"scaffold bp = {total_bp}")
    for r in rings:
        print(f"  ring: bp={r[0]:4d}  z={r[1]:7.2f}  dir={r[2]}")

    from app.routing import sym_origami, modules, noncyclic
    from app.routing.helper import dnaconnector, log
    from app.routing.filehandler import connfile, pathfile, symfile
    from app.routing.sequence import setscafs, setscafsdir
    import numpy as np

    setscafsdir(os.path.join('app', 'sequences'))
    setscafs(args.scaf)

    log.new('sphere', out_abs, console=True, debug=False,
            developermode=False, log=True)

    blank_dir = os.path.join("app", "static", "blanks")
    blank_rings = symfile.getfile(os.path.join(blank_dir, "blank.csv"))
    blank_path = pathfile.getfile(os.path.join(blank_dir, "blankp.csv"))
    blank_conn = connfile.getfile(os.path.join(blank_dir, "blankc.csv"))
    dnaorigami = sym_origami.Origami(blank_rings, blank_path, blank_conn,
                                     "sphere", out_abs)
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
    log.system(f"Created sphere with {len(all_modules)} rings, "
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
        _sh.move(_src, os.path.join(out_abs, "sphere" + _ext))
    _hc = os.path.join(out_abs, "sphere.conf")
    _ho = os.path.join(out_abs, "sphere.oxdna")
    if os.path.exists(_hc) and not os.path.exists(_ho):
        _sh.copy(_hc, _ho)
    print(f"Done. Outputs in {out_abs}")


if __name__ == "__main__":
    main()
