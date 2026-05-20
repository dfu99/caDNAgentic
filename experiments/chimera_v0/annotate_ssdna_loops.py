#!/usr/bin/env python3
"""AFK17-T3: ssDNA-loop annotator for wet-lab readiness.

WC sequencer assigns 'N' to unpaired positions (~2-3% in pure-poly
variants per lesson #124). For IDT oligo ordering these need explicit
nucleotide assignments. Standard convention: poly-T spacers.

This script:
  1. Reads seq.fasta + staples.csv from a chimera dir
  2. Detects consecutive 'N' runs in each staple
  3. Replaces each run with poly-T (T × run-length)
  4. Emits annotated_seq.fasta + idt_order.csv with cleaned sequences
  5. Reports per-staple loop annotations
"""

import argparse
import csv
import sys
from pathlib import Path


def read_fasta(p):
    """Yield (header, seq) tuples."""
    h = None
    s = []
    with open(p) as f:
        for line in f:
            line = line.rstrip()
            if line.startswith(">"):
                if h is not None:
                    yield h, "".join(s)
                h = line[1:]
                s = []
            else:
                s.append(line)
        if h is not None:
            yield h, "".join(s)


def annotate_seq(seq):
    """Replace 'N' runs with 'T' (poly-T spacer). Return (annotated_seq, n_loops, n_n_bases)."""
    annotated = []
    n_loops = 0
    n_n = 0
    i = 0
    in_n_run = False
    while i < len(seq):
        if seq[i] == "N":
            if not in_n_run:
                n_loops += 1
                in_n_run = True
            annotated.append("T")
            n_n += 1
        else:
            in_n_run = False
            annotated.append(seq[i])
        i += 1
    return "".join(annotated), n_loops, n_n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("chimera_dir")
    args = ap.parse_args()
    d = Path(args.chimera_dir)
    fasta_p = d / "seq.fasta"
    if not fasta_p.exists():
        sys.exit(f"ERROR: {fasta_p} not found. Run wc_sequence_chimera.py first.")

    out_fasta = d / "annotated_seq.fasta"
    out_csv = d / "idt_order.csv"

    total_loops = 0
    total_n_bases = 0
    rows = []
    with open(out_fasta, "w") as f:
        for header, seq in read_fasta(fasta_p):
            ann_seq, n_loops, n_n = annotate_seq(seq)
            f.write(f">{header}\n{ann_seq}\n")
            total_loops += n_loops
            total_n_bases += n_n
            # Record IDT row for staples only
            if "staple" in header:
                rows.append({
                    "staple_name": header.split("_")[0] + "_" + header.split("_")[1] + "_" + header.split("_")[2] if "_" in header else header,
                    "length": len(ann_seq),
                    "sequence": ann_seq,
                    "n_loops": n_loops,
                    "n_loop_bases": n_n,
                })

    # Per-staple IDT-ready CSV
    with open(out_csv, "w", newline="") as f:
        if rows:
            w = csv.DictWriter(f, fieldnames=rows[0].keys())
            w.writeheader()
            for r in rows:
                w.writerow(r)

    print(f"Annotated {d.name}")
    print(f"  Total ssDNA loops detected: {total_loops}")
    print(f"  Total N bases replaced with T: {total_n_bases}")
    print(f"  Output: {out_fasta.name}, {out_csv.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
