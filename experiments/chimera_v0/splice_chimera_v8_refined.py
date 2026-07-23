"""Splice V8 REFINED: V7 + corrected splicer-choice from lessons #79+#88-#90.

Per lesson #90: V5 autopicker (avg-staple-length) is WRONG for
cube/dodeca/icosa upper. Only OCTA + TETRA upper actually benefit
from v4. All other Platonics + J34 should use v1.

V8 refined rule:
  upper.name in ('octa', 'tetra')         -> v4 (4 EQ or 3 EQ frags)
  upper.name in ('cube', 'dodeca', 'icosa') -> v1 (asymmetric frags)
  upper.name == 'J34'                     -> v1 (rotunda, lesson #77)
  upper unknown                           -> fall back to V5 (staple length)

V8 also keeps V6 symmetry-mismatch warning + V7 vertex-rank ranking.

Usage:
  python splice_chimera_v8_refined.py \\
    --base-oxdna <base.oxdna> --base-top <base.top> \\
    --upper-oxdna <upper.oxdna> --upper-top <upper.top> \\
    --out-dir <output_dir>
"""

import argparse
import subprocess
from collections import Counter

# Verified counts from .top headers + Wikipedia for vertex/face counts.
# Format: (n_nt, n_strands) -> (name, fold_count, vertex_count)
KNOWN_POLYS = {
    (1116, 11):  ("tetra",  3, 4),
    (2232, 25):  ("octa",   4, 6),
    (2232, 21):  ("cube",   4, 8),
    (5580, 51):  ("dodeca", 5, 20),
    (5580, 55):  ("icosa",  5, 12),
    (8520, 121): ("J34",    5, 25),
}

# Lesson #90: refined splicer-choice by upper-cap name
V4_FRIENDLY_UPPER = {"octa", "tetra"}  # uniform pyDAEDALUS upper-half slice
V1_FRIENDLY_UPPER = {"cube", "dodeca", "icosa", "J34"}  # asymmetric or rotunda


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
    return name, fold, verts, avg_len


def pick_splicer_v8(upper_name, upper_avg_staple):
    """Refined splicer-choice rule per lessons #79, #88, #89, #90.

    Returns (splicer, reason) tuple.
    """
    if upper_name in V4_FRIENDLY_UPPER:
        return "v4", f"v4 (upper={upper_name} produces uniform fragments per lesson #90)"
    if upper_name in V1_FRIENDLY_UPPER:
        return "v1", f"v1 (upper={upper_name} produces asymmetric fragments per lesson #90)"
    # Fall back to V5 avg-staple-length heuristic for unknown upper
    if upper_avg_staple < 45:
        return "v1", f"v1 (avg staple {upper_avg_staple:.1f} nt < 45 -> rotunda fallback)"
    return "v4", f"v4 (avg staple {upper_avg_staple:.1f} nt >= 45 -> Platonic fallback, RISKY)"


def main():
    ap = argparse.ArgumentParser(description="V8 refined splicer")
    ap.add_argument("--base-oxdna", required=True)
    ap.add_argument("--base-top", required=True)
    ap.add_argument("--upper-oxdna", required=True)
    ap.add_argument("--upper-top", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--force-splicer", choices=["v1", "v4"], default=None)
    ap.add_argument("--ignore-symmetry-warning", action="store_true")
    args = ap.parse_args()

    base_name, base_fold, base_verts, base_avg = detect_polyhedron(args.base_top)
    upper_name, upper_fold, upper_verts, upper_avg = detect_polyhedron(args.upper_top)

    print("V8 refined splicer:")
    print(f"  base:  {base_name:10s} fold={base_fold} verts={base_verts} (staple {base_avg:.1f} nt)")
    print(f"  upper: {upper_name:10s} fold={upper_fold} verts={upper_verts} (staple {upper_avg:.1f} nt)")
    print()

    # Symmetry-match check (V6)
    sym_warning = False
    if base_fold is not None and upper_fold is not None and base_fold != upper_fold:
        sym_warning = True
        print(f"  WARNING: SYMMETRY MISMATCH (base fold {base_fold} != upper fold {upper_fold})")
        if base_verts is not None:
            print(f"  Vertex slack: {base_verts} - {upper_fold} = {base_verts - upper_fold}")
        print(f"  Per lesson #87: regime A requires fold-match. Mismatch may give 11-20 nm penalty.")
        if not args.ignore_symmetry_warning:
            print(f"  To proceed, pass --ignore-symmetry-warning")
            return

    # Splicer choice (V8 refined)
    if args.force_splicer:
        picked = args.force_splicer
        reason = f"OVERRIDDEN by --force-splicer={picked}"
    else:
        picked, reason = pick_splicer_v8(upper_name, upper_avg)

    print(f"  PICKED splice_chimera_{picked}.py")
    print(f"  Reason: {reason}")
    print()

    if picked == "v4":
        script = "experiments/chimera_v0/splice_chimera_v4.py"
        cmd = [
            "python", script,
            "--hemi-conf", args.base_oxdna, "--hemi-top", args.base_top,
            "--j34-oxdna", args.upper_oxdna, "--j34-top", args.upper_top,
            "--out-dir", args.out_dir, "--z-min", "0.0",
        ]
    else:
        script = "experiments/chimera_v0/splice_chimera.py"
        cmd = [
            "python", script,
            "--hemi-conf", args.base_oxdna, "--hemi-top", args.base_top,
            "--j34-oxdna", args.upper_oxdna, "--j34-top", args.upper_top,
            "--out-dir", args.out_dir,
        ]

    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
