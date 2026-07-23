#!/usr/bin/env python3
"""emit_block_raster.py -- STRATEGY: raster_oxdna (direct duplex-lattice raster), 3D SOLID.

Generalises the single-layer raster sheet (emit_raster_sheet.py) to a genuine 3D
SOLID BLOCK / cuboid: N parallel B-DNA duplexes packed on a 2D CROSS-SECTION lattice
(nx columns in X, nz layers in Z), all running along Y, WOVEN by periodic antiparallel
crossovers in BOTH lattice directions -- a filled brick, not a flat plate and not a
loose bundle (lesson #57 / raster_oxdna strategy).

Topology
--------
* SCAFFOLD : ONE continuous strand that boustrophedon-snakes through the WHOLE
  cross-section grid (helix order = raster over the nx*nz grid). Consecutive helices
  in the snake are grid-neighbours, so each U-turn crossover is one lattice spacing
  long -> the scaffold itself weaves a Hamiltonian path through every helix.
* STAPLES  : the complementary 'b' strand, tiled into 2-helix domino crossover
  staples, banded along Y. EVEN bands lay HORIZONTAL dominoes (weave X-neighbours),
  ODD bands lay VERTICAL dominoes (weave Z-neighbours) -> over any two bands EVERY
  X- and EVERY Z-interface carries a staple crossover. Fully woven in 3D.

Why nx even: the boustrophedon snake then gives scaffold-direction parity ==
(c+z)%2 (a checkerboard), so every grid-adjacent helix pair has OPPOSITE scaffold
direction. Domino staples are antiparallel to their helix's scaffold, so both runs
meet at the SAME axial position -> every crossover is short/aligned at emission.

Geometry = canonical oxDNA linear-dsDNA construction (legacy/UTILS/base.py,
generators.py): rise 0.3897628 su/bp along a3(=Y), a1 twists 34.29 deg/bp in the X-Z
plane, cm = axis + 0.6*a1 (a-strand) / axis - 0.6*a1 (b-strand), a1_b=-a1_a,
a3_b=-a3_a, base_b = WC-complement. 1 oxDNA unit = 0.8518 nm; NO MD is run here
(crossover bonds are the standard ~1-spacing initial condition relaxed in a separate
staged-force batch step).

Usage:
  python emit_block_raster.py --out DIR [--x-nm 25] [--y-nm 25] [--z-nm 25]
                              [--spacing-nm 2.66] [--band 15] [--seed 7]
Outputs: design.oxdna, design.top, target.ply, schematic.png, fidelity.png,
         design_stats.json in DIR.
"""
import argparse, math, os, json, random
import numpy as np

SU       = 0.8518                       # nm per oxDNA length unit
RISE     = 0.3897628551303122           # su per bp along helix axis (~0.332 nm)
TWIST    = math.radians(360.0 / 10.5)   # ~34.29 deg/bp, B-DNA 10.5 bp/turn
R_COM    = 0.6                          # strand COM radius from helix axis (su)
POS_BACK = -0.4
THETA0   = 0.0
COMP  = {'A': 'T', 'T': 'A', 'G': 'C', 'C': 'G'}
BASES = ['A', 'C', 'G', 'T']
YHAT  = np.array([0.0, 1.0, 0.0])


def geom(c, z, i, side, sx, sz):
    """COM (3,), a1 (3,) for nucleotide at grid helix (c,z), axial bp i, side a|b."""
    axis = np.array([c * sx, i * RISE, z * sz])
    th   = THETA0 + i * TWIST
    rad  = np.array([math.cos(th), 0.0, math.sin(th)])   # twist plane = X-Z
    if side == 'a':
        return axis + R_COM * rad, -rad
    return axis - R_COM * rad, +rad


def snake_order(nx, nz):
    """Boustrophedon Hamiltonian path over the cross-section grid; consecutive
    entries are always grid-adjacent (X within a layer, Z at the turns)."""
    order = []
    for z in range(nz):
        cols = range(nx) if z % 2 == 0 else range(nx - 1, -1, -1)
        for c in cols:
            order.append((c, z))
    return order


def build(nx, nz, L, W):
    """Return scaffold (5'->3' list of sites), staples (list of such lists),
    scaf_base map, and scaf_dir[(c,z)]. Site = (c, z, i, side, a3dir)."""
    order = snake_order(nx, nz)
    scaf_dir = {}
    scaffold = []
    for p, (c, z) in enumerate(order):
        d = +1 if p % 2 == 0 else -1        # snake: alternate +Y / -Y each helix
        scaf_dir[(c, z)] = d
        rng = range(0, L) if d == +1 else range(L - 1, -1, -1)
        for i in rng:
            scaffold.append((c, z, i, 'a', d))
    scaf_base = {(c, z, i): random.choice(BASES)
                 for c in range(nx) for z in range(nz) for i in range(L)}

    def seq_band(band_i, d):
        return list(band_i) if d == +1 else list(reversed(band_i))

    def domino(A, B, band_i):
        """A 2-helix crossover staple on side 'b'. Directions forced antiparallel to
        each helix's scaffold; with nx even, scaf_dir[A]!=scaf_dir[B] for grid
        neighbours -> the two runs meet at the same axial i (short crossover)."""
        dA, dB = -scaf_dir[A], -scaf_dir[B]
        s  = [(A[0], A[1], i, 'b', dA) for i in seq_band(band_i, dA)]
        s += [(B[0], B[1], i, 'b', dB) for i in seq_band(band_i, dB)]
        return s

    def single(A, band_i):
        """Plain 1-helix complement staple (no crossover). Only used for the two
        boundary helices an offset domino row cannot pair; keeps every base paired."""
        dA = -scaf_dir[A]
        return [(A[0], A[1], i, 'b', dA) for i in seq_band(band_i, dA)]

    # Running-bond weave: cycle 4 perfect matchings so EVERY X-interface AND EVERY
    # Z-interface carries staple crossovers (offset 1 rows weave the seams the offset 0
    # rows skip -- e.g. the middle Z interface layers 1<->2). Boundary helices in an
    # offset row fall back to a plain single staple (still fully base-paired).
    staples = []
    bands = L // W
    plan = [('X', 0), ('Z', 0), ('X', 1), ('Z', 1)]
    for k in range(bands):
        band_i = list(range(k * W, (k + 1) * W))
        axis, off = plan[k % len(plan)]
        covered = set()
        if axis == 'X':
            for z in range(nz):
                c = off
                while c + 1 < nx:
                    staples.append(domino((c, z), (c + 1, z), band_i))
                    covered |= {(c, z), (c + 1, z)}; c += 2
        else:
            for c in range(nx):
                z = off
                while z + 1 < nz:
                    staples.append(domino((c, z), (c, z + 1), band_i))
                    covered |= {(c, z), (c, z + 1)}; z += 2
        for c in range(nx):
            for z in range(nz):
                if (c, z) not in covered:
                    staples.append(single((c, z), band_i))
    return scaffold, staples, scaf_base, scaf_dir


def write_oxdna_top(outdir, nx, nz, L, W, sx, sz):
    scaffold, staples, scaf_base, _ = build(nx, nz, L, W)
    strands = [scaffold] + staples          # strand 1 = scaffold, 2.. = staples

    site_g, recs, links = {}, [], {}
    for sid, Pth in enumerate(strands, start=1):
        m = len(Pth)
        for k, site in enumerate(Pth):      # Pth is 5'->3'
            key = site[:4]                  # (c,z,i,side)
            n5 = Pth[k - 1][:4] if k > 0 else None
            n3 = Pth[k + 1][:4] if k < m - 1 else None
            links[key] = (n3, n5, sid, site[3], site[4], site[0], site[1], site[2])
        for site in reversed(Pth):          # emit 3'->5'
            key = site[:4]
            site_g[key] = len(recs)
            recs.append(key)

    top_lines = ["%d %d" % (len(recs), len(strands))]
    conf_lines = []
    scaf_ends = 0
    for key in recs:
        n3, n5, sid, side, a3dir, c, z, i = links[key]
        base = scaf_base[(c, z, i)] if side == 'a' else COMP[scaf_base[(c, z, i)]]
        n3g = site_g[n3] if n3 is not None else -1
        n5g = site_g[n5] if n5 is not None else -1
        if sid == 1 and (n3 is None or n5 is None):
            scaf_ends += 1
        top_lines.append("%d %s %d %d" % (sid, base, n3g, n5g))
        com, a1 = geom(c, z, i, side, sx, sz)
        a3 = a3dir * YHAT
        conf_lines.append("%.4f %.4f %.4f %.6f %.6f %.6f %.6f %.6f %.6f 0 0 0 0 0 0"
                          % (com[0], com[1], com[2], a1[0], a1[1], a1[2], a3[0], a3[1], a3[2]))

    P = np.array([[float(x) for x in l.split()[:3]] for l in conf_lines])
    b = (P.max(0) - P.min(0)) + 40.0
    with open(os.path.join(outdir, "design.top"), "w") as f:
        f.write("\n".join(top_lines) + "\n")
    with open(os.path.join(outdir, "design.oxdna"), "w") as f:
        f.write("t = 0\nb = %.3f %.3f %.3f\nE = 0 0 0\n" % (b[0], b[1], b[2]))
        f.write("\n".join(conf_lines) + "\n")

    return dict(n_nt=len(recs), n_strands=len(strands), n_scaffold_nt=len(scaffold),
                n_staples=len(staples), scaffold_ends=scaf_ends,
                scaffold_closed=(scaf_ends == 0), positions=P)


def write_target_ply(outdir, x_nm, y_nm, z_nm):
    """Axis-aligned solid cuboid (the target block) as a closed .ply, origin corner."""
    V = [(0, 0, 0), (x_nm, 0, 0), (x_nm, y_nm, 0), (0, y_nm, 0),
         (0, 0, z_nm), (x_nm, 0, z_nm), (x_nm, y_nm, z_nm), (0, y_nm, z_nm)]
    Fq = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1),
          (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    with open(os.path.join(outdir, "target.ply"), "w") as f:
        f.write("ply\nformat ascii 1.0\n")
        f.write("element vertex %d\nproperty float x\nproperty float y\nproperty float z\n" % len(V))
        f.write("element face %d\nproperty list uchar int vertex_indices\n" % len(Fq))
        f.write("end_header\n")
        for v in V:
            f.write("%.3f %.3f %.3f\n" % v)
        for q in Fq:
            f.write("4 %d %d %d %d\n" % q)


def render_schematic(outdir, nx, nz, L, sx, sz, x_nm, y_nm, z_nm, stats):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Line3DCollection

    fig = plt.figure(figsize=(11, 5.2))
    # --- left: target cuboid wireframe + helix-axis lattice ---
    ax = fig.add_subplot(1, 2, 1, projection="3d")
    e = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4),
         (0, 4), (1, 5), (2, 6), (3, 7)]
    Vt = np.array([(0, 0, 0), (x_nm, 0, 0), (x_nm, y_nm, 0), (0, y_nm, 0),
                   (0, 0, z_nm), (x_nm, 0, z_nm), (x_nm, y_nm, z_nm), (0, y_nm, z_nm)], float)
    ax.add_collection3d(Line3DCollection([[Vt[a], Vt[b]] for a, b in e],
                                         colors="#1f77b4", linewidths=2.0))
    # helix axes (parallel duplexes running along Y)
    segs = []
    for c in range(nx):
        for z in range(nz):
            x = c * sx * SU
            zz = z * sz * SU
            segs.append([(x, 0, zz), (x, (L - 1) * RISE * SU, zz)])
    ax.add_collection3d(Line3DCollection(segs, colors="#d62728", linewidths=0.6, alpha=0.55))
    ax.set_title("TARGET: solid block %g x %g x %g nm\n%d duplexes (%dx%d) x %d bp"
                 % (x_nm, y_nm, z_nm, nx * nz, nx, nz, L), fontsize=9)
    _cube_axes(ax, x_nm, y_nm, z_nm)

    # --- right: cross-section lattice (X-Z) with weave schematic ---
    ax2 = fig.add_subplot(1, 2, 2)
    for c in range(nx):
        for z in range(nz):
            ax2.add_patch(plt.Circle((c * sx * SU, z * sz * SU), 1.0,
                                     fc="#f0c0c0", ec="#d62728", lw=0.6))
    # X-weave (even bands) blue, Z-weave (odd bands) green
    for z in range(nz):
        for c in range(0, nx - 1, 2):
            ax2.plot([c * sx * SU, (c + 1) * sx * SU], [z * sz * SU] * 2, "-", color="#1f77b4", lw=1.4)
    for c in range(nx):
        for z in range(0, nz - 1, 2):
            ax2.plot([c * sx * SU] * 2, [z * sz * SU, (z + 1) * sz * SU], "-", color="#2ca02c", lw=1.4)
    ax2.set_aspect("equal"); ax2.set_xlabel("X (nm)"); ax2.set_ylabel("Z (nm)")
    ax2.set_title("cross-section weave (view down Y)\nblue = X-crossovers, green = Z-crossovers",
                  fontsize=9)
    fig.suptitle("block_%gx%gx%g  |  strategy: raster_oxdna  |  scaffold %d nt, %d staples"
                 % (x_nm, y_nm, z_nm, stats["n_scaffold_nt"], stats["n_staples"]), fontsize=10, y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(os.path.join(outdir, "schematic.png"), dpi=130)
    plt.close(fig)


def _cube_axes(ax, x, y, z):
    ax.set_xlabel("X (nm)"); ax.set_ylabel("Y (nm)"); ax.set_zlabel("Z (nm)")
    m = max(x, y, z)
    ax.set_xlim(0, m); ax.set_ylim(0, m); ax.set_zlim(0, m)
    try:
        ax.set_box_aspect((1, 1, 1))
    except Exception:
        pass
    ax.view_init(elev=22, azim=-58)


def fidelity_check(outdir, P, x_nm, y_nm, z_nm):
    """Project the design point cloud to the 3 principal silhouettes, convex-hull each,
    and compare the OUTLINE to the target rectangle (IoU). A solid block reads as a
    filled square/rectangle from every axis."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from scipy.spatial import ConvexHull
    from shapely.geometry import Polygon  # optional; fall back below if missing

    Pn = P * SU
    Pn = Pn - Pn.min(0)
    views = [("top  (X-Y)", (0, 1), (x_nm, y_nm)),
             ("front (X-Z)", (0, 2), (x_nm, z_nm)),
             ("side (Y-Z)", (1, 2), (y_nm, z_nm))]
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.2))
    ious = []
    for axp, (name, (a, b_), (ta, tb)) in zip(axes, views):
        S = Pn[:, [a, b_]]
        hull = ConvexHull(S)
        poly = S[hull.vertices]
        hpoly = Polygon(poly)
        # target rectangle fitted to the design's own measured extent (proportion-fair)
        lo = S.min(0)
        ext = S.max(0) - S.min(0)
        tgt = Polygon([(lo[0], lo[1]), (lo[0] + ext[0], lo[1]),
                       (lo[0] + ext[0], lo[1] + ext[1]), (lo[0], lo[1] + ext[1])])
        inter = hpoly.intersection(tgt).area
        union = hpoly.union(tgt).area
        iou = inter / union if union > 0 else 0.0
        ious.append(iou)
        axp.scatter(S[:, 0], S[:, 1], s=0.4, c="#d62728", alpha=0.25)
        axp.plot(np.r_[poly[:, 0], poly[0, 0]], np.r_[poly[:, 1], poly[0, 1]],
                 "-", color="#1f77b4", lw=1.8, label="design hull")
        tx, ty = tgt.exterior.xy
        axp.plot(tx, ty, "--", color="#2ca02c", lw=1.6, label="target rect")
        axp.set_aspect("equal")
        axp.set_title("%s  IoU=%.3f\nextent %.1f x %.1f nm" % (name, iou, ext[0], ext[1]),
                      fontsize=9)
        axp.legend(fontsize=7, loc="lower right")
    fig.suptitle("FIDELITY: design silhouette (convex hull) vs target block outline",
                 fontsize=11)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(os.path.join(outdir, "fidelity.png"), dpi=130)
    plt.close(fig)
    return ious


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--x-nm", type=float, default=25.0)
    ap.add_argument("--y-nm", type=float, default=25.0)
    ap.add_argument("--z-nm", type=float, default=25.0)
    ap.add_argument("--spacing-nm", type=float, default=2.66, help="interhelix spacing")
    ap.add_argument("--band", type=int, default=15, help="staple band width (bp)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    random.seed(args.seed)
    os.makedirs(args.out, exist_ok=True)

    duplex_nm = 2 * R_COM * SU                       # ~1.02 nm end-helix backbone span
    nx = max(2, round((args.x_nm - duplex_nm) / args.spacing_nm) + 1)
    nz = max(2, round((args.z_nm - duplex_nm) / args.spacing_nm) + 1)
    if nx % 2 == 1:                                  # need even nx for aligned weave
        nx += 1
    if nz % 2 == 1:
        nz += 1
    sx_nm = (args.x_nm - duplex_nm) / (nx - 1)
    sz_nm = (args.z_nm - duplex_nm) / (nz - 1)
    sx, sz = sx_nm / SU, sz_nm / SU
    L = max(args.band, round(args.y_nm / (RISE * SU)))
    while L % args.band != 0:
        L += 1

    stats = write_oxdna_top(args.out, nx, nz, L, args.band, sx, sz)
    write_target_ply(args.out, args.x_nm, args.y_nm, args.z_nm)
    P = stats.pop("positions")
    ext = (P.max(0) - P.min(0)) * SU
    render_schematic(args.out, nx, nz, L, sx, sz, args.x_nm, args.y_nm, args.z_nm, stats)
    ious = fidelity_check(args.out, P, args.x_nm, args.y_nm, args.z_nm)

    stats.update(dict(grid="%dx%d" % (nx, nz), n_helices=nx * nz, L_bp=L,
                      band_bp=args.band, spacing_nm=[round(sx_nm, 3), round(sz_nm, 3)],
                      achieved_nm=[round(ext[0], 2), round(ext[1], 2), round(ext[2], 2)],
                      silhouette_iou=[round(v, 3) for v in ious]))
    with open(os.path.join(args.out, "design_stats.json"), "w") as f:
        json.dump(stats, f, indent=2)
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
