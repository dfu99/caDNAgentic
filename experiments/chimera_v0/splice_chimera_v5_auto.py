"""Splice V5: autopicker -- selects v1 or v4 splicer based on upper-cap topology.

Per lesson #77 (R x dome heatmap): v4 pair-aware splicer wins for
octa upper but LOSES for J34 upper. Reason: v4 pair-aware splicing
keeps both base-paired nucleotides together. J34 (Johnson solid)
has internal crossover loops with high local pair density -- v4
keeps too many nt and forces a long bridge across the rotunda.
Octa has no such internal loops -- v4 works perfectly.

V5 detects this by counting STAPLE strand count relative to nt count:
high staple-density (rotunda-loop-rich) caps -> v1
low staple-density (clean Platonic) caps -> v4

Usage:
  python splice_chimera_v5_auto.py \\
    --hemi-conf <hemi.conf> --hemi-top <hemi.top> \\
    --upper-oxdna <upper.oxdna> --upper-top <upper.top> \\
    --out-dir <output_dir>

Will print picked splicer, then exec splice_chimera.py (v1) or
splice_chimera_v4.py (v4) accordingly.
"""

import argparse
import subprocess
from collections import Counter


def count_strands_and_nt(top_path):
    with open(top_path) as f:
        h = f.readline().strip().split()
        n_nt, n_strands = int(h[0]), int(h[1])
    return n_nt, n_strands


def avg_staple_length(top_path):
    """Average staple-strand length (proxy for rotunda-loop density)."""
    with open(top_path) as f:
        f.readline()
        strand_counts = Counter()
        for line in f:
            v = line.strip().split()
            if len(v) >= 4:
                strand_counts[int(v[0])] += 1
    sizes = sorted(strand_counts.values(), reverse=True)
    staple_sizes = sizes[1:]  # exclude scaffold (largest)
    return sum(staple_sizes) / len(staple_sizes) if staple_sizes else 0


def detect_upper_topology(upper_top_path):
    """Classify upper cap as 'platonic' (long staples) or 'rotunda'
    (short staples / Johnson solid with internal loops).

    Empirical thresholds based on lesson #77 + observed library:
      Platonic (octa, cube, dodeca, icosa, tetra): avg staple 49-58 nt
      J34 Johnson solid:                            avg staple 38 nt

    Threshold at 45 nt cleanly separates J34 from all Platonics.
    Reason: J34 rotunda's internal crossover loops require many short
    staples to wind through them; Platonics have face-aligned staples
    that are naturally longer.
    """
    avg_len = avg_staple_length(upper_top_path)
    classification = "rotunda" if avg_len < 45 else "platonic"
    return classification, avg_len


def main():
    ap = argparse.ArgumentParser(description="V5 autopicker splicer")
    ap.add_argument("--hemi-conf", required=True)
    ap.add_argument("--hemi-top", required=True)
    ap.add_argument("--upper-oxdna", required=True)
    ap.add_argument("--upper-top", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--force-splicer", choices=["v1", "v4"], default=None,
                    help="Override autopicker (for testing)")
    args = ap.parse_args()

    classification, avg_len = detect_upper_topology(args.upper_top)
    print(f"V5 autopicker: upper-cap avg staple length = {avg_len:.1f} nt")
    print(f"V5 autopicker: classified as {classification.upper()}")

    if args.force_splicer:
        picked = args.force_splicer
        print(f"V5 autopicker: OVERRIDDEN by --force-splicer={picked}")
    else:
        picked = "v4" if classification == "platonic" else "v1"

    print(f"V5 autopicker: PICKED splice_chimera_{picked}.py")
    print()

    if picked == "v4":
        script = "experiments/chimera_v0/splice_chimera_v4.py"
        cmd = [
            "python", script,
            "--hemi-conf", args.hemi_conf,
            "--hemi-top", args.hemi_top,
            "--j34-oxdna", args.upper_oxdna,
            "--j34-top", args.upper_top,
            "--out-dir", args.out_dir,
            "--z-min", "0.0",
        ]
    else:
        script = "experiments/chimera_v0/splice_chimera.py"
        cmd = [
            "python", script,
            "--hemi-conf", args.hemi_conf,
            "--hemi-top", args.hemi_top,
            "--j34-oxdna", args.upper_oxdna,
            "--j34-top", args.upper_top,
            "--out-dir", args.out_dir,
        ]

    print("V5 autopicker: invoking", " ".join(cmd))
    print()
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
