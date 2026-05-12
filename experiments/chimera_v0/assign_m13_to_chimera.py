"""Assign one continuous M13 scaffold sequence around the merged chimera loop.

The splicer concatenates two scaffolds (hemi half + J34 half), each carrying
its own M13 segment from its source tool — so the chimera has a sequence
"seam" at the splice point. To make the chimera a real, simulatable origami,
we walk the merged scaffold loop in order and write M13[i] (cyclically) at
each position. Staples remain placeholder (their sequence comes from
complementing scaffold via base-pair partners, which we don't track in
oxDNA topology — that's a follow-up task).

Inputs:
  experiments/chimera_v0/iterations/chimera_spliced/chimera.top
  .repos/pyDAEDALUS/pyDAEDALUS/M13.txt

Outputs:
  experiments/chimera_v0/iterations/chimera_spliced/chimera_M13.top
  figures/chimera_scaffold_sequence_2026-05-10.png  (GC content sliding window)
"""

import os
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import os as _os
CHIMERA_DIR = Path(_os.environ.get("CHIM_DIR", "experiments/chimera_v0/iterations/chimera_spliced"))
M13_PATH = Path(".repos/pyDAEDALUS/pyDAEDALUS/M13.txt")
OUT_TOP = CHIMERA_DIR / "chimera_M13.top"


def load_top(path):
    with open(path) as f:
        h = f.readline().strip().split()
        n_nt, n_strands = int(h[0]), int(h[1])
        rows = []
        for line in f:
            v = line.strip().split()
            if len(v) >= 4:
                rows.append([int(v[0]), v[1], int(v[2]), int(v[3])])
    return n_nt, n_strands, rows


def walk_scaffold(rows, sid):
    """Return ordered list of nt indices around the closed scaffold loop."""
    indices = [i for i, r in enumerate(rows) if r[0] == sid]
    start = indices[0]
    seq = [start]
    cur = rows[start][3]
    while cur != start and cur != -1:
        seq.append(cur)
        cur = rows[cur][3]
    return seq


def main():
    M13 = M13_PATH.read_text().strip().replace("\n", "")
    print(f"M13: {len(M13)} nt")

    n_nt, n_strands, rows = load_top(CHIMERA_DIR / "chimera.top")
    print(f"chimera: {n_nt} nt, {n_strands} strands")

    scaf_sid = Counter(r[0] for r in rows).most_common(1)[0][0]
    scaf_walk = walk_scaffold(rows, scaf_sid)
    print(f"scaffold sid={scaf_sid}, walked {len(scaf_walk)} nt around closed loop")
    assert len(scaf_walk) <= len(M13), \
        f"scaffold ({len(scaf_walk)}) longer than M13 ({len(M13)})"

    # Snapshot OLD bases for comparison
    old_bases = [rows[i][1] for i in scaf_walk]

    # Assign M13[k] to scaf_walk[k] (k = position in walk order)
    for k, idx in enumerate(scaf_walk):
        rows[idx][1] = M13[k]

    # Write new .top
    with open(OUT_TOP, "w") as f:
        f.write(f"{n_nt} {n_strands}\n")
        for sid, base, prev, nxt in rows:
            f.write(f"{sid} {base} {prev} {nxt}\n")
    print(f"Wrote {OUT_TOP}")

    new_bases = [rows[i][1] for i in scaf_walk]
    print(f"Old base distribution: {dict(Counter(old_bases))}")
    print(f"New base distribution: {dict(Counter(new_bases))}")

    # Sliding-window GC content (window = 50 nt)
    win = 50
    gc_old = []
    gc_new = []
    for s in range(len(scaf_walk) - win):
        gc_old.append(sum(1 for b in old_bases[s:s+win] if b in "GC") / win)
        gc_new.append(sum(1 for b in new_bases[s:s+win] if b in "GC") / win)

    fig, axes = plt.subplots(2, 1, figsize=(14, 7), sharex=True)
    ax = axes[0]
    ax.plot(gc_old, color="tab:red", lw=0.6, alpha=0.8, label="OLD (concatenated halves)")
    ax.set_ylabel("GC fraction (window=50)")
    ax.set_title("Scaffold GC content BEFORE M13 reassignment\n"
                 "(seam visible at splice point: hemi-half M13 + J34-half M13)")
    ax.set_ylim(0, 1)
    ax.grid(alpha=0.3)
    # Mark splice region (around merged idx position)
    n_hemi_in_walk = sum(1 for i in scaf_walk if i < int(_os.environ.get("N_HEMI", "4494")))
    ax.axvline(n_hemi_in_walk, color="black", linestyle="--", alpha=0.5,
               label=f"approx. splice transition (~idx {n_hemi_in_walk})")
    ax.legend(loc="upper right", fontsize=9)

    ax = axes[1]
    ax.plot(gc_new, color="tab:green", lw=0.6, alpha=0.8, label="NEW (single M13 wrap)")
    ax.set_xlabel("scaffold position (walk order around closed loop)")
    ax.set_ylabel("GC fraction (window=50)")
    ax.set_title(f"Scaffold GC content AFTER reassignment\n"
                 f"(M13 nt 0..{len(scaf_walk)-1} wrapped around loop)")
    ax.set_ylim(0, 1)
    ax.grid(alpha=0.3)
    ax.axvline(n_hemi_in_walk, color="black", linestyle="--", alpha=0.5,
               label="hemi/J34 boundary in walk order")
    ax.legend(loc="upper right", fontsize=9)

    plt.suptitle(f"Chimera scaffold sequence: {len(scaf_walk)} nt M13 wrap (uses {len(scaf_walk)/len(M13)*100:.1f}% of M13)",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out_fig = Path("figures/chimera_scaffold_sequence_2026-05-10.png")
    out_fig.parent.mkdir(exist_ok=True)
    plt.savefig(out_fig, dpi=130, bbox_inches="tight")
    print(f"Wrote {out_fig}")


if __name__ == "__main__":
    main()
