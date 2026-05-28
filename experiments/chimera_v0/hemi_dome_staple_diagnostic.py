#!/usr/bin/env python3
"""AFK63-T2: per-staple property diagnostic — what predicts shedding under MD?

PI hint (2026-05-28): "Simplify, if staple placement or scaffold routing is the
problem." This isolates the WHICH-properties question: of the 24 hemi+dome staples
that shed (67%) at 1e7 CUDA MD, what distinguishes them from the 12 that held?

For each staple, compute:
  1. length       — nt count from .top                             (short = weak)
  2. n_domains    — # contiguous scaffold-bound runs along the staple
                    (high = over-crossover'd; computed by spatial pairing)
  3. mean_z, std_z, dist_to_seam — geometric position relative to the splice plane
  4. binding_frac — fraction of staple nt within scaffold-binding range
                    (low = poorly-paired -> weak)

Then load disassoc.json to know which staples shed, and render:
  (a) staple length distribution, shed vs held
  (b) domain count distribution, shed vs held
  (c) length-vs-domain scatter colored by shed
  (d) distance-to-seam vs shed
  (e) a printed table of the 24 shed staples with all properties
  (f) the SINGLE strongest predictor identified by AUC

Usage:
  python hemi_dome_staple_diagnostic.py --top T --conf C --disassoc J --out F.png
"""
import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.spatial import KDTree
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OXDNA_NM = 0.8518
BIND_NM = 1.5   # max nt->scaffold distance counted as paired (B-DNA backbone ~1 nm)


def load_top(p):
    rows = []
    with open(p) as f:
        f.readline()
        for line in f:
            v = line.split()
            if len(v) >= 4:
                rows.append((int(v[0]), int(v[2]), int(v[3])))   # sid, prev, next
    return rows


def load_conf(p):
    pos = []
    with open(p) as f:
        for i, line in enumerate(f):
            if i < 3:
                continue
            v = line.split()
            if len(v) >= 3:
                pos.append([float(v[0]), float(v[1]), float(v[2])])
    return np.array(pos) * OXDNA_NM


def count_domains(staple_idx, scaf_set, prev, nxt, bound):
    """# contiguous runs of bound nt along the staple's covalent backbone."""
    # walk the staple via prev/next; whenever bound state flips False->True, +1 domain
    if not staple_idx:
        return 0
    visited = set()
    # find one terminus (no prev within staple) — fall back to any nt
    start = staple_idx[0]
    for i in staple_idx:
        if prev[i] not in staple_idx:
            start = i; break
    cur, n_dom, in_dom = start, 0, False
    while cur is not None and cur not in visited and cur in staple_idx:
        visited.add(cur)
        if bound[cur]:
            if not in_dom:
                n_dom += 1
                in_dom = True
        else:
            in_dom = False
        nx = nxt[cur]
        cur = nx if nx in staple_idx else None
    # if some staple nt not walked (cyclic / break), still count their domains
    for i in staple_idx:
        if i not in visited and bound[i]:
            n_dom += 1
    return n_dom


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", required=True)
    ap.add_argument("--conf", required=True)
    ap.add_argument("--disassoc", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seam-z", type=float, default=0.0)
    args = ap.parse_args()

    rows = load_top(args.top)
    pos = load_conf(args.conf)
    n = min(len(rows), len(pos))
    rows, pos = rows[:n], pos[:n]
    sids = np.array([r[0] for r in rows])
    prev = {i: r[1] for i, r in enumerate(rows)}
    nxt  = {i: r[2] for i, r in enumerate(rows)}
    pos[:, 0] -= pos[:, 0].mean()
    pos[:, 1] -= pos[:, 1].mean()

    scaf_id = Counter(sids).most_common(1)[0][0]
    scaf_idx = np.where(sids == scaf_id)[0]
    scaf_set = set(int(i) for i in scaf_idx)
    staple_ids = sorted([int(s) for s in np.unique(sids) if s != scaf_id])

    # spatial pairing: each non-scaffold nt -> nearest scaffold nt; mark bound if within BIND_NM
    tree = KDTree(pos[scaf_idx])
    dists, _ = tree.query(pos, k=1)
    bound = np.zeros(len(pos), dtype=bool)
    for i in range(len(pos)):
        if i not in scaf_set and dists[i] < BIND_NM:
            bound[i] = True

    # disassoc
    dd = json.loads(Path(args.disassoc).read_text())
    shed = {int(k) for k, v in dd.get("final", {}).get("per_staple", {}).items()
            if v.get("disassociated")}

    # per-staple
    props = {}
    for sid in staple_ids:
        si = [int(i) for i in np.where(sids == sid)[0]]
        z = pos[si, 2]
        props[sid] = {
            "length": len(si),
            "n_domains": count_domains(si, scaf_set, prev, nxt, bound),
            "mean_z": float(z.mean()),
            "std_z": float(z.std()),
            "dist_to_seam": float(abs(z.mean() - args.seam_z)),
            "binding_frac": float(bound[si].mean()),
            "shed": sid in shed,
        }

    shed_props = [props[s] for s in staple_ids if props[s]["shed"]]
    held_props = [props[s] for s in staple_ids if not props[s]["shed"]]

    def mean(lst, k): return float(np.mean([p[k] for p in lst])) if lst else float("nan")
    print(f"{'property':16s}  shed_mean  held_mean   delta")
    print("=" * 52)
    for k in ("length", "n_domains", "binding_frac", "dist_to_seam", "std_z"):
        sm, hm = mean(shed_props, k), mean(held_props, k)
        print(f"{k:16s}  {sm:9.2f}  {hm:9.2f}  {sm-hm:+.2f}")
    print(f"\nshed: {len(shed_props)}/{len(staple_ids)}  held: {len(held_props)}/{len(staple_ids)}")

    # crude AUC for each predictor (rank-based; higher value -> more likely shed)
    def auc(prop_key, invert=False):
        scores = np.array([props[s][prop_key] for s in staple_ids])
        if invert: scores = -scores
        labels = np.array([1 if props[s]["shed"] else 0 for s in staple_ids])
        order = np.argsort(scores)
        labels_sorted = labels[order]
        n_pos = labels_sorted.sum(); n_neg = len(labels_sorted) - n_pos
        if n_pos == 0 or n_neg == 0: return 0.5
        # Mann-Whitney AUC
        ranks = np.arange(1, len(labels_sorted) + 1)
        return float((ranks[labels_sorted == 1].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))

    aucs = {
        "shorter-staples-shed": auc("length", invert=True),
        "more-domains-shed": auc("n_domains"),
        "less-bound-shed": auc("binding_frac", invert=True),
        "near-seam-shed": auc("dist_to_seam", invert=True),
        "high-z-spread-shed": auc("std_z"),
    }
    print("\nAUC (1 = perfect predictor, 0.5 = chance, <0.5 = anti-correlated):")
    for k, v in sorted(aucs.items(), key=lambda kv: -abs(kv[1] - 0.5)):
        print(f"  {k:32s}  {v:.2f}")
    best = max(aucs.items(), key=lambda kv: abs(kv[1] - 0.5))
    print(f"\nSTRONGEST PREDICTOR: {best[0]} (AUC {best[1]:.2f})")

    # ---- figure ----
    fig, axes = plt.subplots(2, 3, figsize=(15, 9))
    fig.suptitle(f"Hemi+dome staple-shedding diagnostic — {len(shed_props)} shed / {len(held_props)} held\n"
                 f"strongest MD-shedding predictor: {best[0]} (AUC {best[1]:.2f})",
                 fontsize=12)

    def hist_pair(ax, key, label, bins=10):
        s = [p[key] for p in shed_props]; h = [p[key] for p in held_props]
        rng = (min(s + h + [0]), max(s + h))
        ax.hist(h, bins=bins, range=rng, alpha=0.65, color="#2ca02c", label="held")
        ax.hist(s, bins=bins, range=rng, alpha=0.65, color="#d62728", label="shed")
        ax.set_xlabel(label, fontsize=9); ax.set_ylabel("# staples", fontsize=9)
        ax.legend(fontsize=8)

    hist_pair(axes[0, 0], "length", "staple length (nt)")
    axes[0, 0].set_title(f"length  (AUC short→shed = {aucs['shorter-staples-shed']:.2f})", fontsize=10)
    hist_pair(axes[0, 1], "n_domains", "# scaffold-bound domains")
    axes[0, 1].set_title(f"domain count  (AUC more→shed = {aucs['more-domains-shed']:.2f})", fontsize=10)
    hist_pair(axes[0, 2], "binding_frac", "fraction of nt paired to scaffold")
    axes[0, 2].set_title(f"binding frac  (AUC low→shed = {aucs['less-bound-shed']:.2f})", fontsize=10)

    # scatter length vs n_domains, colored by shed
    ax = axes[1, 0]
    for sid in staple_ids:
        p = props[sid]
        c = "#d62728" if p["shed"] else "#2ca02c"
        ax.scatter(p["length"], p["n_domains"], c=c, s=40, alpha=0.7,
                   edgecolors="black", linewidths=0.5)
    ax.set_xlabel("length (nt)"); ax.set_ylabel("# domains")
    ax.set_title("length × domains (red=shed, green=held)", fontsize=10)

    # distance to seam vs shed
    ax = axes[1, 1]
    for sid in staple_ids:
        p = props[sid]
        c = "#d62728" if p["shed"] else "#2ca02c"
        ax.scatter(p["dist_to_seam"], p["binding_frac"], c=c, s=40, alpha=0.7,
                   edgecolors="black", linewidths=0.5)
    ax.set_xlabel("|mean_z - seam| (nm)"); ax.set_ylabel("binding fraction")
    ax.set_title("seam dist × binding (red=shed)", fontsize=10)

    # AUC bar
    ax = axes[1, 2]
    items = sorted(aucs.items(), key=lambda kv: aucs[kv[0]])
    ax.barh([k for k, _ in items], [v for _, v in items],
            color=["#1f77b4" if v >= 0.5 else "#999999" for _, v in items])
    ax.axvline(0.5, color="black", lw=1, ls="--")
    ax.set_xlim(0, 1); ax.set_xlabel("AUC")
    ax.set_title("predictor strength (>0.5 = predicts shed)", fontsize=10)

    fig.tight_layout(rect=(0, 0, 1, 0.94))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=150)
    print(f"\nfigure -> {args.out}")

    # dump props for downstream simplification step
    sidecar = Path(args.out).with_suffix(".json")
    sidecar.write_text(json.dumps({
        "shed_count": len(shed_props), "held_count": len(held_props),
        "means": {k: {"shed": mean(shed_props, k), "held": mean(held_props, k)}
                  for k in ("length", "n_domains", "binding_frac", "dist_to_seam", "std_z")},
        "auc": aucs, "strongest_predictor": best[0],
        "per_staple": {int(s): props[s] for s in staple_ids},
    }, indent=2, default=float))
    print(f"sidecar -> {sidecar}")


if __name__ == "__main__":
    main()
