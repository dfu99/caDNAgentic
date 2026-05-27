#!/usr/bin/env python3
"""render_md_validation_comparison.py — the MD-validation result figure.

Shows, across several chimeras run through the PI's DNA2 MD protocol:
  (A) potential energy U(t)
  (B) staple disassociation fraction over MD time  <- the PI's stability metric
  (C) initial vs final 3D structure for each design (scaffold blue / staples)

This is the figure that answers the PI's Slack note: energy-min E_pot/nt does
NOT tell you whether a design survives MD; disassociation does.

Usage:
  render_md_validation_comparison.py --out figures/md_validation.png \
      dir1:Label1 dir2:Label2 ...
  (each dir is an md_pi folder with init.top/init.conf/traj_relax.dat/energy_relax.dat)
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from analyze_disassociation import load_top, iter_confs, disassoc

DT = 0.003  # sim-time per step in these CPU runs


def load_energy(p):
    t, U = [], []
    for ln in open(p):
        v = ln.split()
        if len(v) >= 2 and not ln.startswith("#"):
            try:
                t.append(float(v[0])); U.append(float(v[1]))
            except ValueError:
                pass
    return np.array(t), np.array(U)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("specs", nargs="+", help="dir:label pairs")
    ap.add_argument("--out", required=True)
    ap.add_argument("--thresh", type=float, default=2.5)
    ap.add_argument("--max-frames", type=int, default=40)
    args = ap.parse_args()

    runs = []
    for spec in args.specs:
        d, _, label = spec.partition(":")
        d = Path(d)
        if not (d / "traj_relax.dat").exists():
            print(f"skip {d}: no traj_relax.dat"); continue
        n_nt, n_str, sid = load_top(d / "init.top")
        scaf = int(np.bincount(sid).argmax())
        frames = list(iter_confs(d / "traj_relax.dat"))
        if len(frames) > args.max_frames:
            idx = np.linspace(0, len(frames) - 1, args.max_frames).astype(int)
            frames = [frames[i] for i in idx]
        steps, fracs = [], []
        for t, pos in frames:
            n_off, n_st, _ = disassoc(pos, sid, scaf, args.thresh)
            steps.append(t); fracs.append(n_off / n_st)
        et, eU = load_energy(d / "energy_relax.dat")
        runs.append(dict(label=label or d.parent.name, n_nt=n_nt, n_str=n_str,
                         scaf=scaf, sid=sid, frames=frames,
                         steps=np.array(steps), fracs=np.array(fracs),
                         et=et / DT, eU=eU))
        print(f"{label}: {n_nt} nt, final disassoc {fracs[-1]*100:.0f}% "
              f"@ step {int(steps[-1]):,}")

    n = len(runs)
    colors = plt.get_cmap("tab10")(np.linspace(0, 1, max(3, n)))
    fig = plt.figure(figsize=(15, 9))
    gs = fig.add_gridspec(2, max(2, n), height_ratios=[1.0, 1.2], hspace=0.32, wspace=0.25)

    # (A) energy
    axA = fig.add_subplot(gs[0, 0])
    for r, c in zip(runs, colors):
        axA.plot(r["et"], r["eU"], color=c, lw=1.6, label=r["label"])
    axA.set_xlabel("MD step"); axA.set_ylabel("potential energy / nt (sim units)")
    axA.set_title("(A) Energy relaxes & plateaus", fontsize=11)
    axA.legend(fontsize=8); axA.grid(alpha=0.3)

    # (B) disassociation
    axB = fig.add_subplot(gs[0, 1])
    for r, c in zip(runs, colors):
        axB.plot(r["steps"], r["fracs"] * 100, "o-", color=c, lw=1.8, ms=4,
                 label=f"{r['label']} ({r['fracs'][-1]*100:.0f}%)")
    axB.axhline(10, ls="--", c="green", alpha=0.6, lw=1)
    axB.axhline(30, ls="--", c="red", alpha=0.6, lw=1)
    axB.set_xlabel("MD step"); axB.set_ylabel(f"% staples disassociated (> {args.thresh:.1f} nm)")
    axB.set_title("(B) Staple disassociation — the real stability metric", fontsize=11)
    axB.legend(fontsize=8, loc="upper left"); axB.grid(alpha=0.3)
    axB.set_ylim(-2, max(35, axB.get_ylim()[1]))

    # (C) initial vs final per design
    for j, (r, c) in enumerate(zip(runs, colors)):
        sid = r["sid"]; is_scaf = sid == r["scaf"]
        P0 = r["frames"][0][1]; Pf = r["frames"][-1][1]
        cc = P0[is_scaf].mean(0)
        Rlim = np.abs(np.vstack([P0 - cc, Pf - Pf[is_scaf].mean(0)])).max() * 1.05
        # draw the FINAL structure (it shows the damage); staples in red
        ax = fig.add_subplot(gs[1, j], projection="3d")
        Pc = Pf - Pf[is_scaf].mean(0)
        ax.scatter(*Pc[is_scaf].T, s=2, c="#1f4e79", alpha=0.5)
        ax.scatter(*Pc[~is_scaf].T, s=5, c="#d62728", alpha=0.8)
        ax.set_xlim(-Rlim, Rlim); ax.set_ylim(-Rlim, Rlim); ax.set_zlim(-Rlim, Rlim)
        ax.set_axis_off(); ax.view_init(elev=16, azim=35)
        ax.set_title(f"{r['label']}\nFINAL: {r['fracs'][-1]*100:.0f}% staples off",
                     fontsize=10, color=c)

    fig.suptitle("Chimera MD validation (DNA2, 300K) — energy-min is NOT enough; "
                 "MD reveals staple disassociation", fontsize=13, y=0.98)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=130, bbox_inches="tight")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
