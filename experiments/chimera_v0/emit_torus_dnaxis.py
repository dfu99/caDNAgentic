"""Emit a genus-1 DNAxiS TORUS (curved surface-of-revolution) as oxDNA files.

A torus is a surface of revolution whose meridian profile is a CLOSED circle
(the minor circle of radius r) offset from the spin axis by the major radius R.
Unlike the sphere driver (which stacks rings pole-to-pole and leaves two polar
holes), the torus rings wrap the minor circle a full 2*pi and CLOSE onto
themselves -- ring N-1 sits ~interhelical away from ring 0, so distance-based
auto_connections stitches the tube shut, giving the genus-1 handle.

Ring i (phi = 2*pi*i/N around the minor circle):
    radius_from_axis = R + r*cos(phi)
    z                = r*sin(phi)
    bp               = round(2*pi*radius / axial_rise), aligned to 21 (2 turns)

Stepping is constant-arc-length along the minor circle (dphi = interhelical/r)
so neighbouring rings stay ~interhelical apart at every latitude and crossovers
survive all the way around.

Usage (CWD must be repo root; the driver chdirs into .repos/dnaxis itself):
    python experiments/chimera_v0/emit_torus_dnaxis.py --major 30 --minor 8 \
        --out experiments/ab_test/opus/torus_R30_r8/_dnaxis
"""

import argparse
import math
import os
import sys


def build_torus_rings(major, minor, interhelical, axial_rise, ring_stride=1,
                      n_override=None):
    """Rings around the minor circle, ordered phi = 0 .. 2*pi.

    ring_stride>1 subsamples the minor circle (coarser tube wall) to cut the
    nucleotide count for a large torus while preserving the R/r geometry.

    n_override forces an EXACT poloidal ring count (bypassing the arc-length
    derivation). This is the knob for the DNAxiS routing-hang limit: an r=8 nm
    tube wants ~19 rings @2.6 nm (hangs, ~11k bp > p8064), so we build 13 rings
    @3.87 nm instead -- same R/r silhouette, a slightly sparser tube wall that
    still fits p8064 and routes. Poloidal spacing must stay < conn-thresh so
    auto_connections closes the tube.
    """
    if n_override is not None:
        n = int(n_override)
        dphi = 2 * math.pi / n
    else:
        dphi = interhelical / minor
        n = int(round(2 * math.pi / dphi))
        dphi = 2 * math.pi / n        # exact closure over n rings
    rings = []
    dirbit = True
    for i in range(0, n, ring_stride):
        phi = i * dphi
        r = major + minor * math.cos(phi)
        z = minor * math.sin(phi)
        bp = int(round(2 * math.pi * r / axial_rise))
        bp = (bp // 21) * 21          # align to DNAxiS crossover period (2 turns)
        if bp < 84:
            continue
        rings.append([bp, round(z, 6), dirbit])
        dirbit = not dirbit
    return rings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--major", type=float, default=30.0, help="major radius R (nm)")
    ap.add_argument("--minor", type=float, default=8.0, help="minor radius r (nm)")
    ap.add_argument("--out", type=str, required=True, help="output dir")
    ap.add_argument("--scaf", type=str, default="p8064", help="scaffold seq (m13mp18/p8064)")
    ap.add_argument("--ring-stride", type=int, default=1,
                    help="subsample minor-circle rings (>1 = lighter/coarser)")
    ap.add_argument("--n-poloidal", type=int, default=None,
                    help="force EXACT poloidal ring count (routing-hang cap ~13)")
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

    rings = build_torus_rings(args.major, args.minor, config.INTERHELICAL,
                              config.AXIAL_RISE, ring_stride=args.ring_stride,
                              n_override=args.n_poloidal)
    total_bp = sum(r[0] for r in rings)
    print(f"torus R={args.major} r={args.minor}: {len(rings)} rings, "
          f"scaffold bp = {total_bp}, outer_d = {2*(args.major+args.minor)} nm")
    for r in rings:
        print(f"  ring: bp={r[0]:4d}  z={r[1]:7.2f}  dir={r[2]}")

    from app.routing import sym_origami, modules, noncyclic
    from app.routing.helper import dnaconnector, log
    from app.routing.filehandler import connfile, pathfile, symfile
    from app.routing.sequence import setscafs, setscafsdir
    import numpy as np

    setscafsdir(os.path.join('app', 'sequences'))
    setscafs(args.scaf)

    log.new('torus', out_abs, console=True, debug=False,
            developermode=False, log=True)

    blank_dir = os.path.join("app", "static", "blanks")
    blank_rings = symfile.getfile(os.path.join(blank_dir, "blank.csv"))
    blank_path = pathfile.getfile(os.path.join(blank_dir, "blankp.csv"))
    blank_conn = connfile.getfile(os.path.join(blank_dir, "blankc.csv"))
    dnaorigami = sym_origami.Origami(blank_rings, blank_path, blank_conn,
                                     "torus", out_abs)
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
    log.system(f"Created torus with {len(all_modules)} rings, "
               f"scaffold = {dnaorigami.get_scaf_size()} bp")

    dnaorigami.init_protected()
    print("Computing auto_connections...")
    connections = dnaorigami.auto_connections(args.conn_thresh)
    dnaorigami.man_connections = connections
    dnaorigami.apply_asym_connections(connections)
    dnaorigami.apply_strand_connections(connections)

    # spanning pathway 0->1->...->N-1; the ring N-1 <-> ring 0 wraparound is
    # supplied by auto_connections (closes the tube -> genus 1).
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
    try:
        dnaorigami.apply_scaf_seq()
    except Exception as e:
        print(f"  apply_scaf_seq skipped ({e}); bases stay default (fine for MD)")

    print("Saving outputs...")
    dnaorigami.save()
    import glob as _glob
    import shutil as _sh
    for _src in _glob.glob(os.path.join(out_abs, "prova.*")):
        _ext = os.path.splitext(_src)[1]
        _sh.move(_src, os.path.join(out_abs, "torus" + _ext))
    _hc = os.path.join(out_abs, "torus.conf")
    _ho = os.path.join(out_abs, "torus.oxdna")
    if os.path.exists(_hc) and not os.path.exists(_ho):
        _sh.copy(_hc, _ho)
    print(f"Done. Outputs in {out_abs}")


if __name__ == "__main__":
    main()
