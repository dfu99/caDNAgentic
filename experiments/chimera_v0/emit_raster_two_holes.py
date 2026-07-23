#!/usr/bin/env python3
"""Direct duplex-lattice RASTER emitter with a masked central ROUND HOLE.

STRATEGY: raster_oxdna (benchmark/strategies.json) -- the "featured" variant:
a SOLID filled single-layer sheet built as N parallel B-DNA duplexes on a square
lattice, WOVEN by periodic antiparallel crossovers, with a circular region masked
out of the middle -> a genus-1 square frame ("square sheet with a round hole").

This is a hole-aware generalization of emit_raster_sheet.py. The only hard part a
plain raster does not solve is keeping the SCAFFOLD a single connected strand that
routes AROUND the hole (a naive "delete the hole nucleotides" would splice a long
bond straight across the void). We route with a bottom-half + top-half serpentine
that meets at a hole-free column, so every backbone bond is between lattice-adjacent
nucleotides:

  * SCAFFOLD (side 'a'): one continuous strand. Pass 1 serpentines the BOTTOM
    segment of every column (i below the hole), left->right; it is arranged to
    arrive at the rightmost (hole-free) column travelling UP, so it steps straight
    into that column's TOP segment; Pass 2 serpentines the TOP segments right->left.
    Column direction d(h) = (-1)^(N-1+h) is chosen so a column's bottom and top
    halves share the SAME orientation (no mid-column a3 kink).
  * STAPLES (side 'b'): complementary strand, brick pattern of 2-helix antiparallel
    crossover staples, running-bond so every helix-helix interface is woven. Each
    staple only covers present (non-hole) lattice sites; near the hole rim a brick
    shortens or drops to a single-helix staple.

Antiparallel duplex: at every present (h,i) the 'b' base is the Watson-Crick
complement of the 'a' base and its a3 is the negative of the 'a' a3.

Crossover backbone bonds are ~1 interhelical spacing at emission -- the standard
initial condition; the separate staged-relaxation batch (max_backbone_force_far
0.1 -> 1.0) pulls them in. We do NOT run MD here.

Units: 1 oxDNA su = 0.8518 nm; rise 0.3897628551303122 su/bp (~0.332 nm).

Usage:
  python experiments/chimera_v0/emit_raster_holed_sheet.py \
      --width 50 --length 50 --hole-diam 20 \
      --out experiments/ab_test_fidelity/opus/feat_rect_center_hole
Outputs design.oxdna, design.top, design_stats.json in --out.
"""
import argparse, math, os, json, random
import numpy as np

SU = 0.8518                        # nm per oxDNA length unit
RISE = 0.3897628551303122          # su per bp along helix axis (~0.332 nm)
NMB = RISE * SU                     # nm per bp (~0.332)
TWIST = math.radians(360.0 / 10.5) # ~34.29 deg/bp, B-DNA 10.5 bp/turn
R_COM = 0.6                        # strand COM radius from helix axis (su)
POS_BACK = -0.4                    # backbone site offset along a1 (su)
THETA0 = 0.0
COMP = {'A': 'T', 'T': 'A', 'G': 'C', 'C': 'G'}
BASES = ['A', 'C', 'G', 'T']
YHAT = np.array([0.0, 1.0, 0.0])


def geom(h, i, side, spacing):
    """COM (3,), a1 (3,) for nucleotide (helix h, axial bp i, side a|b)."""
    axis = np.array([h * spacing, i * RISE, 0.0])
    th = THETA0 + i * TWIST
    rad = np.array([math.cos(th), 0.0, math.sin(th)])   # in X-Z plane; Y is helix axis
    if side == 'a':
        return axis + R_COM * rad, -rad
    return axis - R_COM * rad, +rad


def hole_extent(N, L, spacing_nm, holes, shape="round"):
    """Per-column removed row range for a LIST of holes. Returns dict
    h -> (i_lo, i_hi) of hole rows (inclusive) for columns intersecting a hole.

    holes: list of (cx, cy, r) in nm. The holes are placed so that NO single
    helix-column (fixed x) intersects two of them (separated along the helix/X
    axis by > 2r), so each column removes at most ONE contiguous band -- exactly
    the regime the bottom+top serpentine routing was built for. We ASSERT this;
    a violation would need genuine 3-segment routing (not supported here).

    shape="round": circular holes. shape="square": square windows of half-side r."""
    ext = {}
    for (cx, cy, r) in holes:
        for h in range(N):
            dx = h * spacing_nm - cx
            if abs(dx) >= r:
                continue
            dy = r if shape == "square" else math.sqrt(r * r - dx * dx)
            i_lo = max(0, math.ceil((cy - dy) / NMB))
            i_hi = min(L - 1, math.floor((cy + dy) / NMB))
            if i_lo <= i_hi:
                assert h not in ext, (
                    "column %d intersects two holes -- separate them further "
                    "along the width/X axis (need >2r gap)" % h)
                ext[h] = (i_lo, i_hi)
    return ext


def build(N, L, band, spacing_nm, holes, shape="round"):
    """Return (scaffold, staples, scaf_base, present, hole_ext).

    scaffold/staples are 5'->3' lists of (h, i, side, a3dir).
    holes: list of (cx, cy, r) nm. All holes share cy here (side-by-side along X).
    """
    hole = hole_extent(N, L, spacing_nm, holes, shape)
    cy = holes[0][1]
    ic = int(round(cy / NMB))            # center row index (shared middle seam row)

    def present(h, i):
        if not (0 <= i < L):
            return False
        if h in hole:
            lo, hi = hole[h]
            if lo <= i <= hi:
                return False
        return True

    # bottom segment last row (bT) and top segment first row (tB) per column
    def bT(h):                            # last present row of bottom segment
        return (hole[h][0] - 1) if h in hole else (ic - 1)

    def tB(h):                            # first present row of top segment
        return (hole[h][1] + 1) if h in hole else ic

    # column orientation: bottom & top halves share it (no mid-column kink), and
    # d(N-1) = (-1)^(2N-2) = +1 so the bottom pass arrives at the last (hole-free)
    # column travelling UP -> steps straight into its top segment.
    def d(h):
        return 1 if (N - 1 + h) % 2 == 0 else -1

    scaf_base = {}
    for h in range(N):
        for i in range(L):
            if present(h, i):
                scaf_base[(h, i)] = random.choice(BASES)

    scaffold = []
    # ---- Pass 1: bottom segments, columns 0..N-1 (serpentine) ----
    for h in range(N):
        rows = list(range(0, bT(h) + 1))          # [0 .. bT]
        if d(h) < 0:
            rows = rows[::-1]
        scaffold += [(h, i, 'a', d(h)) for i in rows]
    # ---- Pass 2: top segments, columns N-1..0 (serpentine back) ----
    for h in range(N - 1, -1, -1):
        rows = list(range(tB(h), L))              # [tB .. L-1]
        if d(h) < 0:
            rows = rows[::-1]
        scaffold += [(h, i, 'a', d(h)) for i in rows]

    # ---- staples: running-bond brick of 2-helix antiparallel crossovers ----
    def astap(h):                                  # 'b' a3dir = -(scaffold a3dir)
        return -d(h)

    def run(h, lo, hi):
        rows = [i for i in range(lo, hi + 1) if present(h, i)]
        if astap(h) < 0:
            rows = rows[::-1]
        return [(h, i, 'b', astap(h)) for i in rows]

    staples = []
    bands = L // band
    for k in range(bands):
        lo, hi = k * band, (k + 1) * band - 1
        if k % 2 == 0:
            pairs = [(h, h + 1) for h in range(0, N - 1, 2)]
            singles = [N - 1] if N % 2 == 1 else []
        else:
            pairs = [(h, h + 1) for h in range(1, N - 1, 2)]
            singles = [0] + ([N - 1] if N % 2 == 0 else [])
        for (h1, h2) in pairs:
            s = run(h1, lo, hi) + run(h2, lo, hi)
            if len(s) >= 2:
                staples.append(s)
            elif len(s) == 1:                      # rim leftover -> keep as 1-mer? skip
                pass
        for h in singles:
            s = run(h, lo, hi)
            if len(s) >= 2:
                staples.append(s)
    return scaffold, staples, scaf_base, present, hole


def write_oxdna_top(outdir, scaffold, staples, scaf_base, spacing):
    strands = [scaffold] + staples
    site_g, recs, links = {}, [], {}
    for sid, P in enumerate(strands, start=1):
        m = len(P)
        for k, site in enumerate(P):
            key = site[:3]
            n5 = P[k - 1][:3] if k > 0 else None
            n3 = P[k + 1][:3] if k < m - 1 else None
            h, i, side, a3dir = site
            links[key] = (n3, n5, sid, side, a3dir, h, i)
        for site in reversed(P):                   # emit 3'->5'
            key = site[:3]
            site_g[key] = len(recs)
            recs.append(key)

    N_nt = len(recs)
    top_lines = ["%d %d" % (N_nt, len(strands))]
    conf_lines = []
    scaf_ends = 0
    for key in recs:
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
    return dict(n_nt=N_nt, n_strands=len(strands), n_scaffold_nt=len(scaffold),
                n_staples=len(staples), scaffold_ends=scaf_ends,
                scaffold_closed=(scaf_ends == 0), positions=P)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--width", type=float, default=50.0, help="target width X (nm)")
    ap.add_argument("--length", type=float, default=50.0, help="target length Y (nm)")
    ap.add_argument("--thickness", type=float, default=2.0, help="target thickness Z (nm)")
    ap.add_argument("--hole-diam", type=float, default=16.0, help="hole size (nm): diameter (round) or full side (square), same for both holes")
    ap.add_argument("--hole-shape", choices=["round", "square"], default="round",
                    help="round=circular hole; square=square window opening (frame)")
    ap.add_argument("--hole1-cx", type=float, default=None, help="hole 1 center along width/X (nm); default width/4")
    ap.add_argument("--hole2-cx", type=float, default=None, help="hole 2 center along width/X (nm); default 3*width/4")
    ap.add_argument("--band", type=int, default=15, help="staple band width (bp)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    random.seed(args.seed)
    os.makedirs(args.out, exist_ok=True)

    bb_nm = abs(POS_BACK - (-R_COM)) * SU * 2
    # bp per helix, snapped to the NEAREST multiple of band (down allowed) so the
    # length is not forced to overshoot the target.
    L = max(args.band, int(round(args.length / NMB / args.band)) * args.band)
    N = max(2, round((args.width - bb_nm) / 2.5) + 1)         # ~2.5 nm interhelical
    spacing_nm = (args.width - bb_nm) / (N - 1)
    spacing = spacing_nm / SU
    cy, r = args.length / 2.0, args.hole_diam / 2.0
    cx1 = args.hole1_cx if args.hole1_cx is not None else args.width / 4.0
    cx2 = args.hole2_cx if args.hole2_cx is not None else 3.0 * args.width / 4.0
    holes = [(cx1, cy, r), (cx2, cy, r)]                       # side-by-side along X

    scaffold, staples, scaf_base, present, hole = build(
        N, L, args.band, spacing_nm, holes, args.hole_shape)
    stats = write_oxdna_top(args.out, scaffold, staples, scaf_base, spacing)

    P = stats.pop("positions")
    ext = (P.max(0) - P.min(0)) * SU
    n_full = 2 * N * L
    stats.update(dict(N_helices=N, L_bp=L, band_bp=args.band,
                      spacing_nm=round(spacing_nm, 3),
                      hole_diam_nm=args.hole_diam, n_holes=2,
                      hole_shape=args.hole_shape,
                      hole_centers_nm=[[round(cx1, 2), round(cy, 2)],
                                       [round(cx2, 2), round(cy, 2)]],
                      hole_cols=sorted(hole.keys()),
                      removed_nt=n_full - stats["n_nt"],
                      achieved_nm=[round(ext[0], 2), round(ext[1], 2), round(ext[2], 2)]))
    with open(os.path.join(args.out, "design_stats.json"), "w") as f:
        json.dump(stats, f, indent=2)
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
