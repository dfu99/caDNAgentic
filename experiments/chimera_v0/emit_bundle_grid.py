#!/usr/bin/env python3
"""emit_bundle_grid.py -- STRATEGY: raster_oxdna, N-helix BUNDLE on an explicit grid.

The `helix_bundle` class wants an EXACT helix count (e.g. an 18-helix bundle),
which the generic emit_block_raster.py cannot hit because its main() derives the
grid from physical dims AND forces nx,nz even (so only even*even = multiples of 4
are reachable: 16, 24, ...; 18 = 6x3 needs an odd factor).

This wrapper reuses emit_block_raster's *verified* weave/geometry/fidelity code
(build/write_oxdna_top/write_target_ply/render_schematic/fidelity_check) but drives
it with an EXPLICIT (nx, nz) helix grid and a target length. The build() weave is
already general: the boustrophedon snake gives scaffold-direction parity == (c+z)%2
for ODD nx/nz too (snake-position parity == (c+z)%2 regardless of nx parity), so
every grid-adjacent pair is antiparallel and every X- and Z-interface is woven by
the running-bond domino plan [('X',0),('Z',0),('X',1),('Z',1)] with a single-staple
fallback on offset-row boundary helices. Nothing about the weave needs even dims.

An N-helix bundle is thus N parallel B-DNA duplexes on an nx*nz cross-section lattice,
all along Y, WOVEN by periodic antiparallel crossovers in BOTH lattice directions --
a filled, thick rod (NOT a wireframe: DAEDALUS is wrong for a rectilinear solid,
lesson #57; NOT a hollow ring: emit_bundle_6hb's n-gon ring degenerates for n>6).

Usage:
  python emit_bundle_grid.py --out DIR --nx 6 --nz 3 --length-nm 150
                             [--spacing-nm 2.66] [--band 15] [--seed 7]
Outputs: design.oxdna, design.top, target.ply, schematic.png, fidelity.png,
         design_stats.json in DIR.
"""
import argparse, os, json, random
import numpy as np
import emit_block_raster as ebr   # reuse the verified raster_oxdna solid emitter

SU, RISE, R_COM = ebr.SU, ebr.RISE, ebr.R_COM


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--nx", type=int, required=True, help="helices along X (cols)")
    ap.add_argument("--nz", type=int, required=True, help="helices along Z (layers)")
    ap.add_argument("--length-nm", type=float, default=150.0)
    ap.add_argument("--spacing-nm", type=float, default=2.66, help="interhelix spacing")
    ap.add_argument("--band", type=int, default=15, help="staple band width (bp)")
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    random.seed(args.seed)
    os.makedirs(args.out, exist_ok=True)

    nx, nz = args.nx, args.nz
    assert nx >= 1 and nz >= 1
    n_hel = nx * nz

    # length -> whole number of staple bands (round to NEAREST band multiple, >=1 band)
    L = max(args.band, int(round(args.length_nm / (RISE * SU))))
    L = max(args.band, int(round(L / args.band)) * args.band)

    # lattice spacing in oxDNA units; physical cross-section extent = center span + 1 duplex
    sx = sz = args.spacing_nm / SU
    duplex_nm = 2 * R_COM * SU                       # ~1.02 nm backbone span of a duplex
    x_nm = (nx - 1) * args.spacing_nm + duplex_nm
    z_nm = (nz - 1) * args.spacing_nm + duplex_nm
    y_nm = (L - 1) * RISE * SU

    stats = ebr.write_oxdna_top(args.out, nx, nz, L, args.band, sx, sz)
    ebr.write_target_ply(args.out, x_nm, y_nm, z_nm)
    P = stats.pop("positions")
    ext = (P.max(0) - P.min(0)) * SU
    ebr.render_schematic(args.out, nx, nz, L, sx, sz, x_nm, y_nm, z_nm, stats)
    ious = ebr.fidelity_check(args.out, P, x_nm, y_nm, z_nm)

    stats.update(dict(
        shape="%d-helix bundle (%dx%d)" % (n_hel, nx, nz),
        strategy="raster_oxdna",
        grid="%dx%d" % (nx, nz),
        n_helices=n_hel,
        L_bp=L, band_bp=args.band,
        spacing_nm=args.spacing_nm,
        target_nm=[round(x_nm, 2), round(args.length_nm, 2), round(z_nm, 2)],
        achieved_nm=[round(float(ext[0]), 2), round(float(ext[1]), 2), round(float(ext[2]), 2)],
        silhouette_iou=[round(float(v), 3) for v in ious],
    ))
    with open(os.path.join(args.out, "design_stats.json"), "w") as f:
        json.dump(stats, f, indent=2)
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
