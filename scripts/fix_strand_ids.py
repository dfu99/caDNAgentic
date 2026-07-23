#!/usr/bin/env python3
"""Renumber strand IDs in a chimera.top to be CONTIGUOUS 1..N.

ROOT CAUSE (found 2026-06-27): the chimera splicer (splice_chimera_v12_auto.py)
merges two independently-routed shapes and renumbers strand IDs, which leaves GAPS
(e.g. octa(+)tetra has 34 strands but IDs span 1..47). oxDNA allocates/indexes
strand arrays by ID; the gaps cause out-of-bounds memory access -> the CPU-min stage
dies with SIGSEGV / munmap_chunk during particle setup, before any step. ~89% of the
heterogeneous designs (313/352) carry this. Verified: 46/46 batch-1 crashers are
non-contiguous, 9/9 successes are contiguous, and remapping to 1..N makes the crasher
relax cleanly with NO coordinate/topology change (positions, bonds, bases untouched).

This is a pure relabel of column 0 (strand id), order-preserving (first appearance ->
1,2,3,...). The oxDNA topology header's strand count is rewritten to the true count.

Usage: fix_strand_ids.py DESIGN_DIR_or_top [--check]
  --check : only report whether contiguous; do not modify.
Backs up the original to <name>.top.noncontig before overwriting.
"""
import os, sys

def load(top):
    lines = open(top).read().splitlines()
    body = [l.split() for l in lines[1:] if l.strip()]
    return lines[0], body

def is_contiguous(body):
    ids = [int(r[0]) for r in body]
    u = sorted(set(ids))
    return u == list(range(u[0], u[-1] + 1)) and u[0] == 1, u

def main():
    p = sys.argv[1]
    top = p if p.endswith(".top") else os.path.join(p, "chimera.top")
    _, body = load(top)
    ok, u = is_contiguous(body)
    if "--check" in sys.argv:
        print("%s: %s (strands=%d, id range %d..%d)"
              % (os.path.basename(os.path.dirname(top)) or top,
                 "contiguous" if ok else "NON-CONTIGUOUS", len(u), u[0], u[-1]))
        return 0 if ok else 1
    if ok:
        print("%s: already contiguous (%d strands)" % (top, len(u)))
        return 0
    # order-preserving remap to 1..N
    order, seen = [], set()
    for r in body:
        s = int(r[0])
        if s not in seen:
            seen.add(s); order.append(s)
    remap = {s: i + 1 for i, s in enumerate(order)}
    for r in body:
        r[0] = str(remap[int(r[0])])
    bak = top + ".noncontig"
    if not os.path.exists(bak):
        os.rename(top, bak)
    else:
        os.remove(top)
    with open(top, "w") as f:
        f.write("%d %d\n" % (len(body), len(order)))
        for r in body:
            f.write(" ".join(r) + "\n")
    print("%s: remapped %d strands to contiguous 1..%d (was max id %d)"
          % (os.path.basename(os.path.dirname(top)) or top, len(order), len(order), max(order)))
    return 0

if __name__ == "__main__":
    sys.exit(main())
