#!/usr/bin/env python3
"""L-shape raster emitter (STRATEGY: raster_oxdna, benchmark/strategies.json).

Emit a SOLID, single-layer flat DNA-origami sheet whose silhouette is a capital "L":
a 50 x 50 nm square with the TOP-RIGHT 25 x 25 nm corner cut out.  Built as N parallel
B-DNA duplexes (helices run along +Y) packed side-by-side along X and WOVEN by periodic
antiparallel crossovers.  This is the raster_oxdna "featured (raster with the notch
masked out)" case -- a full 50x50 rectangle with the top-right quadrant MASKED OUT.

Relationship to emit_raster_tshape.py
-------------------------------------
The T emitter shares a common TOP edge (i=Imax) and varies each column's BOTTOM.
An L is the dual: every column shares the common BOTTOM edge (i=0) and varies its TOP
(itop[h]).  Left columns (x in [0,25nm]) run the FULL height Imax -> the vertical arm;
right columns (x in [25,50nm]) stop at ibar (25nm) -> the bottom arm.  The empty
top-right quadrant is the cut-out corner.  Geometry, duplex construction and staple
weave are copied verbatim from the proven flat-sheet emitter (1 su = 0.8518 nm,
rise 0.3897628 su/bp, twist 360/10.5 deg/bp, COM radius 0.6 su).

Routing
-------
* SCAFFOLD: ONE serpentine strand snaking column 0..N-1.  U-turn crossovers sit at a
  SHARED endpoint of each adjacent pair.  The BOTTOM edge (i=0) is shared by ALL
  columns, so the ONE height transition (tall left block -> short right block) is
  forced to cross over at the bottom; equal-height neighbours may U-turn at either end.
  Open strand (2 ends), matching the existing rect_/T_ raster designs.
* STAPLES: complementary 'b' strand, brick/running-bond 2-helix crossover staples per
  band -> every adjacent helix interface present in a band is woven; an unpaired edge
  column in a band gets a single-helix staple.  A loose duplex array scores as poor
  craft (strategy note), so we weave.

Strand IDs are contiguous 1..N by construction (single emitter, no splice), so
scripts/fix_strand_ids.py is a no-op here -- that fix is only needed after a chimera
splice.

Output <out>/design.oxdna + design.top + target.ply + schematic.png + fidelity.png +
design_stats.json.  NO MD is run here (crossover bonds are the standard ~1-spacing
initial condition relaxed in a SEPARATE staged-force batch step).

Usage:
  python emit_raster_lshape.py --width 50 --height 50 --notch 25 --band 15 --out <dir>
"""
import argparse, math, os, json, random
import numpy as np

SU = 0.8518                        # nm per oxDNA length unit
RISE = 0.3897628551303122          # su per bp along helix axis (~0.332 nm)
TWIST = math.radians(360.0 / 10.5) # ~34.29 deg/bp, B-DNA 10.5 bp/turn
R_COM = 0.6                        # strand COM radius from helix axis (su)
POS_BACK = -0.4                    # backbone site offset along a1 (su)
THETA0 = 0.0
COMP = {'A': 'T', 'T': 'A', 'G': 'C', 'C': 'G'}
BASES = ['A', 'C', 'G', 'T']
YHAT = np.array([0.0, 1.0, 0.0])
NM_PER_BP = RISE * SU              # ~0.332 nm rise per bp


def geom(h, i, side, spacing):
    """COM (3,), a1 (3,) for nucleotide (helix h, axial bp i, side a|b)."""
    axis = np.array([h * spacing, i * RISE, 0.0])
    th = THETA0 + i * TWIST
    rad = np.array([math.cos(th), 0.0, math.sin(th)])   # in X-Z plane; Y is helix axis
    if side == 'a':
        return axis + R_COM * rad, -rad
    return axis - R_COM * rad, +rad


def build_scaffold(N, itop):
    """One serpentine over columns 0..N-1. Each column h spans i in [0, itop[h]].
    Returns (path, col_dir) where path is a 5'->3' list of (h,i) and col_dir[h] is
    +1 if traversed ascending (enter bottom, exit top) else -1. The BOTTOM edge (i=0)
    is shared by ALL columns so any bottom U-turn is valid; a TOP U-turn is valid only
    between equal-height neighbours. Tries both start phases; picks one whose every
    U-turn lands on a shared endpoint of the adjacent columns."""
    for start_bottom in (True, False):
        path, col_dir, ok = [], [0] * N, True
        entry_bottom = start_bottom
        for h in range(N):
            it = itop[h]
            if entry_bottom:                   # enter at bottom i=0, exit at top
                run = range(0, it + 1); col_dir[h] = +1; exit_bottom = False
            else:                              # enter at top, exit at bottom i=0
                run = range(it, -1, -1); col_dir[h] = -1; exit_bottom = True
            for i in run:
                path.append((h, i))
            if h == N - 1:
                break
            if exit_bottom:                    # bottom edge shared by ALL columns
                entry_bottom = True
            else:                              # top crossover only valid if same height
                if itop[h + 1] == it:
                    entry_bottom = False
                else:
                    ok = False; break
        if ok:
            return path, col_dir
    raise RuntimeError("no valid serpentine phase for this mask")


def build(N, itop, band):
    """Return (scaffold, col_dir, staples, scaf_base). Strands are 5'->3' lists of
    (h, i, side, a3dir)."""
    path, col_dir = build_scaffold(N, itop)
    scaffold = [(h, i, 'a', col_dir[h]) for (h, i) in path]
    scaf_base = {(h, i): random.choice(BASES)
                 for h in range(N) for i in range(0, itop[h] + 1)}

    def seq_band(band_i, d):
        return list(band_i) if d == +1 else list(reversed(band_i))

    staples = []
    Imax = max(itop)
    n_bands = Imax // band
    for k in range(n_bands):
        lo, hi = k * band, (k + 1) * band
        band_i = list(range(lo, hi))
        present = [h for h in range(N) if itop[h] >= hi - 1]   # column covers this band
        if not present:
            continue
        # present columns are a CONTIGUOUS run of h (left block or full row)
        off = k % 2
        used = set()
        j = off
        while j + 1 < len(present):
            h1, h2 = present[j], present[j + 1]
            d1, d2 = -col_dir[h1], -col_dir[h2]
            s = [(h1, i, 'b', d1) for i in seq_band(band_i, d1)]
            s += [(h2, i, 'b', d2) for i in seq_band(band_i, d2)]
            staples.append(s)
            used.add(h1); used.add(h2)
            j += 2
        for h in present:
            if h not in used:                                  # unpaired edge column
                d = -col_dir[h]
                staples.append([(h, i, 'b', d) for i in seq_band(band_i, d)])
    return scaffold, col_dir, staples, scaf_base


def write_oxdna_top(outdir, N, itop, band, spacing):
    scaffold, col_dir, staples, scaf_base = build(N, itop, band)
    strands = [scaffold] + staples

    site_g, recs, links = {}, [], {}
    for sid, P in enumerate(strands, start=1):
        m = len(P)
        for k, site in enumerate(P):
            h, i, side, a3dir = site
            key = (h, i, side)
            n5 = P[k - 1][:3] if k > 0 else None
            n3 = P[k + 1][:3] if k < m - 1 else None
            links[key] = (n3, n5, sid, side, a3dir, h, i)
        for site in reversed(P):               # emit 3'->5'
            key = site[:3]
            site_g[key] = len(recs)
            recs.append(key)

    top_lines = ["%d %d" % (len(recs), len(strands))]
    conf_lines = []
    scaf_ends = 0
    for g, key in enumerate(recs):
        n3, n5, sid, side, a3dir, h, i = links[key]
        base = scaf_base[(h, i)] if side == 'a' else COMP[scaf_base[(h, i)]]
        n3g = site_g[n3] if n3 is not None else -1
        n5g = site_g[n5] if n5 is not None else -1
        if sid == 1 and (n3 is None or n5 is None):
            scaf_ends += 1
        top_lines.append("%d %s %d %d" % (sid, base, n3g, n5g))
        com, a1 = geom(h, i, side, spacing)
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
                scaffold_closed=(scaf_ends == 0), positions=P,
                col_dir=col_dir, scaffold=scaffold, staples=staples)


def write_target_ply(outdir, cols_x, itop, spacing, t_nm):
    """Closed .ply of the L solid: union of per-column vertical bars (prisms)."""
    verts, faces = [], []

    def box(x0, x1, y0, y1, z0, z1):
        base = len(verts)
        verts.extend([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                      (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
        for q in [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1),
                  (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]:
            faces.append(tuple(base + v for v in q))

    half = spacing / 2.0
    for h in range(len(itop)):
        x = cols_x[h]
        box((x - half) * SU, (x + half) * SU,
            0.0, itop[h] * RISE * SU,
            -t_nm / 2, t_nm / 2)
    with open(os.path.join(outdir, "target.ply"), "w") as f:
        f.write("ply\nformat ascii 1.0\n")
        f.write("element vertex %d\nproperty float x\nproperty float y\nproperty float z\n" % len(verts))
        f.write("element face %d\nproperty list uchar int vertex_indices\n" % len(faces))
        f.write("end_header\n")
        for v in verts:
            f.write("%.3f %.3f %.3f\n" % v)
        for fc in faces:
            f.write("4 %d %d %d %d\n" % fc)


def render_schematic(outdir, cols_x, itop, spacing, A, band, stats, notch_x, notch_y):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 5.2))
    Imax = max(itop)
    half_nm = spacing * SU / 2.0

    # --- left: target L outline + helix-axis lattice colored by arm ---
    # ideal L outline (50x50 with top-right notch)
    W = cols_x[-1] * SU + half_nm
    H = Imax * RISE * SU
    Lx = [0, W, W, notch_x, notch_x, 0, 0]
    Ly = [0, 0, notch_y, notch_y, H, H, 0]
    ax1.plot(Lx, Ly, "-", color="#12335c", lw=2.2, label="target L outline", zorder=5)
    ax1.fill(Lx, Ly, color="#12335c", alpha=0.06, zorder=0)
    for h in range(len(itop)):
        x = cols_x[h] * SU
        y1 = itop[h] * RISE * SU
        col = "#1e8449" if h < A else "#c0392b"
        ax1.plot([x, x], [0, y1], "-", color=col, lw=1.4, alpha=0.85)
    ax1.plot([], [], "-", color="#1e8449", lw=2, label="vertical-arm duplex (full H)")
    ax1.plot([], [], "-", color="#c0392b", lw=2, label="bottom-arm duplex (to notch)")
    ax1.set_aspect("equal"); ax1.set_xlabel("X (nm)"); ax1.set_ylabel("Y (nm)")
    ax1.set_title("TARGET: L sheet %g x %g nm, %g x %g corner cut\n%d duplexes along Y, band %d bp"
                  % (W, H, W - notch_x, H - notch_y, len(itop), band), fontsize=9)
    ax1.legend(fontsize=7, loc="upper right")

    # --- right: serpentine scaffold path + staple weave (the woven lattice) ---
    scaffold = stats["scaffold"]
    xs = [cols_x[h] * SU for (h, i, s, d) in scaffold]
    ys = [i * RISE * SU for (h, i, s, d) in scaffold]
    ax2.plot(xs, ys, "-", color="#2c3e50", lw=0.7, alpha=0.9, label="scaffold serpentine")
    # staple crossovers: draw a short blue segment at each 2-helix staple's shared band
    nx_cross = 0
    for st in stats["staples"]:
        hset = sorted({h for (h, i, s, d) in st})
        if len(hset) == 2:
            imid = int(np.median([i for (h, i, s, d) in st]))
            x0, x1 = cols_x[hset[0]] * SU, cols_x[hset[1]] * SU
            yv = imid * RISE * SU
            ax2.plot([x0, x1], [yv, yv], "-", color="#1f77b4", lw=1.1, alpha=0.8)
            nx_cross += 1
    ax2.plot([], [], "-", color="#1f77b4", lw=1.6, label="staple crossover (weave)")
    ax2.set_aspect("equal"); ax2.set_xlabel("X (nm)"); ax2.set_ylabel("Y (nm)")
    ax2.set_title("ROUTING: 1 scaffold serpentine + %d staples\n%d inter-helix crossover staples (woven)"
                  % (stats["n_staples"], nx_cross), fontsize=9)
    ax2.legend(fontsize=7, loc="upper right")

    fig.suptitle("feat_L_shape  |  strategy: raster_oxdna  |  scaffold %d nt, %d staples, %d nt total"
                 % (stats["n_scaffold_nt"], stats["n_staples"], stats["n_nt"]),
                 fontsize=10, y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(os.path.join(outdir, "schematic.png"), dpi=130)
    plt.close(fig)


def fidelity_check(outdir, P, cols_x, itop, spacing, notch_x, notch_y):
    """CONCAVE-AWARE silhouette fidelity.  The L is non-convex, so its convex hull is
    the FULL bounding square (the notch is a concavity a hull cannot represent).  The
    meaningful check is therefore a FILLED-SILHOUETTE occupancy IoU: rasterize the
    design's XY point cloud (dilated by the interhelix half-pitch) and compare to the
    target L mask fitted to the design's own measured bbox + notch.  We also draw the
    convex hull to make the point explicit (hull = square by construction)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from scipy.spatial import ConvexHull

    S = P[:, [0, 1]] * SU
    S = S - S.min(0)
    W = S[:, 0].max(); H = S[:, 1].max()
    nxg = notch_x  # notch corner in nm (design frame)
    nyg = notch_y

    # occupancy grid
    res = 0.5  # nm/cell
    gx = np.arange(0, W + res, res)
    gy = np.arange(0, H + res, res)
    GX, GY = np.meshgrid(gx, gy)
    occ = np.zeros(GX.shape, bool)
    r = (spacing * SU) / 2.0 + 0.6            # dilation ~ half interhelix pitch
    # mark cells within r of any design point (fast: bin points to grid then dilate)
    ix = np.clip((S[:, 0] / res).astype(int), 0, len(gx) - 1)
    iy = np.clip((S[:, 1] / res).astype(int), 0, len(gy) - 1)
    seed = np.zeros(GX.shape, bool)
    seed[iy, ix] = True
    rad = int(math.ceil(r / res))
    from scipy.ndimage import binary_dilation
    st = np.ones((2 * rad + 1, 2 * rad + 1), bool)
    occ = binary_dilation(seed, structure=st)

    # target L mask: full WxH minus top-right (x>=nxg, y>=nyg)
    tgt = ~((GX >= nxg) & (GY >= nyg))
    tgt &= (GX <= W) & (GY <= H)

    inter = (occ & tgt).sum()
    union = (occ | tgt).sum()
    iou = inter / union if union else 0.0

    # leak = fraction of actual NUCLEOTIDES whose axis lies inside the cut-out quadrant
    # (x>notch_x AND y>notch_y). The true concavity test: a correct L has ~0 nucleotides
    # there. (An occupancy-cell leak would only reflect finite duplex width crossing the
    # ideal notch line, not real design mass -- so we count points, not dilated cells.)
    in_notch = (S[:, 0] > nxg) & (S[:, 1] > nyg)
    leak = in_notch.sum() / max(len(S), 1)

    # convex hull (illustrative: = bounding square for an L)
    hull = ConvexHull(S)
    poly = S[hull.vertices]

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.6))
    ax = axes[0]
    ax.imshow(occ, origin="lower", extent=[0, W, 0, H], cmap="Reds", alpha=0.85)
    ax.set_title("DESIGN filled silhouette (top view, X-Y)\n%d nt projected" % len(S), fontsize=9)
    ax.set_aspect("equal"); ax.set_xlabel("X (nm)"); ax.set_ylabel("Y (nm)")

    ax = axes[1]
    ax.imshow(tgt, origin="lower", extent=[0, W, 0, H], cmap="Greens", alpha=0.6)
    Lx = [0, W, W, nxg, nxg, 0, 0]; Ly = [0, 0, nyg, nyg, H, H, 0]
    ax.plot(Lx, Ly, "-", color="#12335c", lw=2.0)
    ax.set_title("TARGET L mask\nnotch corner (%.1f, %.1f) nm" % (nxg, nyg), fontsize=9)
    ax.set_aspect("equal"); ax.set_xlabel("X (nm)"); ax.set_ylabel("Y (nm)")

    ax = axes[2]
    ax.scatter(S[:, 0], S[:, 1], s=0.4, c="#c0392b", alpha=0.25)
    ax.plot(np.r_[poly[:, 0], poly[0, 0]], np.r_[poly[:, 1], poly[0, 1]],
            "--", color="#7f8c8d", lw=1.4, label="convex hull (=square)")
    ax.plot(Lx, Ly, "-", color="#12335c", lw=2.0, label="target L outline")
    ax.set_title("overlay: occupancy-IoU=%.3f\nnotch leak=%.1f%% (want ~0)" % (iou, 100 * leak), fontsize=9)
    ax.set_aspect("equal"); ax.set_xlabel("X (nm)"); ax.legend(fontsize=7, loc="upper right")

    fig.suptitle("FIDELITY (concave-aware): design filled silhouette vs target L\n"
                 "convex hull of an L is necessarily its bounding square -> occupancy IoU is the real gate",
                 fontsize=10)
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    fig.savefig(os.path.join(outdir, "fidelity.png"), dpi=130)
    plt.close(fig)
    return dict(occupancy_iou=round(float(iou), 4), notch_leak_frac=round(float(leak), 4),
                hull_is_square=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--width", type=float, default=50.0, help="L bounding width X (nm)")
    ap.add_argument("--height", type=float, default=50.0, help="L bounding height Y (nm)")
    ap.add_argument("--notch", type=float, default=25.0, help="square corner cut size (nm)")
    ap.add_argument("--thickness", type=float, default=2.0, help="sheet thickness Z (nm)")
    ap.add_argument("--band", type=int, default=15, help="staple band width (bp)")
    ap.add_argument("--spacing-nm", type=float, default=2.5, help="interhelix spacing (nm)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    random.seed(args.seed)
    os.makedirs(args.out, exist_ok=True)

    # helices along Y; spacing along X (standard ~2.5nm interhelical for a flat sheet)
    spacing_nm = args.spacing_nm
    N = max(5, round(args.width / spacing_nm) + 1)
    spacing = spacing_nm / SU
    cols_x = [h * spacing for h in range(N)]

    # bp geometry: bottom row i=0 (y=0), full height i=Imax (y=height)
    Imax = round(args.height / NM_PER_BP)
    Imax = (Imax // args.band) * args.band                 # divisible by band
    bar_bp = round((args.height - args.notch) / NM_PER_BP) # short columns reach here
    bar_bp = max(args.band, (bar_bp // args.band) * args.band)

    # left (tall) columns cover x in [0, notch]; right (short) columns beyond
    A = max(1, round(args.notch / spacing_nm) + 1)         # # of full-height columns
    A = min(A, N - 1)
    itop = [Imax if h < A else bar_bp for h in range(N)]

    stats = write_oxdna_top(args.out, N, itop, args.band, spacing)
    write_target_ply(args.out, cols_x, itop, spacing, args.thickness)

    P = stats["positions"]
    ext = (P.max(0) - P.min(0)) * SU
    # notch corner in the design frame: x at first short column, y at short-column top
    notch_x = (A - 0.5) * spacing_nm                       # boundary between tall & short
    notch_y = bar_bp * NM_PER_BP
    render_schematic(args.out, cols_x, itop, spacing, A, args.band, stats, notch_x, notch_y)
    fid = fidelity_check(args.out, P, cols_x, itop, spacing, notch_x, notch_y)

    out_stats = dict(n_nt=stats["n_nt"], n_strands=stats["n_strands"],
                     n_scaffold_nt=stats["n_scaffold_nt"], n_staples=stats["n_staples"],
                     scaffold_ends=stats["scaffold_ends"], scaffold_closed=stats["scaffold_closed"],
                     N_helices=N, tall_cols=A, short_cols=N - A,
                     Imax_bp=Imax, bar_bp=bar_bp, band_bp=args.band,
                     spacing_nm=round(spacing_nm, 3),
                     vertical_arm_width_nm=round(A * spacing_nm, 2),
                     bottom_arm_height_nm=round(bar_bp * NM_PER_BP, 2),
                     notch_corner_nm=[round(notch_x, 2), round(notch_y, 2)],
                     achieved_nm=[round(ext[0], 2), round(ext[1], 2), round(ext[2], 2)],
                     fidelity=fid)
    with open(os.path.join(args.out, "design_stats.json"), "w") as f:
        json.dump(out_stats, f, indent=2)
    print(json.dumps(out_stats, indent=2))


if __name__ == "__main__":
    main()
