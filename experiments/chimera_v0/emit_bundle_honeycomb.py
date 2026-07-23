#!/usr/bin/env python3
"""emit_bundle_honeycomb.py -- STRATEGY: raster_oxdna, N-helix BUNDLE, HONEYCOMB packing.

emit_bundle_grid.py packs the N duplexes on a SQUARE cross-section lattice. The
`helix_bundle` class prompt asks for a HONEYCOMB-packed bundle -- the tighter,
hexagonally-offset 3-neighbour packing that is standard for 3D DNA-origami bundles
(benchmark strategies.json: "square-vs-honeycomb choice IS a promptable variation").

This wrapper reuses emit_block_raster's *verified* topology/weave code UNCHANGED
(build/snake_order/domino weave, write_oxdna_top, fidelity_check) and only swaps the
physical lattice map: `geom` is monkeypatched so ODD cross-section rows are shifted by
half an interhelix spacing in X and the row pitch is compressed to spacing*sqrt(3)/2.
That makes every in-row neighbour AND every offset-row neighbour EQUIDISTANT at one
full spacing -- i.e. hexagonal close packing -- so the domino crossover length is
IDENTICAL to the square case (no crossover is stretched) while the cross-section now
reads as a genuine honeycomb bundle, not a rectangular grid.

Topology/weave (from emit_block_raster, verbatim):
  * SCAFFOLD : one continuous boustrophedon-snake through all nx*nz helices.
  * STAPLES  : 2-helix domino crossover staples, banded along Y, cycling X- then
    Z-interfaces so EVERY interface is woven (a loose bundle scores as poor craft).
The (nx,nz) index grid is unchanged, so the weave plan is unchanged and valid; only
the drawn/emitted xz-positions become hexagonal.

Usage:
  python emit_bundle_honeycomb.py --out DIR --nx 6 --nz 4 --length-nm 100
                                  [--spacing-nm 2.66] [--band 15] [--seed 7]
Outputs: design.oxdna, design.top, target.ply, schematic.png, fidelity.png,
         design_stats.json in DIR.
"""
import argparse, math, os, json, random
import numpy as np
import emit_block_raster as ebr

SU, RISE, TWIST, R_COM, THETA0, YHAT = (
    ebr.SU, ebr.RISE, ebr.TWIST, ebr.R_COM, ebr.THETA0, ebr.YHAT)


def hex_offset_x(z, sx):
    """Half-spacing X shift applied to ODD cross-section rows (honeycomb offset)."""
    return (sx * 0.5) if (z % 2 == 1) else 0.0


def geom_hex(c, z, i, side, sx, sz):
    """Same canonical linear-dsDNA geometry as emit_block_raster.geom, but the helix
    AXIS is placed on a hexagonally-offset lattice (odd rows shifted +sx/2 in X)."""
    x = c * sx + hex_offset_x(z, sx)
    axis = np.array([x, i * RISE, z * sz])
    th = THETA0 + i * TWIST
    rad = np.array([math.cos(th), 0.0, math.sin(th)])   # twist plane = X-Z
    if side == 'a':
        return axis + R_COM * rad, -rad
    return axis - R_COM * rad, +rad


def render_schematic_hex(outdir, nx, nz, L, sx, sz, x_nm, y_nm, z_nm, stats):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Line3DCollection

    fig = plt.figure(figsize=(11, 5.2))
    # --- left: target rod bounding box + hex-lattice helix axes ---
    ax = fig.add_subplot(1, 2, 1, projection="3d")
    e = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4),
         (0, 4), (1, 5), (2, 6), (3, 7)]
    Vt = np.array([(0, 0, 0), (x_nm, 0, 0), (x_nm, y_nm, 0), (0, y_nm, 0),
                   (0, 0, z_nm), (x_nm, 0, z_nm), (x_nm, y_nm, z_nm), (0, y_nm, z_nm)], float)
    ax.add_collection3d(Line3DCollection([[Vt[a], Vt[b]] for a, b in e],
                                         colors="#1f77b4", linewidths=2.0))
    segs = []
    for c in range(nx):
        for z in range(nz):
            x = (c * sx + hex_offset_x(z, sx)) * SU
            zz = z * sz * SU
            segs.append([(x, 0, zz), (x, (L - 1) * RISE * SU, zz)])
    ax.add_collection3d(Line3DCollection(segs, colors="#d62728", linewidths=0.6, alpha=0.55))
    ax.set_title("TARGET: rod-like brick %.1f x %.1f x %.1f nm\n%d duplexes (honeycomb) x %d bp"
                 % (x_nm, y_nm, z_nm, nx * nz, L), fontsize=9)
    ebr._cube_axes(ax, x_nm, y_nm, z_nm)

    # --- right: honeycomb cross-section (X-Z) with weave bonds ---
    ax2 = fig.add_subplot(1, 2, 2)
    pos = {}
    for c in range(nx):
        for z in range(nz):
            px = (c * sx + hex_offset_x(z, sx)) * SU
            pz = z * sz * SU
            pos[(c, z)] = (px, pz)
            ax2.add_patch(plt.Circle((px, pz), R_COM * SU * 2.0,
                                     fc="#f0c0c0", ec="#d62728", lw=0.6, zorder=3))
    # in-row (X) crossovers, and offset-row (Z) crossovers -- the actual woven interfaces
    for z in range(nz):
        for c in range(0, nx - 1, 2):
            (x0, y0), (x1, y1) = pos[(c, z)], pos[(c + 1, z)]
            ax2.plot([x0, x1], [y0, y1], "-", color="#1f77b4", lw=1.4, zorder=2)
    for c in range(nx):
        for z in range(0, nz - 1, 2):
            (x0, y0), (x1, y1) = pos[(c, z)], pos[(c, z + 1)]
            ax2.plot([x0, x1], [y0, y1], "-", color="#2ca02c", lw=1.4, zorder=2)
    ax2.set_aspect("equal"); ax2.set_xlabel("X (nm)"); ax2.set_ylabel("Z (nm)")
    ax2.set_title("honeycomb cross-section (view down Y)\nblue = in-row, green = offset-row crossovers",
                  fontsize=9)
    fig.suptitle("bundle_%dHB honeycomb  |  strategy: raster_oxdna  |  scaffold %d nt, %d staples"
                 % (nx * nz, stats["n_scaffold_nt"], stats["n_staples"]), fontsize=10, y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(os.path.join(outdir, "schematic.png"), dpi=130)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--nx", type=int, required=True, help="helices per row (X)")
    ap.add_argument("--nz", type=int, required=True, help="rows (Z)")
    ap.add_argument("--length-nm", type=float, default=100.0)
    ap.add_argument("--spacing-nm", type=float, default=2.66, help="interhelix spacing")
    ap.add_argument("--band", type=int, default=15, help="staple band width (bp)")
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    random.seed(args.seed)
    os.makedirs(args.out, exist_ok=True)

    nx, nz = args.nx, args.nz
    assert nx >= 1 and nz >= 1
    n_hel = nx * nz

    # length -> whole number of staple bands (>=1)
    L = max(args.band, int(round(args.length_nm / (RISE * SU))))
    L = max(args.band, int(round(L / args.band)) * args.band)

    sx = args.spacing_nm / SU                 # in-row pitch (su)
    sz = sx * math.sqrt(3.0) / 2.0            # honeycomb row pitch -> equidistant neighbours

    # monkeypatch the geometry to honeycomb; verified weave/topology stay intact
    ebr.geom = geom_hex
    stats = ebr.write_oxdna_top(args.out, nx, nz, L, args.band, sx, sz)
    P = stats.pop("positions")
    Pn = P * SU
    ext = Pn.max(0) - Pn.min(0)
    x_nm, y_nm, z_nm = float(ext[0]), float(ext[1]), float(ext[2])

    ebr.write_target_ply(args.out, x_nm, y_nm, z_nm)
    render_schematic_hex(args.out, nx, nz, L, sx, sz, x_nm, y_nm, z_nm, stats)
    ious = ebr.fidelity_check(args.out, P, x_nm, y_nm, z_nm)

    stats.update(dict(
        shape="%d-helix bundle honeycomb (%dx%d offset)" % (n_hel, nx, nz),
        strategy="raster_oxdna",
        packing="honeycomb (hex-offset, equidistant nearest neighbours)",
        grid="%dx%d" % (nx, nz),
        n_helices=n_hel,
        L_bp=L, band_bp=args.band,
        spacing_nm=args.spacing_nm,
        row_pitch_nm=round(sz * SU, 3),
        target_length_nm=args.length_nm,
        achieved_nm=[round(x_nm, 2), round(y_nm, 2), round(z_nm, 2)],
        silhouette_iou=[round(float(v), 3) for v in ious],
    ))
    with open(os.path.join(args.out, "design_stats.json"), "w") as f:
        json.dump(stats, f, indent=2)
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
