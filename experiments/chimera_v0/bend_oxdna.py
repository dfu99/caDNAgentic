#!/usr/bin/env python3
"""bend_oxdna.py — sweep a straight DNA bundle along an arbitrary space curve.

Takes a STRAIGHT multi-helix bundle/tube emitted by DNAxiS (rings stacked along
+z, scaffold + staple crossovers already routed) and re-lays it along a curved
centerline by integrating a Frenet frame from a per-arclength curvature kappa(s)
and torsion tau(s). The cross-section is carried rigidly along the frame; the
.top (strands, 3'/5' neighbours, every crossover) is copied through UNCHANGED —
only 3D coordinates and the per-nucleotide a1/a3 frames move. This is the
MagicDNA / Dietz way to curve a helix bundle: bend the axis along a path.

One knob set -> many shapes (the point: keep trying structures, cheaply):
  --mode arc     constant curvature      -> circular arc (knob: --bend-deg)
  --mode scurve  curvature flips at mid   -> S / ogee     (knob: --bend-deg)
  --mode wave    sinusoidal curvature     -> serpentine   (--bend-deg, --n-wave)
  --mode helix   curvature + torsion      -> 3D coil      (--bend-deg, --twist-deg)
  --mode coil    alias of helix (big tau)
kappa,tau are per-arclength; total tangent turn over the bundle = bend-deg.

Usage:
  bend_oxdna.py --top straight.top --conf straight.oxdna --mode helix \
                --bend-deg 360 --twist-deg 360 \
                --out-top chimera.top --out-conf chimera.oxdna
"""
import argparse
import math
from pathlib import Path

import numpy as np

NM_TO_OXDNA = 1.0 / 0.8518


def read_conf(path):
    lines = Path(path).read_text().splitlines()
    t_line = lines[0]
    box = [float(x) for x in lines[1].split()[2:5]]
    rows = [[float(x) for x in ln.split()] for ln in lines[3:] if ln.strip()]
    return t_line, box, np.array(rows)


def integrate_frames(z_grid, kappa, tau):
    """Frenet-Serret integration along z_grid. Returns (C,T,N,B) per grid point.
    Start: C=0, T=+z, N=+x, B=+y so a zero-curvature run is the identity."""
    C = np.array([0.0, 0.0, 0.0]); T = np.array([0.0, 0.0, 1.0])
    N = np.array([1.0, 0.0, 0.0]); B = np.array([0.0, 1.0, 0.0])
    out = []
    n = len(z_grid)
    for i in range(n):
        out.append((C.copy(), T.copy(), N.copy(), B.copy()))
        if i + 1 < n:
            ds = z_grid[i + 1] - z_grid[i]
            k, t = kappa[i], tau[i]
            T = T + k * N * ds
            N = N + (-k * T + t * B) * ds
            B = B - t * N * ds
            T /= np.linalg.norm(T)
            N = N - np.dot(N, T) * T; N /= np.linalg.norm(N)
            B = np.cross(T, N)
            C = C + T * ds
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--top", required=True)
    ap.add_argument("--conf", required=True)
    ap.add_argument("--mode", choices=["arc", "scurve", "wave", "helix", "coil"], default="arc")
    ap.add_argument("--bend-deg", type=float, default=90.0,
                    help="total in-plane tangent turn over the bundle length (deg)")
    ap.add_argument("--twist-deg", type=float, default=180.0,
                    help="total torsion (out-of-plane precession) for helix/coil (deg)")
    ap.add_argument("--n-wave", type=float, default=2.0, help="wave mode: number of curvature cycles")
    ap.add_argument("--axis", choices=["z", "y", "x"], default="z")
    ap.add_argument("--out-top", required=True)
    ap.add_argument("--out-conf", required=True)
    args = ap.parse_args()

    t_line, box, rows = read_conf(args.conf)
    axmap = {"z": (0, 1, 2), "y": (0, 2, 1), "x": (2, 1, 0)}[args.axis]
    inv = np.argsort(axmap)
    P = rows[:, 0:3][:, axmap]
    A1 = rows[:, 3:6][:, axmap]
    A3 = rows[:, 6:9][:, axmap]

    z = P[:, 2]
    z0, z1 = float(z.min()), float(z.max())
    L = max(z1 - z0, 1e-6)
    cx, cy = float(P[:, 0].mean()), float(P[:, 1].mean())

    # fine integration grid along the bundle axis
    ng = max(200, int(L / 0.5))
    zg = np.linspace(z0, z1, ng)
    sg = zg - z0
    theta = math.radians(args.bend_deg)
    tw = math.radians(args.twist_deg)
    if args.mode == "arc":
        kap = np.full(ng, theta / L); tau = np.zeros(ng)
    elif args.mode == "scurve":
        kap = np.where(sg < L / 2, theta / L, -theta / L); tau = np.zeros(ng)
    elif args.mode == "wave":
        kap = (theta / L) * np.sin(2 * math.pi * args.n_wave * sg / L); tau = np.zeros(ng)
    else:  # helix / coil
        kap = np.full(ng, theta / L); tau = np.full(ng, tw / L)

    frames = integrate_frames(zg, kap, tau)
    idx = np.clip(np.searchsorted(zg, P[:, 2]), 0, ng - 1)

    new = np.zeros_like(P); nA1 = np.zeros_like(A1); nA3 = np.zeros_like(A3)
    for i in range(P.shape[0]):
        C, T, N, B = frames[idx[i]]
        px, py = P[i, 0] - cx, P[i, 1] - cy
        new[i] = C + px * N + py * B
        for src, dst in ((A1, nA1), (A3, nA3)):
            vx, vy, vz = src[i]
            dst[i] = vx * N + vy * B + vz * T

    new_pos = new[:, inv]; new_a1 = nA1[:, inv]; new_a3 = nA3[:, inv]
    new_pos -= new_pos.mean(axis=0)
    span = float(np.max(np.abs(new_pos)) * 2 + 20 * NM_TO_OXDNA)
    box_s = max(span, max(box))

    rows[:, 0:3] = new_pos; rows[:, 3:6] = new_a1; rows[:, 6:9] = new_a3
    out = [t_line, f"b = {box_s:.6f} {box_s:.6f} {box_s:.6f}", "E = 0.0 0.0 0.0"]
    out += [" ".join(f"{v:.6f}" for v in r) for r in rows]
    Path(args.out_conf).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out_top).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out_conf).write_text("\n".join(out) + "\n")
    Path(args.out_top).write_text(Path(args.top).read_text())
    print(f"{args.mode}: {P.shape[0]} nt, bend={args.bend_deg} twist={args.twist_deg} "
          f"L={L*0.8518:.1f}nm box={box_s:.1f}")


if __name__ == "__main__":
    main()
