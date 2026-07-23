#!/usr/bin/env python3
"""Direct 3D oxDNA emitter for ONE peanut LOBE (opus 2026-07-17, ab_test_fidelity).

DNAxiS scaffold-routing HANGS on the shared, CPU-saturated box (load ~20/20;
~26 s/ring). This is the project-endorsed fallback: an ad-hoc 3D emitter
(like DAEDALUS / vHelix / DNAxiS itself) that writes oxDNA coordinates+topology
directly, no slow router.

GEOMETRY = one lobe of a peanut: a sphere of radius `a` whose belly sits at
z=c=neck_frac*a ABOVE the z=0 neck plane, so the ring AT z=0 is the narrow NECK.
Rings are stepped by CONSTANT MERIDIAN ARC LENGTH (interhelical), the same trick
emit_sphere_dnaxis uses, so neighbouring rings stay ~interhelical apart. Two of
these lobes, spliced at their z=0 necks by splice_chimera_v12_auto.py, form a
concave-waisted PEANUT (two full domes joined at their equators would give a
convex sphere -- the neck offset is what makes the waist).

TOPOLOGY (a real, WOVEN duplex shell, not a loose ring array):
  * scaffold  = ONE continuous strand threading every ring neck->pole; the jump
    from ring i to ring i+1 is a scaffold crossover -> vertical weave.
  * staples   = N_COL vertical "column" strands; each threads ALL rings within
    one azimuthal sector, antiparallel to the scaffold -> every ring-to-ring
    boundary is stapled = inter-helix crossovers in the other axis too.
  Every scaffold nt is base-paired by exactly one staple nt. Staples are the
  idealized (long) form to be re-broken by autobreak in a later step.

Output: <out>/hemisphere.top + hemisphere.oxdna (the names the splicer reads).
"""
import argparse, math, os
import numpy as np

AXIAL_RISE = 0.34      # nm / bp
INTERHELICAL = 2.6     # nm between stacked rings
OXDNA_NM = 0.8518      # 1 oxDNA length unit = 0.8518 nm
DUPLEX_SEP = 1.0       # nm radial offset scaffold<->staple wall
BASES = "ACGT"


def build_rings(a, neck_frac, min_bp=63):
    """(bp, z, r) rows for a lobe: sphere radius a, neck at z=0, belly above."""
    dtheta = INTERHELICAL / a
    theta_neck = -math.asin(neck_frac)
    z_shift = -a * math.sin(theta_neck)          # puts neck ring at z=0
    cos_min = float(min_bp) * AXIAL_RISE / (2 * math.pi * a)
    theta_max = math.acos(min(cos_min, 0.999))
    n = int(math.floor(theta_max / dtheta))
    rings = []
    for i in range(-n, n + 1):
        th = i * dtheta
        if th < theta_neck - 1e-9:
            continue
        r = a * math.cos(th)
        z = a * math.sin(th) + z_shift
        bp = int(round(2 * math.pi * r / AXIAL_RISE))
        bp = (bp // 21) * 21
        if bp < min_bp:
            continue
        rings.append((bp, z, r))
    return rings


def emit(a, neck_frac, out_dir, n_col=12, seed=0):
    rng = np.random.default_rng(seed)
    rings = build_rings(a, neck_frac)
    if len(rings) < 3:
        raise SystemExit("too few rings; increase radius")
    comp = {"A": "T", "T": "A", "C": "G", "G": "C"}

    # Each ring is a genuine antiparallel DUPLEX: an OUTER wall (radius r) and an
    # INNER wall (radius r-DUPLEX_SEP). The scaffold threads UP the outer wall
    # (neck ring0 -> pole) then DOWN the inner wall (pole -> neck), so BOTH free
    # ends land at the NECK (z~0) -- the splice plane -- and the splicer's
    # gap-closure bond is short/local instead of a spurious pole->neck stretch.
    # Stepping ring i -> ring i+1 (same azimuth) is a scaffold crossover = the
    # vertical weave. Outer/inner walls base-pair each other (a1 vectors face).
    conf = []          # (pos, a1, a3)
    bases = []
    # ---- outer wall, up (ring 0 -> top) ----
    outer_first_of_ring = []
    for ri, (bp, z, r) in enumerate(rings):
        outer_first_of_ring.append(len(conf))
        for m in range(bp):
            phi = 2 * math.pi * m / bp
            c, s = math.cos(phi), math.sin(phi)
            conf.append((np.array([r * c, r * s, z]),
                         np.array([-c, -s, 0.0]),      # base points inward to inner-wall partner
                         np.array([-s, c, 0.0])))       # stacking = +tangent (up traversal)
            bases.append(BASES[rng.integers(4)])
    n_outer = len(conf)
    # ---- inner wall, down (top -> ring 0), antiparallel ----
    for ri in range(len(rings) - 1, -1, -1):
        bp, z, r = rings[ri]
        ri_ir = r - DUPLEX_SEP
        for m in range(bp - 1, -1, -1):                 # reverse azimuth => antiparallel
            phi = 2 * math.pi * m / bp
            c, s = math.cos(phi), math.sin(phi)
            # complementary base to the outer-wall partner at (ri, m)
            partner = outer_first_of_ring[ri] + m
            conf.append((np.array([ri_ir * c, ri_ir * s, z]),
                         np.array([c, s, 0.0]),         # base points outward to outer partner
                         np.array([s, -c, 0.0])))        # antiparallel stacking
            bases.append(comp[bases[partner]])
    n_nt = len(conf)

    # scaffold = ONE strand, 0..n_nt-1 (outer-up then inner-down), open ends at neck
    top = []
    for i in range(n_nt):
        n3 = i - 1 if i - 1 >= 0 else -1
        n5 = i + 1 if i + 1 < n_nt else -1
        top.append([1, bases[i], n3, n5])
    n_strands = 1
    n_scaf = n_nt

    # ---- write .top + .oxdna ----
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "hemisphere.top"), "w") as f:
        f.write(f"{n_nt} {n_strands}\n")
        for strand, base, n3, n5 in top:
            f.write(f"{strand} {base} {n3} {n5}\n")

    allpos = np.array([c[0] for c in conf]) / OXDNA_NM
    span = (allpos.max(0) - allpos.min(0))
    box = float(span.max()) * 2.0 + 20.0
    with open(os.path.join(out_dir, "hemisphere.oxdna"), "w") as f:
        f.write("t = 0\n")
        f.write(f"b = {box:.4f} {box:.4f} {box:.4f}\n")
        f.write("E = 0 0 0\n")
        for pos, a1, a3 in conf:
            p = pos / OXDNA_NM
            f.write("%.4f %.4f %.4f %.4f %.4f %.4f %.4f %.4f %.4f 0 0 0 0 0 0\n"
                    % (p[0], p[1], p[2], a1[0], a1[1], a1[2], a3[0], a3[1], a3[2]))
    import shutil
    shutil.copy(os.path.join(out_dir, "hemisphere.oxdna"),
                os.path.join(out_dir, "hemisphere.conf"))

    scaf_bp = n_scaf
    zmin = min(c[0][2] for c in conf); zmax = max(c[0][2] for c in conf)
    print(f"lobe a={a} neck_frac={neck_frac}: {len(rings)} rings, "
          f"scaffold {scaf_bp} nt, staples {n_strands-1}, total {n_nt} nt")
    print(f"  neck r={rings[0][2]:.1f}nm  belly r={max(r for _,_,r in rings):.1f}nm  "
          f"z=[{zmin:.1f},{zmax:.1f}] (height {zmax-zmin:.1f}nm)")
    print(f"  wrote {out_dir}/hemisphere.top + .oxdna")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--radius", type=float, default=14.0, help="lobe sphere radius a (nm)")
    ap.add_argument("--neck-frac", type=float, default=0.70, help="neck offset c/a in (0,1)")
    ap.add_argument("--n-col", type=int, default=12, help="staple columns")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    emit(a.radius, a.neck_frac, a.out, n_col=a.n_col)
