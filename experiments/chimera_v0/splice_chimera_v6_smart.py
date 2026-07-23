"""Splice V6 SMART: V5 autopicker + symmetry-mismatch detection.

Extends V5 (avg-staple-length splicer-picker) with rotational
fold-count detection for both base and upper. Warns / blocks if
the base-fold doesn't match the upper-fragment-count.

Per lesson #80: BASE+UPPER ROTATIONAL SYMMETRY MATTERS. Same
components swapped (tetra_octa vs octa_tetra) produces 2.3x splice
penalty if symmetry mismatches.

Heuristic: pyDAEDALUS upper-half slicing produces N fragments where
N = number of edges crossing the equator. We can estimate this by
running the v4 splicer's fragment-detection logic on the upper
input. Same applies to z-flipped base.

Empirical fold counts (from observed library):
  tetra:  3-fold (3 face fragments at equator)
  octa:   4-fold (4 face fragments)
  cube:   4-fold (4 face fragments at equator)
  icosa:  5-fold
  dodeca: 5-fold
  J34:    5-fold (pentagonal rotunda)

Usage:
  python splice_chimera_v6_smart.py \\
    --base-oxdna <base.oxdna> --base-top <base.top> \\
    --upper-oxdna <upper.oxdna> --upper-top <upper.top> \\
    --out-dir <output_dir>

Will print autopicker decision + symmetry-match check, then exec
the chosen splicer.
"""

import argparse
import subprocess
from collections import Counter

# Empirical fold counts from observed library (lesson #80)
# Maps unique signatures (n_nt, n_strands) to (name, fold_count)
# Verified counts taken from each .top header line.
KNOWN_POLYS = {
    (1116, 11): ("tetra",  3),
    (2232, 25): ("octa",   4),
    (2232, 21): ("cube",   4),
    (5580, 51): ("dodeca", 5),
    (5580, 55): ("icosa",  5),
    (8520, 121): ("J34",   5),  # Johnson J34 pentagonal orthobirotunda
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
    """Return (name, fold_count, classification) for known polyhedra."""
    n_nt, n_strands = count_strands_and_nt(top_path)
    if (n_nt, n_strands) in KNOWN_POLYS:
        name, fold = KNOWN_POLYS[(n_nt, n_strands)]
    else:
        name = f"unknown({n_nt},{n_strands})"
        fold = None  # unknown
    avg_len = avg_staple_length(top_path)
    classification = "rotunda" if avg_len < 45 else "platonic"
    return name, fold, classification, avg_len


def main():
    ap = argparse.ArgumentParser(description="V6 smart splicer")
    ap.add_argument("--base-oxdna", required=True,
                    help="z-flipped base polyhedron oxDNA file")
    ap.add_argument("--base-top", required=True)
    ap.add_argument("--upper-oxdna", required=True,
                    help="upper-half polyhedron oxDNA file")
    ap.add_argument("--upper-top", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--force-splicer", choices=["v1", "v4"], default=None)
    ap.add_argument("--ignore-symmetry-warning", action="store_true",
                    help="Proceed even if symmetry mismatch detected")
    args = ap.parse_args()

    # Detect base + upper
    base_name, base_fold, base_cls, base_avg = detect_polyhedron(args.base_top)
    upper_name, upper_fold, upper_cls, upper_avg = detect_polyhedron(args.upper_top)

    print("V6 smart splicer:")
    print(f"  base:  {base_name:10s} fold={base_fold} {base_cls} (avg staple {base_avg:.1f} nt)")
    print(f"  upper: {upper_name:10s} fold={upper_fold} {upper_cls} (avg staple {upper_avg:.1f} nt)")

    # Symmetry-match check
    sym_warning = False
    if base_fold is not None and upper_fold is not None and base_fold != upper_fold:
        sym_warning = True
        print()
        print(f"  WARNING: SYMMETRY MISMATCH (base fold {base_fold} != upper fold {upper_fold})")
        print(f"  Per lesson #80, expect ~2x splice penalty (e.g. octa_tetra: 11.35 nm vs tetra_octa: 4.94 nm).")
        print(f"  Recommended: pick base+upper with matching fold counts.")
        if not args.ignore_symmetry_warning:
            print(f"  To proceed anyway, pass --ignore-symmetry-warning")
            return
    elif base_fold is None or upper_fold is None:
        print(f"  NOTE: at least one polyhedron not in KNOWN_POLYS; symmetry check skipped")

    if args.force_splicer:
        picked = args.force_splicer
    else:
        picked = "v4" if upper_cls == "platonic" else "v1"

    if sym_warning:
        suffix = " (DESPITE SYMMETRY WARNING)"
    else:
        suffix = ""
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
