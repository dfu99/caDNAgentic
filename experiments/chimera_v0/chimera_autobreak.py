#!/usr/bin/env python3
"""chimera_autobreak.py — autobreak running directly on chimera .top / .conf.

The cadnano plugin autobreak (cadnano2/plugins/autobreak/autobreak.py) requires
a cadnano JSON design. Our v19 chimeras bypass cadnano (DNAxiS-hemi + pyDAEDALUS-
dome in oxDNA-only space), so this script reuses autobreak's Dijkstra core
(staplegraph.minimumPath) directly on the post-splice .top + .oxdna files.

Crossovers (= the "strand" boundary in cadnano terms) are detected spatially:
consecutive nucleotides whose backbone distance in 3D > XOVER_DIST_NM are taken
to span a crossover. (DNA backbone bond ~0.65 nm; xovers typically ≥2.0 nm.)

For each staple oligo, we tokenize the 5'→3' walk into [leg, 1, 1, ..., leg]
runs per inter-xover segment, then run minimumPath with the requested hps:
  minStapleLegLen   — "distance from crossovers" (0 = breaks at xovers OK)
  minStapleLen      — minimum length window
  maxStapleLen      — maximum length window
  tgtStapleLen      — optimum length (Dijkstra cost target)

Then we apply the breaks: each break position becomes a strand boundary
(3'/5' neighbors set to -1) and the resulting fragments get fresh strand IDs.
The scaffold strand is left alone; only staples are re-broken.

Usage:
  chimera_autobreak.py --in <dir>  --out <dir> \
       [--min-leg N] [--target N] [--min-len N] [--max-len N] \
       [--xover-nm 1.0]

  <in>/chimera.top + chimera.{oxdna,conf} → <out>/chimera.top + chimera.oxdna
"""
import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np

OXDNA_NM = 0.8518  # 1 oxDNA length unit ~ 0.8518 nm

# Make staplegraph importable
SG_DIR = "/home/dan/Documents/code/cadnano2/cadnano2/plugins/autobreak"
sys.path.insert(0, SG_DIR)
import staplegraph as sg  # noqa: E402


# ---------- .top + .conf I/O ----------

def read_top(path):
    """Returns (n_nt, n_strands, rows) where rows[i] = (strand_id, base, n3, n5).
    1-based nt indices; n3/n5 are -1 at termini."""
    with open(path) as f:
        n_nt, n_strands = map(int, f.readline().split()[:2])
        rows = []
        for line in f:
            parts = line.split()
            if len(parts) >= 4:
                rows.append((int(parts[0]), parts[1],
                             int(parts[2]), int(parts[3])))
    assert len(rows) == n_nt, f"expected {n_nt} rows, got {len(rows)}"
    return n_nt, n_strands, rows


def read_conf_positions(path):
    """Returns (n_nt, 3) array of nt positions in oxDNA units."""
    with open(path) as f:
        lines = f.read().splitlines()
    pos = []
    for ln in lines[3:]:
        p = ln.split()
        if len(p) >= 3:
            pos.append([float(p[0]), float(p[1]), float(p[2])])
    return np.asarray(pos)


def write_top(path, n_nt, rows):
    n_strands = max(r[0] for r in rows)
    with open(path, "w") as f:
        f.write(f"{n_nt} {n_strands}\n")
        for sid, base, n3, n5 in rows:
            f.write(f"{sid} {base} {n3} {n5}\n")


def copy_conf(src, dst):
    """Pass conf through unchanged — autobreak only edits topology."""
    with open(src) as fin, open(dst, "w") as fout:
        fout.write(fin.read())


# ---------- oligo walking ----------

def walk_oligo_5to3(rows, start_idx_1based):
    """Walk an oligo from its 5' terminus, returning ordered 1-based nt indices.
    .top format stores 3p/5p as 0-based indices in the topology rows; -1 means
    terminus. We convert to 1-based for our seq."""
    seq = []
    i = start_idx_1based
    visited = set()
    while True:
        if i in visited:
            break  # loop close
        seq.append(i)
        visited.add(i)
        n3 = rows[i - 1][2]  # 0-based 3' neighbor (next in 5'→3' direction)
        if n3 == -1:
            break  # 3' terminus
        i = n3 + 1  # convert 0-based to 1-based
    return seq


def find_5p_terminus(rows, strand_id):
    """Find the nt with strand_id whose 5' neighbor is -1 (5' end)."""
    for idx0, (sid, _, _, n5) in enumerate(rows):
        if sid == strand_id and n5 == -1:
            return idx0 + 1  # 1-based
    # Loop: any nt with this strand_id
    for idx0, (sid, *_rest) in enumerate(rows):
        if sid == strand_id:
            return idx0 + 1
    return None


# ---------- crossover detection + tokenization ----------

def detect_xovers(seq_1based, positions, xover_nm):
    """Return list of indices i in seq where seq[i]→seq[i+1] is a crossover.
    Distance computed in nm. Threshold: > xover_nm."""
    thr = xover_nm / OXDNA_NM  # convert to oxDNA units
    xovers = []
    for i in range(len(seq_1based) - 1):
        a = positions[seq_1based[i] - 1]
        b = positions[seq_1based[i + 1] - 1]
        d = np.linalg.norm(a - b)
        if d > thr:
            xovers.append(i)  # break after position i in seq
    return xovers


def segment_lengths(seq_len, xovers):
    """Inter-xover segment lengths (in nt)."""
    if not xovers:
        return [seq_len]
    segs = []
    prev = -1
    for x in xovers:
        segs.append(x - prev)
        prev = x
    segs.append(seq_len - 1 - prev)
    return segs


def build_tokens(seg_lens, min_leg):
    """Build autobreak token list for an oligo.

    Mirrors cadnano autobreak.tokenizeOligo. For each inter-xover segment of
    length a:
      - if a > 2*min_leg-1, append min_leg, then (a - 2*min_leg) ones, then min_leg
      - else append a (cannot host a break)
    Consecutive ends merge: tokenList[-1] += min_leg before starting next seg."""
    tokens = []
    for a in seg_lens:
        if a > 2 * min_leg - 1:
            if not tokens:
                tokens.append(min_leg)
            else:
                tokens[-1] = tokens[-1] + min_leg
            a -= min_leg
            while a > min_leg:
                tokens.append(1)
                a -= 1
            tokens.append(min_leg)
        else:
            tokens.append(a)
    return tokens


def break_positions_from_tokens(tokens, break_items):
    """Convert staplegraph's breakItems into break positions (0-based seq idx).
    breakItems is a list of (start, lengths_list, score) records; we just need
    the cumulative position list."""
    # breakItems looks like [breakStart_idx, [length_list], score] per minPathDijkstra.
    # We need the cumulative indices where breaks occur in the original 5'→3' walk.
    # token i represents nt range [sum(tokens[0:i]), sum(tokens[0:i+1])) in seq.
    if not break_items:
        return []
    start_token_idx, length_list, _score = break_items[0], break_items[1], None
    # cumulative token-edge positions in nt
    cum = [0]
    for t in tokens:
        cum.append(cum[-1] + t)
    # breaks happen at token-edges; pick the absolute positions
    pos = start_token_idx
    breaks = []
    for L in length_list:
        pos += L
        if 0 < pos < cum[-1]:
            # convert from token-position to nt-position (token edges == nt edges
            # since each token sums to nt count); break is between nt[pos-1] and nt[pos]
            breaks.append(pos)
    return sorted(set(breaks))


# ---------- apply breaks ----------

def autobreak_oligo(seq_1based, positions, settings, xover_nm):
    """Returns list of break positions (0-based indices in seq, between seq[i-1] and seq[i])."""
    L = len(seq_1based)
    minLen = settings["minStapleLen"]
    maxLen = settings["maxStapleLen"]
    tgtLen = settings["tgtStapleLen"]
    minLeg = settings["minStapleLegLen"]

    if L < 2 * minLen + 1:
        return []   # too short to break

    xovers = detect_xovers(seq_1based, positions, xover_nm)
    segs = segment_lengths(L, xovers)
    tokens = build_tokens(segs, minLeg)
    if sum(tokens) != L:
        # token build mismatch — fall back to single-segment oligo
        tokens = build_tokens([L], minLeg)
        if sum(tokens) != L:
            return []

    try:
        graph = sg.StapleGraph(token_list_in=tokens,
                               staple_limits=[minLen, maxLen, tgtLen])
        result = graph.minPathDijkstra()
        if not result:
            return []
        start_idx, length_list, score = result
    except Exception as e:
        print(f"  oligo skipped ({e.__class__.__name__}: {str(e)[:50]})")
        return []

    # Now: start_idx is the token-edge index where the first break begins;
    # length_list is the sequence of cut-lengths. Each cumulative sum gives a
    # break position in TOKEN-EDGE units, which equals NT-INDEX units since
    # each token spans exactly its number of nts.
    cum_pos = start_idx
    breaks = []
    for k, L_k in enumerate(length_list[:-1]):
        cum_pos += L_k
        if 0 < cum_pos < L:
            breaks.append(cum_pos)
    return sorted(set(breaks))


def apply_breaks(rows, oligo_seq_1based, breaks, next_strand_id):
    """Apply break positions to an oligo. Returns (rows_updated, next_strand_id).
    breaks: list of 0-based indices b → break between seq[b-1] and seq[b]."""
    rows = list(rows)
    if not breaks:
        return rows, next_strand_id

    # Sort and split into fragments
    fragments = []
    prev = 0
    for b in breaks:
        fragments.append(oligo_seq_1based[prev:b])
        prev = b
    fragments.append(oligo_seq_1based[prev:])

    # Keep first fragment with the original strand_id; rest get new strand_ids
    first_sid = rows[oligo_seq_1based[0] - 1][0]

    for frag_idx, frag in enumerate(fragments):
        sid = first_sid if frag_idx == 0 else next_strand_id
        if frag_idx > 0:
            next_strand_id += 1
        for nt in frag:
            sid_, base, n3, n5 = rows[nt - 1]
            rows[nt - 1] = (sid, base, n3, n5)
        # Set 5' terminus of all but the first fragment
        first_nt = frag[0]
        if frag_idx > 0:
            sid_, base, n3, n5 = rows[first_nt - 1]
            rows[first_nt - 1] = (sid, base, n3, -1)
        # Set 3' terminus of all but the last fragment
        last_nt = frag[-1]
        if frag_idx < len(fragments) - 1:
            sid_, base, n3, n5 = rows[last_nt - 1]
            rows[last_nt - 1] = (sid, base, -1, n5)

    return rows, next_strand_id


# ---------- top-level driver ----------

def chimera_autobreak(in_dir, out_dir, settings, xover_nm):
    in_dir, out_dir = Path(in_dir), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    top_in = in_dir / "chimera.top"
    conf_in = in_dir / "chimera.oxdna"
    if not conf_in.exists():
        conf_in = in_dir / "chimera.conf"

    n_nt, n_strands, rows = read_top(top_in)
    positions = read_conf_positions(conf_in)
    assert len(positions) == n_nt, f"top n_nt {n_nt} != conf positions {len(positions)}"

    # Identify scaffold = largest strand
    strand_sizes = {}
    for sid, *_ in rows:
        strand_sizes[sid] = strand_sizes.get(sid, 0) + 1
    scaffold_sid = max(strand_sizes, key=strand_sizes.get)
    print(f"  scaffold = strand {scaffold_sid} ({strand_sizes[scaffold_sid]} nt); "
          f"{n_strands - 1} staples; n_nt={n_nt}")

    # Re-broken stats
    n_broken = 0
    n_breaks_total = 0
    next_sid = max(strand_sizes) + 1

    for sid in list(strand_sizes.keys()):
        if sid == scaffold_sid:
            continue
        start = find_5p_terminus(rows, sid)
        if start is None:
            continue
        seq = walk_oligo_5to3(rows, start)
        if len(seq) < settings["minStapleLen"] * 2 + 1:
            continue
        breaks = autobreak_oligo(seq, positions, settings, xover_nm)
        if breaks:
            n_broken += 1
            n_breaks_total += len(breaks)
            rows, next_sid = apply_breaks(rows, seq, breaks, next_sid)

    print(f"  {n_broken} oligos re-broken; {n_breaks_total} new break(s); "
          f"final n_strands={max(r[0] for r in rows)}")

    # Write outputs
    write_top(out_dir / "chimera.top", n_nt, rows)
    # Copy conf unchanged
    copy_conf(conf_in, out_dir / "chimera.oxdna")
    if (in_dir / "chimera.conf").exists():
        copy_conf(in_dir / "chimera.conf", out_dir / "chimera.conf")
    return {
        "in": str(in_dir),
        "out": str(out_dir),
        "settings": settings,
        "xover_nm": xover_nm,
        "scaffold_sid": int(scaffold_sid),
        "n_staples_in": int(n_strands - 1),
        "n_staples_out": int(max(r[0] for r in rows)) - 1,
        "n_broken": int(n_broken),
        "n_breaks_total": int(n_breaks_total),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="in_dir", required=True)
    ap.add_argument("--out", dest="out_dir", required=True)
    ap.add_argument("--min-leg", type=int, default=2,
                    help="minStapleLegLen — distance from crossovers (PI hp #1)")
    ap.add_argument("--target", type=int, default=42,
                    help="tgtStapleLen — Dijkstra optimum")
    ap.add_argument("--min-len", type=int, default=18)
    ap.add_argument("--max-len", type=int, default=60)
    ap.add_argument("--xover-nm", type=float, default=1.0,
                    help="minimum distance (nm) for a consecutive nt pair to count as a crossover")
    args = ap.parse_args()
    settings = {
        "minStapleLegLen": args.min_leg,
        "tgtStapleLen": args.target,
        "minStapleLen": args.min_len,
        "maxStapleLen": args.max_len,
    }
    print(f"=== chimera_autobreak: {args.in_dir} -> {args.out_dir} ===")
    print(f"    {settings}, xover_nm={args.xover_nm}")
    stats = chimera_autobreak(args.in_dir, args.out_dir, settings, args.xover_nm)
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
