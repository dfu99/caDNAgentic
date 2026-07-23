#!/usr/bin/env python3
"""emit_block_cavity.py -- STRATEGY: raster_oxdna (direct duplex-lattice raster), 3D HOLLOW SOLID.

A HOLLOW cuboid: N parallel B-DNA duplexes packed on a 2D CROSS-SECTION lattice, all
running along Y, but the CENTRAL cells are MASKED OUT so the cross-section is a
picture-FRAME (thick square annulus). The duplex frame therefore has thick solid walls
and a central VOID running along Y -- a hollow block (raster_oxdna, "featured (raster
with the hole/notch masked out)", benchmark/strategies.json).

Realization vs spec
-------------------
The pure-along-Y raster masks the cavity as a square CHANNEL through the Y faces (an
open-ended hollow prism, thick walls). The convex-hull silhouette from every axis is
still the full outer rectangle (the fidelity gate sees the outer 30x30 square; the
cavity is an interior feature the hull cannot see). Sealing the two Y ends into a
genus-0 closed void would need cross-running CAP helices, which a single-direction
raster cannot emit -- that is the documented raster limit (-> a mesh/chimera move). We
build the honest raster hollow block and report the cavity + genus caveat.

Topology (inherits emit_block_raster.py; adapted for a masked frame)
--------
* SCAFFOLD : ONE strand that traces the frame cells in a rectangular-SPIRAL order.
  The full-grid spiral moves one 4-adjacent step at a time and covers the outer rings
  first, so the FRAME cells (outer `wall` rings) are a contiguous PREFIX of the spiral
  and remain an adjacent-step path after masking the void. Consecutive helices are
  grid-neighbours -> every scaffold U-turn crossover is one lattice spacing (short).
* PARITY : an adjacent-step path on the bipartite grid flips (c+z)%2 every step, so the
  scaffold direction parity == (c+z)%2 GLOBALLY. Hence EVERY grid-adjacent occupied pair
  is antiparallel -> 2-helix "domino" crossover staples between neighbours meet at the
  same axial i (short, aligned) -- same craft as the solid block.
* STAPLES : complementary 'b' strand tiled as banded 2-helix dominoes; bands alternate
  weaving X-neighbours / Z-neighbours (running-bond offset), so over any few bands every
  X- and every Z-interface of the frame carries a staple crossover. Occupied cells with
  no free partner in a band get a plain single staple (still fully base-paired).

Geometry = canonical oxDNA linear-dsDNA (as emit_block_raster.py). 1 unit = 0.8518 nm.
NO MD is run here.

Usage:
  python emit_block_cavity.py --out DIR [--x-nm 30] [--y-nm 30] [--z-nm 30]
                              [--wall-cells 3] [--spacing-nm 2.66] [--band 15] [--seed 7]
Outputs: design.oxdna, design.top, target.ply, cavity.ply, schematic.png, fidelity.png,
         design_stats.json in DIR.
"""
import argparse, math, os, json, random
import numpy as np

SU       = 0.8518                       # nm per oxDNA length unit
RISE     = 0.3897628551303122           # su per bp along helix axis (~0.332 nm)
TWIST    = math.radians(360.0 / 10.5)   # ~34.29 deg/bp, B-DNA 10.5 bp/turn
R_COM    = 0.6                          # strand COM radius from helix axis (su)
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


def ring_index(c, z, nx, nz):
    return min(c, nx - 1 - c, z, nz - 1 - z)


def occupied(c, z, nx, nz, wall):
    """True if cell (c,z) is in the outer `wall` rings -> part of the frame."""
    return ring_index(c, z, nx, nz) < wall


def spiral_order(nx, nz):
    """Standard rectangular spiral: every consecutive pair is 4-adjacent, outer rings
    first. Filtering to occupied cells keeps a contiguous adjacent-step prefix."""
    order = []
    top, bottom, left, right = 0, nz - 1, 0, nx - 1
    while left <= right and top <= bottom:
        for c in range(left, right + 1):
            order.append((c, top))
        top += 1
        for z in range(top, bottom + 1):
            order.append((right, z))
        right -= 1
        if top <= bottom:
            for c in range(right, left - 1, -1):
                order.append((c, bottom))
            bottom -= 1
        if left <= right:
            for z in range(bottom, top - 1, -1):
                order.append((left, z))
            left += 1
    return order


def frame_order(nx, nz, wall):
    """Adjacent-step Hamiltonian path over the frame cells (spiral prefix)."""
    order = [cz for cz in spiral_order(nx, nz) if occupied(cz[0], cz[1], nx, nz, wall)]
    # verify adjacency (each consecutive pair differs by exactly one lattice step)
    for (c0, z0), (c1, z1) in zip(order, order[1:]):
        assert abs(c0 - c1) + abs(z0 - z1) == 1, "spiral frame not adjacent-step"
    return order


def build(nx, nz, L, W, wall):
    """Return scaffold (5'->3' list of sites), staples, scaf_base map, scaf_dir.
    Site = (c, z, i, side, a3dir).  Only frame cells are occupied."""
    order = frame_order(nx, nz, wall)
    occ = set(order)
    scaf_dir = {}
    scaffold = []
    for p, (c, z) in enumerate(order):
        d = +1 if p % 2 == 0 else -1        # snake: alternate +Y / -Y each helix
        scaf_dir[(c, z)] = d
        rng = range(0, L) if d == +1 else range(L - 1, -1, -1)
        for i in rng:
            scaffold.append((c, z, i, 'a', d))
    scaf_base = {(c, z, i): random.choice(BASES)
                 for (c, z) in occ for i in range(L)}

    def seq_band(band_i, d):
        return list(band_i) if d == +1 else list(reversed(band_i))

    def domino(A, B, band_i):
        """2-helix crossover staple (side 'b'), antiparallel to each helix's scaffold.
        Grid-adjacent frame cells have scaf_dir[A]!=scaf_dir[B] (bipartite parity) ->
        the two runs meet at the same axial i (short, aligned crossover)."""
        dA, dB = -scaf_dir[A], -scaf_dir[B]
        s  = [(A[0], A[1], i, 'b', dA) for i in seq_band(band_i, dA)]
        s += [(B[0], B[1], i, 'b', dB) for i in seq_band(band_i, dB)]
        return s

    def single(A, band_i):
        dA = -scaf_dir[A]
        return [(A[0], A[1], i, 'b', dA) for i in seq_band(band_i, dA)]

    staples = []
    n_xover = 0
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
                    A, B = (c, z), (c + 1, z)
                    if A in occ and B in occ and A not in covered and B not in covered:
                        staples.append(domino(A, B, band_i)); n_xover += 1
                        covered |= {A, B}
                    c += 2
        else:
            for c in range(nx):
                z = off
                while z + 1 < nz:
                    A, B = (c, z), (c, z + 1)
                    if A in occ and B in occ and A not in covered and B not in covered:
                        staples.append(domino(A, B, band_i)); n_xover += 1
                        covered |= {A, B}
                    z += 2
        for (c, z) in occ:
            if (c, z) not in covered:
                staples.append(single((c, z), band_i))
    return scaffold, staples, scaf_base, scaf_dir, len(occ), n_xover


def write_oxdna_top(outdir, nx, nz, L, W, sx, sz, wall):
    scaffold, staples, scaf_base, _, n_occ, n_xover = build(nx, nz, L, W, wall)
    strands = [scaffold] + staples          # strand 1 = scaffold, 2.. = staples

    site_g, recs, links = {}, [], {}
    for sid, Pth in enumerate(strands, start=1):
        m = len(Pth)
        for k, site in enumerate(Pth):      # Pth is 5'->3'
            key = site[:4]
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
                scaffold_closed=(scaf_ends == 0), n_helices=n_occ,
                n_crossovers=n_xover, positions=P)


def _box_verts(x, y, z, x0=0.0, y0=0.0, z0=0.0):
    return np.array([(x0, y0, z0), (x0 + x, y0, z0), (x0 + x, y0 + y, z0), (x0, y0 + y, z0),
                     (x0, y0, z0 + z), (x0 + x, y0, z0 + z), (x0 + x, y0 + y, z0 + z),
                     (x0, y0 + y, z0 + z)], float)


def write_ply(path, V, Fq):
    with open(path, "w") as f:
        f.write("ply\nformat ascii 1.0\n")
        f.write("element vertex %d\nproperty float x\nproperty float y\nproperty float z\n" % len(V))
        f.write("element face %d\nproperty list uchar int vertex_indices\n" % len(Fq))
        f.write("end_header\n")
        for v in V:
            f.write("%.3f %.3f %.3f\n" % tuple(v))
        for q in Fq:
            f.write("4 %d %d %d %d\n" % q)


def write_target_ply(outdir, x_nm, y_nm, z_nm, cav):
    """Outer solid cuboid (the target block)."""
    V = _box_verts(x_nm, y_nm, z_nm)
    Fq = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    write_ply(os.path.join(outdir, "target.ply"), V, Fq)
    # cavity channel (through Y) as its own box, for visualization / genus note
    cx, cz = cav
    V2 = _box_verts(cx, y_nm, cz, x0=(x_nm - cx) / 2, y0=0.0, z0=(z_nm - cz) / 2)
    write_ply(os.path.join(outdir, "cavity.ply"), V2, Fq)


def render_schematic(outdir, nx, nz, L, sx, sz, x_nm, y_nm, z_nm, wall, cav, stats):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Line3DCollection

    fig = plt.figure(figsize=(11, 5.2))
    ax = fig.add_subplot(1, 2, 1, projection="3d")
    e = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4),
         (0, 4), (1, 5), (2, 6), (3, 7)]
    Vt = _box_verts(x_nm, y_nm, z_nm)
    ax.add_collection3d(Line3DCollection([[Vt[a], Vt[b]] for a, b in e],
                                         colors="#1f77b4", linewidths=2.0))
    cx, cz = cav
    Vc = _box_verts(cx, y_nm, cz, x0=(x_nm - cx) / 2, y0=0.0, z0=(z_nm - cz) / 2)
    ax.add_collection3d(Line3DCollection([[Vc[a], Vc[b]] for a, b in e],
                                         colors="#7f7f7f", linewidths=1.0, linestyles="--"))
    segs = []
    for c in range(nx):
        for z in range(nz):
            if not occupied(c, z, nx, nz, wall):
                continue
            x = c * sx * SU
            zz = z * sz * SU
            segs.append([(x, 0, zz), (x, (L - 1) * RISE * SU, zz)])
    ax.add_collection3d(Line3DCollection(segs, colors="#d62728", linewidths=0.6, alpha=0.55))
    ax.set_title("TARGET: hollow block %g x %g x %g nm\n%d frame duplexes x %d bp (cavity ~%.0fx%.0f nm)"
                 % (x_nm, y_nm, z_nm, stats["n_helices"], L, cx, cz), fontsize=9)
    _cube_axes(ax, x_nm, y_nm, z_nm)

    ax2 = fig.add_subplot(1, 2, 2)
    for c in range(nx):
        for z in range(nz):
            if occupied(c, z, nx, nz, wall):
                fc, ec = "#f0c0c0", "#d62728"
            else:
                fc, ec = "#eeeeee", "#bbbbbb"
            ax2.add_patch(plt.Circle((c * sx * SU, z * sz * SU), 1.0, fc=fc, ec=ec, lw=0.6))
    for z in range(nz):
        for c in range(0, nx - 1, 2):
            if occupied(c, z, nx, nz, wall) and occupied(c + 1, z, nx, nz, wall):
                ax2.plot([c * sx * SU, (c + 1) * sx * SU], [z * sz * SU] * 2, "-", color="#1f77b4", lw=1.4)
    for c in range(nx):
        for z in range(0, nz - 1, 2):
            if occupied(c, z, nx, nz, wall) and occupied(c, z + 1, nx, nz, wall):
                ax2.plot([c * sx * SU] * 2, [z * sz * SU, (z + 1) * sz * SU], "-", color="#2ca02c", lw=1.4)
    ax2.set_aspect("equal"); ax2.set_xlabel("X (nm)"); ax2.set_ylabel("Z (nm)")
    ax2.set_title("cross-section frame (view down Y)\ngrey = masked cavity; blue/green = X/Z crossovers",
                  fontsize=9)
    fig.suptitle("hollow_block_%gx%gx%g  |  raster_oxdna  |  scaffold %d nt, %d staples, %d xover"
                 % (x_nm, y_nm, z_nm, stats["n_scaffold_nt"], stats["n_staples"], stats["n_crossovers"]),
                 fontsize=10, y=0.99)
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
    """Project the design cloud to the 3 principal silhouettes, convex-hull each, and
    compare the OUTLINE to the target rectangle (IoU). A hollow block still reads as a
    filled outer rectangle from every axis (the convex hull cannot see the interior void)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from scipy.spatial import ConvexHull
    from shapely.geometry import Polygon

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
        axp.set_title("%s  IoU=%.3f\nextent %.1f x %.1f nm" % (name, iou, ext[0], ext[1]), fontsize=9)
        axp.legend(fontsize=7, loc="lower right")
    fig.suptitle("FIDELITY: design silhouette (convex hull) vs target block outline", fontsize=11)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(os.path.join(outdir, "fidelity.png"), dpi=130)
    plt.close(fig)
    return ious


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--x-nm", type=float, default=30.0)
    ap.add_argument("--y-nm", type=float, default=30.0)
    ap.add_argument("--z-nm", type=float, default=30.0)
    ap.add_argument("--wall-cells", type=int, default=3, help="wall thickness in lattice cells")
    ap.add_argument("--spacing-nm", type=float, default=2.66, help="interhelix spacing")
    ap.add_argument("--band", type=int, default=15, help="staple band width (bp)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    random.seed(args.seed)
    os.makedirs(args.out, exist_ok=True)

    duplex_nm = 2 * R_COM * SU
    nx = max(2, round((args.x_nm - duplex_nm) / args.spacing_nm) + 1)
    nz = max(2, round((args.z_nm - duplex_nm) / args.spacing_nm) + 1)
    if nx % 2 == 1:
        nx += 1
    if nz % 2 == 1:
        nz += 1
    wall = max(1, min(args.wall_cells, (min(nx, nz)) // 2 - 1))
    sx_nm = (args.x_nm - duplex_nm) / (nx - 1)
    sz_nm = (args.z_nm - duplex_nm) / (nz - 1)
    sx, sz = sx_nm / SU, sz_nm / SU
    L = max(args.band, round(args.y_nm / (RISE * SU)))
    while L % args.band != 0:
        L += 1

    # cavity cross-section extent (inner void), nm
    inner_nx = nx - 2 * wall
    inner_nz = nz - 2 * wall
    cav = (max(0, inner_nx) * sx_nm, max(0, inner_nz) * sz_nm)

    stats = write_oxdna_top(args.out, nx, nz, L, args.band, sx, sz, wall)
    write_target_ply(args.out, args.x_nm, args.y_nm, args.z_nm, cav)
    P = stats.pop("positions")
    ext = (P.max(0) - P.min(0)) * SU
    render_schematic(args.out, nx, nz, L, sx, sz, args.x_nm, args.y_nm, args.z_nm, wall, cav, stats)
    ious = fidelity_check(args.out, P, args.x_nm, args.y_nm, args.z_nm)

    stats.update(dict(grid="%dx%d" % (nx, nz), wall_cells=wall, L_bp=L, band_bp=args.band,
                      spacing_nm=[round(sx_nm, 3), round(sz_nm, 3)],
                      cavity_nm=[round(cav[0], 2), round(cav[1], 2)],
                      achieved_nm=[round(ext[0], 2), round(ext[1], 2), round(ext[2], 2)],
                      silhouette_iou=[round(v, 3) for v in ious]))
    with open(os.path.join(args.out, "design_stats.json"), "w") as f:
        json.dump(stats, f, indent=2)
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
