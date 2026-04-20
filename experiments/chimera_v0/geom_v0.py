"""
geom_v0.py — Geometric mock-up of chimeric sphere + dodecahedron.

This is a pure-geometry placeholder, NOT a real DNA design yet. It lets us
visualize the target shape and check that the equator interface is sane
before committing to scaffold routing in cadnano JSON.

Outputs:
  renders/chimera_v0_<timestamp>.png — 3D matplotlib scatter
"""

import argparse
import datetime as dt
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
from mpl_toolkits.mplot3d.art3d import Poly3DCollection


PHI = (1 + math.sqrt(5)) / 2  # Golden ratio — used for dodecahedron vertices


def hemisphere_helix_positions(radius_nm=30.0, ring_spacing_nm=2.5):
    """Sample helix positions on the bottom hemisphere as DNAxiS rings.

    Each ring is a horizontal circle at constant z. Ring radius shrinks
    from the equator (r=R, z=0) to the south pole (r=0, z=-R).

    Returns: list of (x,y,z) helix positions, plus list of ring radii.
    """
    positions = []
    rings = []
    n_rings = max(1, int(round(radius_nm / ring_spacing_nm)))
    for i in range(n_rings + 1):
        z = -radius_nm + i * ring_spacing_nm
        if z > 0:
            break
        r = math.sqrt(max(0.0, radius_nm**2 - z**2))
        # Number of helices around this ring; ~2.6 nm spacing per helix
        n_hel = max(1, int(round(2 * math.pi * r / 2.6))) if r > 0 else 1
        for k in range(n_hel):
            theta = 2 * math.pi * k / max(1, n_hel)
            positions.append((r * math.cos(theta), r * math.sin(theta), z))
        rings.append((z, r, n_hel))
    return np.array(positions), rings


def dodecahedron_vertices(edge_nm=21.0):
    """Standard regular dodecahedron — 20 vertices.

    Edge length is set by scaling the canonical phi-based coordinates.
    Returns: (20, 3) array of vertex positions.
    """
    a, b = 1.0, PHI
    inv = 1.0 / PHI
    raw = []
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (-1, 1):
                raw.append((x * a, y * a, z * a))
    for x in (-inv, inv):
        for y in (-b, b):
            raw.append((0, x, y))
            raw.append((x, y, 0))
            raw.append((y, 0, x))
    raw = np.unique(np.round(np.array(raw), 6), axis=0)
    # Canonical edge length for these coords is 2/phi
    canonical_edge = 2.0 / PHI
    scale = edge_nm / canonical_edge
    return raw * scale


def dodecahedron_edges(verts, edge_nm):
    """Return list of (i,j) index pairs that are dodecahedron edges."""
    n = len(verts)
    edges = []
    tol = 0.05 * edge_nm
    for i in range(n):
        for j in range(i + 1, n):
            d = np.linalg.norm(verts[i] - verts[j])
            if abs(d - edge_nm) < tol:
                edges.append((i, j))
    return edges


def render(out_path: Path, radius_nm=30.0, edge_nm=21.0):
    hemi_pts, rings = hemisphere_helix_positions(radius_nm)
    # Place dodecahedron above the hemisphere — bottom vertex at z=0 (equator)
    dodec = dodecahedron_vertices(edge_nm)
    # Lift so its lowest vertex sits at z = 0
    dodec[:, 2] -= dodec[:, 2].min()
    edges = dodecahedron_edges(dodec, edge_nm)

    fig = plt.figure(figsize=(8, 9))
    ax = fig.add_subplot(111, projection="3d")

    # Hemisphere helix points
    ax.scatter(
        hemi_pts[:, 0], hemi_pts[:, 1], hemi_pts[:, 2],
        c="#1f77b4", s=8, alpha=0.6, label=f"Hemisphere ({len(hemi_pts)} helix sites)",
    )

    # Equator ring (highlight)
    eq_idx = hemi_pts[:, 2] > -1.0
    ax.scatter(
        hemi_pts[eq_idx, 0], hemi_pts[eq_idx, 1], hemi_pts[eq_idx, 2],
        c="#d62728", s=20, label="Equator interface",
    )

    # Dodecahedron edges
    for i, j in edges:
        xs = [dodec[i, 0], dodec[j, 0]]
        ys = [dodec[i, 1], dodec[j, 1]]
        zs = [dodec[i, 2], dodec[j, 2]]
        ax.plot(xs, ys, zs, c="#2ca02c", lw=1.5, alpha=0.8)
    ax.scatter(
        dodec[:, 0], dodec[:, 1], dodec[:, 2],
        c="#2ca02c", s=30, label=f"Dodecahedron ({len(dodec)} verts, {len(edges)} edges)",
    )

    ax.set_xlabel("x (nm)")
    ax.set_ylabel("y (nm)")
    ax.set_zlabel("z (nm)")
    ax.set_title(
        f"Chimeric DNA origami v0 — geometric layout\n"
        f"Hemisphere R={radius_nm} nm | Dodecahedron edge={edge_nm} nm | "
        f"{len(rings)} rings, {len(hemi_pts)} hemisphere sites"
    )
    ax.legend(loc="upper left", fontsize=8)
    # Equal aspect
    max_range = max(radius_nm, dodec[:, 2].max())
    ax.set_box_aspect([1, 1, (max_range + radius_nm) / (2 * radius_nm)])

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=140, bbox_inches="tight")
    plt.close(fig)
    return out_path, len(hemi_pts), len(dodec), len(edges), len(rings)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--radius", type=float, default=30.0)
    p.add_argument("--edge", type=float, default=21.0)
    p.add_argument("--out", type=Path, default=None)
    args = p.parse_args()

    if args.out is None:
        ts = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        args.out = Path("renders") / f"chimera_v0_{ts}.png"

    out, n_hel, n_v, n_e, n_r = render(args.out, args.radius, args.edge)
    print(f"Rendered: {out}")
    print(f"  Hemisphere: {n_hel} helix sites in {n_r} rings (R={args.radius} nm)")
    print(f"  Dodecahedron: {n_v} vertices, {n_e} edges (edge={args.edge} nm)")


if __name__ == "__main__":
    main()
