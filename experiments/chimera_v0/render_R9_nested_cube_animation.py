#!/usr/bin/env python3
"""Render R9+nested_cube oxDNA trajectory as an animated GIF.

Approach: parse traj.dat (multi-frame oxDNA configuration file), color
nucleotides by SCAFFOLD vs STAPLE identity, render 3D scatter for each
frame, assemble GIF.
"""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter

ITER = Path("/home/dan/Documents/code/caDNAgentic/experiments/chimera_v0/iterations/chimera_R9_nested_cube_v19/md")
OXDNA_NM = 0.8518


def parse_topology(path):
    """Returns sid_array (one entry per nucleotide)."""
    sids = []
    with open(path) as f:
        f.readline()  # header
        for ln in f:
            parts = ln.split()
            if not parts: continue
            sids.append(int(parts[0]))
    return np.array(sids)


def parse_trajectory(path, n_nt):
    """Yields (t, positions_nm) for each frame in the trajectory."""
    with open(path) as f:
        while True:
            t_line = f.readline()
            if not t_line: break
            if not t_line.startswith("t = "):
                continue
            t = float(t_line.split("=")[1].strip())
            f.readline()  # box
            f.readline()  # E
            positions = np.empty((n_nt, 3))
            for i in range(n_nt):
                ln = f.readline()
                parts = ln.split()
                positions[i] = [float(parts[0]), float(parts[1]), float(parts[2])]
            yield t, positions * OXDNA_NM


def main():
    sids = parse_topology(ITER / "init.top")
    n_nt = len(sids)

    # Identify scaffold strand (largest strand)
    unique_sids, counts = np.unique(sids, return_counts=True)
    scaffold_sid = unique_sids[np.argmax(counts)]
    scaffold_mask = (sids == scaffold_sid)
    scaffold_len = scaffold_mask.sum()
    n_strands = len(unique_sids)
    print(f"Total nt: {n_nt}, strands: {n_strands}")
    print(f"Scaffold sid {scaffold_sid}: {scaffold_len} nt ({scaffold_len/n_nt*100:.1f}%)")

    # Read all frames
    frames = list(parse_trajectory(ITER / "traj.dat", n_nt))
    print(f"Frames: {len(frames)}")
    if not frames:
        print("ERROR: no frames in traj.dat")
        return

    # Center frames on COM of first frame
    com0 = frames[0][1].mean(axis=0)
    centered = [(t, P - com0) for t, P in frames]

    # Compute fixed axis limits from all frames
    all_pts = np.vstack([P for _, P in centered])
    lim = np.abs(all_pts).max() * 1.05

    fig = plt.figure(figsize=(11, 10))
    ax = fig.add_subplot(111, projection="3d")

    def draw(idx):
        ax.clear()
        t, P = centered[idx]
        # Scaffold (one continuous loop) in dark red, staples in blue/gray gradient
        ax.scatter(P[scaffold_mask, 0], P[scaffold_mask, 1], P[scaffold_mask, 2],
                   c='darkred', s=6, alpha=0.85, label=f'SCAFFOLD ({scaffold_len} nt, ONE continuous loop)')

        # Staples - color by strand id for visual variety
        staple_mask = ~scaffold_mask
        ax.scatter(P[staple_mask, 0], P[staple_mask, 1], P[staple_mask, 2],
                   c=sids[staple_mask], s=4, alpha=0.5, cmap='viridis',
                   label=f'STAPLES ({n_strands-1} short strands, ~43 nt each)')

        ax.set_xlim(-lim, lim)
        ax.set_ylim(-lim, lim)
        ax.set_zlim(-lim, lim)
        ax.set_xlabel("x (nm)")
        ax.set_ylabel("y (nm)")
        ax.set_zlabel("z (nm)")
        ax.set_title(f"R9+nested_cube oxDNA relaxation (t={t:.0f})  "
                     f"frame {idx+1}/{len(centered)}",
                     fontsize=12, fontweight="bold")
        ax.legend(loc='upper right', fontsize=9)
        # Rotate viewpoint slowly
        ax.view_init(elev=18, azim=20 + idx * 4)
        return ax,

    anim = FuncAnimation(fig, draw, frames=len(centered), interval=200, blit=False)
    out = Path("/home/dan/Documents/code/caDNAgentic/figures/R9_nested_cube_trajectory_2026-05-21.gif")
    anim.save(out, writer=PillowWriter(fps=8))
    print(f"Saved: {out}")
    print(f"  scaffold = ONE strand of {scaffold_len} nt (CLOSED LOOP)")
    print(f"  staples = {n_strands-1} short strands averaging {(n_nt-scaffold_len)/(n_strands-1):.0f} nt each")


if __name__ == "__main__":
    main()
