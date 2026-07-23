#!/usr/bin/env python3
"""Emit a hemispherical DOME (northern hemisphere shell) as oxDNA files via DNAxiS.

Differs from emit_sphere_dnaxis.py only in that rings cover theta in [0, theta_max]
(equator z=0 up to the apex) instead of pole-to-pole, so the result is a dome sitting
on its circular base. Rings are stepped by CONSTANT ARC LENGTH along the meridian
(dtheta = INTERHELICAL / R) -- constant-dz would fling apex rings apart in 3D and the
auto_connections crossover search would drop the top links. The tiny apex cap
(circumference < ~84 bp) is left open (standard DNAxiS pole hole; still genus 0).

For a hemisphere height == R, so "40 nm tall" -> R=40 -> ~23 rings, ~11.8k bp scaffold.
That exceeds any single stock scaffold, so a synthetic long scaffold (e.g. p13000) is
injected at the front of AVAIL_SEQUENCES to keep it a SINGLE closed scaffold loop.

Usage (CWD may be anywhere; the driver chdirs into .repos/dnaxis itself):
    python experiments/chimera_v0/emit_dome_dnaxis.py --radius 40 --scaf p13000 \
        --out experiments/ab_test/fable/sor_hemispherical
"""

import argparse
import math
import os
import sys


def build_cone_tube_rings(r_base, r_tube, h_cone, h_tube, interhelical, axial_rise):
    """Rings for a CONE that transitions into a straight POLYGONAL TUBE.

    Meridian (base -> top), parameterised by z:
      cone   region  z in [0, h_cone]:   r(z) = r_base + (r_tube-r_base)*z/h_cone
      tube   region  z in [h_cone, h_cone+h_tube]: r(z) = r_tube (constant)
    Rings are dropped every `interhelical` of MERIDIAN ARC LENGTH so the 3D gap
    between neighbouring rings stays ~= interhelical everywhere (same rule as the
    dome emitter). The seam ring at z=h_cone is shared by both regions, giving a
    single continuous manifold (one scaffold loop) across the cone->tube splice.
    Each ring is a discrete polygon of duplexes -> the tube reads as polygonal.
    """
    def bp_of(r):
        b = int(round(2 * math.pi * r / axial_rise))
        return (b // 21) * 21          # align to DNAxiS crossover period (2 turns)

    def r_at(z):
        if z <= h_cone:
            return r_base + (r_tube - r_base) * (z / h_cone)
        return r_tube

    z_total = h_cone + h_tube
    N = 40000
    dz = z_total / N
    rings = []
    dirbit = True
    # base ring
    b = bp_of(r_base)
    if b >= 84:
        rings.append([b, 0.0, dirbit]); dirbit = not dirbit
    prev_r, prev_z = r_base, 0.0
    arc = 0.0
    target = interhelical
    seam_done = False
    for i in range(1, N + 1):
        z = i * dz
        r = r_at(z)
        arc += math.hypot(r - prev_r, z - prev_z)
        prev_r, prev_z = r, z
        # force a ring exactly at the seam so the two regions share a boundary ring
        if (not seam_done) and z >= h_cone:
            b = bp_of(r_tube)
            if b >= 84:
                rings.append([b, round(h_cone, 6), dirbit]); dirbit = not dirbit
            seam_done = True
            target = arc + interhelical
            continue
        if arc >= target:
            b = bp_of(r)
            if b >= 84:
                rings.append([b, round(z, 6), dirbit]); dirbit = not dirbit
            target += interhelical
    return rings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--r-base", type=float, default=12.0, help="cone base radius (nm)")
    ap.add_argument("--r-tube", type=float, default=6.5, help="tube radius = cone top radius (nm)")
    ap.add_argument("--h-cone", type=float, default=25.0, help="cone axial height (nm)")
    ap.add_argument("--h-tube", type=float, default=25.0, help="tube axial height (nm)")
    ap.add_argument("--out", type=str, required=True, help="output dir")
    ap.add_argument("--scaf", type=str, default="p13000", help="scaffold sequence name")
    ap.add_argument("--conn-thresh", type=float, default=4.5,
                    help="auto_connections distance threshold in nm")
    args = ap.parse_args()

    out_abs = os.path.abspath(args.out)
    os.makedirs(out_abs, exist_ok=True)

    _here = os.path.dirname(os.path.abspath(__file__))
    _candidates = [
        os.path.abspath(os.path.join(_here, "../../.repos/dnaxis")),
        "/home/dan/Documents/code/caDNAgentic/.repos/dnaxis",
    ]
    dnaxis_dir = next((c for c in _candidates
                       if os.path.exists(os.path.join(c, "config.ini"))), _candidates[0])
    if not os.path.exists(os.path.join(dnaxis_dir, "config.ini")):
        sys.stderr.write(f"dnaxis dir not found: {dnaxis_dir}\n")
        sys.exit(1)
    os.chdir(dnaxis_dir)
    sys.path.insert(0, dnaxis_dir)

    from app import config

    rings = build_cone_tube_rings(args.r_base, args.r_tube, args.h_cone, args.h_tube,
                                  config.INTERHELICAL, config.AXIAL_RISE)
    total_bp = sum(r[0] for r in rings)
    top_z = max(r[1] for r in rings) if rings else 0.0
    print(f"cone->tube r_base={args.r_base} r_tube={args.r_tube} h_cone={args.h_cone} "
          f"h_tube={args.h_tube} (top_z~={top_z:.1f}nm): {len(rings)} rings, scaffold bp = {total_bp}")
    for r in rings:
        print(f"  ring: bp={r[0]:4d}  z={r[1]:7.2f}  dir={r[2]}")

    from app.routing import sym_origami, modules, noncyclic
    from app.routing.helper import dnaconnector, log
    from app.routing.filehandler import connfile, pathfile, symfile
    from app.routing.sequence import setscafs, setscafsdir
    import numpy as np

    setscafsdir(os.path.join('app', 'sequences'))
    # Make the (possibly synthetic) long scaffold available + first in priority so
    # the whole dome routes as ONE scaffold loop.
    seqpath = os.path.join('app', 'sequences', args.scaf + '.txt')
    if not os.path.exists(seqpath):
        sys.stderr.write(f"scaffold file not found: {seqpath}\n")
        sys.exit(1)
    if args.scaf not in config.AVAIL_SEQUENCES:
        config.AVAIL_SEQUENCES.insert(0, args.scaf)
    setscafs(args.scaf)

    log.new('conetube', out_abs, console=True, debug=False,
            developermode=False, log=True)

    blank_dir = os.path.join("app", "static", "blanks")
    blank_rings = symfile.getfile(os.path.join(blank_dir, "blank.csv"))
    blank_path = pathfile.getfile(os.path.join(blank_dir, "blankp.csv"))
    blank_conn = connfile.getfile(os.path.join(blank_dir, "blankc.csv"))
    dnaorigami = sym_origami.Origami(blank_rings, blank_path, blank_conn,
                                     "conetube", out_abs)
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
    log.system(f"Created cone-tube with {len(all_modules)} rings, "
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
        _sh.move(_src, os.path.join(out_abs, "design" + _ext))
    _dc = os.path.join(out_abs, "design.conf")
    _do = os.path.join(out_abs, "design.oxdna")
    if os.path.exists(_dc) and not os.path.exists(_do):
        _sh.copy(_dc, _do)
    print(f"Done. Outputs in {out_abs}")


if __name__ == "__main__":
    main()
