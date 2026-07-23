"""Splice V10: HEMI+OCTA-only v4. Tightest evidence-based splicer-choice rule.

Per AFK11 evidence (chimera_R20_dodeca_v4: 16.76 nm vs v1 9.40 nm) and
chimera_v4_tetra (R20+tetra v4: 18.77 nm vs v1 chimera_tetra: 7.70 nm),
v4 only wins for HEMI+OCTA. Drops V9's HEMI+tetra->v4 clause.

V10 final rule:
  HEMI base + octa upper       -> v4 (only proven case)
  HEMI base + ANY OTHER upper  -> v1
  POLY base + ANY upper        -> v1

Most conservative rule possible -- v4 only when there's empirical evidence
it wins.

Usage:
  python splice_chimera_v10.py \\
    --base-oxdna <base.oxdna> --base-top <base.top> \\
    --upper-oxdna <upper.oxdna> --upper-top <upper.top> \\
    --out-dir <output_dir>
"""

import argparse
import subprocess
from collections import Counter

KNOWN_POLYS = {
    (1116, 11):  ("tetra",  3, 4),
    (2232, 25):  ("octa",   4, 6),
    (2232, 21):  ("cube",   4, 8),
    (5580, 51):  ("dodeca", 5, 20),
    (5580, 55):  ("icosa",  5, 12),
    (8520, 121): ("J34",    5, 25),
}

KNOWN_HEMIS = {
    (2436, 33):  ("hemi_R15", 15),
    (3570, 48):  ("hemi_R18", 18),
    (4494, 60):  ("hemi_R20", 20),
    (5124, 71):  ("hemi_R22", 22),
    (6636, 91):  ("hemi_R25", 25),
}


def count_strands_and_nt(top_path):
    with open(top_path) as f:
        h = f.readline().strip().split()
        return int(h[0]), int(h[1])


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
    n_nt, n_strands = count_strands_and_nt(top_path)
    if (n_nt, n_strands) in KNOWN_POLYS:
        name, fold, verts = KNOWN_POLYS[(n_nt, n_strands)]
        return "poly", name, fold, verts
    if (n_nt, n_strands) in KNOWN_HEMIS:
        name, R = KNOWN_HEMIS[(n_nt, n_strands)]
        return "hemi", name, R, None
    if "dnaxis_hemi" in hint_path:
        return "hemi", f"hemi(?, n_nt={n_nt})", None, None
    return "unknown", f"unknown({n_nt},{n_strands})", None, None


def pick_splicer_v10(base_kind, upper_name):
    """V10 final rule (most conservative, evidence-based).

    Returns (splicer, reason).
    """
    if base_kind == "hemi" and upper_name == "octa":
        return "v4", "v4 (HEMI base + octa upper, the ONLY proven v4-wins case, lesson #92)"
    if base_kind == "poly":
        return "v1", "v1 (POLY base, lesson #92)"
    return "v1", f"v1 (HEMI base + {upper_name} upper -- v4 not proven to win, conservative default)"


def main():
    ap = argparse.ArgumentParser(description="V10 conservative splicer")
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

    print("V10 conservative splicer:")
    print(f"  base:  kind={base_kind:8s} name={base_name:14s} fold/R={base_fold_or_R} verts={base_verts}")
    print(f"  upper: kind={upper_kind:8s} name={upper_name:14s} fold={upper_fold} verts={upper_verts}")

    if base_kind == "poly" and upper_kind == "poly" and base_fold_or_R != upper_fold:
        print(f"  NOTE: poly+poly with mismatched fold (base={base_fold_or_R}, upper={upper_fold})")
        if not args.ignore_symmetry_warning:
            print(f"  Per lesson #80, expect splice penalty. Pass --ignore-symmetry-warning to proceed.")
            return

    if args.force_splicer:
        picked = args.force_splicer
        reason = f"OVERRIDDEN by --force-splicer={picked}"
    else:
        picked, reason = pick_splicer_v10(base_kind, upper_name)

    print(f"  PICKED splice_chimera_{picked}.py")
    print(f"  Reason: {reason}")
    print()

    if picked == "v4":
        cmd = ["python", "experiments/chimera_v0/splice_chimera_v4.py",
               "--hemi-conf", args.base_oxdna, "--hemi-top", args.base_top,
               "--j34-oxdna", args.upper_oxdna, "--j34-top", args.upper_top,
               "--out-dir", args.out_dir, "--z-min", "0.0"]
    else:
        cmd = ["python", "experiments/chimera_v0/splice_chimera.py",
               "--hemi-conf", args.base_oxdna, "--hemi-top", args.base_top,
               "--j34-oxdna", args.upper_oxdna, "--j34-top", args.upper_top,
               "--out-dir", args.out_dir]

    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
