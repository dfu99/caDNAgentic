#!/usr/bin/env python3
"""emit_bundle_solid.py -- STRATEGY: raster_oxdna, SOLID N-helix BUNDLE.

Emit a compact, FILLED helix bundle: nx*nz parallel B-DNA duplexes packed on a
SQUARE cross-section lattice (nx columns in X, nz layers in Z), all running along Y,
WOVEN by periodic antiparallel domino crossovers in BOTH lattice directions. This is
the raster_oxdna strategy for the `helix_bundle` class -- a solid rod, NOT a wireframe
(DAEDALUS is wrong for a thick rectilinear solid, lesson #57) and NOT a hollow ring
(emit_bundle_6hb's n-gon, which has a lumen and reads as a tube for large n).

Why this instead of emit_block_raster's main(): an 18-helix bundle needs EXACTLY 18
duplexes, and 18 is NOT expressible as (even x even) in a pure rectangle. The proven
weave only requires nx EVEN (the boustrophedon snake then gives scaffold-direction
parity == (c+z)%2, a bipartite checkerboard, so every grid-adjacent pair is
antiparallel and every crossover is aligned at emission); nz may be ODD. So 6x3 = 18
works with the SAME proven build/weave, exactly as the 12HB reference used 4x3.
A square lattice is chosen (not a triangular hex close-pack) because a compact hex
packing is non-bipartite -- triangles -> no 2-colouring -> crossovers can't all be
made antiparallel. Square-vs-honeycomb is a promptable lattice variation; for a clean
exactly-18 solid the bipartite square lattice is the robust choice.

Reuses emit_block_raster.build / write_oxdna_top / fidelity_check verbatim (proven to
score silhouette-IoU ~1.0 on the block/12HB references). Adds a BUNDLE-labelled
schematic (parallel helix axes + end-on cross-section weave). NO MD is run here.

Usage:
  python emit_bundle_solid.py --out DIR [--nx 6] [--nz 3] [--length-nm 150]
                              [--spacing-nm 2.66] [--band 15] [--seed 7]
Outputs: design.oxdna, design.top, target.ply, schematic.png, fidelity.png,
         design_stats.json in DIR.
"""
import argparse, os, json, random, importlib.util
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("ebr", os.path.join(HERE, "emit_block_raster.py"))
ebr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ebr)
SU, RISE, R_COM = ebr.SU, ebr.RISE, ebr.R_COM


def bundle_schematic(outdir, nx, nz, L, sx, sz, spacing_nm, stats):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Line3DCollection

    ax_nm = (L - 1) * RISE * SU
    fig = plt.figure(figsize=(11.5, 5.3))

    # --- left: 3D bundle -- nx*nz parallel helix axes running along Y + weave rungs ---
    ax = fig.add_subplot(1, 2, 1, projection="3d")
    segs = []
    for c in range(nx):
        for z in range(nz):
            x, zz = c * sx * SU, z * sz * SU
            segs.append([(x, 0, zz), (x, ax_nm, zz)])
    ax.add_collection3d(Line3DCollection(segs, colors="#d62728", linewidths=1.4, alpha=0.85))
    rungs = []
    for yb in np.linspace(0.06, 0.94, 10):
        y = yb * ax_nm
        for z in range(nz):                       # X-neighbour rungs
            for c in range(nx - 1):
                rungs.append([(c * sx * SU, y, z * sz * SU), ((c + 1) * sx * SU, y, z * sz * SU)])
        for c in range(nx):                       # Z-neighbour rungs
            for z in range(nz - 1):
                rungs.append([(c * sx * SU, y, z * sz * SU), (c * sx * SU, y, (z + 1) * sz * SU)])
    ax.add_collection3d(Line3DCollection(rungs, colors="#888888", linewidths=0.4, alpha=0.4))
    ax.set_title("TARGET: %d-helix bundle (%dx%d)\n%d duplexes x %d bp = %.1f nm long"
                 % (nx * nz, nx, nz, nx * nz, L, ax_nm), fontsize=9)
    ax.set_xlabel("X (nm)"); ax.set_ylabel("Y = bundle axis (nm)"); ax.set_zlabel("Z (nm)")
    m = max(ax_nm, 10)
    ax.set_xlim(-m / 2, m / 2); ax.set_ylim(0, m); ax.set_zlim(-m / 2, m / 2)
    try: ax.set_box_aspect((1, 1, 1))
    except Exception: pass
    ax.view_init(elev=16, azim=-60)

    # --- right: end-on cross-section (X-Z) with the woven lattice ---
    ax2 = fig.add_subplot(1, 2, 2)
    for c in range(nx):
        for z in range(nz):
            ax2.add_patch(plt.Circle((c * sx * SU, z * sz * SU), 1.0,
                                     fc="#cfe3f7", ec="#1f77b4", lw=1.2))
    for z in range(nz):                           # X crossovers (blue)
        for c in range(nx - 1):
            ax2.plot([c * sx * SU, (c + 1) * sx * SU], [z * sz * SU] * 2, "-", color="#1f77b4", lw=1.6)
    for c in range(nx):                           # Z crossovers (green)
        for z in range(nz - 1):
            ax2.plot([c * sx * SU] * 2, [z * sz * SU, (z + 1) * sz * SU], "-", color="#2ca02c", lw=1.6)
    ax2.plot([], [], "-", color="#1f77b4", lw=1.6, label="X-crossovers (even bands)")
    ax2.plot([], [], "-", color="#2ca02c", lw=1.6, label="Z-crossovers (odd bands)")
    ax2.set_aspect("equal"); ax2.set_xlabel("X (nm)"); ax2.set_ylabel("Z (nm)")
    ax2.set_title("end-on cross-section (down Y): %dx%d square lattice\ninterhelix %.2f nm"
                  % (nx, nz, spacing_nm), fontsize=9)
    ax2.legend(fontsize=7, loc="upper right"); ax2.margins(0.28)

    fig.suptitle("%dHB  |  strategy: raster_oxdna  |  scaffold %d nt, %d staples (woven X+Z)"
                 % (nx * nz, stats["n_scaffold_nt"], stats["n_staples"]), fontsize=10, y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(os.path.join(outdir, "schematic.png"), dpi=130)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--nx", type=int, default=6, help="columns in X (MUST be even)")
    ap.add_argument("--nz", type=int, default=3, help="layers in Z (may be odd)")
    ap.add_argument("--length-nm", type=float, default=150.0)
    ap.add_argument("--spacing-nm", type=float, default=2.66)
    ap.add_argument("--band", type=int, default=15)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    assert args.nx % 2 == 0, "square-lattice weave needs an even nx (bipartite checkerboard)"
    random.seed(args.seed)
    os.makedirs(args.out, exist_ok=True)

    nx, nz, band = args.nx, args.nz, args.band
    sx = sz = args.spacing_nm / SU
    L = round(args.length_nm / (RISE * SU))
    L -= L % band                                  # round DOWN to a whole number of bands
    L = max(L, band)

    stats = ebr.write_oxdna_top(args.out, nx, nz, L, band, sx, sz)
    duplex_nm = 2 * R_COM * SU
    x_nm = (nx - 1) * args.spacing_nm + duplex_nm
    z_nm = (nz - 1) * args.spacing_nm + duplex_nm
    y_nm = (L - 1) * RISE * SU
    ebr.write_target_ply(args.out, x_nm, y_nm, z_nm)
    P = stats.pop("positions")
    bundle_schematic(args.out, nx, nz, L, sx, sz, args.spacing_nm, stats)
    ious = ebr.fidelity_check(args.out, P, x_nm, y_nm, z_nm)
    ext = (P.max(0) - P.min(0)) * SU

    stats.update(dict(strategy="raster_oxdna", grid="%dx%d" % (nx, nz), n_helices=nx * nz,
                      L_bp=L, band_bp=band, spacing_nm=round(args.spacing_nm, 3),
                      length_nm=round(float(ext[1]), 2),
                      achieved_nm=[round(float(ext[0]), 2), round(float(ext[1]), 2), round(float(ext[2]), 2)],
                      silhouette_iou=[round(float(v), 3) for v in ious]))
    with open(os.path.join(args.out, "design_stats.json"), "w") as f:
        json.dump(stats, f, indent=2)
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
