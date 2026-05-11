"""Splicer v5 — K-contact-node routing on raw hemi + raw J34.

Heuristic Phase 2-3: instead of v1's single-point splice, use K contact-node
splices spread around the equator so the scaffold genuinely alternates hemi
↔ J34 territory K times.

Operates on RAW hemi + RAW J34 (each closed-gap → single closed loop), not on
v4 (which has fragmented dome scaffold and would force re-gluing).
Trade-off: J34 stays full sphere (lower-half geometry overlaps hemi). This
isolates the routing heuristic from the trim-vs-no-trim question.

Algorithm (K=2 example):
  - Pick 2 contact-node candidates spread around equator
  - For each (cA, cB): cut hemi at H_a, H_b and J34 at D_a, D_b
  - Reconnect: H_a → D_a → ... → D_b → H_b → ...(hemi continues)... → H_a
  - One closed loop alternating hemi ↔ J34 territory
"""

import argparse
import csv
from collections import Counter
from pathlib import Path

import numpy as np

OXDNA_NM = 0.8518


def load_top(p):
    with open(p) as f:
        h = f.readline().strip().split()
        n_nt, n_strands = int(h[0]), int(h[1])
        rows = []
        for line in f:
            v = line.strip().split()
            if len(v) >= 4:
                rows.append([int(v[0]), v[1], int(v[2]), int(v[3])])
    return n_nt, n_strands, rows


def load_conf(p):
    h = []
    rows = []
    with open(p) as f:
        for i, line in enumerate(f):
            if i < 3:
                h.append(line.rstrip("\n"))
                continue
            v = line.rstrip("\n").split()
            if len(v) >= 3:
                pos = np.array([float(v[0]), float(v[1]), float(v[2])])
                rest = " ".join(v[3:])
                rows.append((pos, rest))
    return h, rows


def identify_scaffold_strand(rows):
    return Counter(r[0] for r in rows).most_common(1)[0][0]


def close_scaffold_gap(rows, sid):
    e5 = [i for i, r in enumerate(rows) if r[0] == sid and r[3] == -1]
    e3 = [i for i, r in enumerate(rows) if r[0] == sid and r[2] == -1]
    if len(e5) == 1 and len(e3) == 1:
        a, b = e5[0], e3[0]
        rows[a] = [rows[a][0], rows[a][1], rows[a][2], b]
        rows[b] = [rows[b][0], rows[b][1], a, rows[b][3]]


def walk_loop(rows, sid):
    indices = [i for i, r in enumerate(rows) if r[0] == sid]
    start = indices[0]
    seq = [start]
    cur = rows[start][3]
    while cur != -1 and cur != start:
        seq.append(cur)
        cur = rows[cur][3]
    return seq


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hemi-conf", default="experiments/chimera_v0/iterations/dnaxis_hemi/hemisphere.conf")
    ap.add_argument("--hemi-top",  default="experiments/chimera_v0/iterations/dnaxis_hemi/hemisphere.top")
    ap.add_argument("--j34-oxdna", default="experiments/chimera_v0/iterations/j34_singleXO/22_pentagonal_orthobirotunda_(J34)_33_scaf_full_M13_singleXOVs_2026-05-03.cndo.oxdna")
    ap.add_argument("--j34-top",   default="experiments/chimera_v0/iterations/j34_singleXO/22_pentagonal_orthobirotunda_(J34)_33_scaf_full_M13_singleXOVs_2026-05-03.cndo.top")
    ap.add_argument("--K", type=int, default=2, help="number of contact-node splices (must be even ≥ 2)")
    ap.add_argument("--out-dir", default=None)
    args = ap.parse_args()

    if args.K % 2 != 0:
        print(f"Warning: K={args.K} is odd; rounding down to {args.K - 1}")
        args.K -= 1

    out = Path(args.out_dir or f"experiments/chimera_v0/iterations/chimera_v5_K{args.K}")
    out.mkdir(parents=True, exist_ok=True)

    hN, hS, h_top = load_top(args.hemi_top)
    h_header, h_conf = load_conf(args.hemi_conf)
    print(f"hemi: {hN} nt, {hS} strands")
    jN, jS, j_top = load_top(args.j34_top)
    _, j_conf = load_conf(args.j34_oxdna)
    print(f"J34: {jN} nt, {jS} strands")

    # Flip hemi z, close hemi scaffold gap
    h_conf = [(np.array([p[0], p[1], -p[2]]), r) for p, r in h_conf]
    h_scaf_sid = identify_scaffold_strand(h_top)
    close_scaffold_gap(h_top, h_scaf_sid)
    j_scaf_sid = identify_scaffold_strand(j_top)
    close_scaffold_gap(j_top, j_scaf_sid)

    # Translate J34 so its z_min lands at hemi z_max (≈0.5)
    h_zmax = max(p[2] for p, _ in h_conf) * OXDNA_NM
    j_zmin_orig = min(p[2] for p, _ in j_conf) * OXDNA_NM
    dz_ox = (h_zmax - j_zmin_orig) / OXDNA_NM
    j_conf = [(np.array([p[0], p[1], p[2] + dz_ox]), r) for p, r in j_conf]

    # MERGE topologies: hemi keeps indices 0..hN-1, J34 offset by hN
    new_rows: list[list] = [list(r) for r in h_top]
    for r in j_top:
        sid, base, prev, nxt = r
        merged_sid = h_scaf_sid if sid == j_scaf_sid else sid + hS
        new_prev = prev + hN if prev != -1 else -1
        new_next = nxt + hN if nxt != -1 else -1
        new_rows.append([merged_sid, base, new_prev, new_next])
    pos = np.array([p for p, _ in (h_conf + j_conf)]) * OXDNA_NM

    # Identify K contact-pairs at the equator. Hemi rim = hemi nt with z near
    # h_zmax; J34 waist = J34 nt with z near h_zmax (its translated z_min).
    BAND = 2.0
    splice_z = (h_zmax + min(p[2] for p, _ in j_conf) * OXDNA_NM) / 2
    hemi_rim = [i for i in range(hN)
                if abs(pos[i, 2] - splice_z) <= BAND
                and new_rows[i][0] == h_scaf_sid]
    dome_floor = [i for i in range(hN, hN + jN)
                  if abs(pos[i, 2] - splice_z) <= BAND
                  and new_rows[i][0] == h_scaf_sid]  # h_scaf_sid because J34 scaf merged
    print(f"  hemi rim scaf nt:   {len(hemi_rim)}")
    print(f"  dome floor scaf nt: {len(dome_floor)}")

    # Pair: for each hemi rim nt, find nearest dome floor nt within 1.5 nm
    pairs = []
    for hi in hemi_rim:
        d = np.linalg.norm(pos[dome_floor] - pos[hi], axis=1)
        if len(d) == 0:
            continue
        k = int(np.argmin(d))
        if d[k] <= 1.5:
            pairs.append({"hemi_idx": hi, "dome_idx": dome_floor[k], "dist": float(d[k])})
    pairs.sort(key=lambda p: p["dist"])
    print(f"  contact pairs (≤1.5 nm): {len(pairs)}")

    if args.K > len(pairs):
        raise SystemExit(f"K={args.K} > pairs {len(pairs)}")

    # Walk hemi scaffold for max-spread selection
    hemi_walk = [i for i in walk_loop(new_rows, h_scaf_sid) if i < hN]
    walk_pos = {idx: k for k, idx in enumerate(hemi_walk)}
    L = len(hemi_walk)
    pairs = [p for p in pairs if p["hemi_idx"] in walk_pos]
    pairs.sort(key=lambda p: walk_pos[p["hemi_idx"]])

    # Greedy max-spread K
    chosen = [pairs[0]]
    while len(chosen) < args.K:
        best, best_d = None, -1
        for p in pairs:
            if p in chosen:
                continue
            md = min(min(
                abs(walk_pos[p["hemi_idx"]] - walk_pos[c["hemi_idx"]]),
                L - abs(walk_pos[p["hemi_idx"]] - walk_pos[c["hemi_idx"]]),
            ) for c in chosen)
            if md > best_d:
                best_d, best = md, p
        chosen.append(best)
    chosen.sort(key=lambda p: walk_pos[p["hemi_idx"]])
    print(f"chosen {args.K} contacts (hemi walk-order spread):")
    for c in chosen:
        print(f"  hemi[{c['hemi_idx']}] ↔ dome[{c['dome_idx']}] dist={c['dist']:.2f} nm")

    # K-splice: pair contacts (cA, cB), (cC, cD), ... — each PAIR makes one
    # alternating excursion. Cut hemi between H_a→H_a.next and H_b→H_b.next;
    # cut J34 between D_a→D_a.next and D_b→D_b.next; reconnect to form one
    # loop traversing hemi(...→H_a) → J34(D_a→...→D_b) → hemi(H_b.next→...→H_a.next... wait)
    #
    # Cleaner: 4-way swap-cut for each pair.
    #   Before: H_a→H_an, H_b→H_bn, D_a→D_an, D_b→D_bn (4 backbone bonds)
    #   After:  H_a→D_a, D_an→H_b, H_bn→D_b, D_bn→H_an
    # This ensures alternation: hemi ... → H_a → D_a → (J34) → D_b → H_bn → (hemi) → ...
    # Wait this doesn't cleanly form one loop. Let me try a known-working pattern:
    #   2-pair (K=2) is essentially what v4's single-cut does but with TWO chosen
    #   crossings: 1st at (H_a, D_a) and 2nd at (H_b, D_b). Reconnect:
    #   H_a→D_a, D_a's "other end" walking back D_b→H_b, then continue hemi.
    # Simplest 2-cut formulation:
    #   Cut hemi link H_a → H_an. Cut J34 link D_a → D_an.
    #   Cut hemi link H_b → H_bn. Cut J34 link D_b → D_bn.
    #   Reconnect: H_a→D_a, D_an→H_bn, H_b→D_b, D_bn→H_an.
    bond_lens = []
    for i in range(0, args.K, 2):
        cA, cB = chosen[i], chosen[i + 1]
        H_a, D_a = cA["hemi_idx"], cA["dome_idx"]
        H_b, D_b = cB["hemi_idx"], cB["dome_idx"]
        H_an = new_rows[H_a][3]
        H_bn = new_rows[H_b][3]
        D_an = new_rows[D_a][3]
        D_bn = new_rows[D_b][3]

        def relink(u, v):
            sid, base, prev, _ = new_rows[u]
            new_rows[u] = [sid, base, prev, v]
            if v != -1:
                sid, base, _, nxt = new_rows[v]
                new_rows[v] = [sid, base, u, nxt]
            bond_lens.append(float(np.linalg.norm(pos[u] - pos[v]) if v != -1 else 0))

        relink(H_a, D_a)
        relink(D_an, H_bn) if D_an != -1 and H_bn != -1 else None
        relink(H_b, D_b)
        relink(D_bn, H_an) if D_bn != -1 and H_an != -1 else None

    print(f"K-splice bond lengths: {[f'{b:.2f}' for b in bond_lens]} nm")
    print(f"  total {sum(bond_lens):.2f} nm | mean {np.mean(bond_lens):.2f} nm")

    # Verify scaffold connectivity
    visited = set()
    comps = []
    indices = [i for i, r in enumerate(new_rows) if r[0] == h_scaf_sid]
    for s in indices:
        if s in visited:
            continue
        path = []
        cur = s
        while cur != -1 and cur not in visited:
            visited.add(cur)
            path.append(cur)
            cur = new_rows[cur][3]
        comps.append((len(path), cur == s))
    print(f"after K={args.K} splice: scaffold components = {len(comps)}")
    longest = max(comps, key=lambda x: x[0])
    print(f"  longest comp len={longest[0]} circular={longest[1]}")

    # Write
    n_strands = len(set(r[0] for r in new_rows))
    new_conf = h_conf + j_conf
    xs = [p[0] for p, _ in new_conf]
    ys = [p[1] for p, _ in new_conf]
    zs = [p[2] for p, _ in new_conf]
    box = max(max(xs)-min(xs), max(ys)-min(ys), max(zs)-min(zs)) * 1.2
    header = ["t = 0", f"b = {box:.6f} {box:.6f} {box:.6f}", "E = 0.000000 0.000000 0.000000"]
    with open(out / "chimera.top", "w") as f:
        f.write(f"{len(new_rows)} {n_strands}\n")
        for sid, b, prev, nxt in new_rows:
            f.write(f"{sid} {b} {prev} {nxt}\n")
    for fn in ("chimera.conf", "chimera.oxdna"):
        with open(out / fn, "w") as f:
            for h in header:
                f.write(h + "\n")
            for p, rest in new_conf:
                f.write(f"{p[0]} {p[1]} {p[2]} {rest}\n")
    print(f"wrote {out}/chimera.{{top,conf,oxdna}}")


if __name__ == "__main__":
    main()
