#!/usr/bin/env python3
"""Fix coincident nucleotides in an oxDNA configuration. The chimera splicer emits
EXACT-duplicate bead positions where two meshes share vertices/edges (e.g.
octa(+)tetra). oxDNA's cell-list build corrupts the heap on zero-distance pairs and
aborts the CPU-min stage with `munmap_chunk(): invalid pointer` (SIGABRT).

Fix: nudge any bead that coincides with an already-placed bead (within EPS) by a
small deterministic offset until it is >SEP from all neighbours. The displacement
(~0.3 oxDNA units ~= 0.26 nm) is far below a base step, so the CPU-min stage pulls
bonded beads back to proper spacing; we only need to break the exact degeneracy.

Usage: dedup_oxdna.py DESIGN_DIR_or_oxdna [--eps 0.05] [--sep 0.2]
Backs up the original to <name>.oxdna.coincident before overwriting.
"""
import os, sys, math
from collections import defaultdict

def arg(f, d):
    return sys.argv[sys.argv.index(f) + 1] if f in sys.argv else d

EPS = float(arg("--eps", "0.05"))   # treat closer than this as coincident
SEP = float(arg("--sep", "0.2"))    # push apart to at least this

def offset(i, k):
    # deterministic pseudo-random small unit vector (no RNG; reproducible)
    a = (i * 12.9898 + k * 78.233)
    b = (i * 39.346 + k * 11.135)
    c = (i * 53.711 + k * 7.919)
    vx, vy, vz = math.sin(a), math.sin(b), math.sin(c)
    n = math.sqrt(vx*vx + vy*vy + vz*vz) or 1.0
    return vx/n, vy/n, vz/n

def main():
    p = sys.argv[1]
    ox = p if p.endswith(".oxdna") else os.path.join(p, "chimera.oxdna")
    with open(ox) as f:
        lines = f.readlines()
    hdr, body = lines[:3], [l for l in lines[3:] if l.strip()]
    rows = [l.split() for l in body]
    pos = [[float(r[0]), float(r[1]), float(r[2])] for r in rows]
    N = len(pos)
    cs = max(SEP, 0.5)
    grid = defaultdict(list)
    def key(c): return (int(c[0]//cs), int(c[1]//cs), int(c[2]//cs))
    def near(c):
        x, y, z = key(c)
        out = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    out += grid.get((x+dx, y+dy, z+dz), [])
        return out
    moved = 0
    for i in range(N):
        c = pos[i]
        k = 0
        # while too close to any already-placed bead, nudge
        while any(math.dist(c, pos[j]) < EPS for j in near(c)):
            ux, uy, uz = offset(i, k)
            step = SEP * (1 + 0.3 * k)
            c = [pos[i][0] + ux*step, pos[i][1] + uy*step, pos[i][2] + uz*step]
            k += 1
            if k > 50:
                break
        if k:
            moved += 1
            pos[i] = c
            rows[i][0], rows[i][1], rows[i][2] = "%.6f" % c[0], "%.6f" % c[1], "%.6f" % c[2]
        grid[key(pos[i])].append(i)
    if moved:
        bak = ox + ".coincident"
        if not os.path.exists(bak):
            os.rename(ox, bak)
        else:
            os.remove(ox)
        with open(ox, "w") as f:
            f.writelines(hdr)
            for r in rows:
                f.write(" ".join(r) + "\n")
    print("dedup %s: N=%d moved=%d (eps=%.3f sep=%.3f)" % (os.path.basename(os.path.dirname(ox)) or ox, N, moved, EPS, SEP))
    return moved

if __name__ == "__main__":
    main()
