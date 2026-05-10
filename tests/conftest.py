"""Shared test helpers for chimera pipeline pytest suite."""

import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "experiments" / "chimera_v0"))


def read_top(path):
    """Return (n_nt, n_strands, rows) where rows = [[sid, base, prev, next], ...]."""
    with open(path) as f:
        h = f.readline().strip().split()
        n_nt, n_strands = int(h[0]), int(h[1])
        rows = []
        for line in f:
            v = line.strip().split()
            if len(v) >= 4:
                rows.append([int(v[0]), v[1], int(v[2]), int(v[3])])
    return n_nt, n_strands, rows


def scaffold_components(rows, sid):
    """Walk strand sid via 5'-next; return list of (length, is_circular) tuples."""
    indices = [i for i, r in enumerate(rows) if r[0] == sid]
    visited = set()
    comps = []
    for s in indices:
        if s in visited:
            continue
        path = []
        cur = s
        while cur != -1 and cur not in visited:
            visited.add(cur)
            path.append(cur)
            cur = rows[cur][3]
        comps.append((len(path), cur == s))
    return comps


def longest_strand_sid(rows):
    return Counter(r[0] for r in rows).most_common(1)[0][0]
