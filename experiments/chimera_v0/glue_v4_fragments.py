"""Glue v4's J34 scaffold fragments into a single closed loop.

chimera_v4_upper has the longest J34 upper-arc scaffold spliced into hemi
(merged into sid=60), plus 13 shorter scaffold-fragment strands demoted to
fresh strand IDs. To set up Phase 2 K-splicing, we need ONE continuous J34
upper-rotunda scaffold loop, not 14 fragments.

Approach:
  1. Identify all J34 scaffold-fragment strands (sid >= 130 in v4 numbering;
     these are the demoted ones).
  2. Each fragment is a linear arc with a 5'-end (next=-1) and 3'-end
     (prev=-1). We need to glue them END-TO-END into one loop.
  3. Greedy TSP: pick the cheapest endpoint pairing — for each pair of
     fragments, the 4 possible endpoint linkages have different bond
     lengths; pick the cheapest as a "glue edge."
  4. Build a graph of glue edges; find a Hamiltonian-like circuit through
     all 13 fragments + close the loop.
  5. Apply the chosen glue bonds to the topology.

Result: J34-fragment-only scaffold becomes one closed loop. Plus the main
hemi + longest-J34-arc loop stays as is. They're two SEPARATE scaffold
loops in the chimera. Phase 3 K-splice can then merge them into one big
loop with K crossings.

Outputs:
  iterations/chimera_v4_glued/chimera.{top,conf,oxdna}
  figures/chimera_v4_glue_bonds_2026-05-11.png  (glue-bond histogram)
"""

import os
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OXDNA_NM = 0.8518
import os as _os
SRC = Path(_os.environ.get("GLUE_SRC", "experiments/chimera_v0/iterations/chimera_v4_upper"))
OUT = Path(_os.environ.get("GLUE_OUT", "experiments/chimera_v0/iterations/chimera_v4_glued"))


def load_top(p):
    with open(p) as f:
        h = f.readline().strip().split()
        n_nt, n_strands = int(h[0]), int(h[1])
        rows = []
        for line in f:
            v = line.strip().split()
            if len(v) >= 4:
                rows.append([int(v[0]), v[1], int(v[2]), int(v[3])])
    return n_nt, n_strands, rows


def load_conf(p):
    h = []
    rows = []
    with open(p) as f:
        for i, line in enumerate(f):
            if i < 3:
                h.append(line.rstrip("\n"))
                continue
            v = line.rstrip("\n").split()
            if len(v) >= 3:
                pos = np.array([float(v[0]), float(v[1]), float(v[2])])
                rest = " ".join(v[3:])
                rows.append((pos, rest))
    return h, rows


def main():
    n_nt, n_strands, rows = load_top(SRC / "chimera.top")
    header, conf_rows = load_conf(SRC / "chimera.conf")
    pos = np.array([p for p, _ in conf_rows]) * OXDNA_NM
    print(f"loaded chimera_v4_upper: {n_nt} nt, {n_strands} strands")

    # Identify J34 scaffold-fragment strands. These are demoted in v4: their
    # sid is jS + 10 + i where jS=121 (J34 strand count), so sid >= 131.
    # The main scaffold sid (60) contains hemi+longest-arc; we don't touch it.
    # Use empirical strand-length filter: demoted scaf fragments have many
    # short strands of typical scaffold length range (>=8 nt) without a paired
    # complement strand. Easier proxy: pick all sid > 121 strands.
    main_scaf_sid = Counter(r[0] for r in rows).most_common(1)[0][0]
    print(f"main scaffold sid={main_scaf_sid} (will not touch)")

    by_sid: dict[int, list[int]] = {}
    for i, r in enumerate(rows):
        by_sid.setdefault(r[0], []).append(i)

    # Demoted fragments per v4 splicer: pre-merge sid = jS+10 = 131, then merge
    # offsets by hS. So merged sid = 131+hS. We detect the OFFSET by reading
    # the env var DEMOTED_HS (= hS) or default 60 (R=20).
    hS = int(_os.environ.get("DEMOTED_HS", 60))
    LO = 131 + hS
    HI = LO + 14  # at most 13 demoted fragments
    DEMOTED_RANGE = range(LO, HI)
    frag_sids = sorted([sid for sid in by_sid if sid in DEMOTED_RANGE])
    print(f"demoted scaffold fragments (sid {LO}..{HI - 1}): {len(frag_sids)} strands")

    if not frag_sids:
        print("no fragments to glue — exiting")
        return

    # Walk each fragment to get its ordered nt sequence. A "fragment sid" may
    # actually contain multiple sub-arcs if the per-nt slicer broke an arc
    # internally — split each sub-arc as its own fragment for gluing.
    fragments = []  # list of (sid, ordered_nt_indices)
    for sid in frag_sids:
        idxs = by_sid[sid]
        idx_set = set(idxs)
        # Find ALL 3'-end starts (prev=-1) within this sid
        starts = [i for i in idxs if rows[i][2] == -1]
        # Also length-1 (both prev and next = -1): treat as singleton sub-frag
        # Walk each start forward via 5'-next, stopping when we leave idx_set
        walked = set()
        for s in starts:
            if s in walked:
                continue
            seq = [s]
            walked.add(s)
            cur = rows[s][3]
            while cur != -1 and cur in idx_set and cur not in walked:
                seq.append(cur)
                walked.add(cur)
                cur = rows[cur][3]
            fragments.append((sid, seq))
        # Any remaining isolated nt (no prev=-1, no walk reach) — singletons
        unreached = [i for i in idxs if i not in walked]
        for i in unreached:
            fragments.append((sid, [i]))
    print(f"walked {len(fragments)} fragments, lengths: {sorted([len(f[1]) for f in fragments], reverse=True)}")

    # Each fragment has an "in" (3'-end = idxs[0]) and "out" (5'-end = idxs[-1])
    # For a single closed loop through all fragments, we need to pick a
    # circular order of fragments and link out_i → in_{i+1} (mod K).
    # Greedy heuristic: nearest-neighbor TSP starting from fragment 0.
    K = len(fragments)
    in_idx = [f[1][0] for f in fragments]  # 3' ends (will receive incoming bond)
    out_idx = [f[1][-1] for f in fragments]  # 5' ends (will send outgoing bond)

    # Distance matrix: cost[i, j] = ||pos[out_idx[i]] - pos[in_idx[j]]|| (i != j)
    cost = np.full((K, K), np.inf)
    for i in range(K):
        for j in range(K):
            if i == j:
                continue
            cost[i, j] = float(np.linalg.norm(pos[out_idx[i]] - pos[in_idx[j]]))

    # Nearest-neighbor TSP with closing edge
    visited = {0}
    order = [0]
    while len(order) < K:
        last = order[-1]
        nxt = None
        nxt_d = np.inf
        for j in range(K):
            if j in visited:
                continue
            if cost[last, j] < nxt_d:
                nxt_d, nxt = cost[last, j], j
        order.append(nxt)
        visited.add(nxt)
    glue_bonds = []
    for k in range(K):
        i = order[k]
        j = order[(k + 1) % K]
        glue_bonds.append((out_idx[i], in_idx[j], cost[i, j]))

    bond_lens = [b[2] for b in glue_bonds]
    print(f"glue bonds: {K} total")
    print(f"  min={min(bond_lens):.2f} median={np.median(bond_lens):.2f} max={max(bond_lens):.2f} nm")
    print(f"  total length: {sum(bond_lens):.1f} nm")

    # Apply glue bonds: out_i.next = in_j; in_j.prev = out_i
    # Also unify all fragment sids into one (use the smallest fragment sid)
    target_sid = min(frag_sids)
    for sid in frag_sids:
        for idx in by_sid[sid]:
            sid_old, base, prev, nxt = rows[idx]
            rows[idx] = [target_sid, base, prev, nxt]
    for (a, b, _) in glue_bonds:
        sid, base, prev, _ = rows[a]
        rows[a] = [sid, base, prev, b]
        sid, base, _, nxt = rows[b]
        rows[b] = [sid, base, a, nxt]

    # Verify the new fragment-loop is single circular component
    visited_v = set()
    components = []
    frag_indices_all = [i for i, r in enumerate(rows) if r[0] == target_sid]
    for s in frag_indices_all:
        if s in visited_v:
            continue
        cur, path = s, []
        while cur != -1 and cur not in visited_v:
            visited_v.add(cur)
            path.append(cur)
            cur = rows[cur][3]
        components.append((len(path), cur == s))
    print(f"glued fragment scaffold: {len(components)} components")
    for k, (l, circ) in enumerate(components[:3]):
        print(f"  comp{k}: len={l} circular={circ}")

    # Re-count strands
    new_n_strands = len(set(r[0] for r in rows))

    # Write
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "chimera.top", "w") as f:
        f.write(f"{n_nt} {new_n_strands}\n")
        for sid, b, prev, nxt in rows:
            f.write(f"{sid} {b} {prev} {nxt}\n")
    for fn in ("chimera.conf", "chimera.oxdna"):
        with open(OUT / fn, "w") as f:
            for h in header:
                f.write(h + "\n")
            for p, rest in conf_rows:
                f.write(f"{p[0]} {p[1]} {p[2]} {rest}\n")
    print(f"wrote {OUT}/chimera.{{top,conf,oxdna}}")

    # Render glue-bond histogram + 3D view
    fig, axes = plt.subplots(1, 2, figsize=(15, 6))

    ax = axes[0]
    ax.hist(bond_lens, bins=20, color="tab:purple", alpha=0.7)
    ax.axvline(0.4, color="black", linestyle=":", alpha=0.5, label="oxDNA bp ≈ 0.4 nm")
    ax.set_xlabel("glue bond length (nm)")
    ax.set_ylabel("count")
    ax.set_title(f"v4 fragment-glue bond lengths\n"
                 f"K={K} bonds, max={max(bond_lens):.1f} nm")
    ax.legend(); ax.grid(alpha=0.3)

    ax = axes[1]
    # 2D top-down view of fragment endpoints + glue bonds
    for sid, seq in fragments:
        seg = pos[seq]
        ax.plot(seg[:, 0], seg[:, 1], lw=0.6, alpha=0.6)
        ax.scatter(pos[seq[0], 0], pos[seq[0], 1], c="green", s=20, zorder=3, marker="^")
        ax.scatter(pos[seq[-1], 0], pos[seq[-1], 1], c="red", s=20, zorder=3, marker="v")
    for (a, b, d) in glue_bonds:
        ax.plot([pos[a, 0], pos[b, 0]], [pos[a, 1], pos[b, 1]],
                "k--", lw=1.0, alpha=0.5)
    ax.set_aspect("equal"); ax.set_xlabel("x (nm)"); ax.set_ylabel("y (nm)")
    ax.set_title(f"Fragments (colored) + glue bonds (dashed)\n"
                 f"green ▲ = in (3'-end), red ▼ = out (5'-end)")
    ax.grid(alpha=0.3)

    plt.suptitle(f"chimera_v4_glued — {K} J34 fragments glued into one loop\n"
                 f"total glue length {sum(bond_lens):.1f} nm",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = "figures/chimera_v4_glue_bonds_2026-05-11.png"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
