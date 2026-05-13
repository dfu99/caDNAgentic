#!/usr/bin/env python3
"""V13-level iteration on the splicer eval (PI lesson #100, extended 2026-05-13).

Original eval (validate_internucleotide.py) flags any bond > 1 nm. But that
mixes two sources:
  1. Scaffold splice — what the splicer is responsible for
  2. Staple-side anomalies in the source polyhedron (pyDAEDALUS pre-existing)

This script decomposes per chimera:
  * scaffold_max_bond, scaffold_anomalies
  * staple_max_bond,   staple_anomalies

If scaffold is clean (max <= 1 nm), the splicer succeeded and remaining
anomalies are inherited from the upper-cap. That separates the question of
"is the splicer done?" (scaffold check) from "is the upper-cap clean?"
(staple check).

Strand identification rule: the scaffold is the single longest strand.
In a chimera, scaffold is the spliced loop joining hemi + upper-cap.
"""

import argparse
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

OXDNA_NM = 0.8518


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


def analyze(d: Path, threshold=1.0):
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

    # Strand sizes: find the largest = scaffold
    counts: dict[int, int] = defaultdict(int)
    for r in rows:
        counts[r[0]] += 1
    scaffold_strand = max(counts.items(), key=lambda kv: kv[1])[0]
    scaffold_len = counts[scaffold_strand]

    scaf_anom = 0
    scaf_max = 0.0
    scaf_bond_count = 0
    stp_anom = 0
    stp_max = 0.0
    stp_bond_count = 0
    worst_scaf = None
    for i, r in enumerate(rows):
        nxt = r[3]
        if nxt == -1 or nxt >= len(pos):
            continue
        d_nm = float(np.linalg.norm(pos[i] - pos[nxt]))
        is_scaffold = (r[0] == scaffold_strand)
        if is_scaffold:
            scaf_bond_count += 1
            if d_nm > scaf_max:
                scaf_max = d_nm
                worst_scaf = (i, nxt, d_nm)
            if d_nm > threshold:
                scaf_anom += 1
        else:
            stp_bond_count += 1
            if d_nm > stp_max:
                stp_max = d_nm
            if d_nm > threshold:
                stp_anom += 1
    return {
        "dir": str(d),
        "n_nt": n_nt,
        "n_strands": n_strands,
        "scaffold_strand": scaffold_strand,
        "scaffold_len": scaffold_len,
        "scaffold_bonds": scaf_bond_count,
        "scaffold_max_bond_nm": scaf_max,
        "scaffold_anomalies": scaf_anom,
        "staple_bonds": stp_bond_count,
        "staple_max_bond_nm": stp_max,
        "staple_anomalies": stp_anom,
        "worst_scaffold_bond": worst_scaf,
    }


def fmt(r):
    name = Path(r["dir"]).name
    scaf_ok = "OK " if r["scaffold_anomalies"] == 0 else "WARN"
    return (f"[{scaf_ok}] {name}: "
            f"scaffold max={r['scaffold_max_bond_nm']:.2f} nm "
            f"(anom={r['scaffold_anomalies']}/{r['scaffold_bonds']}) | "
            f"staple max={r['staple_max_bond_nm']:.2f} nm "
            f"(anom={r['staple_anomalies']}/{r['staple_bonds']}) | "
            f"len_scaf={r['scaffold_len']}, n_strands={r['n_strands']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", nargs="?", help="chimera directory")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--threshold", type=float, default=1.0)
    ap.add_argument("--csv", type=str, default=None, help="write CSV summary")
    args = ap.parse_args()

    if args.all:
        root = Path(__file__).parent / "iterations"
        results = []
        for d in sorted(root.iterdir()):
            if not d.is_dir():
                continue
            if not d.name.startswith("chimera_"):
                continue
            r = analyze(d, args.threshold)
            if r is None:
                continue
            results.append(r)
            print(fmt(r))

        # Sort by scaffold-clean first, then by staple max
        results.sort(key=lambda r: (r["scaffold_anomalies"] > 0,
                                    r["scaffold_max_bond_nm"],
                                    r["staple_max_bond_nm"]))
        n_scaf_clean = sum(1 for r in results if r["scaffold_anomalies"] == 0)
        print(f"\nLibrary: {len(results)} variants.")
        print(f"Scaffold-clean (splicer succeeded): {n_scaf_clean}/{len(results)}")
        print(f"\nTop 15 by scaffold-clean + lowest staple max:")
        for r in results[:15]:
            print(f"  {fmt(r)}")
        if args.csv:
            import csv as _csv
            with open(args.csv, "w") as f:
                w = _csv.writer(f)
                w.writerow(["dir", "n_nt", "n_strands", "scaffold_len",
                            "scaffold_max_bond_nm", "scaffold_anomalies",
                            "staple_max_bond_nm", "staple_anomalies"])
                for r in results:
                    w.writerow([Path(r["dir"]).name, r["n_nt"], r["n_strands"],
                                r["scaffold_len"],
                                f"{r['scaffold_max_bond_nm']:.3f}",
                                r["scaffold_anomalies"],
                                f"{r['staple_max_bond_nm']:.3f}",
                                r["staple_anomalies"]])
            print(f"\nWrote: {args.csv}")
        sys.exit(0 if n_scaf_clean == len(results) else 1)

    if not args.path:
        ap.error("path required (or --all)")
    r = analyze(Path(args.path), args.threshold)
    if r is None:
        print(f"ERROR: chimera.top not found in {args.path}", file=sys.stderr)
        sys.exit(2)
    print(fmt(r))
    if r["worst_scaffold_bond"]:
        i, j, d = r["worst_scaffold_bond"]
        print(f"  worst scaffold bond: nt {i} -> {j} = {d:.2f} nm")
    sys.exit(0 if r["scaffold_anomalies"] == 0 else 1)


if __name__ == "__main__":
    main()
