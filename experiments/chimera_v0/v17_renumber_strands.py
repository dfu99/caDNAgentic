#!/usr/bin/env python3
"""V17 — renumber non-consecutive strand IDs in V12b/V16 output.

V12b's merge operation creates gaps in strand IDs (upper-strand IDs get
offset by hS, but the centroid filter drops some, leaving non-consecutive
IDs like [1..21, 23, 28, 29, 33, 34, 40, 41, 42] for 29 strands).
oxDNA requires sequential 1..n_strands IDs and crashes on non-consecutive.

V17 reads chimera.top, builds a {old_id → new_id} mapping (1, 2, ...,
n_strands in original order), and rewrites the .top file. Conf is unchanged.
"""

import argparse
import shutil
import sys
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("chimera_dir")
    ap.add_argument("--out-suffix", default="v17")
    args = ap.parse_args()

    d = Path(args.chimera_dir)
    top_p = d / "chimera.top"

    rows = []
    with open(top_p) as f:
        h = f.readline().strip().split()
        n_nt, n_strands_header = int(h[0]), int(h[1])
        for line in f:
            v = line.strip().split()
            if len(v) >= 4:
                rows.append([int(v[0]), v[1], int(v[2]), int(v[3])])

    # Find unique strand IDs in order of first appearance (preserve walking order)
    seen = []
    seen_set = set()
    for r in rows:
        if r[0] not in seen_set:
            seen.append(r[0])
            seen_set.add(r[0])
    print(f"Original strand IDs: {sorted(set(r[0] for r in rows))}")
    print(f"Number of unique strands: {len(seen)}")
    print(f"Header claimed n_strands: {n_strands_header}")

    # Renumber: map old IDs to 1..n
    mapping = {old: new for new, old in enumerate(seen, start=1)}
    print(f"Renumbering {len(mapping)} strand IDs to 1..{len(mapping)}")

    # Rewrite topology
    out_dir = d.parent / (d.name + "_v17")
    out_dir.mkdir(exist_ok=True)
    new_top = out_dir / "chimera.top"
    with open(new_top, "w") as f:
        f.write(f"{n_nt} {len(seen)}\n")
        for r in rows:
            new_sid = mapping[r[0]]
            f.write(f"{new_sid} {r[1]} {r[2]} {r[3]}\n")

    # Copy conf unchanged
    for fname in ["chimera.conf", "chimera.oxdna"]:
        src = d / fname
        if src.exists():
            shutil.copy(src, out_dir / fname)

    print(f"Wrote V17 output to {out_dir}/")
    print(f"  chimera.top: {n_nt} nt, {len(seen)} strands (consecutive IDs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
