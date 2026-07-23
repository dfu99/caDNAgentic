#!/usr/bin/env python3
"""Direct duplex-lattice RASTER emitter (strategy: raster_oxdna, benchmark/strategies.json).

Emit N parallel DNA duplexes on a square lattice and WEAVE them with periodic
antiparallel crossovers -- a SOLID, filled single-layer sheet / brick. This is the
right primitive for thin/thick rectilinear solids where a DAEDALUS wireframe is wrong
(lesson #57). No external CAD tool; the agent writes the emitter (per the strategy).

Architecture (classic flat single-layer origami):
  * N helices run along +Y (the long axis), spaced along X, single layer in Z.
  * SCAFFOLD: one strand, serpentine over the 'a' strand of every helix, with a
    U-turn crossover at alternating ends -> weaves neighbours at the ends.
  * STAPLES: the complementary 'b' strand, broken into a BRICK pattern of 2-helix
    crossover staples -> weaves every neighbour pair periodically along the length.
  * Each helix is a proper antiparallel duplex (a3 of 'b' = -a3 of 'a'); staple bases
    are the Watson-Crick complement of the scaffold base they pair with.

Crossover backbone bonds are ~1 interhelical spacing long at emission -- this is the
STANDARD initial condition (cf. lesson: "tacoxDNA initial placement ignores crossovers
-- only lattice positions matter"). The separate staged-relaxation batch step
(max_backbone_force_far 0.1 -> 1.0) pulls them in. We do NOT run MD here.

Units: 1 oxDNA su = 0.8518 nm; rise 0.3897628551303122 su/bp (~0.332 nm).

Usage:
  python experiments/chimera_v0/emit_raster_sheet.py --width 30 --length 40 \
      --out experiments/ab_test_fidelity/fable/rect_30x40
Outputs design.oxdna, design.top, target.ply, schematic.png, fidelity.png in --out.
"""
import argparse, math, os, json, random
import numpy as np

SU = 0.8518                       # nm per oxDNA length unit
RISE = 0.3897628551303122         # su per bp along helix axis (~0.332 nm)
TWIST = math.radians(360.0 / 10.5)  # ~34.29 deg/bp, B-DNA 10.5 bp/turn
R_COM = 0.6                        # strand COM radius from helix axis (su)
POS_BACK = -0.4                   # backbone site offset along a1 (su)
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
        return axis + R_COM * rad, -rad                 # 'a' backbone on +rad side
    return axis - R_COM * rad, +rad                     # 'b' backbone on -rad side


def dir_scaf(h):
    return +1 if h % 2 == 0 else -1     # serpentine: even helix runs +Y, odd runs -Y


def build(N, L, W):
    """Return (scaffold, staples, scaf_base). Each strand is a 5'->3' list of
    (h, i, side, a3dir); scaf_base maps (h,i)->base char."""
    # ---- scaffold: serpentine over side 'a' of every helix ----
    scaffold = []
    for h in range(N):
        d = dir_scaf(h)
        rng = range(0, L) if d == +1 else range(L - 1, -1, -1)
        for i in rng:
            scaffold.append((h, i, 'a', d))
    scaf_base = {(h, i): random.choice(BASES) for h in range(N) for i in range(L)}

    # ---- staples: brick pattern of 2-helix crossover staples on side 'b' ----
    def dstap(h):                       # antiparallel to scaffold on the same helix
        return -dir_scaf(h)

    def seq_band(band_i, d):
        return list(band_i) if d == +1 else list(reversed(band_i))

    staples = []
    bands = L // W
    for k in range(bands):
        band_i = list(range(k * W, (k + 1) * W))
        if k % 2 == 0:                  # even band: pair (0,1),(2,3),...
            pairs = [(h, h + 1) for h in range(0, N - 1, 2)]
            singles = [N - 1] if N % 2 == 1 else []
        else:                           # odd band: pair (1,2),(3,4),...
            pairs = [(h, h + 1) for h in range(1, N - 1, 2)]
            singles = [0] + ([N - 1] if N % 2 == 0 else [])
        for (h1, h2) in pairs:
            d1, d2 = dstap(h1), dstap(h2)
            s = [(h1, i, 'b', d1) for i in seq_band(band_i, d1)]
            s += [(h2, i, 'b', d2) for i in seq_band(band_i, d2)]
            staples.append(s)           # crossover joins the two runs at a shared i
        for h in singles:
            d = dstap(h)
            staples.append([(h, i, 'b', d) for i in seq_band(band_i, d)])
    return scaffold, staples, scaf_base


def write_oxdna_top(outdir, N, L, W, spacing):
    scaffold, staples, scaf_base = build(N, L, W)
    strands = [scaffold] + staples      # strand 1 = scaffold, 2..= staples

    # assign global indices in topology (3'->5') emission order
    site_g, recs = {}, []               # recs: (sid, base, com, a1, a3)
    links = {}                          # site3 -> (n3_site3, n5_site3)
    for sid, P in enumerate(strands, start=1):
        m = len(P)
        for k, site in enumerate(P):    # P is 5'->3'
            h, i, side, a3dir = site
            key = (h, i, side)
            n5 = P[k - 1][:3] if k > 0 else None            # 5' neighbour
            n3 = P[k + 1][:3] if k < m - 1 else None        # 3' neighbour
            links[key] = (n3, n5, sid, side, a3dir, h, i)
        for site in reversed(P):        # emit 3'->5'
            key = site[:3]
            site_g[key] = len(recs)
            recs.append(key)

    # build nucleotide table
    N_nt = len(recs)
    top_lines = ["%d %d" % (N_nt, len(strands))]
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

    # box from extents + pad
    P = np.array([[float(x) for x in l.split()[:3]] for l in conf_lines])
    span = P.max(0) - P.min(0)
    b = span + 40.0
    with open(os.path.join(outdir, "design.top"), "w") as f:
        f.write("\n".join(top_lines) + "\n")
    with open(os.path.join(outdir, "design.oxdna"), "w") as f:
        f.write("t = 0\nb = %.3f %.3f %.3f\nE = 0 0 0\n" % (b[0], b[1], b[2]))
        f.write("\n".join(conf_lines) + "\n")

    return dict(n_nt=N_nt, n_strands=len(strands), n_scaffold_nt=len(scaffold),
                n_staples=len(staples), scaffold_ends=scaf_ends,
                scaffold_closed=(scaf_ends == 0), positions=P)


def write_target_ply(outdir, w_nm, l_nm, t_nm):
    """Axis-aligned box (the target rectangular slab) as a closed .ply."""
    x0, x1 = 0.0, w_nm
    y0, y1 = 0.0, l_nm
    z0, z1 = -t_nm / 2, t_nm / 2
    V = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--width", type=float, default=30.0, help="target width X (nm)")
    ap.add_argument("--length", type=float, default=40.0, help="target length Y (nm)")
    ap.add_argument("--thickness", type=float, default=2.0, help="target thickness Z (nm)")
    ap.add_argument("--band", type=int, default=15, help="staple band width (bp)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    random.seed(args.seed)
    os.makedirs(args.out, exist_ok=True)

    # backbone sits ~1.0 su = 0.8518 nm from the helix axis -> duplex ~1.70 nm wide.
    bb_nm = abs(POS_BACK - (-R_COM)) * SU * 2  # 2 * 1.0 su in nm
    # helices along Y; count/spacing to fill the width
    L = max(2, round(args.length / (RISE * SU)))            # bp per helix
    N = max(2, round((args.width - bb_nm) / (2.5)) + 1)     # ~2.5 nm interhelical
    spacing_nm = (args.width - bb_nm) / (N - 1)
    spacing = spacing_nm / SU
    # make L divisible by band
    while L % args.band != 0:
        L += 1

    stats = write_oxdna_top(args.out, N, L, args.band, spacing)
    write_target_ply(args.out, args.width, args.length, args.thickness)

    P = stats.pop("positions")
    ext = (P.max(0) - P.min(0)) * SU
    stats.update(dict(N_helices=N, L_bp=L, band_bp=args.band,
                      spacing_nm=round(spacing_nm, 3),
                      achieved_nm=[round(ext[0], 2), round(ext[1], 2), round(ext[2], 2)]))
    with open(os.path.join(args.out, "design_stats.json"), "w") as f:
        json.dump(stats, f, indent=2)
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
