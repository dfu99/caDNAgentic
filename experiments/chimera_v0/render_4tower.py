"""Render multi-dome chimera concept: R=30nm hemisphere + 4 NSEW dome towers.

This is a GEOMETRIC concept — no scaffold routing yet. Demonstrates the
4-tower placement and tower-base / hemisphere-top geometry overlap.
The towers use the existing J34 upper rotunda scaled down to ~10 nm base.

For an actual oxDNA file, we'd need:
  1. Emit hemisphere R=30nm via dnaxis (works with --min-r 18 --conn-thresh 6)
  2. Emit 4 small polyhedra (or scale J34) — pyDAEDALUS doesn't natively scale,
     so we'd use a different (smaller) PLY mesh per tower
  3. Splice each tower at its base ring to its hemisphere-top placement
  4. Single chimera.oxdna with one continuous scaffold per tower or multi-scaf
"""

import math
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401


OXDNA_NM = 0.8518


def read_pos(p):
    pos = []
    with open(p) as f:
        for i, l in enumerate(f):
            if i < 3:
                continue
            v = l.strip().split()
            if len(v) >= 3:
                pos.append([float(v[0]), float(v[1]), float(v[2])])
    return np.array(pos) * OXDNA_NM


def synth_hemisphere(R, n_rings=12, dphi=0.05):
    """Synth hemisphere point cloud for visual placeholder (R=30nm not yet emitted via dnaxis)."""
    pts = []
    for i in range(n_rings):
        z = -(i / n_rings) * R  # bowl-down: z from 0 (top equator) to -R (apex)
        r = math.sqrt(R * R - z * z)
        if r < 1:
            break
        n = max(8, int(2 * math.pi * r / 0.34))
        for k in range(n):
            theta = 2 * math.pi * k / n
            pts.append([r * math.cos(theta), r * math.sin(theta), z])
    return np.array(pts)


def main():
    R_HEMI = 30.0
    TOWER_BASE_R = 5.0  # 10 nm diameter
    PLACEMENT_R = 18.0  # NSEW towers placed 18 nm from center

    # Hemisphere placeholder (would be emitted via dnaxis at R=30)
    hemi = synth_hemisphere(R_HEMI)

    # Load J34 upper rotunda from existing artifact, scale, translate to NSEW
    j34 = read_pos("experiments/chimera_v0/iterations/j34_singleXO/22_pentagonal_orthobirotunda_(J34)_33_scaf_full_M13_singleXOVs_2026-05-03.cndo.oxdna")
    upper = j34[j34[:, 2] >= 0]
    # Scale J34 upper down so its base ring radius ~= TOWER_BASE_R
    eq_band = upper[np.abs(upper[:, 2]) < 1.5]
    eq_r = np.linalg.norm(eq_band[:, :2], axis=1).mean()
    scale = TOWER_BASE_R / eq_r
    print(f"J34 upper equator r = {eq_r:.2f} nm; scale by {scale:.3f} for {TOWER_BASE_R} nm tower base")
    upper_s = upper * scale

    # Place 4 towers at NSEW
    placements = [
        ( PLACEMENT_R,  0.0),
        (-PLACEMENT_R,  0.0),
        ( 0.0,  PLACEMENT_R),
        ( 0.0, -PLACEMENT_R),
    ]
    # Each tower needs to sit on the hemisphere surface at its xy placement.
    # z_base for placement(x,y) = -sqrt(0) + dnaxis-ring-z at that radius.
    # Hemisphere top is z=0 over the entire equator — but the tower needs to
    # sit on the surface, which slopes down. For x,y at radius PLACEMENT_R,
    # the hemisphere surface z = sqrt(R_HEMI^2 - PLACEMENT_R^2) flipped to neg
    # (bowl-down). Wait — the equator is at z=0 (top), so the surface at xy
    # radius PLACEMENT_R has z = -(R_HEMI - sqrt(R_HEMI^2 - PLACEMENT_R^2)).
    # Actually for a bowl-down hemisphere with equator at z=0 and apex at z=-R,
    # the surface at horizontal r is at z = -(R - sqrt(R^2 - r^2)) where r is
    # the horizontal distance from axis. But we want the tower on the OUTSIDE
    # of the bowl, which is the convex side facing up. For PLACEMENT_R < R,
    # the surface IS at the convex top. Compute z_surface(r):
    #   For bowl-down, z_surface(r) = -(R - sqrt(R^2 - r^2))
    # That gives 0 at r=0 (top of bowl... wait no, the BOTTOM of a bowl-down
    # hemisphere is the apex, and the OPENING/RIM is at z=0).
    # So the OUTSIDE of the bowl (downward-facing convex shell) is at
    # z = -sqrt(R^2 - r^2). At r=0: z=-R (apex). At r=R: z=0 (rim).
    # The towers should sit on the INSIDE of the bowl (facing up) at the rim
    # area, OR on a separate flat top. For the chimera concept here, place
    # them at the rim at their xy positions and shift up so their base aligns
    # with hemisphere TOP.
    # Simplest interpretation: hemisphere = lower half (apex at z=-R, rim at z=0).
    # Towers stand on the rim plane at z=0, offset NSEW.

    fig = plt.figure(figsize=(14, 6))
    ax1 = fig.add_subplot(121, projection="3d")
    ax1.scatter(hemi[:, 0], hemi[:, 1], hemi[:, 2], s=0.5, c="tab:blue", alpha=0.4,
                label=f"hemisphere R={R_HEMI}nm (placeholder)")
    colors = ["tab:orange", "tab:green", "tab:red", "tab:purple"]
    for (px, py), c in zip(placements, colors):
        # Center tower at xy=(px,py), with base at z=0 (rim)
        upper_t = upper_s.copy()
        upper_t[:, 0] += px - upper_t[:, 0].mean()
        upper_t[:, 1] += py - upper_t[:, 1].mean()
        upper_t[:, 2] = upper_t[:, 2] - upper_t[:, 2].min()  # base at z=0
        ax1.scatter(upper_t[:, 0], upper_t[:, 1], upper_t[:, 2], s=0.5, c=c, alpha=0.6,
                    label=f"tower @({px:+.0f},{py:+.0f})")
    ax1.set_xlabel("x (nm)")
    ax1.set_ylabel("y (nm)")
    ax1.set_zlabel("z (nm)")
    ax1.set_title(f"4-tower chimera concept\nR={R_HEMI}nm hemisphere + 4 NSEW J34-derived towers")
    ax1.view_init(elev=20, azim=30)
    ax1.legend(loc="upper left", fontsize=7)

    # Top view
    ax2 = fig.add_subplot(122)
    ax2.scatter(hemi[:, 0], hemi[:, 1], s=2, c="tab:blue", alpha=0.3, label="hemisphere")
    th = np.linspace(0, 2 * np.pi, 64)
    ax2.plot(R_HEMI * np.cos(th), R_HEMI * np.sin(th), "b--", lw=1, alpha=0.4, label=f"rim R={R_HEMI}")
    for (px, py), c in zip(placements, colors):
        ax2.scatter(px, py, s=300, c=c, edgecolor="black", zorder=5)
        ax2.add_patch(plt.Circle((px, py), TOWER_BASE_R, fill=False, ec=c, lw=2))
        ax2.annotate(f"({px:+.0f},{py:+.0f})", (px, py),
                     xytext=(8, 8), textcoords="offset points", fontsize=9)
    ax2.set_aspect("equal")
    ax2.set_xlim(-R_HEMI * 1.2, R_HEMI * 1.2)
    ax2.set_ylim(-R_HEMI * 1.2, R_HEMI * 1.2)
    ax2.set_title(f"Top view: 4 NSEW towers (radius {TOWER_BASE_R}nm) on R={R_HEMI}nm rim")
    ax2.set_xlabel("x (nm)")
    ax2.set_ylabel("y (nm)")
    ax2.legend(loc="upper right", fontsize=8)
    ax2.grid(True, alpha=0.3)

    plt.suptitle("Multi-dome chimera concept (placeholder hemisphere + scaled J34 towers)",
                 fontsize=13)
    plt.tight_layout()
    out = "figures/multidome_concept_2026-05-05.png"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    plt.savefig(out, dpi=120, bbox_inches="tight")
    print(f"Wrote {out}")

    # Compute scaffold budget
    nt_hemi_R30 = int(math.pi * R_HEMI ** 2 / 0.34)  # rough estimate ~ pi*R^2 / axial_rise
    nt_per_tower = int(len(upper) * scale ** 2)
    total = nt_hemi_R30 + 4 * nt_per_tower
    print(f"\nEstimated scaffold budget:")
    print(f"  hemisphere R={R_HEMI}nm: ~{nt_hemi_R30} nt (single layer)")
    print(f"  per tower (scaled J34 upper, scale={scale:.2f}): ~{nt_per_tower} nt")
    print(f"  4 towers: {4 * nt_per_tower} nt")
    print(f"  TOTAL: ~{total} nt (vs 2*p8064 = 16128 budget)")


if __name__ == "__main__":
    main()
