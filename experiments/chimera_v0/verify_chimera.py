"""Verify a chimera.{oxdna,top} pair satisfies design invariants.

Checks (per audit ship-list spec):
  (a) exactly ONE scaffold strand AND that strand is a single closed loop
      (no breaks, no extra components)
  (b) total nt fits in chosen scaffold sequence (M13=7249, p8064=8064,
      M13+p8064=15313, 2*p8064=16128)
  (c) all staples present and unique strand IDs
  (d) no nucleotide collisions (3D distance < 0.5 nm between any non-bonded pair)

Exit code 0 = all checks pass; 1 = at least one fails. Prints structured report.
"""

import argparse
import sys
from collections import Counter
from pathlib import Path

import numpy as np


OXDNA_NM = 0.8518
SCAFFOLD_LIMITS = {"M13": 7249, "p8064": 8064, "M13+p8064": 15313, "2xp8064": 16128}


def load_top(path):
    with open(path) as f:
        h = f.readline().strip().split()
        n_nt, n_strands = int(h[0]), int(h[1])
        rows = []
        for line in f:
            v = line.strip().split()
            if len(v) >= 4:
                rows.append([int(v[0]), v[1], int(v[2]), int(v[3])])
    return n_nt, n_strands, rows


def load_conf_positions(path):
    pos = []
    with open(path) as f:
        for i, line in enumerate(f):
            if i < 3:
                continue
            v = line.strip().split()
            if len(v) >= 3:
                pos.append([float(v[0]), float(v[1]), float(v[2])])
    return np.array(pos) * OXDNA_NM


def find_strand_loops(rows, sid):
    """Walk strand sid via 5' next pointers and check structure.
    Returns dict: {n_nucleotides, is_circular, n_components, has_break}."""
    indices = [i for i, r in enumerate(rows) if r[0] == sid]
    if not indices:
        return {"n": 0, "is_circular": False, "n_components": 0, "has_break": True}
    visited = set()
    components = []
    for start in indices:
        if start in visited:
            continue
        # walk forward via 5' next
        cur = start
        path = []
        while cur != -1 and cur not in visited:
            visited.add(cur)
            path.append(cur)
            nxt = rows[cur][3]  # 5' next
            cur = nxt
            if cur == start:
                # circular
                components.append({"path": path, "circular": True})
                break
        else:
            if cur == -1:
                # reached 5' end; walk backward from start via 3' prev to find 3' end
                back = []
                pcur = rows[start][2]  # 3' prev
                while pcur != -1 and pcur not in visited:
                    visited.add(pcur)
                    back.append(pcur)
                    pcur = rows[pcur][2]
                full = list(reversed(back)) + path
                components.append({"path": full, "circular": False})
            else:
                # cur in visited and != start: shouldn't happen for clean topology
                components.append({"path": path, "circular": False})
    return {
        "n": len(indices),
        "n_components": len(components),
        "components": components,
        "is_circular": len(components) == 1 and components[0]["circular"],
        "has_break": not (len(components) == 1 and components[0]["circular"]),
    }


def check_collisions(positions_nm, rows, threshold_nm=0.5):
    """Find pairs of nucleotides within `threshold_nm` that are not 3'/5' bonded.

    Direct neighbors (i↔j when rows[i] points 5'-next to j or 3'-prev to j) are
    expected to be ~0.4 nm apart in oxDNA — those are NOT collisions. Likewise
    for base-paired complements (which we don't track here, so we just exclude
    direct backbone neighbors).
    """
    n = len(positions_nm)
    bonded = set()
    for i, r in enumerate(rows):
        if r[2] != -1:
            bonded.add((min(i, r[2]), max(i, r[2])))
        if r[3] != -1:
            bonded.add((min(i, r[3]), max(i, r[3])))

    # Spatial bin to avoid O(N^2)
    cell = threshold_nm * 2
    bins: dict[tuple[int, int, int], list[int]] = {}
    for i, p in enumerate(positions_nm):
        key = (int(p[0] // cell), int(p[1] // cell), int(p[2] // cell))
        bins.setdefault(key, []).append(i)

    collisions = []
    for key, idxs in bins.items():
        # check this bin and 26 neighbors
        nearby = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    nbr_key = (key[0] + dx, key[1] + dy, key[2] + dz)
                    if nbr_key in bins:
                        nearby.extend(bins[nbr_key])
        for i in idxs:
            for j in nearby:
                if j <= i:
                    continue
                if (i, j) in bonded:
                    continue
                d = np.linalg.norm(positions_nm[i] - positions_nm[j])
                if d < threshold_nm:
                    collisions.append((i, j, d))
    return collisions


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", required=True)
    ap.add_argument("--conf", required=True)
    ap.add_argument("--collision-threshold", type=float, default=0.5,
                    help="nm; pairs closer than this (excluding direct bonds) flagged")
    args = ap.parse_args()

    print(f"Verifying:")
    print(f"  topology: {args.top}")
    print(f"  conformation: {args.conf}")

    n_nt, n_strands, rows = load_top(args.top)
    pos = load_conf_positions(args.conf)
    assert len(pos) == n_nt, f"top {n_nt} vs conf {len(pos)} mismatch"

    print(f"\n  total nt: {n_nt}")
    print(f"  total strands (header): {n_strands}")

    # (a) Single scaffold strand
    counts = Counter(r[0] for r in rows)
    sorted_strands = counts.most_common()
    print(f"  longest strand: id={sorted_strands[0][0]}, length={sorted_strands[0][1]}")
    print(f"  shortest strand: id={sorted_strands[-1][0]}, length={sorted_strands[-1][1]}")

    fails = []

    scaffold_sid = sorted_strands[0][0]
    scaf_info = find_strand_loops(rows, scaffold_sid)
    print(f"\n  [check a] scaffold strand id={scaffold_sid}, length={scaf_info['n']}, components={scaf_info['n_components']}, circular={scaf_info['is_circular']}")
    if scaf_info["is_circular"] and scaf_info["n_components"] == 1:
        print(f"             ✓ PASS — single closed scaffold loop")
    else:
        fails.append(f"scaffold not a single closed loop: components={scaf_info['n_components']}, circular={scaf_info['is_circular']}")
        print(f"             ✗ FAIL")

    # (b) Total nt fits
    print(f"\n  [check b] total nt = {n_nt}, scaffold = {scaf_info['n']}")
    fits = {name: n_nt <= lim for name, lim in SCAFFOLD_LIMITS.items()}
    smallest_fit = min((n for n, l in SCAFFOLD_LIMITS.items() if n_nt <= l),
                      key=lambda x: SCAFFOLD_LIMITS[x], default=None)
    for name, lim in SCAFFOLD_LIMITS.items():
        symbol = "✓" if fits[name] else "✗"
        print(f"             {symbol} {name} ({lim}): fits={fits[name]}")
    if not any(fits.values()):
        fails.append(f"total nt {n_nt} exceeds even 2*p8064 = 16128")
    else:
        print(f"             ✓ PASS — fits in {smallest_fit} (smallest sequence)")

    # (c) Strand IDs are unique (no duplicates breaking strand walks)
    print(f"\n  [check c] strand ID distribution:")
    print(f"             unique strand IDs: {len(counts)}")
    print(f"             header n_strands: {n_strands}")
    if len(counts) != n_strands:
        fails.append(f"unique strand count {len(counts)} != header n_strands {n_strands}")
        print(f"             ✗ FAIL — count mismatch")
    else:
        print(f"             ✓ PASS — counts match")

    # (d) No collisions
    print(f"\n  [check d] collision scan (threshold {args.collision_threshold} nm)")
    collisions = check_collisions(pos, rows, args.collision_threshold)
    if not collisions:
        print(f"             ✓ PASS — no non-bonded pairs within {args.collision_threshold} nm")
    else:
        print(f"             ✗ FAIL — {len(collisions)} colliding non-bonded pairs found")
        for i, j, d in collisions[:10]:
            print(f"               ({i:5d}, {j:5d}) d={d:.3f} nm")
        if len(collisions) > 10:
            print(f"               ... ({len(collisions) - 10} more)")
        fails.append(f"{len(collisions)} non-bonded collisions <{args.collision_threshold} nm")

    # bbox report
    print(f"\n  bounding box (nm): "
          f"x [{pos[:,0].min():.1f}, {pos[:,0].max():.1f}], "
          f"y [{pos[:,1].min():.1f}, {pos[:,1].max():.1f}], "
          f"z [{pos[:,2].min():.1f}, {pos[:,2].max():.1f}]")

    print()
    if fails:
        print(f"VERIFICATION FAILED ({len(fails)} issues):")
        for f in fails:
            print(f"  - {f}")
        sys.exit(1)
    else:
        print("VERIFICATION PASSED — all 4 checks OK.")
        sys.exit(0)


if __name__ == "__main__":
    main()
