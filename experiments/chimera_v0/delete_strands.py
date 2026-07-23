#!/usr/bin/env python3
"""AFK63-T3: drop specified strands from a chimera .top + .conf pair.

Subtractive simplification per PI directive 2026-05-28 ("simplify if staple
placement is the problem"): the T2 diagnostic showed the shed staples are the
SHORT, SINGLE-DOMAIN, NEAR-SEAM ones. Remove them and see whether the structure
holds — testing "were these staples dead weight / perturbation sources, or
necessary anchors?".

Usage:
  python delete_strands.py --top T.top --conf C.oxdna --drop 1,3,4,5,6 \
      --out-top OUT.top --out-conf OUT.oxdna

Topology surgery:
  1. Drop nt rows whose strand_id in --drop.
  2. Rewrite prev/next pointers to map old nt indices -> new (kept-only) indices.
  3. Renumber remaining strand_ids consecutively (1..N).
  4. Rewrite header (n_nt, n_strands).
  5. Filter .conf to keep only the same nt rows in the same order.

Scaffold connectivity is preserved (scaffold strand is never dropped — its
strand_id should not appear in --drop). Single closed scaffold loop is preserved.
"""
import argparse
from collections import Counter
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", required=True)
    ap.add_argument("--conf", required=True)
    ap.add_argument("--drop", required=True,
                    help="comma-separated strand IDs to delete, e.g. 1,3,4,5,6")
    ap.add_argument("--out-top", required=True)
    ap.add_argument("--out-conf", required=True)
    args = ap.parse_args()

    drop = {int(s) for s in args.drop.split(",") if s.strip()}

    # ---- load top ----
    with open(args.top) as f:
        _header = f.readline()   # consume, we rebuild it below
        rows = []   # (strand_id, base, prev, next)  -- raw
        for line in f:
            v = line.split()
            if len(v) >= 4:
                rows.append((int(v[0]), v[1], int(v[2]), int(v[3])))
    n_nt_old = len(rows)
    sid_counts = Counter(r[0] for r in rows)
    scaf_id = max(sid_counts.items(), key=lambda kv: kv[1])[0]
    if scaf_id in drop:
        raise SystemExit(f"refuse to drop scaffold strand {scaf_id}")
    print(f"input: {n_nt_old} nt, {len(sid_counts)} strands; scaffold = strand {scaf_id}")

    keep_mask = [r[0] not in drop for r in rows]
    n_keep = sum(keep_mask)
    n_drop = n_nt_old - n_keep
    dropped_strands = sorted([s for s in sid_counts if s in drop])
    if not dropped_strands:
        print(f"WARNING: no strands matched --drop {sorted(drop)} (existing: {sorted(sid_counts)})")
    print(f"dropping strands {dropped_strands} ({n_drop} nt); keeping {n_keep} nt")

    # build old_idx -> new_idx map
    new_idx = {}
    j = 0
    for i, keep in enumerate(keep_mask):
        if keep:
            new_idx[i] = j
            j += 1
    # remap a pointer: kept->new_idx, dropped or -1 -> -1
    def remap(p):
        return new_idx.get(p, -1) if p >= 0 else -1

    # consecutive strand renumber for kept rows
    kept_sids_in_order = []
    seen = {}
    next_sid = 1
    for i, r in enumerate(rows):
        if not keep_mask[i]:
            continue
        s = r[0]
        if s not in seen:
            seen[s] = next_sid
            next_sid += 1
            kept_sids_in_order.append(s)
    n_strands_new = len(seen)

    # write new .top
    out_top_lines = [f"{n_keep} {n_strands_new}\n"]
    for i, r in enumerate(rows):
        if not keep_mask[i]:
            continue
        sid, base, prev, nxt = r
        out_top_lines.append(f"{seen[sid]} {base} {remap(prev)} {remap(nxt)}\n")
    Path(args.out_top).write_text("".join(out_top_lines))
    print(f"wrote {args.out_top}  ({n_keep} nt, {n_strands_new} strands)")

    # ---- filter .conf in the same order ----
    with open(args.conf) as f:
        c_header = [next(f) for _ in range(3)]
        c_rows = []
        for line in f:
            if line.strip():
                c_rows.append(line)
    if len(c_rows) < n_nt_old:
        raise SystemExit(f"conf has fewer rows ({len(c_rows)}) than top ({n_nt_old})")
    kept_rows = [c_rows[i] for i in range(n_nt_old) if keep_mask[i]]
    Path(args.out_conf).write_text("".join(c_header) + "".join(kept_rows))
    print(f"wrote {args.out_conf} ({len(kept_rows)} nt)")


if __name__ == "__main__":
    main()
