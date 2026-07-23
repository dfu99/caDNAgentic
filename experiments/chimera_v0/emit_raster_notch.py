#!/usr/bin/env python3
"""Corner-notched rectangle raster emitter (STRATEGY: raster_oxdna, benchmark/strategies.json).

Emit a SOLID, single-layer flat DNA-origami sheet whose silhouette is a W x H
rectangle with a small right-triangular NOTCH cut from one corner.  Built as N
parallel B-DNA duplexes (helices run along +Y, height H) packed side-by-side along
X (width W) and WOVEN by periodic antiparallel crossovers.  This is the raster_oxdna
"featured (raster with the notch masked out)" case.

The notch is realized as a per-column bottom row index ibot[h]: columns near the
notched corner start higher up (their bottom bp are removed), giving a diagonal
(triangular) missing corner.  The top edge i=Imax is shared by ALL columns.

ROUTING KEY (why the scaffold stays a single serpentine over a non-rectangular mask):
  The proven flat-sheet serpentine (emit_raster_tshape.build_scaffold) can only U-turn
  at the BOTTOM between two columns of EQUAL ibot; TOP U-turns are always valid (top
  edge shared).  So the notch staircase is quantized to 2-column-wide steps: ibot is
  constant within each column PAIR (2k, 2k+1) and only changes between pairs.  With the
  serpentine phase that puts every bottom U-turn INSIDE a pair, all bottom crossovers
  are equal-ibot (valid) and every level change lands on a top crossover (valid).
  -> one open serpentine scaffold, exactly like the rect_* raster designs.

Geometry copied verbatim from emit_raster_tshape.py / emit_raster_sheet.py
(1 su = 0.8518 nm, rise 0.3897628 su/bp, twist 360/10.5 deg/bp, COM radius 0.6 su).

Output <out>/design.oxdna + design.top + target.ply + design_stats.json.
Usage:
  python emit_raster_notch.py --width 40 --height 60 --notch-x 14 --notch-y 18 \
      --band 15 --out <dir>
"""
import argparse, math, os, json, random
import numpy as np

SU = 0.8518                        # nm per oxDNA length unit
RISE = 0.3897628551303122          # su per bp along helix axis (~0.332 nm)
TWIST = math.radians(360.0 / 10.5) # ~34.29 deg/bp, B-DNA 10.5 bp/turn
R_COM = 0.6                        # strand COM radius from helix axis (su)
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
    Bottom U-turns valid only between equal-ibot columns; top U-turns always valid.
    Tries both start phases; picks the one whose every bottom U-turn is equal-ibot."""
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
    raise RuntimeError("no valid serpentine phase for this mask (need 2-col-wide steps)")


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
        # present columns are a CONTIGUOUS run of h (monotone corner notch)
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
    """Closed .ply of the notched solid: union of per-column vertical bars (prisms)."""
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
    ap.add_argument("--width", type=float, default=40.0, help="rectangle width X (nm)")
    ap.add_argument("--height", type=float, default=60.0, help="rectangle height Y (nm)")
    ap.add_argument("--notch-x", type=float, default=14.0, help="notch leg along width (nm)")
    ap.add_argument("--notch-y", type=float, default=18.0, help="notch leg along height (nm)")
    ap.add_argument("--corner", choices=["br", "bl"], default="br",
                    help="which bottom corner to notch (br=right, bl=left)")
    ap.add_argument("--thickness", type=float, default=2.0, help="sheet thickness Z (nm)")
    ap.add_argument("--band", type=int, default=15, help="staple band width (bp)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    random.seed(args.seed)
    os.makedirs(args.out, exist_ok=True)

    # helices along Y; spacing ~2.5 nm along X. N EVEN so column pairs share ibot.
    N = max(6, round(args.width / 2.5) + 1)
    if N % 2:
        N += 1
    spacing_nm = args.width / (N - 1)
    spacing = spacing_nm / SU

    # bp geometry: bottom row i=0 (y=0), top row i=Imax (y=height); band-aligned Imax
    Imax = round(args.height / NM_PER_BP)
    Imax = (Imax // args.band) * args.band                 # divisible by band

    cols_x = [h * spacing for h in range(N)]                # su
    x_nm = [h * spacing_nm for h in range(N)]               # nm

    # --- corner-notch staircase, constant within each column PAIR ---
    x_start = args.width - args.notch_x                     # notch begins here along width
    def cut_bp_at(xnm):
        if args.corner == "bl":
            xnm = args.width - xnm                          # mirror for left corner
        if xnm <= x_start:
            return 0
        frac = (xnm - x_start) / max(args.notch_x, 1e-9)    # 0..1 toward corner
        cut_nm = args.notch_y * frac
        return round(cut_nm / NM_PER_BP)

    ibot = [0] * N
    for k in range(N // 2):                                  # pair (2k, 2k+1)
        xm = 0.5 * (x_nm[2 * k] + x_nm[2 * k + 1])          # pair midpoint x
        c = min(cut_bp_at(xm), Imax - args.band)            # keep >= 1 band tall
        ibot[2 * k] = ibot[2 * k + 1] = c

    stats = write_oxdna_top(args.out, N, Imax, ibot, args.band, spacing)
    write_target_ply(args.out, cols_x, ibot, Imax, spacing, args.thickness)

    P = stats.pop("positions")
    ext = (P.max(0) - P.min(0)) * SU
    notch_cols = sum(1 for v in ibot if v > 0)
    stats.update(dict(N_helices=N, Imax_bp=Imax, band_bp=args.band,
                      spacing_nm=round(spacing_nm, 3),
                      notch_x_nm=args.notch_x, notch_y_nm=args.notch_y,
                      notch_corner=args.corner, notch_cols=notch_cols,
                      max_cut_bp=max(ibot), max_cut_nm=round(max(ibot) * NM_PER_BP, 2),
                      ibot=ibot,
                      achieved_nm=[round(ext[0], 2), round(ext[1], 2), round(ext[2], 2)]))
    with open(os.path.join(args.out, "design_stats.json"), "w") as f:
        json.dump(stats, f, indent=2)
    print(json.dumps({k: v for k, v in stats.items() if k != "ibot"}, indent=2))


if __name__ == "__main__":
    main()
