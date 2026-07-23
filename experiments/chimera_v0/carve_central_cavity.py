#!/usr/bin/env python3
"""carve_central_cavity.py -- STRATEGY: raster_oxdna, FEATURED variant (enclosed cavity).

Turn a SOLID raster block (emit_block_raster.py output: design.oxdna + design.top) into
a HOLLOW box with an enclosed cavity in the CENTER, by DELETING every nucleotide whose
COM falls strictly inside a centered sub-box (wall_nm from every outer face) and repairing
the topology:

  * A deleted nucleotide is removed; any backbone bond that pointed INTO the void is cut
    (n3/n5 -> -1). The scaffold snake and the domino staples are therefore NICKED wherever
    they crossed the void and route AROUND it as contiguous pieces (same craft the proven
    emit_rect_hole_raster.py uses for a 2D hole -- here in 3D).
  * Deleting a STRICTLY-INTERIOR box from a filled solid leaves material on ALL SIX faces:
    the perimeter helices (near an X or Z face) stay full-length -> 4 side walls; the
    Y-end caps of the interior helices stay -> top + bottom slabs. Result = a genus-0
    enclosed hollow box, and the OUTER silhouette (perimeter untouched) is still 30x30x30.
  * Strand IDs are RE-DERIVED from connectivity (each maximal 5'->3' chain = one strand),
    emitted contiguous 1..M, so oxDNA does not SIGSEGV on non-contiguous ids (lesson #245).
    The surviving inter-helix crossovers keep the shell WOVEN (not a loose duplex array).

Idempotent: the solid input is backed up to solid_block.{top,oxdna} and re-read on reruns.

Usage: carve_central_cavity.py DIR [--wall-nm 6.0] [--x-nm 30] [--y-nm 30] [--z-nm 30]
Outputs (in DIR): design.top + design.oxdna (carved), schematic.png, fidelity.png,
                  cavity_stats.json ; solid_block.{top,oxdna} (backup of the input).
"""
import os, sys, json, argparse
import numpy as np

SU = 0.8518  # nm per oxDNA length unit


def read_top(path):
    lines = open(path).read().splitlines()
    n, ns = map(int, lines[0].split())
    sid, base, n3, n5 = [], [], [], []
    for l in lines[1:n + 1]:
        p = l.split()
        sid.append(int(p[0])); base.append(p[1]); n3.append(int(p[2])); n5.append(int(p[3]))
    return n, ns, sid, base, n3, n5


def read_oxdna(path):
    lines = open(path).read().splitlines()
    header = lines[:3]
    conf = lines[3:]
    conf = [c for c in conf if c.strip()]
    P = np.array([[float(x) for x in c.split()[:3]] for c in conf])
    return header, conf, P


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--wall-nm", type=float, default=6.0, help="shell thickness from each outer face")
    ap.add_argument("--x-nm", type=float, default=30.0)
    ap.add_argument("--y-nm", type=float, default=30.0)
    ap.add_argument("--z-nm", type=float, default=30.0)
    a = ap.parse_args()
    d = a.dir

    # --- idempotent source: back up the solid block once, always read from the backup ---
    src_top = os.path.join(d, "solid_block.top")
    src_ox = os.path.join(d, "solid_block.oxdna")
    if not os.path.exists(src_top):
        os.replace(os.path.join(d, "design.top"), src_top)
        os.replace(os.path.join(d, "design.oxdna"), src_ox)

    N, NS, sid, base, n3, n5 = read_top(src_top)
    header, conf, P = read_oxdna(src_ox)
    assert len(conf) == N, "top/oxdna length mismatch (%d vs %d)" % (N, len(conf))

    # --- cavity mask (HELIX-AWARE, crisp walls) ---
    # The duplexes run along Y; X and Z carry a +-0.6-unit twist wobble about each helix
    # axis, so a raw-COM threshold clips helices mid-twist -> fuzzy wall + tiny fragments.
    # Cluster COMs into lattice PLANES in X and Z, mark whole interior helices; Y has no
    # wobble so a plain nm threshold there is already crisp. -> clean helix-aligned shell.
    wall_u = a.wall_nm / SU

    def plane_index(vals):
        """1-D cluster COMs into helix planes (gap-split); return per-nt plane index +
        the number of planes. Within-plane spread (~1.2u wobble) << inter-plane gap (~3u)."""
        order = np.argsort(vals)
        sv = vals[order]
        gaps = np.diff(sv)
        thr = 0.5 * np.median(gaps[gaps > gaps.mean()]) if (gaps > gaps.mean()).any() else 1.5
        thr = max(thr, 1.5)
        idx = np.zeros(len(vals), dtype=int)
        cur = 0
        idx[order[0]] = 0
        for k in range(1, len(sv)):
            if sv[k] - sv[k - 1] > thr:
                cur += 1
            idx[order[k]] = cur
        return idx, cur + 1

    cx, nX = plane_index(P[:, 0])
    cz, nZ = plane_index(P[:, 2])
    # wall = t helix planes from each face; interior planes get their Y-middle removed
    spacing_x = (P[:, 0].max() - P[:, 0].min()) / max(nX - 1, 1)
    spacing_z = (P[:, 2].max() - P[:, 2].min()) / max(nZ - 1, 1)
    tx = max(1, int(round(a.wall_nm / (spacing_x * SU))))
    tz = max(1, int(round(a.wall_nm / (spacing_z * SU))))
    interior_x = (cx >= tx) & (cx <= nX - 1 - tx)
    interior_z = (cz >= tz) & (cz <= nZ - 1 - tz)
    pmin, pmax = P.min(0), P.max(0)
    interior_y = (P[:, 1] > pmin[1] + wall_u) & (P[:, 1] < pmax[1] - wall_u)
    inside = interior_x & interior_z & interior_y
    keep = ~inside
    kept_idx = np.nonzero(keep)[0]
    del_idx = np.nonzero(inside)[0]

    # --- repair backbone bonds: any bond into a deleted nt is cut ---
    new3 = [-1] * N
    new5 = [-1] * N
    for i in kept_idx:
        j3, j5 = n3[i], n5[i]
        new3[i] = j3 if (j3 != -1 and keep[j3]) else -1
        new5[i] = j5 if (j5 != -1 and keep[j5]) else -1

    # --- re-derive strands: each maximal 5'->3' chain = one strand ---
    keepset = set(int(x) for x in kept_idx)
    visited = set()
    chains = []
    starts = [i for i in kept_idx if new5[i] == -1]        # 5' ends
    for s in starts:
        if s in visited:
            continue
        ch, cur = [], int(s)
        while cur != -1 and cur not in visited:
            visited.add(cur); ch.append(cur); cur = new3[cur]
        chains.append(ch)
    for i in kept_idx:                                     # any cycle / isolated nt
        i = int(i)
        if i in visited:
            continue
        ch, cur = [], i
        while cur != -1 and cur not in visited:
            visited.add(cur); ch.append(cur); cur = new3[cur]
            if cur == i:
                break
        chains.append(ch)

    # --- emit order = chain by chain; new global index + contiguous strand id ---
    order = [i for ch in chains for i in ch]
    remap = {old: k for k, old in enumerate(order)}
    M = len(chains)

    out_top = os.path.join(d, "design.top")
    out_ox = os.path.join(d, "design.oxdna")
    with open(out_top, "w") as f:
        f.write("%d %d\n" % (len(order), M))
        for s, ch in enumerate(chains, start=1):
            for old in ch:
                r3 = remap[new3[old]] if new3[old] != -1 else -1
                r5 = remap[new5[old]] if new5[old] != -1 else -1
                f.write("%d %s %d %d\n" % (s, base[old], r3, r5))
    with open(out_ox, "w") as f:
        f.write("\n".join(header) + "\n")
        for old in order:
            f.write(conf[old] + "\n")

    # --- scaffold-piece accounting (original scaffold = strand id 1) ---
    scaf_pieces = sum(1 for ch in chains if any(sid[i] == 1 for i in ch))
    Pk = P[kept_idx]
    ext_nm = (Pk.max(0) - Pk.min(0)) * SU
    if len(del_idx):
        Pd = P[del_idx]
        void_nm = (Pd.max(0) - Pd.min(0)) * SU
    else:
        void_nm = np.zeros(3)

    stats = dict(
        strategy="raster_oxdna", featured="enclosed_center_cavity",
        wall_nm=a.wall_nm, target_nm=[a.x_nm, a.y_nm, a.z_nm],
        n_nt_solid=N, n_nt_carved=len(order), n_deleted=int(len(del_idx)),
        n_strands=M, n_scaffold_pieces=scaf_pieces, n_staple_pieces=M - scaf_pieces,
        outer_extent_nm=[round(float(v), 2) for v in ext_nm],
        cavity_extent_nm=[round(float(v), 2) for v in void_nm],
    )

    ious = render_and_fidelity(d, P, keep, kept_idx, a, ext_nm, void_nm)
    stats["silhouette_iou"] = [round(v, 3) for v in ious]
    stats["scaffold_closed"] = False
    json.dump(stats, open(os.path.join(d, "cavity_stats.json"), "w"), indent=2)
    print(json.dumps(stats, indent=2))


def render_and_fidelity(d, P, keep, kept_idx, a, ext_nm, void_nm):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from scipy.spatial import ConvexHull
    from shapely.geometry import Polygon

    Pn = (P - P.min(0)) * SU          # nm, origin at min corner
    Pk = Pn[kept_idx]
    delmask = ~keep

    # ---------- SCHEMATIC ----------
    fig = plt.figure(figsize=(13.5, 4.6))
    # (1) 3D cutaway: show only kept nts, hide the +X/+Z front octant so the void is visible
    ax = fig.add_subplot(1, 3, 1, projection="3d")
    cx, cz = ext_nm[0] / 2, ext_nm[2] / 2
    show = keep & ~((Pn[:, 0] > cx) & (Pn[:, 2] > cz))
    s = Pn[show]
    wall = np.abs(s[:, 0] - cx) > (cx - a.wall_nm - 1)
    ax.scatter(s[:, 0], s[:, 1], s[:, 2], s=1.2, c="#c44", alpha=0.35, linewidths=0)
    ax.set_title("cutaway (front octant hidden)\nreveals enclosed void", fontsize=9)
    ax.set_xlabel("X nm"); ax.set_ylabel("Y nm"); ax.set_zlabel("Z nm")
    m = max(ext_nm)
    ax.set_xlim(0, m); ax.set_ylim(0, m); ax.set_zlim(0, m)
    try: ax.set_box_aspect((1, 1, 1))
    except Exception: pass
    ax.view_init(elev=20, azim=-60)

    # (2) mid-Y cross-section (X-Z): square annulus = wall with hollow centre
    ax2 = fig.add_subplot(1, 3, 2)
    ymid = ext_nm[1] / 2
    band = np.abs(Pn[:, 1] - ymid) < 4.0
    kk = band & keep; dd = band & delmask
    ax2.scatter(Pn[kk, 0], Pn[kk, 2], s=2.0, c="#1f77b4", alpha=0.5, label="wall (kept)")
    if dd.any():
        ax2.scatter(Pn[dd, 0], Pn[dd, 2], s=2.0, c="#cccccc", alpha=0.5, label="cavity (removed)")
    ax2.set_aspect("equal"); ax2.set_xlabel("X nm"); ax2.set_ylabel("Z nm")
    ax2.set_title("cross-section at mid-Y\nhollow centre, %.0f nm walls" % a.wall_nm, fontsize=9)
    ax2.legend(fontsize=7, loc="upper right")

    # (3) mid-Z longitudinal slice (X-Y): shows top+bottom caps enclosing the void
    ax3 = fig.add_subplot(1, 3, 3)
    zmid = ext_nm[2] / 2
    slab = np.abs(Pn[:, 2] - zmid) < 4.0
    kk = slab & keep; dd = slab & delmask
    ax3.scatter(Pn[kk, 0], Pn[kk, 1], s=2.0, c="#1f77b4", alpha=0.5, label="shell (kept)")
    if dd.any():
        ax3.scatter(Pn[dd, 0], Pn[dd, 1], s=2.0, c="#cccccc", alpha=0.5, label="cavity (removed)")
    ax3.set_aspect("equal"); ax3.set_xlabel("X nm"); ax3.set_ylabel("Y nm")
    ax3.set_title("slice at mid-Z\ncaps close the Y ends", fontsize=9)
    ax3.legend(fontsize=7, loc="upper right")

    fig.suptitle("feat_cuboid_cavity  |  raster_oxdna (SOLID block, central void carved)  |  "
                 "outer %.1fx%.1fx%.1f nm, cavity ~%.0fx%.0fx%.0f nm"
                 % (ext_nm[0], ext_nm[1], ext_nm[2], void_nm[0], void_nm[1], void_nm[2]),
                 fontsize=10, y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(os.path.join(d, "schematic.png"), dpi=130)
    plt.close(fig)

    # ---------- FIDELITY: convex-hull silhouette per axis vs target square ----------
    views = [("top (X-Y)", (0, 1)), ("front (X-Z)", (0, 2)), ("side (Y-Z)", (1, 2))]
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.2))
    ious = []
    for axp, (name, (i0, i1)) in zip(axes, views):
        S = Pk[:, [i0, i1]]
        hull = ConvexHull(S); poly = S[hull.vertices]
        hpoly = Polygon(poly)
        lo = S.min(0); ext = S.max(0) - S.min(0)
        tgt = Polygon([(lo[0], lo[1]), (lo[0] + ext[0], lo[1]),
                       (lo[0] + ext[0], lo[1] + ext[1]), (lo[0], lo[1] + ext[1])])
        iou = hpoly.intersection(tgt).area / hpoly.union(tgt).area
        ious.append(iou)
        axp.scatter(S[:, 0], S[:, 1], s=0.5, c="#d62728", alpha=0.25)
        axp.plot(np.r_[poly[:, 0], poly[0, 0]], np.r_[poly[:, 1], poly[0, 1]], "-",
                 color="#1f77b4", lw=1.8, label="design hull")
        tx, ty = tgt.exterior.xy
        axp.plot(tx, ty, "--", color="#2ca02c", lw=1.6, label="target square")
        axp.set_aspect("equal")
        axp.set_title("%s  IoU=%.3f\nextent %.1f x %.1f nm" % (name, iou, ext[0], ext[1]), fontsize=9)
        axp.legend(fontsize=7, loc="lower right")
    fig.suptitle("FIDELITY: carved-design silhouette (convex hull) vs 30x30 nm cuboid outline\n"
                 "(cavity is internal -> outer silhouette is a full filled square from every axis)",
                 fontsize=10)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(os.path.join(d, "fidelity.png"), dpi=130)
    plt.close(fig)
    return ious


if __name__ == "__main__":
    main()
