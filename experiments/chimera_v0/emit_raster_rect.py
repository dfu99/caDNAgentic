#!/usr/bin/env python3
"""
emit_raster_rect.py -- STRATEGY: raster_oxdna (direct duplex-lattice raster).

Emit a SOLID single-layer flat DNA-origami sheet as N parallel B-DNA duplexes on a
square lattice, WOVEN by periodic antiparallel crossovers:

  * SCAFFOLD: one continuous strand that boustrophedon-rasters through every helix
    (helix 0 +Y, helix 1 -Y, ...). Every adjacent helix pair is joined by an
    antiparallel scaffold crossover at alternating ends -> the whole sheet is one
    connected object, not a loose duplex array.
  * STAPLES: the complementary strand, broken into ~2*B-nt "brick" staples. Each
    brick spans TWO adjacent helices with a single antiparallel crossover at the
    matched junction row; bricks are laid in a running-bond pattern so EVERY
    helix-helix interface carries staple crossovers (fully woven). Edge columns get
    single-helix staples where a brick would run off the sheet.

Geometry uses oxDNA's own generator constants (legacy/UTILS/base.py, generators.py):
  BASE_BASE=0.3897628551303122 (rise/bp), twist 35.9 deg/bp, CM_CENTER_DS=0.6,
  POS_BACK=-0.4, FENE_EPS=2.0 -> complement COM = scaffold COM + 1.2*a1.

Output: <out>/design.oxdna + <out>/design.top  (strand ids contiguous 1..N by build).
1 oxDNA length unit = 0.8518 nm.

Usage:
  python emit_raster_rect.py --out DIR [--width-nm 50] [--length-nm 50]
                             [--helices M] [--bp L] [--block B] [--seed S]
"""
import os, sys, argparse, math
import numpy as np

# --- oxDNA model constants (from .repos/oxDNA/legacy/UTILS/base.py) ---
NM_PER_UNIT   = 0.8518
BASE_BASE     = 0.3897628551303122   # rise per bp along helix axis (a3)
POS_BACK      = -0.4
POS_BASE      = 0.4
CM_CENTER_DS  = POS_BASE + 0.2       # 0.6
FENE_EPS      = 2.0
TWIST_DEG     = 35.9                 # deg per bp (oxDNA generator default)
COMP_OFFSET   = -(FENE_EPS + 2 * POS_BACK)   # = -1.2 ; comp_cm = scaf_cm - COMP_OFFSET*ca1 = scaf_cm + 1.2*a1

NUM2BASE = {0: 'A', 1: 'G', 2: 'C', 3: 'T'}   # oxDNA base.py mapping; WC complement = 3 - n


def rot_matrix(axis, angle_rad):
    axis = np.asarray(axis, float); axis = axis / np.linalg.norm(axis)
    ct, st = math.cos(angle_rad), math.sin(angle_rad)
    olc = 1.0 - ct
    x, y, z = axis
    return np.array([
        [olc*x*x+ct,   olc*x*y-st*z, olc*x*z+st*y],
        [olc*x*y+st*z, olc*y*y+ct,   olc*y*z-st*x],
        [olc*x*z-st*y, olc*y*z+st*x, olc*z*z+ct]])


def build_helix(L, dir_vec, start_axis, perp, seq_nums):
    """Return per-i dicts for scaffold(ns1) and complement(ns2) of one duplex.
    Replicates oxDNA StrandGenerator canonical double-helix loop."""
    a3 = np.asarray(dir_vec, float); a3 /= np.linalg.norm(a3)
    a1 = np.asarray(perp, float);   a1 = a1 - a3 * np.dot(a3, a1); a1 /= np.linalg.norm(a1)
    R  = rot_matrix(a3, math.radians(TWIST_DEG))
    rb = np.asarray(start_axis, float).copy()
    scaf, comp = [], []
    for i in range(L):
        scaf_cm = rb - CM_CENTER_DS * a1
        ca1, ca3 = -a1, -a3
        comp_cm = scaf_cm + COMP_OFFSET * ca1          # = scaf_cm + 1.2*a1 (oxDNA generators.py)
        sb = int(seq_nums[i])
        scaf.append(dict(cm=scaf_cm.copy(), a1=a1.copy(), a3=a3.copy(), base=NUM2BASE[sb]))
        comp.append(dict(cm=comp_cm.copy(), a1=ca1.copy(), a3=ca3.copy(), base=NUM2BASE[3 - sb]))
        if i != L - 1:
            a1 = R @ a1
            rb = rb + a3 * BASE_BASE
    return scaf, comp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--width-nm",  type=float, default=50.0)   # X extent (across helices)
    ap.add_argument("--length-nm", type=float, default=50.0)   # Y extent (along helices)
    ap.add_argument("--helices", type=int, default=0)          # 0 -> auto from width
    ap.add_argument("--bp",      type=int, default=0)          # 0 -> auto from length
    ap.add_argument("--block",   type=int, default=15)         # rows per staple domain
    ap.add_argument("--seed",    type=int, default=7)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)

    DUPLEX_R = 1.0  # units; backbone radius from axis (see header derivation)
    # interhelix spacing so helices just touch (~2 nm center-to-center) -> solid sheet
    D = 2.0 * DUPLEX_R * 1.18                                   # ~2.36 units ~2.01 nm
    W_units = a.width_nm / NM_PER_UNIT
    L_units = a.length_nm / NM_PER_UNIT
    M = a.helices if a.helices > 0 else max(2, int(round((W_units - 2*DUPLEX_R) / D)) + 1)
    L = a.bp      if a.bp > 0      else max(4, int(round(L_units / BASE_BASE)) + 1)
    B = a.block

    # per-helix sequences (scaffold side, random ACGT)
    seqs = rng.integers(0, 4, size=(M, L))

    helices = []  # helices[j] = (scaf_list, comp_list)
    for j in range(M):
        Xj = j * D
        if j % 2 == 0:
            dirv, start = (0, 1, 0), (Xj, 0.0, 0.0)
        else:
            dirv, start = (0, -1, 0), (Xj, (L - 1) * BASE_BASE, 0.0)
        scaf, comp = build_helix(L, dirv, start, (0, 0, 1), seqs[j])
        helices.append((scaf, comp))

    # ---- assemble strands as ordered lists of nucleotide dicts (5'->3') ----
    strands = []  # each: list of nt dicts

    # SCAFFOLD: one strand, raster order. For every helix, i=0..L-1 is already the
    # correct 5'->3' raster direction (starts chosen so crossovers meet end-to-end).
    scaffold_nts = []
    for j in range(M):
        scaffold_nts.extend(helices[j][0])
    strands.append(scaffold_nts)
    n_scaf_cross = M - 1

    # STAPLES: brick running-bond over the complement layer.
    # row r (absolute Y, 0=bottom). complement 5'->3' order is i=L-1..0 for every
    # helix; even helix row=i, odd helix row=L-1-i.
    def comp_nt(j, row):
        i = row if (j % 2 == 0) else (L - 1 - row)
        return helices[j][1][i]

    def comp_block_53(j, rlo, rhi):
        """complement nts of helix j over rows [rlo,rhi] in 5'->3' order."""
        rows = range(rlo, rhi + 1)
        if j % 2 == 0:      # even: 5'->3' = rows high->low
            rows = range(rhi, rlo - 1, -1)
        else:               # odd:  5'->3' = rows low->high
            rows = range(rlo, rhi + 1)
        return [comp_nt(j, r) for r in rows]

    n_stap_cross = 0
    nbands = math.ceil(L / B)
    for b in range(nbands):
        rlo = b * B
        rhi = min((b + 1) * B - 1, L - 1)
        start_col = 0 if (b % 2 == 0) else 1
        covered = [False] * M
        c = start_col
        while c < M:
            if c + 1 <= M - 1:
                # brick spanning helices (c, c+1): concat c-order then (c+1)-order,
                # junction rows match automatically -> single antiparallel crossover
                stap = comp_block_53(c, rlo, rhi) + comp_block_53(c + 1, rlo, rhi)
                strands.append(stap); n_stap_cross += 1
                covered[c] = covered[c + 1] = True
            else:
                stap = comp_block_53(c, rlo, rhi)      # edge single-helix staple
                strands.append(stap); covered[c] = True
            c += 2
        # cover any column skipped by the running-bond offset (edges) as single staples
        for cc in range(M):
            if not covered[cc]:
                strands.append(comp_block_53(cc, rlo, rhi))

    # ---- write .top and .oxdna in global-index order (strand by strand) ----
    os.makedirs(a.out, exist_ok=True)
    # assign global indices
    idx = 0
    for s in strands:
        for nt in s:
            nt['gid'] = idx; idx += 1
    N = idx
    n_strands = len(strands)

    all_pos = np.array([nt['cm'] for s in strands for nt in s])
    center = (all_pos.max(0) + all_pos.min(0)) / 2.0
    ext = all_pos.max(0) - all_pos.min(0)
    box = float(max(ext.max() + 20.0, 40.0))

    top_path = os.path.join(a.out, "design.top")
    conf_path = os.path.join(a.out, "design.oxdna")
    with open(top_path, "w") as ft:
        ft.write("%d %d\n" % (N, n_strands))
        for sid, s in enumerate(strands, start=1):
            k = len(s)
            for m, nt in enumerate(s):
                n5 = s[m-1]['gid'] if m > 0 else -1        # prev (lower gid)
                n3 = s[m+1]['gid'] if m < k-1 else -1      # next (higher gid)
                ft.write("%d %s %d %d\n" % (sid, nt['base'], n3, n5))
    with open(conf_path, "w") as fc:
        fc.write("t = 0\n")
        fc.write("b = %f %f %f\n" % (box, box, box))
        fc.write("E = 0.000000 0.000000 0.000000\n")
        for s in strands:
            for nt in s:
                r = nt['cm'] - center
                a1 = nt['a1']; a3 = nt['a3']
                fc.write("%.8g %.8g %.8g %.8g %.8g %.8g %.8g %.8g %.8g 0 0 0 0 0 0\n"
                         % (r[0], r[1], r[2], a1[0], a1[1], a1[2], a3[0], a3[1], a3[2]))

    # ---- stats ----
    dims_nm = ext * NM_PER_UNIT
    scaf_len = len(scaffold_nts)
    stap_lens = [len(s) for s in strands[1:]]
    print("RASTER RECTANGLE emitted")
    print("  out        : %s" % a.out)
    print("  helices M  : %d   bp/helix L: %d   block B: %d" % (M, L, B))
    print("  nucleotides: %d   strands: %d (1 scaffold + %d staples)" % (N, n_strands, n_strands-1))
    print("  scaffold nt: %d  (LINEAR raster; %d antiparallel scaffold crossovers)" % (scaf_len, n_scaf_cross))
    print("  staples    : %d  (min/med/max len %d/%d/%d nt; %d 2-helix crossover bricks)"
          % (len(stap_lens), min(stap_lens), int(np.median(stap_lens)), max(stap_lens), n_stap_cross))
    print("  bbox (nm)  : X=%.1f  Y=%.1f  Z=%.2f   [target 50 x 50 x 2]" % (dims_nm[0], dims_nm[1], dims_nm[2]))
    print("  box (units): %.1f" % box)
    print("WROTE %s , %s" % (conf_path, top_path))


if __name__ == "__main__":
    main()
