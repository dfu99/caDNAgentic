#!/usr/bin/env python3
"""emit_rect_hole_raster.py -- STRATEGY: raster_oxdna, FEATURED variant (genus-1 slab).

A 50 x 50 x 2 nm single-layer flat DNA-origami sheet with a ROUND HOLE in the middle.
This is the raster_oxdna primitive (parallel duplexes + antiparallel crossovers ->
SOLID filled sheet) with the hole/feature MASKED OUT (benchmark/strategies.json:
"featured (raster with the hole/notch masked out)").

Geometry (matches the PROVEN emit_rect_raster.py used for rect_50x50, IoU 1.0):
  helix axis along +X; M helices stacked along +Y at spacing dy (~2.04 nm); thin in Z.
  radial u(theta) in the Y-Z plane; the two strands STRADDLE the axis --
    COM_scaffold = rb - 0.6*u   (a1 = +u)
    COM_staple   = rb + 0.6*u   (a1 = -u)   -> backbones ~1.7 nm apart, a real B-duplex.
  RISE 0.3897628 u/bp along a3, twist 2*pi/10.34 rad/bp.  1 oxDNA unit = 0.8518 nm.

Topology
--------
* A central disk of radius r_hole is MASKED: at every (helix j, column c) lattice site
  whose AXIS point rb falls inside the disk, BOTH the scaffold nt and its complementary
  staple nt are omitted. The mask is round -> the silhouette shows a genuine round hole.
* SCAFFOLD: one serpentine strand snaking column-by-column through every helix (even
  helix +X, odd helix -X) with U-turn crossovers at the OUTER edges (col 0 / L-1, always
  outside the central hole -> every adjacent helix pair is scaffold-woven at the rim).
  Where a helix crosses the hole its scaffold is NICKED (a strand cannot pass through
  absent nucleotides) -> the scaffold routes AROUND the hole as a few contiguous strands
  (arms chained through the rim), not one strand. Piece count is reported.
* STAPLES: the complementary strand, tiled into antiparallel DOUBLE-CROSSOVER "brick"
  staples that each pair a contiguous block on helix j AND the matching block on helix
  j+1, crossing between them -> the inter-helix WEAVE. Blocks straddling the hole are
  split into contiguous runs; comp nts with no cross-partner get single-helix staples so
  every remaining base is paired. Pairs are (0,1),(2,3),...; odd interfaces are woven by
  the scaffold rim crossovers (same craft level as the proven emit_rect_raster).

Output: <out>/design.oxdna + <out>/design.top  (index order scaffold(s) then staples;
strand ids contiguous 1..N by build).

Usage:
  python emit_rect_hole_raster.py --out DIR [--width-nm 50] [--length-nm 50]
         [--hole-diam-nm 22] [--dy-nm 2.04] [--block 15] [--seed 0]
"""
import os, argparse, json, math
import numpy as np

NM_PER_U = 0.8518
RISE_U   = 0.3897628551303122          # BASE_BASE, oxDNA units/bp
RISE_NM  = RISE_U * NM_PER_U           # ~0.332 nm/bp
CM_OFF   = 0.6                         # COM straddle offset from axis (CM_CENTER_DS)
BP_TURN  = 10.34
TWIST    = 2.0 * math.pi / BP_TURN     # rad/bp
NUM2BASE = {0: "A", 1: "G", 2: "C", 3: "T"}
COMP_N   = {0: 3, 1: 2, 2: 1, 3: 0}    # WC complement of oxDNA base index
XHAT     = np.array([1.0, 0.0, 0.0])


class Nt:
    __slots__ = ("pos", "a1", "a3", "base", "strand", "n3", "n5", "idx")
    def __init__(self, pos, a1, a3, base):
        self.pos = pos; self.a1 = a1; self.a3 = a3; self.base = base
        self.strand = 0; self.n3 = None; self.n5 = None; self.idx = -1


def u_vec(theta):
    return np.array([0.0, math.cos(theta), math.sin(theta)])   # radial, in Y-Z plane


def chain(strand, sid):
    for j, nt in enumerate(strand):
        nt.strand = sid
        nt.n5 = strand[j - 1] if j > 0 else None
        nt.n3 = strand[j + 1] if j < len(strand) - 1 else None


def contiguous_runs(cols):
    runs, cur = [], []
    for c in sorted(cols):
        if cur and c == cur[-1] + 1:
            cur.append(c)
        else:
            if cur: runs.append(cur)
            cur = [c]
    if cur: runs.append(cur)
    return runs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--width-nm", type=float, default=50.0, help="across-helix width (Y)")
    ap.add_argument("--length-nm", type=float, default=50.0, help="helix-axis length (X)")
    ap.add_argument("--hole-diam-nm", type=float, default=22.0, help="central round hole diameter")
    ap.add_argument("--dy-nm", type=float, default=2.04, help="inter-helix spacing (solid sheet)")
    ap.add_argument("--block", type=int, default=15, help="staple crossover spacing (bp)")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    os.makedirs(a.out, exist_ok=True)

    L = int(round(a.length_nm / RISE_NM)) + 1                       # bp per helix (X)
    dy_u = a.dy_nm / NM_PER_U
    M = int(round((a.width_nm / NM_PER_U - 2 * CM_OFF) / dy_u)) + 1  # helices (Y)

    r_hole_u = (a.hole_diam_nm / 2.0) / NM_PER_U
    xc = (L - 1) * RISE_U / 2.0
    yc = (M - 1) * dy_u / 2.0
    def masked(j, c):
        dx = c * RISE_U - xc; dy = j * dy_u - yc
        return (dx * dx + dy * dy) < r_hole_u * r_hole_u

    print("RASTER(hole)  target %.0f x %.0f x 2 nm, hole diam %.0f nm  ->  M=%d helices  L=%d bp/helix"
          % (a.width_nm, a.length_nm, a.hole_diam_nm, M, L))
    print("        rise=%.3f nm/bp  inter-helix=%.2f nm  block=%d bp" % (RISE_NM, a.dy_nm, a.block))

    # ---- build every helix; store per (j,col) -> scaffold Nt / staple(comp) Nt, or absent ----
    scaf_g = [dict() for _ in range(M)]
    comp_g = [dict() for _ in range(M)]
    for j in range(M):
        scaf_dir = 1.0 if j % 2 == 0 else -1.0          # even helix +X, odd -X
        for c in range(L):
            if masked(j, c):
                continue
            s = c if j % 2 == 0 else (L - 1 - c)        # twist accumulates along 5'->3'
            u = u_vec(TWIST * s)
            rb = np.array([c * RISE_U, j * dy_u, 0.0])
            b = int(rng.integers(0, 4))
            scaf_g[j][c] = Nt(rb - CM_OFF * u,  u.copy(),  scaf_dir * XHAT, b)
            comp_g[j][c] = Nt(rb + CM_OFF * u, -u.copy(), -scaf_dir * XHAT, COMP_N[b])

    # ---- SCAFFOLD: serpentine with nicks at the hole, U-turns at the outer rim ----
    scaf_strands, cur = [], []
    for j in range(M):
        cols = range(L) if j % 2 == 0 else range(L - 1, -1, -1)
        for c in cols:
            nt = scaf_g[j].get(c)
            if nt is None:                              # inside the hole -> nick
                if cur: scaf_strands.append(cur); cur = []
                continue
            cur.append(nt)                              # rim U-turn cols stay in cur -> woven rim
    if cur: scaf_strands.append(cur)

    sid = 1
    for st in scaf_strands:
        chain(st, sid); sid += 1
    n_scaf = sid - 1

    # ---- STAPLES: antiparallel double-crossover bricks, RUNNING BOND ----
    # Brick-offset per block: even blocks staple pairs (0,1),(2,3),...; odd blocks
    # (1,2),(3,4),... so EVERY adjacent helix interface is stapled across in alternating
    # blocks (Rothemund raster weave -- the proven rect_50x50 pattern, no loose duplexes).
    staples = []
    n_double = [0]
    nblk = (L + a.block - 1) // a.block

    def add_single(hh, c0, c1):
        cols = [c for c in range(c0, c1) if c in comp_g[hh]]
        for run in contiguous_runs(cols):
            seq = run if hh % 2 == 1 else list(reversed(run))      # helix in its own 5'->3'
            staples.append([comp_g[hh][c] for c in seq])

    def add_pair_block(j, jp, c0, c1):
        cj  = [c for c in range(c0, c1) if c in comp_g[j]]
        cjp = [c for c in range(c0, c1) if c in comp_g[jp]]
        common = sorted(set(cj) & set(cjp))
        for run in contiguous_runs(common):
            odd_j, even_j = (j, jp) if j % 2 == 1 else (jp, j)     # odd helix first (its 5'->3' = +col)
            st = [comp_g[odd_j][c] for c in run]                   # odd helix, increasing col
            st += [comp_g[even_j][c] for c in reversed(run)]       # crossover; even helix decreasing col
            staples.append(st); n_double[0] += 1
        # comp nts with no cross-partner in this block -> single-helix staples
        for hh, only in ((j, sorted(set(cj) - set(common))), (jp, sorted(set(cjp) - set(common)))):
            for run in contiguous_runs(only):
                seq = run if hh % 2 == 1 else list(reversed(run))
                staples.append([comp_g[hh][c] for c in seq])

    for b in range(nblk):
        c0, c1 = b * a.block, min((b + 1) * a.block, L)
        if b % 2 == 0:
            pairs = list(range(0, M - 1, 2)); alone = [M - 1] if M % 2 == 1 else []
        else:
            pairs = list(range(1, M - 1, 2)); alone = [0] + ([M - 1] if M % 2 == 0 else [])
        for j in pairs:
            add_pair_block(j, j + 1, c0, c1)
        for j in alone:
            add_single(j, c0, c1)

    for st in staples:
        if st:
            chain(st, sid); sid += 1
    n_stap = sid - 1 - n_scaf

    # ---- global index order: scaffold(s) then staples ----
    order = []
    for st in scaf_strands: order.extend(st)
    for st in staples:      order.extend(st)
    for i, nt in enumerate(order):
        nt.idx = i
    N = len(order); nstrands = sid - 1

    def ref(x):
        return x.idx if isinstance(x, Nt) else -1

    with open(os.path.join(a.out, "design.top"), "w") as f:
        f.write("%d %d\n" % (N, nstrands))
        for nt in order:
            f.write("%d %s %d %d\n" % (nt.strand, NUM2BASE[nt.base], ref(nt.n3), ref(nt.n5)))

    P = np.array([nt.pos for nt in order])
    lo, hi = P.min(0), P.max(0)
    box = (hi - lo).max() + 20.0
    shift = box / 2.0 - (hi + lo) / 2.0
    with open(os.path.join(a.out, "design.oxdna"), "w") as f:
        f.write("t = 0\nb = %f %f %f\nE = 0.000000 0.000000 0.000000\n" % (box, box, box))
        for nt in order:
            p = nt.pos + shift
            f.write("%.6f %.6f %.6f %.6f %.6f %.6f %.6f %.6f %.6f 0 0 0 0 0 0\n"
                    % (p[0], p[1], p[2], nt.a1[0], nt.a1[1], nt.a1[2],
                       nt.a3[0], nt.a3[1], nt.a3[2]))

    dims = (hi - lo) * NM_PER_U
    print("WROTE %s  (%d nt, %d strands: %d scaffold piece(s) + %d staples)"
          % (a.out, N, nstrands, n_scaf, n_stap))
    print("       measured bbox  x=%.1f y=%.1f z=%.1f nm  (target %.0f x %.0f x 2)"
          % (dims[0], dims[1], dims[2], a.length_nm, a.width_nm))
    print("       inter-helix weave: %d double-crossover staples + scaffold rim crossovers"
          % n_double[0])

    meta = dict(strategy="raster_oxdna", featured="round_center_hole",
                width_nm=a.width_nm, length_nm=a.length_nm, hole_diam_nm=a.hole_diam_nm,
                helices=M, bp_per_helix=L, block=a.block, dy_nm=a.dy_nm,
                n_nt=N, n_strands=nstrands, n_scaffold_pieces=n_scaf, n_staples=n_stap,
                n_double_xover_staples=n_double[0],
                measured_bbox_nm=[round(float(d), 2) for d in dims])
    json.dump(meta, open(os.path.join(a.out, "emit_meta.json"), "w"), indent=2)


if __name__ == "__main__":
    main()
