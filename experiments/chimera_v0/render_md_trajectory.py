#!/usr/bin/env python3
"""render_md_trajectory.py — make the trajectory VIDEO the PI asked for.

Renders an oxDNA MD trajectory as an animated 3D point cloud, scaffold vs
staples colour-coded, with a slowly rotating camera. A staple that
disassociates flies away from the scaffold and is visually obvious. Also drops
a static "initial vs final" comparison panel.

Usage:
  render_md_trajectory.py --dir <md_pi_dir> --out <prefix> [--max-frames 150]
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, FFMpegWriter, PillowWriter
import numpy as np

OXDNA_NM = 0.8518


def load_top_sid(p):
    with open(p) as f:
        n_nt, n_strands = map(int, f.readline().split()[:2])
        sid = [int(line.split()[0]) for line in f if len(line.split()) >= 4]
    return n_nt, n_strands, np.array(sid)


def iter_confs(p):
    pos, t = [], 0
    with open(p) as f:
        for line in f:
            if line.startswith("t ="):
                if pos:
                    yield t, np.array(pos) * OXDNA_NM
                    pos = []
                t = float(line.split("=")[1])
            elif line.startswith(("b =", "E =")):
                continue
            else:
                v = line.split()
                if len(v) >= 3:
                    pos.append([float(v[0]), float(v[1]), float(v[2])])
    if pos:
        yield t, np.array(pos) * OXDNA_NM


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--out", required=True, help="output prefix")
    ap.add_argument("--max-frames", type=int, default=150)
    ap.add_argument("--title", default="")
    args = ap.parse_args()
    d = Path(args.dir)

    n_nt, n_strands, sid = load_top_sid(d / "init.top")
    scaffold_id = int(np.bincount(sid).argmax())
    is_scaf = sid == scaffold_id

    frames = list(iter_confs(d / "traj_relax.dat"))
    if not frames:
        raise SystemExit(f"no frames in {d/'traj_relax.dat'}")
    if len(frames) > args.max_frames:
        idx = np.linspace(0, len(frames) - 1, args.max_frames).astype(int)
        frames = [frames[i] for i in idx]
    print(f"{len(frames)} frames, {n_nt} nt, scaffold #{scaffold_id} "
          f"({is_scaf.sum()} nt), {n_strands-1} staples")

    # consistent axis limits from union of first & last frame (centered on scaffold)
    P0 = frames[0][1]
    c0 = P0[is_scaf].mean(axis=0)
    allP = np.vstack([P0 - c0, frames[-1][1] - frames[-1][1][is_scaf].mean(axis=0)])
    R = np.abs(allP).max() * 1.05

    # staple colours
    staple_ids = sorted(set(sid[~is_scaf].tolist()))
    cmap = plt.get_cmap("hsv")
    scol = {s: cmap(i / max(1, len(staple_ids))) for i, s in enumerate(staple_ids)}
    stp_colors = np.array([scol[s] for s in sid[~is_scaf]])

    fig = plt.figure(figsize=(8, 8))
    ax = fig.add_subplot(111, projection="3d")

    def draw(i):
        ax.clear()
        t, P = frames[i]
        c = P[is_scaf].mean(axis=0)
        Pc = P - c
        ax.scatter(*Pc[is_scaf].T, s=3, c="#1f4e79", alpha=0.55, label="scaffold")
        ax.scatter(*Pc[~is_scaf].T, s=6, c=stp_colors, alpha=0.9)
        ax.set_xlim(-R, R); ax.set_ylim(-R, R); ax.set_zlim(-R, R)
        ax.set_axis_off()
        ax.view_init(elev=18, azim=i * 1.6)
        ax.set_title(f"{args.title}\nstep {int(t/0.003):>8,}  "
                     f"frame {i+1}/{len(frames)}", fontsize=11)
        return []

    anim = FuncAnimation(fig, draw, frames=len(frames), interval=80)
    mp4 = f"{args.out}.mp4"
    # conda ffmpeg's libopenh264 is often broken; mpeg4 is always present
    for codec in ("mpeg4", "h264"):
        try:
            anim.save(mp4, writer=FFMpegWriter(fps=12, codec=codec, bitrate=3000))
            print(f"wrote {mp4} (codec={codec})")
            break
        except Exception as e:
            print(f"  ffmpeg codec={codec} failed: {str(e)[:80]}")
    # always also write a gif (autoplays inline in Slack)
    anim.save(f"{args.out}.gif", writer=PillowWriter(fps=12))
    print(f"wrote {args.out}.gif")
    plt.close(fig)

    # static initial-vs-final panel
    fig2 = plt.figure(figsize=(13, 6.5))
    for col, (label, fr) in enumerate([("INITIAL (t=0)", frames[0]),
                                        (f"FINAL (t={frames[-1][0]:.0f})", frames[-1])]):
        P = fr[1]
        ax = fig2.add_subplot(1, 2, col + 1, projection="3d")
        c = P[is_scaf].mean(axis=0)
        Pc = P - c
        ax.scatter(*Pc[is_scaf].T, s=4, c="#1f4e79", alpha=0.55)
        ax.scatter(*Pc[~is_scaf].T, s=8, c=stp_colors, alpha=0.9)
        ax.set_xlim(-R, R); ax.set_ylim(-R, R); ax.set_zlim(-R, R)
        ax.set_axis_off(); ax.view_init(elev=18, azim=35)
        ax.set_title(label, fontsize=13)
    fig2.suptitle(args.title + " — scaffold (blue) vs staples (colour)", fontsize=13)
    fig2.tight_layout()
    fig2.savefig(f"{args.out}_initial_vs_final.png", dpi=130)
    print(f"wrote {args.out}_initial_vs_final.png")


if __name__ == "__main__":
    main()
