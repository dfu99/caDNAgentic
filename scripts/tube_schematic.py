#!/usr/bin/env python3
"""Schematic of the TARGET shape for the fidelity A/B run.

Target: hollow open-ended tube, diameter 25 nm, length 40 nm (genus-1 hollow tube).
Renders schematic.png (3D wireframe + dimensioned side silhouette) and writes an
open-cylinder mesh to schematic.ply. Pure numpy/matplotlib -- no design deps.
"""
import argparse, math, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch


def tube_mesh(radius, length, n_theta=64, n_z=24):
    """Open-ended hollow cylinder mesh (no caps). Returns (verts, faces)."""
    thetas = np.linspace(0, 2 * math.pi, n_theta, endpoint=False)
    zs = np.linspace(-length / 2.0, length / 2.0, n_z)
    verts = []
    for z in zs:
        for th in thetas:
            verts.append([radius * math.cos(th), radius * math.sin(th), z])
    verts = np.array(verts)
    faces = []
    for i in range(n_z - 1):
        for j in range(n_theta):
            a = i * n_theta + j
            b = i * n_theta + (j + 1) % n_theta
            c = (i + 1) * n_theta + (j + 1) % n_theta
            d = (i + 1) * n_theta + j
            faces.append([a, b, c])
            faces.append([a, c, d])
    return verts, faces


def write_ply(path, verts, faces):
    with open(path, "w") as f:
        f.write("ply\nformat ascii 1.0\n")
        f.write(f"element vertex {len(verts)}\n")
        f.write("property float x\nproperty float y\nproperty float z\n")
        f.write(f"element face {len(faces)}\n")
        f.write("property list uchar int vertex_indices\n")
        f.write("end_header\n")
        for v in verts:
            f.write(f"{v[0]:.4f} {v[1]:.4f} {v[2]:.4f}\n")
        for tri in faces:
            f.write(f"3 {tri[0]} {tri[1]} {tri[2]}\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--diameter", type=float, default=25.0)
    ap.add_argument("--length", type=float, default=40.0)
    ap.add_argument("--out", type=str, required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    R = args.diameter / 2.0
    L = args.length

    verts, faces = tube_mesh(R, L)
    write_ply(os.path.join(args.out, "schematic.ply"), verts, faces)

    fig = plt.figure(figsize=(11, 5.2))
    fig.suptitle("TARGET: hollow tube  ·  diameter 25 nm  ·  length 40 nm  ·  genus 1",
                 fontsize=14, weight="bold")

    # --- 3D wireframe of the open tube ---
    ax = fig.add_subplot(1, 2, 1, projection="3d")
    thetas = np.linspace(0, 2 * math.pi, 60)
    for z in np.linspace(-L / 2, L / 2, 9):          # rings
        ax.plot(R * np.cos(thetas), R * np.sin(thetas), z, color="#2c6fbb", lw=1.0, alpha=0.8)
    for th in np.linspace(0, 2 * math.pi, 16, endpoint=False):  # verticals
        ax.plot([R * math.cos(th)] * 2, [R * math.sin(th)] * 2, [-L / 2, L / 2],
                color="#7aa8d8", lw=0.6, alpha=0.6)
    ax.set_box_aspect((1, 1, L / (2 * R)))
    ax.set_title("3D wireframe (open-ended, hollow)", fontsize=10)
    ax.set_xlabel("x (nm)"); ax.set_ylabel("y (nm)"); ax.set_zlabel("z (nm)")
    ax.view_init(elev=18, azim=35)

    # --- Dimensioned side silhouette (the fidelity target outline) ---
    ax2 = fig.add_subplot(1, 2, 2)
    ax2.add_patch(Rectangle((-R, -L / 2), 2 * R, L, fill=True, facecolor="#cfe0f2",
                            edgecolor="#12335c", lw=2.2))
    # hollow interior hint (inner walls dashed)
    ax2.plot([-R + 1.2, -R + 1.2], [-L / 2, L / 2], "--", color="#12335c", lw=0.9, alpha=0.7)
    ax2.plot([R - 1.2, R - 1.2], [-L / 2, L / 2], "--", color="#12335c", lw=0.9, alpha=0.7)
    ax2.annotate("", xy=(R, L / 2 + 3), xytext=(-R, L / 2 + 3),
                 arrowprops=dict(arrowstyle="<->", color="#c0392b", lw=1.6))
    ax2.text(0, L / 2 + 5, "diameter 25 nm", ha="center", color="#c0392b", fontsize=10, weight="bold")
    ax2.annotate("", xy=(R + 5, L / 2), xytext=(R + 5, -L / 2),
                 arrowprops=dict(arrowstyle="<->", color="#c0392b", lw=1.6))
    ax2.text(R + 7, 0, "length 40 nm", va="center", rotation=90, color="#c0392b",
             fontsize=10, weight="bold")
    ax2.set_xlim(-R - 12, R + 14); ax2.set_ylim(-L / 2 - 10, L / 2 + 12)
    ax2.set_aspect("equal"); ax2.set_title("Side silhouette (= fidelity target outline)", fontsize=10)
    ax2.set_xlabel("radial (nm)"); ax2.set_ylabel("axial (nm)")
    ax2.grid(alpha=0.25)

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    out_png = os.path.join(args.out, "schematic.png")
    fig.savefig(out_png, dpi=140)
    print("wrote", out_png)
    print("wrote", os.path.join(args.out, "schematic.ply"),
          f"({len(verts)} verts, {len(faces)} faces)")


if __name__ == "__main__":
    main()
