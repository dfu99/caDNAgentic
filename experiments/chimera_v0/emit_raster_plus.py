#!/usr/bin/env python3
"""Direct duplex-lattice RASTER emitter for a PLUS / CROSS flat sheet.

STRATEGY: raster_oxdna (benchmark/strategies.json) applied to a FEATURED shape --
"raster with the hole/notch masked out". A plus is a square with its 4 corners
removed, so we emit the standard woven single-layer raster (parallel duplexes along
Y, spaced along X, antiparallel crossovers) but MASK each helix to only the rows
inside the plus:

  * CENTRAL helices (middle 1/3 of X)  -> FULL length in Y  = the vertical bar
  * OUTER helices  (left & right 1/3)  -> only the middle 1/3 of Y = horizontal bar
  union = a plus.

Weave (a loose duplex array scores as poor craft -- lesson, strategies.json):
  * SCAFFOLD: one connected strand, fixed-parity serpentine over side 'a' of every
    helix (even +Y, odd -Y), each helix traversing only its active (masked) rows.
    U-turn crossovers weave neighbours at the band ends. 2 of the ~N junctions --
    where an outer helix (mid rows) meets a central helix (full rows) -- carry a
    longer arm-junction backbone bond; that is an initial-condition artefact the
    staged-relaxation batch pulls in (we do NOT run MD here), and it does not affect
    the 2D silhouette.
  * STAPLES: complementary side 'b', broken into a running-bond BRICK pattern of
    2-helix antiparallel crossover staples -> every adjacent helix pair is woven
    periodically along the length (edge/leftover helices get single staples).

Units: 1 oxDNA su = 0.8518 nm; rise 0.3897628551303122 su/bp (~0.332 nm). Strand ids
are contiguous 1..N by construction (no splice -> no fix_strand_ids needed).

Usage:
  python emit_raster_plus.py --across 50 --thickness 2 --band 15 \
      --out experiments/ab_test_fidelity/opus/feat_plus_shape
Outputs design.oxdna, design.top, target.ply, schematic.png, fidelity.png, design_stats.json.
"""
import argparse, math, os, json, random
import numpy as np

SU = 0.8518                       # nm per oxDNA length unit
RISE = 0.3897628551303122         # su per bp along helix axis (~0.332 nm)
TWIST = math.radians(360.0 / 10.5)
R_COM = 0.6
POS_BACK = -0.4
THETA0 = 0.0
COMP = {'A': 'T', 'T': 'A', 'G': 'C', 'C': 'G'}
BASES = ['A', 'C', 'G', 'T']
YHAT = np.array([0.0, 1.0, 0.0])


def geom(h, i, side, spacing):
    axis = np.array([h * spacing, i * RISE, 0.0])
    th = THETA0 + i * TWIST
    rad = np.array([math.cos(th), 0.0, math.sin(th)])
    if side == 'a':
        return axis + R_COM * rad, -rad
    return axis - R_COM * rad, +rad


def dir_scaf(h):
    return +1 if h % 2 == 0 else -1


def build_plus(N, L, W, cen_cols, r_lo, r_hi):
    """Masked plus raster. Return (scaffold, staples, scaf_base, active_set)."""
    def arange(h):
        return (0, L - 1) if h in cen_cols else (r_lo, r_hi)

    active = set()
    for h in range(N):
        lo, hi = arange(h)
        for i in range(lo, hi + 1):
            active.add((h, i))

    # ---- scaffold: fixed-parity serpentine over each helix's active rows ----
    scaffold = []
    for h in range(N):
        d = dir_scaf(h)
        lo, hi = arange(h)
        rng = range(lo, hi + 1) if d == +1 else range(hi, lo - 1, -1)
        for i in rng:
            scaffold.append((h, i, 'a', d))
    scaf_base = {(h, i): random.choice(BASES) for (h, i) in active}

    # ---- staples: running-bond brick of 2-helix antiparallel crossovers ----
    def dstap(h):
        return -dir_scaf(h)

    def seq_band(band_i, d):
        return list(band_i) if d == +1 else list(reversed(band_i))

    staples = []
    bands = L // W
    for k in range(bands):
        b0, b1 = k * W, (k + 1) * W - 1
        central_band = (b0 >= r_lo and b1 <= r_hi)
        band_i = list(range(b0, b1 + 1))
        act = list(range(N)) if central_band else sorted(cen_cols)
        start = 0 if k % 2 == 0 else 1
        pairs, singles = [], []
        if start == 1 and act:
            singles.append(act[0])
        p = start
        while p + 1 < len(act):
            h1, h2 = act[p], act[p + 1]
            if h2 == h1 + 1:
                pairs.append((h1, h2))
            else:
                singles += [h1, h2]
            p += 2
        if p < len(act):
            singles.append(act[p])
        for (h1, h2) in pairs:
            d1, d2 = dstap(h1), dstap(h2)
            s = [(h1, i, 'b', d1) for i in seq_band(band_i, d1)]
            s += [(h2, i, 'b', d2) for i in seq_band(band_i, d2)]
            staples.append(s)
        for h in singles:
            d = dstap(h)
            staples.append([(h, i, 'b', d) for i in seq_band(band_i, d)])
    return scaffold, staples, scaf_base, active


def write_oxdna_top(outdir, N, L, W, spacing, cen_cols, r_lo, r_hi):
    scaffold, staples, scaf_base, active = build_plus(N, L, W, cen_cols, r_lo, r_hi)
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
        for site in reversed(P):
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
    c = (P.max(0) + P.min(0)) / 2.0
    b = (P.max(0) - P.min(0)) + 40.0
    with open(os.path.join(outdir, "design.top"), "w") as f:
        f.write("\n".join(top_lines) + "\n")
    with open(os.path.join(outdir, "design.oxdna"), "w") as f:
        f.write("t = 0\nb = %.3f %.3f %.3f\nE = 0 0 0\n" % (b[0], b[1], b[2]))
        for l in conf_lines:
            v = l.split()
            v[0] = "%.4f" % (float(v[0]) - c[0])
            v[1] = "%.4f" % (float(v[1]) - c[1])
            v[2] = "%.4f" % (float(v[2]) - c[2])
            f.write(" ".join(v) + "\n")

    return dict(n_nt=len(recs), n_strands=len(strands), n_scaffold_nt=len(scaffold),
                n_staples=len(staples), scaffold_ends=scaf_ends,
                scaffold_closed=(scaf_ends == 0), positions=P - c, active=active)


def plus_outline(s):
    """12-vertex plus polygon, arm width s, total extent 3s, CCW."""
    return np.array([
        (s, 0), (2 * s, 0), (2 * s, s), (3 * s, s), (3 * s, 2 * s), (2 * s, 2 * s),
        (2 * s, 3 * s), (s, 3 * s), (s, 2 * s), (0, 2 * s), (0, s), (s, s), (s, 0)])


def write_target_ply(outdir, s, t_nm):
    """Plus prism (extruded plus) as a closed .ply reference (12-gon caps + 12 side quads)."""
    o2 = plus_outline(s)[:-1]  # 12 verts
    z0, z1 = -t_nm / 2, t_nm / 2
    V = [(x, y, z0) for (x, y) in o2] + [(x, y, z1) for (x, y) in o2]
    n = len(o2)
    faces = []
    faces.append(list(range(n)))                    # bottom cap (12-gon)
    faces.append(list(range(2 * n - 1, n - 1, -1)))  # top cap
    for i in range(n):                              # side quads
        j = (i + 1) % n
        faces.append([i, j, j + n, i + n])
    with open(os.path.join(outdir, "target.ply"), "w") as f:
        f.write("ply\nformat ascii 1.0\n")
        f.write("element vertex %d\nproperty float x\nproperty float y\nproperty float z\n" % len(V))
        f.write("element face %d\nproperty list uchar int vertex_indices\n" % len(faces))
        f.write("end_header\n")
        for v in V:
            f.write("%.3f %.3f %.3f\n" % v)
        for fc in faces:
            f.write("%d %s\n" % (len(fc), " ".join(map(str, fc))))


def render_schematic(outdir, s, across, thick):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    o = plus_outline(s)
    fig, ax = plt.subplots(figsize=(4.6, 4.6))
    ax.fill(o[:, 0], o[:, 1], color="#2e86de", alpha=0.30)
    ax.plot(o[:, 0], o[:, 1], color="#1b4f8a", lw=2.4)
    ax.annotate("", xy=(3 * s, -0.10 * s), xytext=(0, -0.10 * s),
                arrowprops=dict(arrowstyle="<->", color="#333"))
    ax.text(1.5 * s, -0.22 * s, "%.0f nm" % across, ha="center", va="top", fontsize=11)
    ax.annotate("", xy=(-0.10 * s, 3 * s), xytext=(-0.10 * s, 0),
                arrowprops=dict(arrowstyle="<->", color="#333"))
    ax.text(-0.20 * s, 1.5 * s, "%.0f nm" % across, ha="right", va="center",
            rotation=90, fontsize=11)
    ax.text(1.5 * s, 1.5 * s, "plus / cross\nflat sheet\n(t ~ %.0f nm)" % thick,
            ha="center", va="center", fontsize=10, color="#1b4f8a", weight="bold")
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("TARGET schematic: plus/cross flat sheet, ~%.0f nm across" % across,
                 fontsize=11, weight="bold")
    fig.tight_layout(); fig.savefig(os.path.join(outdir, "schematic.png"), dpi=150)
    plt.close(fig)


def render_fidelity(outdir, P, s_target, achieved):
    """Top-down (XY) silhouette of the design vs the target plus outline + convex hull.
    A plus is CONCAVE: its convex hull is an octagon, so the hull only bounds the
    envelope. The real fidelity call is the FILLED footprint -> we report the fraction
    of design nucleotides inside the target plus and IoU of the rasterized footprints."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.path import Path
    try:
        from scipy.spatial import ConvexHull
        have_scipy = True
    except Exception:
        have_scipy = False

    XY = P[:, :2].copy()
    # center design footprint onto the target plus (target spans 0..3s in both axes)
    XY[:, 0] += -XY[:, 0].min()
    XY[:, 1] += -XY[:, 1].min()
    # scale target plus so its extent matches the design footprint extent (proportion-fair)
    ext = XY.max(0)
    sx = ext[0] / (3 * s_target); sy = ext[1] / (3 * s_target)
    o = plus_outline(s_target).astype(float)
    o[:, 0] *= sx; o[:, 1] *= sy
    tpath = Path(o)

    inside = tpath.contains_points(XY)
    frac_in = float(inside.mean())

    # footprint IoU on a grid (design points dilated to cells vs target plus area)
    gx = np.linspace(0, ext[0], 160); gy = np.linspace(0, ext[1], 160)
    GX, GY = np.meshgrid(gx, gy)
    tmask = tpath.contains_points(np.c_[GX.ravel(), GY.ravel()]).reshape(GY.shape)
    # design occupancy: nearest-point coverage within one cell of a nucleotide
    cell = max(gx[1] - gx[0], gy[1] - gy[0]) * 1.6
    dmask = np.zeros_like(tmask, dtype=bool)
    ix = np.clip(((XY[:, 0]) / ext[0] * (len(gx) - 1)).astype(int), 0, len(gx) - 1)
    iy = np.clip(((XY[:, 1]) / ext[1] * (len(gy) - 1)).astype(int), 0, len(gy) - 1)
    dmask[iy, ix] = True
    # dilate design mask by ~1 cell so the point cloud reads as a filled footprint
    from scipy.ndimage import binary_dilation
    dmask = binary_dilation(dmask, iterations=2)
    iou = (dmask & tmask).sum() / max((dmask | tmask).sum(), 1)

    fig, axes = plt.subplots(1, 2, figsize=(9.4, 4.8))
    ax = axes[0]
    ax.scatter(XY[:, 0], XY[:, 1], s=2.2, c="#c0392b", alpha=0.5, linewidths=0)
    ax.plot(o[:, 0], o[:, 1], color="#1b4f8a", lw=2.2, label="target plus outline")
    if have_scipy and len(XY) >= 3:
        hull = ConvexHull(XY)
        hp = np.vstack([XY[hull.vertices], XY[hull.vertices][:1]])
        ax.plot(hp[:, 0], hp[:, 1], "--", color="#8e44ad", lw=1.6,
                label="design convex hull (octagon)")
    ax.set_aspect("equal"); ax.legend(fontsize=8, loc="upper right")
    ax.set_title("DESIGN top-down silhouette vs TARGET plus\nfrac nt inside plus = %.3f"
                 % frac_in, fontsize=10, weight="bold")
    ax.set_xticks([]); ax.set_yticks([])

    ax = axes[1]
    ax.imshow((dmask.astype(int) + 2 * tmask.astype(int)), origin="lower",
              extent=[0, ext[0], 0, ext[1]], cmap="viridis", aspect="equal")
    ax.set_title("Filled-footprint overlap\ndesign vs target plus  IoU = %.3f" % iou,
                 fontsize=10, weight="bold")
    ax.set_xticks([]); ax.set_yticks([])
    fig.suptitle("FIDELITY: plus/cross flat sheet  |  achieved bbox %.1f x %.1f x %.1f nm"
                 % (achieved[0], achieved[1], achieved[2]), fontsize=11, weight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(outdir, "fidelity.png"), dpi=150)
    plt.close(fig)
    return frac_in, float(iou)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--across", type=float, default=50.0, help="plus extent X=Y (nm)")
    ap.add_argument("--thickness", type=float, default=2.0)
    ap.add_argument("--band", type=int, default=10, help="staple band width (bp)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    random.seed(args.seed)
    os.makedirs(args.out, exist_ok=True)

    bb_nm = abs(POS_BACK - (-R_COM)) * SU * 2
    N = max(3, round((args.across - bb_nm) / 2.5) + 1)
    spacing_nm = (args.across - bb_nm) / (N - 1)
    spacing = spacing_nm / SU
    # L as a multiple of 3*band so Y splits into three EQUAL thirds (each a whole
    # number of staple bands) -> the horizontal arm is exactly 1/3 of the height,
    # matching the ideal equal-armed plus.
    L0 = max(2, round(args.across / (RISE * SU)))
    third_bands = max(1, round(L0 / (3.0 * args.band)))
    L = 3 * third_bands * args.band

    # plus mask: central 1/3 of helices (X) full length; central 1/3 of rows (Y)
    cen_lo, cen_hi = N // 3, N - 1 - N // 3
    cen_cols = set(range(cen_lo, cen_hi + 1))
    r_lo = third_bands * args.band
    r_hi = 2 * third_bands * args.band - 1

    stats = write_oxdna_top(args.out, N, L, args.band, spacing, cen_cols, r_lo, r_hi)
    P = stats.pop("positions")
    active = stats.pop("active")
    ext = (P.max(0) - P.min(0)) * SU
    achieved = [round(ext[0], 2), round(ext[1], 2), round(ext[2], 2)]

    # target plus arm width s (nm) = across/3
    s_target = args.across / 3.0
    write_target_ply(args.out, s_target, args.thickness)
    render_schematic(args.out, s_target, args.across, args.thickness)
    frac_in, iou = render_fidelity(args.out, P, s_target, achieved)

    stats.update(dict(N_helices=N, L_bp=L, band_bp=args.band,
                      spacing_nm=round(spacing_nm, 3),
                      central_cols=[cen_lo, cen_hi], central_rows=[r_lo, r_hi],
                      n_active_nt=len(active), achieved_nm=achieved,
                      target_nm=[args.across, args.across, args.thickness],
                      silhouette_frac_inside_plus=round(frac_in, 3),
                      silhouette_footprint_iou=round(iou, 3)))
    with open(os.path.join(args.out, "design_stats.json"), "w") as f:
        json.dump(stats, f, indent=2)
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
