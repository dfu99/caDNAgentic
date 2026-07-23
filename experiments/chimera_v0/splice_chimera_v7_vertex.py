"""Splice V7 VERTEX-AWARE: V6 + base-ranking by vertex count.

Extends V6 (autopicker + symmetry-mismatch warning) with vertex-count
awareness per lesson #83: when symmetry mismatches, the mismatch
penalty depends on the BASE VERTEX COUNT, not just fold count.

Key insight (lesson #83): dodeca (5-fold, 20 vert) + tetra(3) = 7.71 nm
                          icosa  (5-fold, 12 vert) + tetra(3) = 11.14 nm
Same folds, different vertices, 45% penalty difference.

V7 behavior:
- Same as V6 (avg-staple + fold-detection + warning + override)
- ADDITIONALLY: when mismatch detected, prints a recommended-base list
  ranked by (vertex_count - upper_fragments) — larger = more flexibility.

Usage:
  python splice_chimera_v7_vertex.py \\
    --base-oxdna <base.oxdna> --base-top <base.top> \\
    --upper-oxdna <upper.oxdna> --upper-top <upper.top> \\
    --out-dir <output_dir>
"""

import argparse
import subprocess
from collections import Counter

# Verified counts from .top headers + Wikipedia for vertex counts.
# Format: (n_nt, n_strands) -> (name, fold_count, vertex_count)
KNOWN_POLYS = {
    (1116, 11):  ("tetra",  3, 4),    # tetrahedron: 4 vertices, 4 faces, 6 edges
    (2232, 25):  ("octa",   4, 6),    # octahedron:  6 vertices, 8 faces, 12 edges
    (2232, 21):  ("cube",   4, 8),    # cube:        8 vertices, 6 faces, 12 edges
    (5580, 51):  ("dodeca", 5, 20),   # dodecahedron: 20 vertices, 12 faces, 30 edges
    (5580, 55):  ("icosa",  5, 12),   # icosahedron:  12 vertices, 20 faces, 30 edges
    (8520, 121): ("J34",    5, 25),   # Johnson J34: ~25 vertices (rotunda)
}


def count_strands_and_nt(top_path):
    with open(top_path) as f:
        h = f.readline().strip().split()
        n_nt, n_strands = int(h[0]), int(h[1])
    return n_nt, n_strands


def avg_staple_length(top_path):
    with open(top_path) as f:
        f.readline()
        strand_counts = Counter()
        for line in f:
            v = line.strip().split()
            if len(v) >= 4:
                strand_counts[int(v[0])] += 1
    sizes = sorted(strand_counts.values(), reverse=True)
    staple_sizes = sizes[1:]
    return sum(staple_sizes) / len(staple_sizes) if staple_sizes else 0


def detect_polyhedron(top_path):
    n_nt, n_strands = count_strands_and_nt(top_path)
    if (n_nt, n_strands) in KNOWN_POLYS:
        name, fold, verts = KNOWN_POLYS[(n_nt, n_strands)]
    else:
        name = f"unknown({n_nt},{n_strands})"
        fold = None
        verts = None
    avg_len = avg_staple_length(top_path)
    classification = "rotunda" if avg_len < 45 else "platonic"
    return name, fold, verts, classification, avg_len


def recommend_alternative_bases(upper_fold):
    """Rank known polyhedra as candidate bases for given upper fold.
    Score: (vertex_count - upper_fold) -- larger = more candidates to skip."""
    candidates = []
    for (nt, ns), (name, fold, verts) in KNOWN_POLYS.items():
        if name == "J34":
            continue  # don't recommend J34 as base (Johnson, has rotunda)
        candidates.append((name, fold, verts, verts - upper_fold))
    candidates.sort(key=lambda x: -x[3])  # higher slack first
    return candidates


def main():
    ap = argparse.ArgumentParser(description="V7 vertex-aware splicer")
    ap.add_argument("--base-oxdna", required=True)
    ap.add_argument("--base-top", required=True)
    ap.add_argument("--upper-oxdna", required=True)
    ap.add_argument("--upper-top", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--force-splicer", choices=["v1", "v4"], default=None)
    ap.add_argument("--ignore-symmetry-warning", action="store_true")
    args = ap.parse_args()

    base_name, base_fold, base_verts, base_cls, base_avg = detect_polyhedron(args.base_top)
    upper_name, upper_fold, upper_verts, upper_cls, upper_avg = detect_polyhedron(args.upper_top)

    print("V7 vertex-aware splicer:")
    print(f"  base:  {base_name:10s} fold={base_fold} verts={base_verts} {base_cls} (staple {base_avg:.1f} nt)")
    print(f"  upper: {upper_name:10s} fold={upper_fold} verts={upper_verts} {upper_cls} (staple {upper_avg:.1f} nt)")

    sym_warning = False
    if base_fold is not None and upper_fold is not None and base_fold != upper_fold:
        sym_warning = True
        slack = base_verts - upper_fold if base_verts is not None else None
        print()
        print(f"  WARNING: SYMMETRY MISMATCH (base fold {base_fold} != upper fold {upper_fold})")
        print(f"  Per lessons #80, #82, #83: expect splice penalty proportional to fold/vertex mismatch.")
        if slack is not None:
            print(f"  Current base vertex slack: {base_verts} - {upper_fold} = {slack}")
        print()
        print(f"  Alternative bases ranked by vertex-slack (lesson #83):")
        for name, fold, verts, this_slack in recommend_alternative_bases(upper_fold):
            marker = " ← current" if name == base_name else ""
            match = " (FOLD-MATCHED)" if fold == upper_fold else ""
            print(f"    {name:8s} verts={verts:3d}  slack={this_slack:3d}{match}{marker}")
        print()
        if not args.ignore_symmetry_warning:
            print(f"  To proceed anyway, pass --ignore-symmetry-warning")
            return
    elif base_fold is None or upper_fold is None:
        print(f"  NOTE: at least one polyhedron not in KNOWN_POLYS; symmetry check skipped")

    if args.force_splicer:
        picked = args.force_splicer
    else:
        picked = "v4" if upper_cls == "platonic" else "v1"

    suffix = " (DESPITE SYMMETRY WARNING)" if sym_warning else ""
    print(f"  PICKED splice_chimera_{picked}.py{suffix}")
    print()

    if picked == "v4":
        script = "experiments/chimera_v0/splice_chimera_v4.py"
        cmd = [
            "python", script,
            "--hemi-conf", args.base_oxdna,
            "--hemi-top", args.base_top,
            "--j34-oxdna", args.upper_oxdna,
            "--j34-top", args.upper_top,
            "--out-dir", args.out_dir,
            "--z-min", "0.0",
        ]
    else:
        script = "experiments/chimera_v0/splice_chimera.py"
        cmd = [
            "python", script,
            "--hemi-conf", args.base_oxdna,
            "--hemi-top", args.base_top,
            "--j34-oxdna", args.upper_oxdna,
            "--j34-top", args.upper_top,
            "--out-dir", args.out_dir,
        ]

    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
