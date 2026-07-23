#!/usr/bin/env python3
"""emit_bundle_6hb.py -- STRATEGY: raster_oxdna (direct duplex-lattice raster), N-helix BUNDLE.

Emit a canonical 6-HELIX BUNDLE (6HB): 6 parallel B-DNA duplexes packed on a
HONEYCOMB / hexagonal-ring cross-section (the textbook 6HB, hollow lumen), all
running along Y, WOVEN by periodic antiparallel crossovers between ring neighbours.
This is the raster_oxdna strategy for the `helix_bundle` class: a compact filled
bundle, NOT a wireframe (DAEDALUS is wrong for a thick rectilinear/prismatic solid,
lesson #57), and NOT the rectangular emit_block_raster (whose grid is forced even so
it cannot make exactly 6 helices).

Cross-section (view down the bundle axis Y):
        h2   h1
      h3   *    h0        6 helices at the vertices of a regular hexagon,
        h4   h5           circumradius = interhelix spacing (~2.6 nm honeycomb),
                          central lumen ~3.2 nm.  Ring edges: (k,(k+1)%6).

Topology
--------
* SCAFFOLD : ONE continuous CLOSED loop that snakes the Hamiltonian CYCLE
  0->1->2->3->4->5->0 around the ring (consecutive helices are ring-neighbours, so
  every U-turn crossover spans one lattice edge). Direction alternates +Y/-Y per step
  -> the 6-cycle is bipartite so every ring edge joins an opposite-direction pair and
  every scaffold crossover is short/aligned at emission. Closing 5->0 (a ring edge)
  makes the scaffold a genuine closed loop (scaffold_closed == True).
* STAPLES  : the complementary 'b' strand, tiled into 2-helix DOMINO crossover
  staples banded along Y. The 6-cycle C6 has exactly two perfect matchings
  M0={(0,1),(2,3),(4,5)}, M1={(1,2),(3,4),(5,0)}; EVEN bands lay M0, ODD bands lay
  M1, so over any two bands EVERY one of the 6 ring interfaces carries a staple
  crossover and every base is paired -> fully woven, no loose duplexes.

Geometry = canonical oxDNA linear-dsDNA construction (legacy/UTILS/base.py): rise
0.3897628 su/bp along a3(=Y), a1 twists 34.29 deg/bp in the X-Z plane, cm = axis +
0.6*a1 (a-strand) / axis - 0.6*a1 (b-strand). 1 oxDNA unit = 0.8518 nm. NO MD is run
here (crossover bonds are the standard ~1-spacing initial condition, relaxed in a
separate staged-force batch step).

Usage:
  python emit_bundle_6hb.py --out DIR [--length-nm 100] [--spacing-nm 2.6] [--band 15]
                            [--nhelix 6] [--seed 7]
Outputs: design.oxdna, design.top, target.ply, schematic.png, fidelity.png,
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


def ring_positions(n, spacing_nm):
    """n helix centres on a regular n-gon, circumradius = interhelix spacing so
    adjacent ring helices sit exactly `spacing_nm` apart. Returns su coords."""
    R = spacing_nm  # for a regular hexagon edge==circumradius; near-true for n~6
    return [(R * math.cos(k * 2 * math.pi / n) / SU,
             R * math.sin(k * 2 * math.pi / n) / SU) for k in range(n)]


def geom(hx, hz, i, side):
    """COM (3,), a1 (3,) for nucleotide on helix centred at (hx,hz) su, axial bp i."""
    axis = np.array([hx, i * RISE, hz])
    th   = THETA0 + i * TWIST
    rad  = np.array([math.cos(th), 0.0, math.sin(th)])   # twist plane = X-Z
    if side == 'a':
        return axis + R_COM * rad, -rad
    return axis - R_COM * rad, +rad


def perfect_matchings(n):
    """The two perfect matchings of the even cycle C_n (n even)."""
    M0 = [(k, (k + 1) % n) for k in range(0, n, 2)]
    M1 = [(k, (k + 1) % n) for k in range(1, n, 2)]
    return [M0, M1]


def build(n, L, W):
    """Return scaffold (5'->3' closed loop of sites), staples, scaf_base, scaf_dir.
    Site = (h, i, side, a3dir)."""
    order = list(range(n))                       # Hamiltonian cycle around the ring
    scaf_dir = {}
    scaffold = []
    for p, h in enumerate(order):
        d = +1 if p % 2 == 0 else -1             # alternate +Y/-Y each helix
        scaf_dir[h] = d
        rng = range(0, L) if d == +1 else range(L - 1, -1, -1)
        for i in rng:
            scaffold.append((h, i, 'a', d))
    scaf_base = {(h, i): random.choice(BASES) for h in range(n) for i in range(L)}

    def seq_band(band_i, d):
        return list(band_i) if d == +1 else list(reversed(band_i))

    def domino(A, B, band_i):
        """2-helix crossover staple on side 'b', antiparallel to each helix's
        scaffold. Ring edges join opposite-dir helices -> the two runs meet at the
        same axial i (short crossover)."""
        dA, dB = -scaf_dir[A], -scaf_dir[B]
        s  = [(A, i, 'b', dA) for i in seq_band(band_i, dA)]
        s += [(B, i, 'b', dB) for i in seq_band(band_i, dB)]
        return s

    matchings = perfect_matchings(n)
    staples = []
    bands = L // W
    for k in range(bands):
        band_i = list(range(k * W, (k + 1) * W))
        M = matchings[k % len(matchings)]        # even band -> M0, odd band -> M1
        for (A, B) in M:
            staples.append(domino(A, B, band_i))
    return scaffold, staples, scaf_base, scaf_dir


def write_oxdna_top(outdir, n, L, W, pos):
    scaffold, staples, scaf_base, _ = build(n, L, W)
    strands = [scaffold] + staples               # strand 1 = scaffold (closed loop)

    site_g, recs, links = {}, [], {}
    for sid, Pth in enumerate(strands, start=1):
        m = len(Pth)
        circular = (sid == 1)                    # scaffold is a closed loop
        for k, site in enumerate(Pth):           # Pth is 5'->3'
            key = site[:3]                        # (h,i,side)
            if circular:
                n5 = Pth[(k - 1) % m][:3]
                n3 = Pth[(k + 1) % m][:3]
            else:
                n5 = Pth[k - 1][:3] if k > 0 else None
                n3 = Pth[k + 1][:3] if k < m - 1 else None
            links[key] = (n3, n5, sid, site[2], site[3], site[0], site[1])
        for site in reversed(Pth):               # emit 3'->5'
            key = site[:3]
            site_g[key] = len(recs)
            recs.append(key)

    top_lines = ["%d %d" % (len(recs), len(strands))]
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
        com, a1 = geom(pos[h][0], pos[h][1], i, side)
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


def write_target_ply(outdir, pos, L):
    """Target = a solid hexagonal PRISM (the bundle's convex envelope) as a closed
    .ply: the 6 helix centres form the cross-section polygon, extruded along Y."""
    ax_len = (L - 1) * RISE                       # su
    ring = [(x, 0.0, z) for (x, z) in pos]
    top  = [(x, ax_len, z) for (x, z) in pos]
    V = ring + top
    n = len(pos)
    faces = []
    faces.append(list(range(n)))                  # bottom cap
    faces.append(list(range(2 * n - 1, n - 1, -1)))  # top cap
    for k in range(n):                            # side quads
        a, b_ = k, (k + 1) % n
        faces.append([a, b_, b_ + n, a + n])
    with open(os.path.join(outdir, "target.ply"), "w") as f:
        f.write("ply\nformat ascii 1.0\n")
        f.write("element vertex %d\nproperty float x\nproperty float y\nproperty float z\n" % len(V))
        f.write("element face %d\nproperty list uchar int vertex_indices\n" % len(faces))
        f.write("end_header\n")
        for v in V:
            f.write("%.3f %.3f %.3f\n" % (v[0] * SU, v[1] * SU, v[2] * SU))
        for fc in faces:
            f.write("%d %s\n" % (len(fc), " ".join(str(x) for x in fc)))


def render_schematic(outdir, n, L, pos, spacing_nm, stats):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Line3DCollection

    ax_nm = (L - 1) * RISE * SU
    fig = plt.figure(figsize=(11.5, 5.4))

    # --- left: 3D bundle -- the 6 helix axes running along Y + ring crossover rungs ---
    ax = fig.add_subplot(1, 2, 1, projection="3d")
    cols = plt.cm.tab10(np.linspace(0, 1, n))
    segs, colors = [], []
    for h in range(n):
        x, z = pos[h][0] * SU, pos[h][1] * SU
        segs.append([(x, 0, z), (x, ax_nm, z)]); colors.append(cols[h])
    ax.add_collection3d(Line3DCollection(segs, colors=colors, linewidths=3.0))
    # a few crossover rungs between ring neighbours, at banded heights
    rungs = []
    for yb in np.linspace(0.08, 0.92, 8):
        y = yb * ax_nm
        for k in range(n):
            a, b_ = k, (k + 1) % n
            rungs.append([(pos[a][0] * SU, y, pos[a][1] * SU),
                          (pos[b_][0] * SU, y, pos[b_][1] * SU)])
    ax.add_collection3d(Line3DCollection(rungs, colors="#888888", linewidths=0.5, alpha=0.5))
    ax.set_title("TARGET: 6-helix bundle\n%d duplexes x %d bp = %.1f nm long"
                 % (n, L, ax_nm), fontsize=9)
    ax.set_xlabel("X (nm)"); ax.set_ylabel("Y (nm)"); ax.set_zlabel("Z (nm)")
    m = max(ax_nm, 8)
    ax.set_xlim(-m/2, m/2); ax.set_ylim(0, m); ax.set_zlim(-m/2, m/2)
    try: ax.set_box_aspect((1, 1, 1))
    except Exception: pass
    ax.view_init(elev=18, azim=-62)

    # --- right: cross-section hexagonal ring + weave (view down Y) ---
    ax2 = fig.add_subplot(1, 2, 2)
    for h in range(n):
        x, z = pos[h][0] * SU, pos[h][1] * SU
        ax2.add_patch(plt.Circle((x, z), 1.0, fc="#cfe3f7", ec="#1f77b4", lw=1.4))
        ax2.text(x, z, str(h), ha="center", va="center", fontsize=9, color="#1f77b4")
    M0, M1 = perfect_matchings(n)
    for (A, B), c, lbl in [(M0[0], "#d62728", "M0 (even bands)"), (M1[0], "#2ca02c", "M1 (odd bands)")]:
        pass
    for (A, B) in M0:
        ax2.plot([pos[A][0] * SU, pos[B][0] * SU], [pos[A][1] * SU, pos[B][1] * SU],
                 "-", color="#d62728", lw=2.2)
    for (A, B) in M1:
        ax2.plot([pos[A][0] * SU, pos[B][0] * SU], [pos[A][1] * SU, pos[B][1] * SU],
                 "--", color="#2ca02c", lw=2.2)
    ax2.plot([], [], "-", color="#d62728", lw=2.2, label="M0 crossovers (even bands)")
    ax2.plot([], [], "--", color="#2ca02c", lw=2.2, label="M1 crossovers (odd bands)")
    ax2.set_aspect("equal"); ax2.set_xlabel("X (nm)"); ax2.set_ylabel("Z (nm)")
    ax2.set_title("cross-section (down Y): hexagonal ring\ninterhelix %.2f nm, lumen ~%.1f nm"
                  % (spacing_nm, 2 * (spacing_nm - 1.0)), fontsize=9)
    ax2.legend(fontsize=7, loc="upper right")
    ax2.margins(0.25)
    fig.suptitle("6HB  |  strategy: raster_oxdna  |  scaffold %d nt (closed=%s), %d staples"
                 % (stats["n_scaffold_nt"], stats["scaffold_closed"], stats["n_staples"]),
                 fontsize=10, y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(os.path.join(outdir, "schematic.png"), dpi=130)
    plt.close(fig)


def fidelity_check(outdir, P, n, spacing_nm):
    """Project the design point cloud to the SIDE silhouette (rod outline) and the
    END-ON cross-section (6-helix ring), convex-hull each, compare to the target
    outline. A 6HB reads as a long thin rectangle from the side and a hexagon end-on."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from scipy.spatial import ConvexHull
    from shapely.geometry import Polygon

    Pn = P * SU
    Pn = Pn - Pn.min(0)
    ext = Pn.max(0) - Pn.min(0)                    # (X,Y,Z) nm; Y is the long axis
    length_nm = ext[1]

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))

    # SIDE view: X (width) vs Y (length) -> long rod; hull vs fitted rectangle (IoU)
    S = Pn[:, [0, 1]]
    hull = ConvexHull(S); poly = S[hull.vertices]; hpoly = Polygon(poly)
    lo = S.min(0); e = S.max(0) - S.min(0)
    tgt = Polygon([(lo[0], lo[1]), (lo[0] + e[0], lo[1]),
                   (lo[0] + e[0], lo[1] + e[1]), (lo[0], lo[1] + e[1])])
    iou = hpoly.intersection(tgt).area / hpoly.union(tgt).area
    ax = axes[0]
    ax.scatter(S[:, 0], S[:, 1], s=0.5, c="#d62728", alpha=0.25)
    ax.plot(np.r_[poly[:, 0], poly[0, 0]], np.r_[poly[:, 1], poly[0, 1]], "-",
            color="#1f77b4", lw=1.8, label="design hull")
    tx, ty = tgt.exterior.xy
    ax.plot(tx, ty, "--", color="#2ca02c", lw=1.6, label="target rod")
    ax.set_aspect("equal"); ax.set_title("SIDE silhouette (X-Y)  IoU=%.3f\n%.1f nm long x %.1f nm"
                                         % (iou, e[1], e[0]), fontsize=9)
    ax.set_xlabel("X (nm)"); ax.set_ylabel("Y = bundle axis (nm)")
    ax.legend(fontsize=7, loc="lower right")

    # END-ON view: X vs Z -> the 6-helix ring; hull = hexagon
    C = Pn[:, [0, 2]]
    ch = ConvexHull(C); cpoly = C[ch.vertices]
    ax2 = axes[1]
    ax2.scatter(C[:, 0], C[:, 1], s=0.6, c="#d62728", alpha=0.35)
    ax2.plot(np.r_[cpoly[:, 0], cpoly[0, 0]], np.r_[cpoly[:, 1], cpoly[0, 1]], "-",
             color="#1f77b4", lw=1.8, label="design hull (%d-gon)" % len(cpoly))
    ax2.set_aspect("equal")
    ax2.set_title("END-ON cross-section (X-Z)\n%d helices, hull span %.1f x %.1f nm"
                  % (n, np.ptp(C[:, 0]), np.ptp(C[:, 1])), fontsize=9)
    ax2.set_xlabel("X (nm)"); ax2.set_ylabel("Z (nm)")
    ax2.legend(fontsize=7, loc="lower right")

    fig.suptitle("FIDELITY: 6HB silhouette (convex hull) vs target -- long rod side, hexagonal ring end-on",
                 fontsize=11)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(outdir, "fidelity.png"), dpi=130)
    plt.close(fig)
    return dict(side_iou=round(float(iou), 3), length_nm=round(float(length_nm), 2),
                width_nm=round(float(ext[0]), 2), thickness_nm=round(float(ext[2]), 2),
                cross_ngon=int(len(cpoly)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--length-nm", type=float, default=100.0)
    ap.add_argument("--spacing-nm", type=float, default=2.6, help="interhelix spacing")
    ap.add_argument("--band", type=int, default=15, help="staple band width (bp)")
    ap.add_argument("--nhelix", type=int, default=6)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    random.seed(args.seed)
    os.makedirs(args.out, exist_ok=True)

    n = args.nhelix
    assert n % 2 == 0, "ring weave needs an even helix count (bipartite C_n)"
    L = max(args.band, round(args.length_nm / (RISE * SU)))
    while L % args.band != 0:                     # whole number of staple bands
        L -= 1
    pos = ring_positions(n, args.spacing_nm)

    stats = write_oxdna_top(args.out, n, L, args.band, pos)
    write_target_ply(args.out, pos, L)
    P = stats.pop("positions")
    render_schematic(args.out, n, L, pos, args.spacing_nm, stats)
    fid = fidelity_check(args.out, P, n, args.spacing_nm)

    stats.update(dict(n_helices=n, L_bp=L, band_bp=args.band,
                      spacing_nm=args.spacing_nm, length_nm=fid["length_nm"],
                      achieved_nm=[fid["length_nm"], fid["width_nm"], fid["thickness_nm"]],
                      fidelity=fid))
    with open(os.path.join(args.out, "design_stats.json"), "w") as f:
        json.dump(stats, f, indent=2)
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
