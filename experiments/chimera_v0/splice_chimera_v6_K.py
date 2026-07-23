"""Splicer v6 — Phase 3 K-splice on chimera_v4_glued.

chimera_v4_glued has 2 closed scaffold loops:
  - sid=60:  3300 nt (hemi + longest J34 arc) "main loop"
  - sid=131: 424 nt  (15 glued J34 sub-fragments) "fragment loop"

This script merges them via K swap-cuts at the closest contact pairs
between the two loops. K=1: single swap-cut (analogous to v1 splicer
between two separate scaffolds). K=2: two swap-cuts → loop crosses
between hemi/J34 territory twice.

Algorithm:
  1. Identify nt-pairs (one from sid=60, one from sid=131) within 1.5 nm.
  2. Greedy max-spread selection of K pairs.
  3. For each pair: swap-cut. main.next=frag, frag.next=main_old_next, etc.
  4. After K swap-cuts: should be 1 closed loop containing both.

Output: iterations/chimera_v6_K<K>/chimera.{top,oxdna,top}
"""

import argparse
from collections import Counter
from pathlib import Path

import numpy as np

OXDNA_NM = 0.8518
PAIR_MAX_NM = 1.5
import os as _os
SRC = Path(_os.environ.get("V6_SRC", "experiments/chimera_v0/iterations/chimera_v4_glued"))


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
    ap.add_argument("--K", type=int, default=1)
    ap.add_argument("--out-dir", default=None)
    args = ap.parse_args()
    K = args.K
    out = Path(args.out_dir or f"experiments/chimera_v0/iterations/chimera_v6_K{K}")
    out.mkdir(parents=True, exist_ok=True)

    n_nt, n_strands, rows = load_top(SRC / "chimera.top")
    header, conf_rows = load_conf(SRC / "chimera.conf")
    pos = np.array([p for p, _ in conf_rows]) * OXDNA_NM
    print(f"loaded {SRC.name}: {n_nt} nt, {n_strands} strands")

    # Identify the two scaffold loops: walk every strand and find closed loops
    # by checking if the walk returns to start. Pick the two largest CLOSED loops.
    closed_loops: list[tuple[int, int]] = []  # (sid, length)
    seen_strands = set()
    for sid in set(r[0] for r in rows):
        if sid in seen_strands:
            continue
        seen_strands.add(sid)
        idxs = [i for i, r in enumerate(rows) if r[0] == sid]
        # Walk from idxs[0]
        start = idxs[0]
        cur = rows[start][3]
        seq = [start]
        is_circular = False
        while cur != -1 and cur not in seq:
            seq.append(cur)
            cur = rows[cur][3]
        if cur == start:
            is_circular = True
        if is_circular and len(seq) >= 100:  # filter out staples
            closed_loops.append((sid, len(seq)))
    closed_loops.sort(key=lambda x: -x[1])
    print(f"closed scaffold-like loops: {closed_loops[:3]}")
    if len(closed_loops) < 2:
        raise SystemExit("need >= 2 closed loops to merge; found {}".format(len(closed_loops)))
    main_sid, main_len = closed_loops[0]
    frag_sid, frag_len = closed_loops[1]
    print(f"main loop sid={main_sid} (len {main_len})")
    print(f"frag loop sid={frag_sid} (len {frag_len})")

    main_idx = [i for i, r in enumerate(rows) if r[0] == main_sid]
    frag_idx = [i for i, r in enumerate(rows) if r[0] == frag_sid]

    # All cross-loop pairs within PAIR_MAX_NM (main_i, frag_j, dist)
    pairs = []
    for fi in frag_idx:
        d = np.linalg.norm(pos[main_idx] - pos[fi], axis=1)
        k = int(np.argmin(d))
        if d[k] <= PAIR_MAX_NM:
            pairs.append((main_idx[k], fi, float(d[k])))
    pairs.sort(key=lambda x: x[2])
    print(f"cross-loop contact pairs ≤ {PAIR_MAX_NM} nm: {len(pairs)}")
    if not pairs:
        raise SystemExit("no contact pairs — increase PAIR_MAX_NM")

    if K > len(pairs):
        K = len(pairs)
        print(f"  reducing K to {K} (max available pairs)")

    # Smarter selector: for each candidate (M, F), compute the TWO post-swap-cut
    # bond lengths (M→F_next and F→M_next) and pick candidate(s) that minimize
    # the MAX of those. Replaces the closest-contact-only greedy.
    main_walk = walk_loop(rows, main_sid)
    main_pos = {idx: k for k, idx in enumerate(main_walk)}
    pairs = [p for p in pairs if p[0] in main_pos]

    def post_swap_max_bond(M, F):
        M_next = rows[M][3]
        F_next = rows[F][3]
        b1 = float(np.linalg.norm(pos[M] - pos[F_next])) if F_next != -1 else 0.0
        b2 = float(np.linalg.norm(pos[F] - pos[M_next])) if M_next != -1 else 0.0
        return max(b1, b2)

    pairs_with_cost = [(M, F, d, post_swap_max_bond(M, F)) for (M, F, d) in pairs]
    pairs_with_cost.sort(key=lambda x: x[3])  # ascending post-swap max bond
    print(f"top 5 pairs by post-swap-cut max bond:")
    for k, p in enumerate(pairs_with_cost[:5]):
        print(f"  main[{p[0]}] ↔ frag[{p[1]}] contact={p[2]:.2f} post-swap-max={p[3]:.2f} nm")
    chosen = [(p[0], p[1], p[2]) for p in pairs_with_cost[:K]]
    chosen.sort(key=lambda p: main_pos[p[0]])
    print(f"chosen K={K} cross-loop contacts:")
    for c in chosen:
        print(f"  main[{c[0]}] ↔ frag[{c[1]}] dist={c[2]:.2f} nm")

    # Apply K swap-cuts. For each pair (M, F):
    #   Before: M → M_next  AND  F → F_next  (each within their own loop)
    #   After:  M → F_next  AND  F → M_next  (loops merge across this cut)
    # After K cuts on TWO closed loops, you get back to ONE closed loop iff K is ODD.
    # If K is even, you stay at TWO loops. So for proper merge, use K odd.
    if K % 2 == 0:
        print(f"  WARNING: K={K} is even — two closed loops will remain merged-then-split. Try K odd for single-loop merge.")

    bond_lens = []
    for (M, F, _) in chosen:
        M_next = rows[M][3]
        F_next = rows[F][3]
        # M.next = F_next
        sid, base, prev, _ = rows[M]
        rows[M] = [sid, base, prev, F_next]
        # F.next = M_next
        sid, base, prev, _ = rows[F]
        rows[F] = [sid, base, prev, M_next]
        # F_next.prev = M
        if F_next != -1:
            sid, base, _, nxt = rows[F_next]
            rows[F_next] = [sid, base, M, nxt]
        # M_next.prev = F
        if M_next != -1:
            sid, base, _, nxt = rows[M_next]
            rows[M_next] = [sid, base, F, nxt]
        bond_lens.append(float(np.linalg.norm(pos[M] - pos[F_next] if F_next != -1 else pos[M])))
        bond_lens.append(float(np.linalg.norm(pos[F] - pos[M_next] if M_next != -1 else pos[F])))

    # Unify strand IDs: rename frag_sid → main_sid for all visited fragment nt
    # (since they're now part of the same scaffold loop topologically)
    if K >= 1:
        for i, r in enumerate(rows):
            if r[0] == frag_sid:
                rows[i] = [main_sid, r[1], r[2], r[3]]

    print(f"swap-cut bond lengths: {[f'{b:.2f}' for b in bond_lens]} nm")
    print(f"  max bond now: {max(bond_lens):.2f} nm (vs v4 ~34 nm)")

    # Verify
    visited = set()
    comps = []
    for i in [j for j, r in enumerate(rows) if r[0] == main_sid]:
        if i in visited:
            continue
        cur, path = i, []
        while cur != -1 and cur not in visited:
            visited.add(cur)
            path.append(cur)
            cur = rows[cur][3]
        comps.append((len(path), cur == i))
    print(f"after K={K} swap-cuts on 2 loops: scaffold components = {len(comps)}")
    for k, (l, circ) in enumerate(comps[:3]):
        print(f"  comp{k}: len={l} circular={circ}")

    n_strands_new = len(set(r[0] for r in rows))
    with open(out / "chimera.top", "w") as f:
        f.write(f"{n_nt} {n_strands_new}\n")
        for sid, b, prev, nxt in rows:
            f.write(f"{sid} {b} {prev} {nxt}\n")
    for fn in ("chimera.conf", "chimera.oxdna"):
        with open(out / fn, "w") as f:
            for h in header:
                f.write(h + "\n")
            for p, rest in conf_rows:
                f.write(f"{p[0]} {p[1]} {p[2]} {rest}\n")
    print(f"wrote {out}/chimera.{{top,conf,oxdna}}")


if __name__ == "__main__":
    main()
