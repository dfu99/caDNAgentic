#!/usr/bin/env python3
"""Direct duplex-lattice RASTER emitter (strategy: raster_oxdna).

Emit a SOLID, single-layer flat rectangle as N parallel B-DNA duplexes packed
side-by-side on a lattice, WEAVED together with periodic antiparallel crossovers
(a loose duplex array is poor craft -- lesson: must add crossovers or the duplexes
drift apart in MD).  Bypasses DAEDALUS: a flat rectilinear solid is a filled sheet,
not a wireframe (lesson #57).

Topology
--------
* SCAFFOLD  : ONE continuous serpentine strand that snakes through every helix
              row (row h even runs +axis, row h odd runs -axis) -> scaffold
              crossovers at alternating row-ends connect ALL adjacent rows.
* STAPLES   : the complementary strand, tiled into antiparallel double-crossover
              staples.  Each staple base-pairs a block on row h AND the same block
              on row h+1, crossing between them -> the inter-helix weave.

Geometry is the canonical oxDNA linear-dsDNA construction (oxDNA/legacy/UTILS
generators.py + model.h): rise BASE_BASE=0.3897628 u/bp along a3, a1 twists
35.9 deg/bp about a3, cm = axis_pt - 0.6*a1, complement cm = cm - 1.2*a1,
a1_c=-a1, a3_c=-a3, base_c = 3-base.  1 oxDNA unit = 0.8518 nm.

Output: <out>/design.oxdna + <out>/design.top  (oxDNA index order = scaffold, then
staples; strand ids contiguous 1..N).

Usage:
  python emit_rect_raster.py --out DIR [--long-nm 80] [--wide-nm 20] \
       [--axis y] [--helices N] [--block 16] [--seed 0]
"""
import os, sys, argparse
import numpy as np

# ---- oxDNA model constants (src/model.h, legacy/UTILS/base.py) ----
NM_PER_U     = 0.8518
BASE_BASE    = 0.3897628551303122     # rise per bp along a3 (oxDNA units)
CM_CENTER_DS = 0.6                     # POS_BASE(0.4)+0.2
COMP_OFF     = 1.2                     # FENE_EPS(2.0)+2*POS_BACK(-0.4)=1.2 ; cm_c = cm - 1.2*a1
TWIST_DEG    = 35.9                    # per-bp helix rotation
NUM2BASE     = {0: "A", 1: "G", 2: "C", 3: "T"}


def rot_matrix(axis, ang):
    axis = np.asarray(axis, float); axis = axis / np.linalg.norm(axis)
    c, s = np.cos(ang), np.sin(ang); C = 1 - c
    x, y, z = axis
    return np.array([[c + x*x*C,   x*y*C - z*s, x*z*C + y*s],
                     [y*x*C + z*s, c + y*y*C,   y*z*C - x*s],
                     [z*x*C - y*s, z*y*C + x*s, c + z*z*C]])


class Nt:
    __slots__ = ("pos", "a1", "a3", "base", "strand", "n3", "n5", "idx")
    def __init__(self, pos, a1, a3, base):
        self.pos = pos; self.a1 = a1; self.a3 = a3; self.base = base
        self.strand = 0; self.n3 = -1; self.n5 = -1; self.idx = -1


def build_helix(L, axis_dir, perp, origin, seq):
    """Canonical oxDNA linear dsDNA. Returns (scaffold[list Nt 5'->3'],
    complement dict col->Nt) for one helix of L bp starting at `origin`,
    stepping +BASE_BASE along axis_dir. Scaffold nt k is at step k (5'->3')."""
    R = rot_matrix(axis_dir, np.deg2rad(TWIST_DEG))
    a1 = perp / np.linalg.norm(perp)
    a3 = axis_dir / np.linalg.norm(axis_dir)
    rb = np.array(origin, float)
    scaf, comp = [], []
    for k in range(L):
        cm = rb - CM_CENTER_DS * a1
        scaf.append(Nt(cm.copy(), a1.copy(), a3.copy(), int(seq[k])))
        # complement partner (built at same k; paired base)
        cm_c = cm - COMP_OFF * a1
        comp.append(Nt(cm_c.copy(), -a1.copy(), -a3.copy(), 3 - int(seq[k])))
        a1 = R @ a1
        rb = rb + a3 * BASE_BASE
    return scaf, comp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--long-nm", type=float, default=80.0, help="helix-axis length")
    ap.add_argument("--wide-nm", type=float, default=20.0, help="across-helix width")
    ap.add_argument("--axis", choices=["x", "y"], default="y",
                    help="which world axis the helices run along")
    ap.add_argument("--helices", type=int, default=0, help="0 = auto from width")
    ap.add_argument("--block", type=int, default=16, help="crossover spacing (bp)")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    os.makedirs(a.out, exist_ok=True)

    # ---- lattice sizing ----
    L = int(round(a.long_nm / (BASE_BASE * NM_PER_U)))         # bp per helix
    L = (L // a.block) * a.block                                # make divisible by block
    # idealized oxDNA duplex half-extent is 1.8 u (cm .. complement cm) -> ~3.05 nm diameter
    HELIX_DIAM_NM = 2 * 1.8 * NM_PER_U
    # inter-helix PACKING distance is a physical constant for crossover-linked B-DNA
    # (single-layer flat sheet ~ 2.5 nm), NOT a free knob -- fix it so the sheet is SOLID,
    # then pick the helix count that best fills the target width.
    PACK_NM = 2.5
    if a.helices > 0:
        H = a.helices
    else:
        H = max(2, int(round((a.wide_nm - HELIX_DIAM_NM) / PACK_NM)) + 1)
    s_nm = PACK_NM
    s_u = s_nm / NM_PER_U
    rise_nm = BASE_BASE * NM_PER_U

    if a.axis == "y":
        AX = np.array([0.0, 1.0, 0.0]); PERP = np.array([1.0, 0.0, 0.0])
        row_off = lambda h: np.array([h * s_u, 0.0, 0.0])
        span = (L - 1) * BASE_BASE
    else:
        AX = np.array([1.0, 0.0, 0.0]); PERP = np.array([0.0, 1.0, 0.0])
        row_off = lambda h: np.array([0.0, h * s_u, 0.0])
        span = (L - 1) * BASE_BASE

    print("RASTER  target %.0f x %.0f x 2 nm  ->  H=%d helices  L=%d bp/helix"
          % (a.long_nm, a.wide_nm, H, L))
    print("        rise=%.3f nm/bp  inter-helix=%.2f nm  block=%d bp  axis=%s"
          % (rise_nm, s_nm, a.block, a.axis))

    # ---- build every helix (row h even runs +AX, odd runs -AX) ----
    rows_scaf, rows_comp = [], []       # indexed by row -> dict col->Nt
    for h in range(H):
        seq = rng.integers(0, 4, L)
        if h % 2 == 0:                                  # forward
            origin = row_off(h)
            scaf, comp = build_helix(L, AX, PERP, origin, seq)
            scaf_by_col = {k: scaf[k] for k in range(L)}         # col == step
            comp_by_col = {k: comp[k] for k in range(L)}
        else:                                           # reverse (antiparallel)
            origin = row_off(h) + AX * (L - 1) * BASE_BASE
            scaf, comp = build_helix(L, -AX, PERP, origin, seq[::-1])
            # step k of a reverse helix sits at column (L-1-k)
            scaf_by_col = {L - 1 - k: scaf[k] for k in range(L)}
            comp_by_col = {L - 1 - k: comp[k] for k in range(L)}
        rows_scaf.append(scaf_by_col); rows_comp.append(comp_by_col)

    # ---- SCAFFOLD: single serpentine strand, 5'->3' through all rows ----
    scaffold = []
    for h in range(H):
        cols = range(L) if h % 2 == 0 else range(L - 1, -1, -1)  # 5'->3' by column
        for c in cols:
            scaffold.append(rows_scaf[h][c])
    # chain neighbours (n5 = previous, n3 = next in 5'->3')
    for j, nt in enumerate(scaffold):
        nt.strand = 1
        nt.n5 = scaffold[j - 1] if j > 0 else None
        nt.n3 = scaffold[j + 1] if j < len(scaffold) - 1 else None

    # ---- STAPLES: antiparallel double-crossover, weave rows (h, h+1) ----
    # complement 5'->3' runs by DECREASING col on even rows, INCREASING col on odd rows.
    staples = []
    nblk = L // a.block
    for h in range(0, H - 1, 2):                        # pairs (0,1),(2,3),...
        for b in range(nblk):
            a0 = b * a.block; a1c = a0 + a.block         # block cols [a0, a1c)
            st = []
            # start on the odd row (h+1): 5'-start at low col, increasing col
            for c in range(a0, a1c):
                st.append(rows_comp[h + 1][c])
            # crossover at col a1c-1 to even row h, then decreasing col (its 5'->3')
            for c in range(a1c - 1, a0 - 1, -1):
                st.append(rows_comp[h][c])
            staples.append(st)
    # any leftover top row (odd H) -> plain complement staples so every base is paired
    if H % 2 == 1:
        h = H - 1
        for b in range(nblk):
            a0 = b * a.block; a1c = a0 + a.block
            cols = range(a1c - 1, a0 - 1, -1) if h % 2 == 0 else range(a0, a1c)
            staples.append([rows_comp[h][c] for c in cols])

    sid = 2
    for st in staples:
        for j, nt in enumerate(st):
            nt.strand = sid
            nt.n5 = st[j - 1] if j > 0 else None
            nt.n3 = st[j + 1] if j < len(st) - 1 else None
        sid += 1

    # ---- global index order: scaffold then staples ----
    order = list(scaffold)
    for st in staples:
        order.extend(st)
    for i, nt in enumerate(order):
        nt.idx = i
    N = len(order)
    nstrands = sid - 1

    # ---- write .top ----
    def ref(x):
        return x.idx if isinstance(x, Nt) else -1
    top = os.path.join(a.out, "design.top")
    with open(top, "w") as f:
        f.write("%d %d\n" % (N, nstrands))
        for nt in order:
            f.write("%d %s %d %d\n" % (nt.strand, NUM2BASE[nt.base], ref(nt.n3), ref(nt.n5)))

    # ---- write .oxdna (box padded around all coords) ----
    P = np.array([nt.pos for nt in order])
    lo, hi = P.min(0), P.max(0)
    ext = (hi - lo).max()
    box = ext + 20.0
    cen = (hi + lo) / 2.0
    shift = box / 2.0 - cen
    conf = os.path.join(a.out, "design.oxdna")
    with open(conf, "w") as f:
        f.write("t = 0\n")
        f.write("b = %f %f %f\n" % (box, box, box))
        f.write("E = 0.000000 0.000000 0.000000\n")
        for nt in order:
            p = nt.pos + shift
            f.write("%.6f %.6f %.6f %.6f %.6f %.6f %.6f %.6f %.6f 0 0 0 0 0 0\n"
                    % (p[0], p[1], p[2], nt.a1[0], nt.a1[1], nt.a1[2],
                       nt.a3[0], nt.a3[1], nt.a3[2]))

    # measured silhouette dims (nm)
    dims = (hi - lo) * NM_PER_U
    print("WROTE %s  (%d nt, %d strands: 1 scaffold + %d staples)"
          % (a.out, N, nstrands, nstrands - 1))
    print("       measured bbox  x=%.1f y=%.1f z=%.1f nm" % (dims[0], dims[1], dims[2]))
    xover = (H - 1) + len(staples)     # scaffold row-end crossovers + staple crossovers
    print("       inter-helix crossovers: %d scaffold + %d staple = %d"
          % (H - 1, len(staples), xover))


if __name__ == "__main__":
    main()
