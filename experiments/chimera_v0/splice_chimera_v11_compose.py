"""Splice V11 COMPOSE: auto-chain multiple splices for N-cap multi-cap chimeras.

Per lesson #95: the splicer composes -- output of one splice can serve
as base for the next. V11 automates this for arbitrary N-cap towers.

Algorithm:
  1. Take initial base (input #0)
  2. For each upper input #i (i >= 1):
     - Splice upper #i onto current chimera using V10 rule
     - Output goes to <out-dir>/stage_<i>/
     - Becomes base for next iteration
  3. Final output is in <out-dir>/stage_<N-1>/chimera.{top,conf,oxdna}

Per lesson #95: each intermediate splice still requires single-closed-loop
scaffold. V11 verifies this between stages.

Usage:
  python splice_chimera_v11_compose.py \\
    --base-top <base.top> --base-conf-or-oxdna <base.{conf,oxdna}> \\
    --upper-top <u1.top> --upper-conf-or-oxdna <u1.{conf,oxdna}> \\
    --upper-top <u2.top> --upper-conf-or-oxdna <u2.{conf,oxdna}> \\
    [...more --upper pairs...] \\
    --out-dir <output_dir>

Example: build R20+octa+octa+octa (4-element):
  python splice_chimera_v11_compose.py \\
    --base-top dnaxis_hemi/hemisphere.top --base-conf-or-oxdna dnaxis_hemi/hemisphere.conf \\
    --upper-top octa.cndo.top --upper-conf-or-oxdna octa.cndo.oxdna \\
    --upper-top octa.cndo.top --upper-conf-or-oxdna octa.cndo.oxdna \\
    --upper-top octa.cndo.top --upper-conf-or-oxdna octa.cndo.oxdna \\
    --out-dir iterations/chimera_R20_3xocta_v11
"""

import argparse
import shutil
import subprocess
from collections import Counter
from pathlib import Path

import sys
sys.path.insert(0, "experiments/chimera_v0")
from splice_chimera_v10 import detect_input, pick_splicer_v10  # noqa: E402


def count_scaf_loops(top_path):
    """Quick check: how many closed scaffold loops in this top file?"""
    with open(top_path) as f:
        f.readline()
        rows = []
        for line in f:
            v = line.strip().split()
            if len(v) >= 4:
                rows.append([int(v[0]), v[1], int(v[2]), int(v[3])])
    sids = Counter(r[0] for r in rows)
    scaf_sid = sids.most_common(1)[0][0]
    indices = [i for i, r in enumerate(rows) if r[0] == scaf_sid]
    visited = set()
    closed = 0
    for s in indices:
        if s in visited:
            continue
        cur = s
        path = []
        while cur != -1 and cur not in visited:
            visited.add(cur)
            path.append(cur)
            cur = rows[cur][3]
        if cur == s:
            closed += 1
    return closed


def main():
    ap = argparse.ArgumentParser(description="V11 compose splicer")
    ap.add_argument("--base-top", required=True)
    ap.add_argument("--base-conf-or-oxdna", required=True)
    ap.add_argument("--upper-top", action="append", required=True,
                    help="upper-cap .top file (can repeat)")
    ap.add_argument("--upper-conf-or-oxdna", action="append", required=True,
                    help="upper-cap .{conf,oxdna} file (paired with --upper-top)")
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()

    if len(args.upper_top) != len(args.upper_conf_or_oxdna):
        print("ERROR: --upper-top and --upper-conf-or-oxdna must have equal counts")
        return 1

    n_uppers = len(args.upper_top)
    out_root = Path(args.out_dir)
    out_root.mkdir(parents=True, exist_ok=True)

    print(f"V11 COMPOSE: building {n_uppers + 1}-element multi-cap chimera")
    print(f"  initial base: {args.base_top}")
    for i, ut in enumerate(args.upper_top):
        print(f"  upper #{i + 1}:    {ut}")
    print()

    current_base_top = args.base_top
    current_base_conf = args.base_conf_or_oxdna

    for i, (ut, uc) in enumerate(zip(args.upper_top, args.upper_conf_or_oxdna)):
        stage_dir = out_root / f"stage_{i + 1}"
        stage_dir.mkdir(exist_ok=True)
        print(f"=== Stage {i + 1}: splice upper onto current base ===")

        # V10 rule: pick splicer based on base + upper
        bk, bn, bf, bv = detect_input(current_base_top, current_base_conf)
        uk, un, uf, uv = detect_input(ut, uc)
        picked, reason = pick_splicer_v10(bk, un)
        print(f"  base: {bn}, upper: {un}, picked: splice_chimera_{picked}.py")
        print(f"  reason: {reason}")

        if picked == "v4":
            cmd = [
                "python", "experiments/chimera_v0/splice_chimera_v4.py",
                "--hemi-conf", current_base_conf, "--hemi-top", current_base_top,
                "--j34-oxdna", uc, "--j34-top", ut,
                "--out-dir", str(stage_dir), "--z-min", "0.0",
            ]
        else:
            cmd = [
                "python", "experiments/chimera_v0/splice_chimera.py",
                "--hemi-conf", current_base_conf, "--hemi-top", current_base_top,
                "--j34-oxdna", uc, "--j34-top", ut,
                "--out-dir", str(stage_dir),
            ]

        subprocess.run(cmd, check=True)

        # Verify the stage output has 1 closed scaffold loop (lesson #95 requirement)
        n_loops = count_scaf_loops(stage_dir / "chimera.top")
        if n_loops != 1:
            print(f"  ERROR: stage {i + 1} produced {n_loops} closed loops (need 1).")
            print(f"  Aborting compose. Check intermediate output at {stage_dir}.")
            return 1
        print(f"  Stage {i + 1} OK: 1 closed scaffold loop\n")

        # Use stage output as next iteration's base
        current_base_top = str(stage_dir / "chimera.top")
        current_base_conf = str(stage_dir / "chimera.conf")

    # Copy final stage output to root
    final_stage = out_root / f"stage_{n_uppers}"
    for fname in ["chimera.top", "chimera.conf", "chimera.oxdna"]:
        src = final_stage / fname
        if src.exists():
            shutil.copy(src, out_root / fname)
    print(f"V11 COMPOSE: final {n_uppers + 1}-element chimera at {out_root}/chimera.{{top,conf,oxdna}}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
