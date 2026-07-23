#!/usr/bin/env python3
"""rebreak_staples.py — split over-long staples in an oxDNA topology so every staple is < max_len nt
(PI 2026-06-09: condense staples below 60 nt for synthesis price/feasibility).

pyDAEDALUS DX routing emits a few long vertex staples (e.g. 81 nt) even on uniform low-degree meshes.
Splitting a long staple at an internal backbone bond into two shorter staples is standard DNA-origami
practice (origami staples are nicked everywhere already) — it does NOT move any nucleotide, so the
.oxdna conf is untouched; only the topology connectivity changes. The scaffold strand is never split.

Mechanics: a strand is a chain linked by 3'/5' neighbor indices (cols: strand base 3'nbr 5'nbr).
To sever the bond between chain position k-1 (5'-side) and k: set nt[k-1].5'=-1 and nt[k].3'=-1, then
give nt[k:] a fresh strand id. For a staple of length L we cut into ceil(L/max_len) near-equal pieces.

Usage: rebreak_staples.py --top in.top --out out.top [--max-len 60] [--seq-out seqs.csv]
"""
import argparse
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-len", type=int, default=60)
    ap.add_argument("--seq-out")
    a = ap.parse_args()

    lines = Path(a.top).read_text().splitlines()
    n_nt, n_strands = map(int, lines[0].split()[:2])
    # nt[i] = [strand, base, n3, n5]; index i == line order (oxDNA matches conf by order)
    nt = []
    for ln in lines[1:]:
        p = ln.split()
        nt.append([int(p[0]), p[1], int(p[2]), int(p[3])])
    assert len(nt) == n_nt

    # group nucleotide indices by strand; scaffold = the longest strand (never split)
    from collections import defaultdict
    members = defaultdict(list)
    for i, x in enumerate(nt):
        members[x[0]].append(i)
    scaffold = max(members, key=lambda s: len(members[s]))

    def chain_order(idxs):
        """order a strand's nt indices 3'->5' (start where 3'nbr == -1)."""
        idxset = set(idxs)
        start = next((i for i in idxs if nt[i][2] == -1), idxs[0])
        order, cur, seen = [], start, set()
        while cur != -1 and cur in idxset and cur not in seen:
            order.append(cur); seen.add(cur); cur = nt[cur][3]      # follow 5' neighbor
        # if traversal didn't cover all (defensive), append leftovers
        for i in idxs:
            if i not in seen:
                order.append(i)
        return order

    next_id = max(members) + 1
    n_split = 0
    long_before = 0
    for s, idxs in list(members.items()):
        if s == scaffold or len(idxs) <= a.max_len:
            continue
        long_before += 1
        order = chain_order(idxs)
        L = len(order)
        import math
        pieces = math.ceil(L / a.max_len)
        cut = [round(L * k / pieces) for k in range(1, pieces)]      # internal cut positions
        for c in cut:
            prev, here = order[c - 1], order[c]
            nt[prev][3] = -1          # 5' end of upstream piece
            nt[here][2] = -1          # 3' end of downstream piece
        # assign new strand ids to each downstream segment
        seg_id = s
        for pos in range(L):
            if pos in cut:
                seg_id = next_id; next_id += 1
                n_split += 1
            nt[order[pos]][0] = seg_id

    new_strands = len({x[0] for x in nt})
    out = [f"{n_nt} {new_strands}"]
    for x in nt:
        out.append(f"{x[0]} {x[1]} {x[2]} {x[3]}")
    Path(a.out).write_text("\n".join(out) + "\n")

    # report resulting staple-length distribution
    from collections import Counter
    cnt = Counter(x[0] for x in nt)
    stap = sorted(v for k, v in cnt.items() if k != scaffold)
    print(f"long staples (>{a.max_len}) before: {long_before}; cuts made: {n_split}")
    print(f"strands {n_strands} -> {new_strands}; scaffold {cnt[scaffold]} nt; "
          f"staples {len(stap)} len {min(stap)}-{max(stap)} dist {dict(sorted(Counter(stap).items()))}")

    if a.seq_out:
        # emit per-staple sequence (5'->3') for synthesis
        rows = []
        for s, idxs in defaultdict(list, {k: [i for i, x in enumerate(nt) if x[0] == k]
                                          for k in set(x[0] for x in nt)}).items():
            if s == scaffold:
                continue
            # order 3'->5' then reverse to 5'->3'
            idxset = set(idxs); start = next((i for i in idxs if nt[i][2] == -1), idxs[0])
            order, cur, seen = [], start, set()
            while cur != -1 and cur in idxset and cur not in seen:
                order.append(cur); seen.add(cur); cur = nt[cur][3]
            seq = "".join(nt[i][1] for i in reversed(order))
            rows.append((s, len(seq), seq))
        with open(a.seq_out, "w") as f:
            f.write("strand,length,sequence_5to3\n")
            for s, L, seq in sorted(rows):
                f.write(f"{s},{L},{seq}\n")
        print(f"wrote {a.seq_out} ({len(rows)} staples)")


if __name__ == "__main__":
    main()
