"""Splice V9 BASE-AWARE: V8 + HEMI vs POLY base detection.

Per lesson #92: v4's pair-aware advantage applies ONLY to HEMI+POLY
combos. For PURE-POLY base + any upper, v1 always wins.

V9 final rule:
  HEMI base + octa/tetra upper       -> v4 (lesson #77)
  HEMI base + cube/dodeca/icosa upper -> v1 (lesson #88-#90)
  HEMI base + J34 upper              -> v1 (lesson #77)
  POLY base + ANY upper              -> v1 (lesson #92, NEW)

Hemisphere detection: known dnaxis hemisphere signatures
  (2436, 33):  R=15
  (3570, 48):  R=18
  (4494, 60):  R=20
  (5124, 71):  R=22
  (6636, 91):  R=25
Or path contains "dnaxis_hemi".

Usage:
  python splice_chimera_v9_base_aware.py \\
    --base-oxdna <base.oxdna> --base-top <base.top> \\
    --upper-oxdna <upper.oxdna> --upper-top <upper.top> \\
    --out-dir <output_dir>
"""

import argparse
import subprocess
from collections import Counter

# Known polyhedra (lessons #79+#84+#91)
KNOWN_POLYS = {
    (1116, 11):  ("tetra",  3, 4),
    (2232, 25):  ("octa",   4, 6),
    (2232, 21):  ("cube",   4, 8),
    (5580, 51):  ("dodeca", 5, 20),
    (5580, 55):  ("icosa",  5, 12),
    (8520, 121): ("J34",    5, 25),
}

# Known dnaxis hemispheres (lesson #92 source)
KNOWN_HEMIS = {
    (2436, 33):  ("hemi_R15", 15),
    (3570, 48):  ("hemi_R18", 18),
    (4494, 60):  ("hemi_R20", 20),
    (5124, 71):  ("hemi_R22", 22),
    (6636, 91):  ("hemi_R25", 25),
}

# Lesson #90: refined upper-cap suitability
V4_FRIENDLY_UPPER = {"octa", "tetra"}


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


def detect_input(top_path, hint_path=""):
    """Returns (kind, name, fold_or_R, vertex_count_or_None).
    kind ∈ {'hemi', 'poly', 'unknown'}.
    """
    n_nt, n_strands = count_strands_and_nt(top_path)
    if (n_nt, n_strands) in KNOWN_POLYS:
        name, fold, verts = KNOWN_POLYS[(n_nt, n_strands)]
        return "poly", name, fold, verts
    if (n_nt, n_strands) in KNOWN_HEMIS:
        name, R = KNOWN_HEMIS[(n_nt, n_strands)]
        return "hemi", name, R, None
    # Path-based fallback
    if "dnaxis_hemi" in hint_path:
        return "hemi", f"hemi(?, n_nt={n_nt})", None, None
    return "unknown", f"unknown({n_nt},{n_strands})", None, None


def pick_splicer_v9(base_kind, upper_kind, upper_name, upper_avg_staple):
    """Final splicer-choice rule per lesson #92.

    Returns (splicer, reason).
    """
    # POLY base: always v1
    if base_kind == "poly":
        return "v1", f"v1 (POLY base, lesson #92: pure-poly always uses v1)"
    # HEMI base: v4 only for octa/tetra upper
    if base_kind == "hemi":
        if upper_name in V4_FRIENDLY_UPPER:
            return "v4", f"v4 (HEMI base + {upper_name} upper, lesson #77+#92)"
        return "v1", f"v1 (HEMI base + {upper_name} upper, lesson #88-#90)"
    # Unknown base: fall back to V5 staple-length on upper
    if upper_avg_staple < 45:
        return "v1", f"v1 (unknown base, avg staple {upper_avg_staple:.1f} < 45 -> rotunda)"
    return "v1", f"v1 (unknown base, default conservative)"


def main():
    ap = argparse.ArgumentParser(description="V9 base-aware splicer")
    ap.add_argument("--base-oxdna", required=True)
    ap.add_argument("--base-top", required=True)
    ap.add_argument("--upper-oxdna", required=True)
    ap.add_argument("--upper-top", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--force-splicer", choices=["v1", "v4"], default=None)
    ap.add_argument("--ignore-symmetry-warning", action="store_true")
    args = ap.parse_args()

    base_kind, base_name, base_fold_or_R, base_verts = detect_input(args.base_top, args.base_oxdna)
    upper_kind, upper_name, upper_fold, upper_verts = detect_input(args.upper_top, args.upper_oxdna)
    upper_avg = avg_staple_length(args.upper_top)

    print("V9 base-aware splicer:")
    print(f"  base:  kind={base_kind:8s} name={base_name:14s} fold/R={base_fold_or_R} verts={base_verts}")
    print(f"  upper: kind={upper_kind:8s} name={upper_name:14s} fold={upper_fold} verts={upper_verts}")
    print(f"  upper avg staple: {upper_avg:.1f} nt")
    print()

    # Symmetry check (only for poly+poly)
    if base_kind == "poly" and upper_kind == "poly" and base_fold_or_R != upper_fold:
        print(f"  WARNING: SYMMETRY MISMATCH (base fold {base_fold_or_R} != upper fold {upper_fold})")
        if base_verts is not None:
            print(f"  Vertex slack: {base_verts} - {upper_fold} = {base_verts - upper_fold}")
        if not args.ignore_symmetry_warning:
            print(f"  To proceed, pass --ignore-symmetry-warning")
            return

    # Splicer choice (V9 final)
    if args.force_splicer:
        picked = args.force_splicer
        reason = f"OVERRIDDEN by --force-splicer={picked}"
    else:
        picked, reason = pick_splicer_v9(base_kind, upper_kind, upper_name, upper_avg)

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
