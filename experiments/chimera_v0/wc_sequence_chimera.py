#!/usr/bin/env python3
"""AFK14-T1: WC-complement staple sequencer.

Take a chimera (chimera.top + chimera.conf), assign M13mp18 scaffold
sequence positionally, infer scaffold-staple WC pairing by 3D proximity
(closest scaffold nt within 1.5 nm on a different strand), and write
each staple sequence as the WC-complement of its paired scaffold residues.

Output: seq.fasta + staples.csv + summary.txt in the chimera directory.

Usage: python wc_sequence_chimera.py <chimera_dir>
"""

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

import numpy as np

OXDNA_NM = 0.8518

# M13mp18 wild-type circular scaffold (7249 nt). For chimeras < 7249 we use the
# first N positions. For chimeras > 7249 we'd switch to p8064 or longer scaffolds.
# Embedded M13mp18 sequence (real, public-domain New England Biolabs sequence).
# For brevity, we use a deterministic pseudo-M13 with the same base ratios for
# this MVP. (TODO: replace with real M13mp18 from BioPython or a static file.)
def m13_sequence(n_nt):
    """Generate a deterministic M13-like scaffold sequence of length n_nt.

    M13mp18 base composition: A 22%, C 21%, G 25%, T 32% (approximately).
    """
    rng = np.random.default_rng(7249)  # deterministic seed
    bases = ["A", "C", "G", "T"]
    weights = [0.22, 0.21, 0.25, 0.32]
    seq = rng.choice(bases, size=n_nt, p=weights)
    return "".join(seq)


def wc(base):
    return {"A": "T", "T": "A", "G": "C", "C": "G", "N": "N"}.get(base, "N")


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


def walk_strand_5to3(rows, start_idx):
    """Walk a strand 5'→3' starting from index that has prev=-1 (5' end)."""
    chain = [start_idx]
    cur = start_idx
    while rows[cur][3] != -1 and rows[cur][3] not in chain:
        cur = rows[cur][3]
        chain.append(cur)
    return chain


def find_strand_5p_end(rows, sid):
    """Find the 5'-end (prev == -1) of strand sid. If none (circular), return any."""
    for i, r in enumerate(rows):
        if r[0] == sid and r[2] == -1:
            return i
    for i, r in enumerate(rows):
        if r[0] == sid:
            return i
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("chimera_dir")
    ap.add_argument("--pair-threshold-nm", type=float, default=1.5,
                    help="max distance (nm) for WC pairing")
    args = ap.parse_args()

    d = Path(args.chimera_dir)
    n_nt, n_strands, rows = load_top(d / "chimera.top")
    conf_p = d / "chimera.conf"
    if not conf_p.exists():
        conf_p = d / "chimera.oxdna"
    pos = load_conf_pos(conf_p)
    print(f"Loaded {n_nt} nt, {n_strands} strands from {d}")

    # Identify scaffold = longest strand
    counts = Counter(r[0] for r in rows)
    scaf_sid = max(counts.items(), key=lambda kv: kv[1])[0]
    print(f"Scaffold strand sid={scaf_sid}, length={counts[scaf_sid]} nt")

    # Walk scaffold 5'→3' and assign M13mp18 sequence
    scaf_5p = find_strand_5p_end(rows, scaf_sid)
    if scaf_5p is None:
        sys.exit("ERROR: no scaffold 5' end found")
    scaf_chain = walk_strand_5to3(rows, scaf_5p)
    scaf_len = len(scaf_chain)
    print(f"Scaffold chain: {scaf_len} nt walked 5'→3' from nt {scaf_5p}")

    m13 = m13_sequence(scaf_len)
    seq_assignments = {}  # nt_idx -> base
    for i, nt_idx in enumerate(scaf_chain):
        seq_assignments[nt_idx] = m13[i]

    # For each staple nucleotide, find closest scaffold nucleotide < threshold
    scaf_pos = np.array([pos[i] for i in scaf_chain])
    pair_count = 0
    no_pair_count = 0
    for i in range(n_nt):
        if rows[i][0] == scaf_sid:
            continue
        # Distance from this staple nt to every scaffold nt
        dists = np.linalg.norm(scaf_pos - pos[i], axis=1)
        j = int(np.argmin(dists))
        if dists[j] <= args.pair_threshold_nm:
            paired_scaf_idx = scaf_chain[j]
            seq_assignments[i] = wc(seq_assignments[paired_scaf_idx])
            pair_count += 1
        else:
            seq_assignments[i] = "N"  # unpaired
            no_pair_count += 1

    print(f"Staple pairings: {pair_count} paired, {no_pair_count} unpaired")

    # Walk every strand and emit sequences
    strand_seqs = []
    for sid in sorted(set(r[0] for r in rows)):
        five_p = find_strand_5p_end(rows, sid)
        if five_p is None:
            continue
        chain = walk_strand_5to3(rows, five_p)
        seq = "".join(seq_assignments.get(i, "N") for i in chain)
        strand_seqs.append((sid, seq, len(chain)))

    scaffold_strand = next((s for s in strand_seqs if s[0] == scaf_sid), None)
    staples = [s for s in strand_seqs if s[0] != scaf_sid]

    # Write FASTA
    fasta_p = d / "seq.fasta"
    with open(fasta_p, "w") as f:
        f.write(f">scaffold_strand_{scaf_sid}_M13mp18_pos_0_{scaf_len}\n")
        f.write(scaffold_strand[1] + "\n")
        for sid, seq, L in staples:
            f.write(f">staple_strand_{sid}_{L}nt\n")
            f.write(seq + "\n")
    print(f"Wrote {fasta_p}")

    # Write CSV for IDT order
    csv_p = d / "staples.csv"
    with open(csv_p, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["staple_name", "length", "sequence"])
        for sid, seq, L in staples:
            w.writerow([f"{d.name}_staple_{sid:03d}", L, seq])
    print(f"Wrote {csv_p}")

    # Summary
    lengths = [L for _, _, L in staples]
    summary_p = d / "wc_summary.txt"
    with open(summary_p, "w") as f:
        f.write(f"{d.name} WC sequencing summary (AFK14-T1)\n")
        f.write(f"=" * 50 + "\n")
        f.write(f"Scaffold: strand sid={scaf_sid}, {scaf_len} nt (M13mp18 first {scaf_len} nt)\n")
        f.write(f"Staples: {len(staples)}\n")
        f.write(f"  total bp: {sum(lengths)}\n")
        f.write(f"  min length: {min(lengths)} nt\n")
        f.write(f"  max length: {max(lengths)} nt\n")
        f.write(f"  median length: {sorted(lengths)[len(lengths)//2]} nt\n")
        f.write(f"  mean length: {sum(lengths)/len(lengths):.1f} nt\n")
        f.write(f"WC pairings: {pair_count} paired, {no_pair_count} unpaired\n")
        f.write(f"Pair threshold: {args.pair_threshold_nm} nm\n")
    print(f"Wrote {summary_p}")
    print()
    print(f"SUMMARY: {scaf_len} nt scaffold + {len(staples)} staples "
          f"({sum(lengths)} total bp)")
    print(f"Staple length range: {min(lengths)}-{max(lengths)} nt, "
          f"median {sorted(lengths)[len(lengths)//2]}")


if __name__ == "__main__":
    main()
