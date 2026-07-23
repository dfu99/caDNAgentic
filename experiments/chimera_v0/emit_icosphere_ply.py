"""Emit a PLY mesh of the V14 icosphere upper half (chimera dome target) for pyDAEDALUS input."""

import argparse
import math
from pathlib import Path

import numpy as np

PHI = (1 + math.sqrt(5)) / 2


def icosphere_upper_half(frequency: int, base_radius: float):
    """Subdivided icosahedron upper half. Returns (verts_nm, faces_idx)."""
    verts = []
    for x in (-1, 1):
        for y in (-1, 1):
            verts.append((0, x, y * PHI))
            verts.append((x, y * PHI, 0))
            verts.append((y * PHI, 0, x))
    verts = np.array(sorted(set(map(tuple, verts))))

    edge_len = 2.0
    tol = 0.05
    faces = []
    for i in range(len(verts)):
        for j in range(i + 1, len(verts)):
            for k in range(j + 1, len(verts)):
                if (abs(np.linalg.norm(verts[i] - verts[j]) - edge_len) < tol
                        and abs(np.linalg.norm(verts[j] - verts[k]) - edge_len) < tol
                        and abs(np.linalg.norm(verts[i] - verts[k]) - edge_len) < tol):
                    faces.append((i, j, k))

    def subdivide(v, f):
        new_v = list(v)
        midpoints = {}
        def mid(a, b):
            key = tuple(sorted([a, b]))
            if key in midpoints:
                return midpoints[key]
            mp = ((np.array(new_v[a]) + np.array(new_v[b])) / 2).tolist()
            mp_n = np.array(mp) / np.linalg.norm(mp) * np.linalg.norm(new_v[a])
            midpoints[key] = len(new_v)
            new_v.append(mp_n.tolist())
            return midpoints[key]
        new_f = []
        for (a, b, c) in f:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            new_f += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        return [list(p) for p in new_v], new_f

    for _ in range(frequency - 1):
        verts, faces = subdivide([list(v) for v in verts], faces)
    verts = np.array(verts)

    # Project to unit sphere
    verts = verts / np.linalg.norm(verts, axis=1, keepdims=True)

    # Upper half: keep z >= 0
    keep_mask = verts[:, 2] >= -0.01
    keep_idx = {old: new for new, old in enumerate(np.where(keep_mask)[0])}
    new_verts = verts[keep_mask]
    new_faces = [
        (keep_idx[a], keep_idx[b], keep_idx[c])
        for (a, b, c) in faces
        if a in keep_idx and b in keep_idx and c in keep_idx
    ]

    # Scale so equator vertices have radius = base_radius
    near_eq = new_verts[np.abs(new_verts[:, 2]) < 0.1]
    scale = base_radius / np.linalg.norm(near_eq[:, :2], axis=1).mean() if len(near_eq) else base_radius
    new_verts = new_verts * scale

    return new_verts, new_faces


def icosphere_full(frequency: int, radius: float):
    """Closed icosphere (full sphere, no equator cut). Returns (verts_nm, faces_idx)."""
    verts = []
    for x in (-1, 1):
        for y in (-1, 1):
            verts.append((0, x, y * PHI))
            verts.append((x, y * PHI, 0))
            verts.append((y * PHI, 0, x))
    verts = np.array(sorted(set(map(tuple, verts))))
    edge_len = 2.0
    tol = 0.05
    faces = []
    for i in range(len(verts)):
        for j in range(i + 1, len(verts)):
            for k in range(j + 1, len(verts)):
                if (abs(np.linalg.norm(verts[i] - verts[j]) - edge_len) < tol
                        and abs(np.linalg.norm(verts[j] - verts[k]) - edge_len) < tol
                        and abs(np.linalg.norm(verts[i] - verts[k]) - edge_len) < tol):
                    faces.append((i, j, k))

    def subdivide(v, f):
        new_v = list(v)
        midpoints = {}
        def mid(a, b):
            key = tuple(sorted([a, b]))
            if key in midpoints:
                return midpoints[key]
            mp = ((np.array(new_v[a]) + np.array(new_v[b])) / 2).tolist()
            mp_n = np.array(mp) / np.linalg.norm(mp) * np.linalg.norm(new_v[a])
            midpoints[key] = len(new_v)
            new_v.append(mp_n.tolist())
            return midpoints[key]
        new_f = []
        for (a, b, c) in f:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            new_f += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        return [list(p) for p in new_v], new_f

    for _ in range(frequency - 1):
        verts, faces = subdivide([list(v) for v in verts], faces)
    verts = np.array(verts)
    verts = verts / np.linalg.norm(verts, axis=1, keepdims=True) * radius
    return verts, faces


def write_ply(path: Path, verts, faces):
    with open(path, "w") as f:
        f.write("ply\n")
        f.write("format ascii 1.0\n")
        f.write(f"element vertex {len(verts)}\n")
        f.write("property float32 x\nproperty float32 y\nproperty float32 z\n")
        f.write(f"element face {len(faces)}\n")
        f.write("property list uint8 int32 vertex_indices\n")
        f.write("end_header\n")
        for v in verts:
            f.write(f"{v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
        for face in faces:
            f.write(f"{len(face)} " + " ".join(str(i) for i in face) + "\n")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--freq", type=int, default=2)
    p.add_argument("--radius", type=float, default=20.0)
    p.add_argument("--out", type=Path,
                   default=Path("experiments/chimera_v0/iterations/v14_freq2_R20_dome.ply"))
    p.add_argument("--close-base", action="store_true",
                   help="Add a base face (single polygon) closing the equator -- needed by pyDAEDALUS")
    p.add_argument("--full-sphere", action="store_true",
                   help="Emit the full closed icosphere (not upper half) -- safest for pyDAEDALUS")
    args = p.parse_args()

    if args.full_sphere:
        verts, faces = icosphere_full(args.freq, args.radius)
    else:
        verts, faces = icosphere_upper_half(args.freq, args.radius)

    if args.close_base:
        import math
        eq_idx = [i for i in range(len(verts)) if abs(verts[i, 2]) < 0.5]
        eq_idx.sort(key=lambda i: math.atan2(verts[i, 1], verts[i, 0]))
        # Add as a single n-gon face (vertices in angular order, reversed for outward normal)
        faces = list(faces) + [tuple(reversed(eq_idx))]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_ply(args.out, verts, faces)

    # Edge stats
    edges_set = set()
    for face in faces:
        for k in range(len(face)):
            edges_set.add(frozenset((face[k], face[(k+1) % len(face)])))
    edge_lens = [np.linalg.norm(verts[list(e)[0]] - verts[list(e)[1]]) for e in edges_set]

    print(f"Wrote: {args.out}")
    print(f"  Vertices: {len(verts)}")
    print(f"  Faces:    {len(faces)}")
    print(f"  Edges:    {len(edges_set)}")
    print(f"  Edge length: min={min(edge_lens):.2f} mean={np.mean(edge_lens):.2f} max={max(edge_lens):.2f} nm")
    print(f"  Base radius: {args.radius} nm")


if __name__ == "__main__":
    main()
