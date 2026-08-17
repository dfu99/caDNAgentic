"""Structure — the universal 3D representation of a DNA nanostructure, parsed from oxDNA.

Every backend in this package emits oxDNA (top + conf), and oxDNA stores the FULL rigid-body pose of
each nucleotide: centre-of-mass position, a1 (the base-pairing direction), and a3 (the helical-axis /
stacking direction), plus strand connectivity in the topology. That is enough to understand the design
in 3D without the cadnano lattice — which is only one projection of this, not the master.

From pose + connectivity this derives, on demand (cached):
  * base_pairs — Watson-Crick partners (antiparallel a1, complementary base, close, mutual-nearest)
  * helices    — duplexes, as clusters of base-pair midpoints sharing an axis line (a3)
  * crossovers — strand transitions between helices
  * obbs       — one oriented bounding box per helix (centre, axis, half-length, radius)
  * voids      — empty interior regions (the geometric basis for cavity detection: a cavity is a
                 bounding volume that no helix OBB occupies)

Pure numpy; no cadnano, no external tools. Coordinates are in oxDNA length units (1 unit = 0.8518 nm).
"""
import math

import numpy as np

UNIT_NM = 0.8518
_COMPLEMENT = {"A": "T", "T": "A", "G": "C", "C": "G", "U": "A"}
# pairing thresholds (oxDNA units): paired COMs sit ~0.8u apart along a1, with a1 antiparallel
_PAIR_MAX_DIST = 1.3
_PAIR_A1_DOT = -0.75
_HELIX_XY_TOL = 1.2          # base-pair midpoints within this ⊥ distance are the same helix
_HELIX_RADIUS_NM = 1.2       # duplex radius for OBB / void tests


class Structure:
    def __init__(self, pos, a1, a3, base, strand, p3, p5, box=None):
        self.pos = np.asarray(pos, float)          # (N,3) centre of mass
        self.a1 = np.asarray(a1, float)            # (N,3) base-pairing direction
        self.a3 = np.asarray(a3, float)            # (N,3) helical axis / stacking
        self.base = list(base)                     # N base letters
        self.strand = np.asarray(strand, int)      # (N,) strand id
        self.p3 = np.asarray(p3, int)              # (N,) 3' neighbour index (-1 none)
        self.p5 = np.asarray(p5, int)              # (N,) 5' neighbour index (-1 none)
        self.box = np.asarray(box, float) if box is not None else None
        self._cache = {}

    @property
    def n(self):
        return len(self.base)

    # ----------------------------------------------------------------- parse
    @classmethod
    def from_oxdna(cls, top_path, conf_path):
        with open(top_path) as f:
            tlines = f.read().split("\n")
        n_nt = int(tlines[0].split()[0])
        strand, base, p3, p5 = [], [], [], []
        for i in range(n_nt):
            s, b, a, c = tlines[1 + i].split()[:4]
            strand.append(int(s)); base.append(b); p3.append(int(a)); p5.append(int(c))
        with open(conf_path) as f:
            clines = f.read().split("\n")
        box = None
        for ln in clines[:3]:
            if ln.startswith("b"):
                box = [float(x) for x in ln.split("=")[1].split()]
        pos, a1, a3 = [], [], []
        data = [ln for ln in clines[3:] if ln.strip()][:n_nt]
        for ln in data:
            p = ln.split()
            pos.append([float(p[0]), float(p[1]), float(p[2])])
            a1.append([float(p[3]), float(p[4]), float(p[5])])
            a3.append([float(p[6]), float(p[7]), float(p[8])])
        return cls(pos, a1, a3, base, strand, p3, p5, box)

    # ----------------------------------------------------------------- strands
    def strands(self):
        if "strands" not in self._cache:
            d = {}
            for i, s in enumerate(self.strand):
                d.setdefault(int(s), []).append(i)
            self._cache["strands"] = d
        return self._cache["strands"]

    def scaffold_strand(self):
        """Heuristic: the longest strand is the scaffold."""
        st = self.strands()
        return max(st, key=lambda s: len(st[s])) if st else None

    # ----------------------------------------------------------------- base pairs
    def base_pairs(self):
        """Dict i->j of Watson-Crick partners (mutual nearest, antiparallel a1, complementary)."""
        if "pairs" in self._cache:
            return self._cache["pairs"]
        from scipy.spatial import cKDTree
        tree = cKDTree(self.pos)
        best = {}
        for i in range(self.n):
            for j in tree.query_ball_point(self.pos[i], _PAIR_MAX_DIST):
                if j == i or self.strand[j] == self.strand[i]:
                    continue
                if _COMPLEMENT.get(self.base[i]) != self.base[j]:
                    continue
                if float(self.a1[i] @ self.a1[j]) > _PAIR_A1_DOT:
                    continue
                d = float(np.linalg.norm(self.pos[i] - self.pos[j]))
                if i not in best or d < best[i][1]:
                    best[i] = (j, d)
        pairs = {}
        for i, (j, _d) in best.items():                # keep only MUTUAL nearest
            if best.get(j, (None,))[0] == i:
                pairs[i] = j
        self._cache["pairs"] = pairs
        return pairs

    # ----------------------------------------------------------------- helices
    def helices(self):
        """List of helices. Each: {axis(3), point(3), members[nt idx], n_bp, length_nm}. A helix is a
        cluster of base-pair MIDPOINTS sharing an axis line (⊥ position), extended along mean a3."""
        if "helices" in self._cache:
            return self._cache["helices"]
        pairs = self.base_pairs()
        seen = set()
        mids, owners = [], []
        for i, j in pairs.items():
            if i in seen or j in seen:
                continue
            seen.add(i); seen.add(j)
            mids.append((self.pos[i] + self.pos[j]) / 2.0)
            owners.append((i, j))
        if not mids:
            self._cache["helices"] = []
            return []
        mids = np.array(mids)
        # dominant helical axis = mean |a3| (assumes roughly parallel helices, true for lattice bundles;
        # curved designs would need per-helix axes — a documented simplification, not a bug)
        axis = _unit(np.mean(np.abs(self.a3), axis=0))
        # project midpoints onto plane ⊥ axis, cluster in 2D by a tolerance grid
        e1, e2 = _basis(axis)
        proj = np.column_stack([_proj(mids, e1), _proj(mids, e2)])
        labels = _grid_cluster(proj, _HELIX_XY_TOL)
        helices = []
        for lab in sorted(set(labels)):
            idx = [k for k, l in enumerate(labels) if l == lab]
            members = []
            for k in idx:
                members += list(owners[k])
            m = mids[idx]
            along = _proj(m, axis)
            helices.append({
                "axis": axis.tolist(),
                "point": m.mean(axis=0).tolist(),
                "members": members, "n_bp": len(idx),
                "length_nm": round(float(along.max() - along.min()) * UNIT_NM, 1),
            })
        helices.sort(key=lambda h: -h["n_bp"])
        self._cache["helices"] = helices
        return helices

    # ----------------------------------------------------------------- crossovers
    def crossovers(self):
        """Count strand steps whose two nucleotides sit in DIFFERENT helices (inter-helix transitions)."""
        h_of = {}
        for hi, h in enumerate(self.helices()):
            for m in h["members"]:
                h_of[m] = hi
        n = 0
        for i in range(self.n):
            j = self.p3[i]
            if 0 <= j < self.n and h_of.get(i) is not None and h_of.get(j) is not None and h_of[i] != h_of[j]:
                n += 1
        return n

    # ----------------------------------------------------------------- OBBs + voids
    def obbs(self):
        """Oriented bounding box per helix: {center, axis, half_len, radius} in oxDNA units."""
        out = []
        for h in self.helices():
            axis = np.array(h["axis"]); pts = self.pos[h["members"]]
            c = pts.mean(axis=0); along = _proj(pts - c, axis)
            out.append({"center": c.tolist(), "axis": axis.tolist(),
                        "half_len": float((along.max() - along.min()) / 2 + 0.5),
                        "radius": _HELIX_RADIUS_NM / UNIT_NM})
        return out

    def voids(self, grid_nm=2.0, dilate=1):
        """Interior empty regions — the geometric basis for cavity detection. Voxelize the bounding box,
        mark voxels near an actual NUCLEOTIDE as occupied (so a scaffold gap, which has no nucleotides,
        stays empty even though it lies within a helix's span), dilate to bridge the duplex width, and
        return interior connected empty components. A cavity is the largest interior void."""
        if self.n == 0:
            return []
        lo = self.pos.min(axis=0) - 2.0
        hi = self.pos.max(axis=0) + 2.0
        step = grid_nm / UNIT_NM
        nx, ny, nz = [max(1, int((hi[k] - lo[k]) / step) + 1) for k in range(3)]
        occ = np.zeros((nx, ny, nz), bool)
        gx = lo[0] + (np.arange(nx) + 0.5) * step
        gy = lo[1] + (np.arange(ny) + 0.5) * step
        gz = lo[2] + (np.arange(nz) + 0.5) * step
        ix = np.clip(((self.pos - lo) / step).astype(int), 0, [nx - 1, ny - 1, nz - 1])
        occ[ix[:, 0], ix[:, 1], ix[:, 2]] = True         # a voxel is filled iff a nucleotide sits in it
        if dilate:
            from scipy.ndimage import binary_dilation     # bridge backbone/duplex width so a solid
            occ = binary_dilation(occ, iterations=dilate)  # region has no spurious internal holes
        empty = ~occ
        # a cavity voxel is WALLED by material on both sides along >=2 of the 3 axes: 3/3 = enclosed
        # void, 2/3 = through-hole in a thin sheet (the 2x12-cavity case), <=1 = open to the outside.
        bounded = np.zeros(occ.shape, int)
        for ax in range(3):
            below = np.maximum.accumulate(occ, axis=ax)
            above = np.flip(np.maximum.accumulate(np.flip(occ, ax), axis=ax), ax)
            bounded += (below & above).astype(int)
        interior = empty & (bounded >= 2)
        comps = _components(interior)
        vox_vol = grid_nm ** 3
        res = []
        for comp in comps:
            if len(comp) < 2:
                continue
            cen = np.mean([[gx[a], gy[b], gz[c]] for a, b, c in comp], axis=0) * UNIT_NM
            res.append({"center_nm": [round(float(x), 1) for x in cen],
                        "volume_nm3": round(len(comp) * vox_vol, 1), "n_voxels": len(comp)})
        res.sort(key=lambda r: -r["volume_nm3"])
        return res

    def has_cavity(self, min_volume_nm3=50.0):
        v = self.voids()
        return bool(v and v[0]["volume_nm3"] >= min_volume_nm3)

    # ----------------------------------------------------------------- summary
    def summary(self):
        h = self.helices()
        v = self.voids()
        return {
            "n_nt": self.n, "n_strands": len(self.strands()),
            "scaffold_len": len(self.strands().get(self.scaffold_strand(), [])),
            "n_base_pairs": len(self.base_pairs()),
            "n_helices": len(h), "crossovers": self.crossovers(),
            "extent_nm": [round(float((self.pos.max(axis=0) - self.pos.min(axis=0))[k] * UNIT_NM), 1) for k in range(3)],
            "cavity": (v[0] if v else None), "has_cavity": self.has_cavity(),
        }


# --------------------------------------------------------------------- helpers
def _proj(points, axis):
    """Scalar projection of each row of `points` (N,3) onto `axis` (3,).

    Deliberately elementwise (points * axis).sum rather than `points @ axis`: NumPy's BLAS matmul
    path raises spurious 'divide by zero / overflow / invalid value encountered in matmul' RuntimeWarnings
    on its SIMD padding lanes even when inputs and result are perfectly finite. The ufunc path gives the
    identical result with no warning."""
    return (points * axis).sum(axis=-1)


def _unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else np.array([0.0, 0.0, 1.0])


def _basis(axis):
    """Two orthonormal vectors spanning the plane ⊥ axis."""
    a = _unit(axis)
    ref = np.array([1.0, 0.0, 0.0]) if abs(a[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
    e1 = _unit(np.cross(a, ref)); e2 = _unit(np.cross(a, e1))
    return e1, e2


def _grid_cluster(pts, tol):
    """Cheap single-linkage-ish clustering: snap to a tol grid, then merge adjacent occupied cells."""
    keys = {}
    labels = [-1] * len(pts)
    cell = {}
    for i, p in enumerate(pts):
        cell[i] = (round(p[0] / tol), round(p[1] / tol))
    # union-find over points within tol
    parent = list(range(len(pts)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x

    def union(a, b):
        parent[find(a)] = find(b)
    from collections import defaultdict
    bucket = defaultdict(list)
    for i, (cx, cy) in cell.items():
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                bucket[(cx + dx, cy + dy)].append(i)
    for i in range(len(pts)):
        for j in bucket[cell[i]]:
            if j != i and np.hypot(*(pts[i] - pts[j])) <= tol:
                union(i, j)
    roots = {}
    for i in range(len(pts)):
        r = find(i)
        labels[i] = roots.setdefault(r, len(roots))
    return labels


def _components(mask):
    """Connected components (6-neighbour) of a boolean voxel mask -> list of lists of (a,b,c)."""
    from collections import deque
    nx, ny, nz = mask.shape
    seen = np.zeros_like(mask)
    comps = []
    for a in range(nx):
        for b in range(ny):
            for c in range(nz):
                if mask[a, b, c] and not seen[a, b, c]:
                    comp = []; dq = deque([(a, b, c)]); seen[a, b, c] = True
                    while dq:
                        x, y, z = dq.popleft(); comp.append((x, y, z))
                        for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                            nxx, nyy, nzz = x + dx, y + dy, z + dz
                            if 0 <= nxx < nx and 0 <= nyy < ny and 0 <= nzz < nz and mask[nxx, nyy, nzz] and not seen[nxx, nyy, nzz]:
                                seen[nxx, nyy, nzz] = True; dq.append((nxx, nyy, nzz))
                    comps.append(comp)
    return comps
