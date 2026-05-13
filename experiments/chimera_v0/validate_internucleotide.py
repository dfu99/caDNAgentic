#!/usr/bin/env python3
"""Hard-coded splice/structure validator (PI 2026-05-13).

Eval rule: along any continuous strand, adjacent-nucleotide distance must be
~0.34 nm (axial rise per bp). Distances > 1.0 nm (10 Å) indicate the strand
was forced through space it cannot physically span — almost always a splice
gone wrong (lesson #100).

Usage:
    python validate_internucleotide.py <chimera_dir>           # one dir
    python validate_internucleotide.py --all                   # scan library

Exit code 0 if no anomalous bonds; non-zero otherwise.
"""

import argparse
import sys
from pathlib import Path

import numpy as np

OXDNA_NM = 0.8518
THRESHOLD_NM = 1.0  # PI's hard cutoff: >10 Å on a continuous strand is wrong


def load_top(p):
    rows = []
    with open(p) as f:
        h = f.readline().strip().split()
        n_nt, n_strands = int(h[0]), int(h[1])
        for line in f:
            v = line.strip().split()
            if len(v) >= 4:
                rows.append([int(v[0]), v[1], int(v[2]), int(v[3])])
    return n_nt, n_strands, rows


def load_conf_pos(p):
    pos = []
    with open(p) as f:
        for i, line in enumerate(f):
            if i < 3:
                continue
            v = line.strip().split()
            if len(v) >= 3:
                pos.append([float(v[0]), float(v[1]), float(v[2])])
    return np.array(pos) * OXDNA_NM


def validate_dir(d: Path):
    """Validate one chimera directory. Returns (n_anomalous, max_bond_nm, details)."""
    top_p = d / "chimera.top"
    conf_p = d / "chimera.conf"
    if not top_p.exists():
        return None
    if not conf_p.exists():
        conf_p = d / "chimera.oxdna"
        if not conf_p.exists():
            return None
    n_nt, n_strands, rows = load_top(top_p)
    pos = load_conf_pos(conf_p)
    if len(pos) != n_nt:
        return None

    # For every nucleotide with a 3' neighbor, compute bond length.
    anomalies = []
    max_d = 0.0
    bond_count = 0
    for i, r in enumerate(rows):
        nxt = r[3]
        if nxt == -1 or nxt >= len(pos):
            continue
        d_nm = float(np.linalg.norm(pos[i] - pos[nxt]))
        bond_count += 1
        if d_nm > max_d:
            max_d = d_nm
        if d_nm > THRESHOLD_NM:
            anomalies.append((i, nxt, r[0], d_nm))
    return {
        "dir": str(d),
        "n_nt": n_nt,
        "n_strands": n_strands,
        "bond_count": bond_count,
        "max_bond_nm": max_d,
        "n_anomalies": len(anomalies),
        "anomalies": anomalies,
    }


def print_report(res, verbose=False):
    name = Path(res["dir"]).name
    flag = "OK " if res["n_anomalies"] == 0 else "WARN"
    msg = (f"[{flag}] {name}: max_bond={res['max_bond_nm']:.2f} nm  "
           f"anomalous={res['n_anomalies']}/{res['bond_count']} bonds (>1 nm)")
    print(msg)
    if verbose and res["anomalies"]:
        # show top 5 worst
        sorted_anom = sorted(res["anomalies"], key=lambda a: -a[3])[:5]
        for i, j, sid, d in sorted_anom:
            print(f"    nt {i} -> {j} (strand {sid}): {d:.2f} nm")
    return res["n_anomalies"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", nargs="?", help="chimera directory containing chimera.top/conf")
    ap.add_argument("--all", action="store_true", help="scan all dirs under iterations/")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--threshold", type=float, default=1.0,
                    help="nm cutoff for anomalous bond (default 1.0 = 10 Å)")
    args = ap.parse_args()

    global THRESHOLD_NM
    THRESHOLD_NM = args.threshold

    if args.all:
        root = Path(__file__).parent / "iterations"
        worst_overall = 0
        all_results = []
        for d in sorted(root.iterdir()):
            if not d.is_dir():
                continue
            if not d.name.startswith("chimera_"):
                continue
            res = validate_dir(d)
            if res is None:
                continue
            n = print_report(res, args.verbose)
            worst_overall += n
            all_results.append(res)
        all_results.sort(key=lambda r: r["max_bond_nm"])
        print(f"\nTotal variants scanned: {len(all_results)}")
        print(f"Total anomalous bonds across library: {worst_overall}")
        print("\nTop 10 CLEANEST:")
        for r in all_results[:10]:
            print(f"  {Path(r['dir']).name}: max_bond {r['max_bond_nm']:.2f} nm, anomalous {r['n_anomalies']}")
        sys.exit(0 if worst_overall == 0 else 1)

    if not args.path:
        ap.error("path required (or use --all)")
    res = validate_dir(Path(args.path))
    if res is None:
        print(f"ERROR: chimera.top not found in {args.path}", file=sys.stderr)
        sys.exit(2)
    n = print_report(res, verbose=True)
    sys.exit(0 if n == 0 else 1)


if __name__ == "__main__":
    main()
