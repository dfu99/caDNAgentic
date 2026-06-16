#!/usr/bin/env python3
"""render_letters.py — preview routed block-letter meshes as a word (PI 2026-06-16 letters demo)."""
import argparse
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

EXP = Path(__file__).resolve().parent


def read_ply(path):
    verts, faces = [], []
    with open(path) as f:
        lines = f.read().splitlines()
    nv = nf = 0
    i = 0
    while not lines[i].startswith("end_header"):
        if lines[i].startswith("element vertex"):
            nv = int(lines[i].split()[-1])
        if lines[i].startswith("element face"):
            nf = int(lines[i].split()[-1])
        i += 1
    i += 1
    for _ in range(nv):
        verts.append([float(x) for x in lines[i].split()[:3]]); i += 1
    for _ in range(nf):
        p = [int(x) for x in lines[i].split()]; faces.append(p[1:1 + p[0]]); i += 1
    return np.array(verts), faces


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--word", default="CELL")
    ap.add_argument("--plydir", default=str(EXP / "custom_ply"))
    ap.add_argument("--out", default=str(EXP.parent.parent / "figures/letters_cell.png"))
    a = ap.parse_args()
    plydir = Path(a.plydir)
    fig = plt.figure(figsize=(12, 4.2))
    ax = fig.add_subplot(111, projection="3d")
    xoff = 0.0
    colors = ["#2c7fb8", "#41b6c4", "#7fcdbb", "#1d91c0", "#225ea8", "#253494"]
    for k, ch in enumerate(a.word.upper()):
        p = plydir / f"letter_{ch}.ply"
        if not p.exists():
            continue
        V, F = read_ply(p)
        V = V.copy(); V[:, 0] += xoff
        polys = [V[f] for f in F]
        pc = Poly3DCollection(polys, facecolor=colors[k % len(colors)], edgecolor="k", linewidths=0.4, alpha=0.95)
        ax.add_collection3d(pc)
        width = V[:, 0].max() - (xoff)
        xoff = V[:, 0].max() + 0.8
    ax.set_xlim(0, xoff); ax.set_ylim(-0.5, 5.5); ax.set_zlim(-1, 2)
    ax.set_box_aspect((xoff, 5.5, 2.5))
    ax.view_init(elev=68, azim=-90)
    ax.set_axis_off()
    ax.set_title(f'"{a.word.upper()}" — each letter a routable DNA-origami wireframe (one scaffold + staples)',
                 fontsize=12, y=0.92)
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    fig.savefig(a.out, dpi=140, bbox_inches="tight")
    print("wrote", a.out)


if __name__ == "__main__":
    main()
