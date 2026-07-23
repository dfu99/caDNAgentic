#!/usr/bin/env python3
"""T-shape raster emitter (STRATEGY: raster_oxdna, benchmark/strategies.json).

Emit a SOLID, single-layer flat DNA-origami sheet whose silhouette is a capital
"T", built as N parallel B-DNA duplexes (helices run along +Y) packed side-by-side
along X and WOVEN by periodic antiparallel crossovers.  This is the raster_oxdna
"featured (raster with the notch masked out)" case: a full 50x50 rectangle with the
two shoulder rectangles (left+right, below the top bar) MASKED OUT -> a T.

Geometry is copied verbatim from the proven flat-sheet emitter emit_raster_sheet.py
(1 su = 0.8518 nm, rise 0.3897628 su/bp, twist 360/10.5 deg/bp, COM radius 0.6 su),
so every helix is a valid antiparallel duplex and staples are WC-complementary.

Mask (a "comb" hanging from a common top row i=Imax):
  * STEM columns (central band, width ~stem_nm): full height, i in [0, Imax].
  * OUTER columns (left+right of the stem): only the top BAR, i in [Imax-bar_bp, Imax].
All columns share the top edge, so the T bar is continuous and every column reaches
i=Imax.

Routing:
  * SCAFFOLD: ONE serpentine strand snaking column 0..N-1.  U-turn crossovers sit at
    a SHARED endpoint of each adjacent pair; wherever the column length changes
    (outer<->stem) the crossover is forced to the common TOP edge (always shared).
    Open strand (2 ends), matching the existing rect_* raster designs.
  * STAPLES: complementary 'b' strand, brick/running-bond 2-helix crossover staples
    per band -> every adjacent helix interface that exists in a band is woven; edge/
    unpaired columns get single-helix staples.

Output <out>/design.oxdna + design.top + target.ply + design_stats.json.
Usage:
  python emit_raster_tshape.py --width 50 --height 50 --bar-nm 12 --stem-nm 17 \
      --band 15 --out <dir>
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


def build_scaffold(N, ibot, Imax):
    """One serpentine over columns 0..N-1. Each column h spans i in [ibot[h], Imax].
    Returns (path, col_dir) where path is a 5'->3' list of (h,i) and col_dir[h] is
    +1 if that column was traversed ascending (i increasing) else -1.
    Tries both start phases; picks the one whose every U-turn lands on a shared
    endpoint of the adjacent columns."""
    for start_top in (True, False):
        path, col_dir, ok = [], [0] * N, True
        entry_top = start_top
        for h in range(N):
            ib = ibot[h]
            if entry_top:                      # enter at top, exit at bottom
                run = range(Imax, ib - 1, -1); col_dir[h] = -1; exit_top = False
            else:                              # enter at bottom, exit at top
                run = range(ib, Imax + 1); col_dir[h] = +1; exit_top = True
            for i in run:
                path.append((h, i))
            if h == N - 1:
                break
            if exit_top:                       # top edge is shared by ALL columns
                entry_top = True
            else:                              # bottom crossover only valid if same depth
                if ibot[h + 1] == ib:
                    entry_top = False
                else:
                    ok = False; break
        if ok:
            return path, col_dir
    raise RuntimeError("no valid serpentine phase for this mask")


def build(N, Imax, ibot, band):
    """Return (scaffold, col_dir, staples, scaf_base). Strands are 5'->3' lists of
    (h, i, side, a3dir)."""
    path, col_dir = build_scaffold(N, ibot, Imax)
    scaffold = [(h, i, 'a', col_dir[h]) for (h, i) in path]
    scaf_base = {(h, i): random.choice(BASES)
                 for h in range(N) for i in range(ibot[h], Imax + 1)}

    # ---- staples: running-bond 2-helix crossover staples on side 'b' ----
    def seq_band(band_i, d):
        return list(band_i) if d == +1 else list(reversed(band_i))

    staples = []
    n_bands = Imax // band
    for k in range(n_bands):
        lo, hi = k * band, (k + 1) * band
        band_i = list(range(lo, hi))
        present = [h for h in range(N) if ibot[h] <= lo]   # column covers this band
        if not present:
            continue
        # present columns are always a CONTIGUOUS run of h (stem block or full row)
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
            if h not in used:                              # unpaired edge column
                d = -col_dir[h]
                staples.append([(h, i, 'b', d) for i in seq_band(band_i, d)])
    return scaffold, col_dir, staples, scaf_base


def write_oxdna_top(outdir, N, Imax, ibot, band, spacing):
    scaffold, col_dir, staples, scaf_base = build(N, Imax, ibot, band)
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
                scaffold_closed=(scaf_ends == 0), positions=P)


def write_target_ply(outdir, cols_x, ibot, Imax, spacing, t_nm):
    """Closed .ply of the T solid: union of per-column vertical bars (prisms)."""
    verts, faces = [], []

    def box(x0, x1, y0, y1, z0, z1):
        base = len(verts)
        verts.extend([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                      (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
        for q in [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1),
                  (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]:
            faces.append(tuple(base + v for v in q))

    half = spacing / 2.0
    for h in range(len(ibot)):
        x = cols_x[h]
        box((x - half) * SU, (x + half) * SU,
            ibot[h] * RISE * SU, Imax * RISE * SU,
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--width", type=float, default=50.0, help="T bar width X (nm)")
    ap.add_argument("--height", type=float, default=50.0, help="T total height Y (nm)")
    ap.add_argument("--bar-nm", type=float, default=12.0, help="top bar height (nm)")
    ap.add_argument("--stem-nm", type=float, default=17.0, help="stem width (nm)")
    ap.add_argument("--thickness", type=float, default=2.0, help="sheet thickness Z (nm)")
    ap.add_argument("--band", type=int, default=15, help="staple band width (bp)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    random.seed(args.seed)
    os.makedirs(args.out, exist_ok=True)

    # helices along Y; spacing ~2.5 nm along X (standard interhelical for a flat sheet)
    N = max(5, round(args.width / 2.5) + 1)
    spacing_nm = args.width / (N - 1)
    spacing = spacing_nm / SU

    # bp geometry: bottom row i=0 (y=0), top row i=Imax (y=height); bar = top band
    Imax = round(args.height / NM_PER_BP)
    Imax = (Imax // args.band) * args.band                 # divisible by band
    bar_bp = round(args.bar_nm / NM_PER_BP)
    bar_bp = max(args.band, (bar_bp // args.band) * args.band)
    ibar = Imax - bar_bp

    # choose stem columns: central, symmetric, EVEN count (clean U-turn parity)
    S = max(2, round(args.stem_nm / spacing_nm))
    if S % 2:
        S += 1
    if (N - S) % 2:                                        # keep symmetric outer blocks
        N += 1
        spacing_nm = args.width / (N - 1)
        spacing = spacing_nm / SU
    S = min(S, N - 2)
    if S % 2:
        S -= 1
    A = (N - S) // 2                                       # outer columns per side
    ibot = [0 if (A <= h < A + S) else ibar for h in range(N)]
    cols_x = [h * spacing for h in range(N)]

    stats = write_oxdna_top(args.out, N, Imax, ibot, args.band, spacing)
    write_target_ply(args.out, cols_x, ibot, Imax, spacing, args.thickness)

    P = stats.pop("positions")
    ext = (P.max(0) - P.min(0)) * SU
    stem_w_nm = (S - 1) * spacing_nm + spacing_nm          # stem span incl. helix width
    stats.update(dict(N_helices=N, stem_cols=S, outer_cols_per_side=A,
                      Imax_bp=Imax, bar_bp=bar_bp, band_bp=args.band,
                      spacing_nm=round(spacing_nm, 3),
                      stem_width_nm=round(stem_w_nm, 2),
                      bar_height_nm=round(bar_bp * NM_PER_BP, 2),
                      achieved_nm=[round(ext[0], 2), round(ext[1], 2), round(ext[2], 2)]))
    with open(os.path.join(args.out, "design_stats.json"), "w") as f:
        json.dump(stats, f, indent=2)
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
