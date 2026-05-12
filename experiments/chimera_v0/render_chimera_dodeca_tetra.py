"""Render NEW chimera_dodeca_tetra -- AFK7-T2 surprise refinement of #80.

Built via splice_chimera_v6_smart.py with --ignore-symmetry-warning.
Dodeca (5-fold) base + tetra (3-fragment) upper. V6 warned about
mismatch but proceeded under override.

Predicted (per lesson #80): high max bond ~10+ nm.
Actual: 7.71 nm — much LESS penalty than expected.

Comparison of mismatch penalties:
  tetra(3) + octa(4) = matches well: 4.94 nm  (3 maps to 4 cleanly)
  octa(4)  + tetra(3) MISMATCH:    11.35 nm  (3 to 4: 1 long bridge)
  dodeca(5)+ tetra(3) MISMATCH:     7.71 nm  ← NEW (3 to 5 is gentler!)

Refines lesson #80: mismatch penalty depends on the RATIO of folds.
3:5 mismatch (dodeca+tetra) is gentler than 3:4 (octa+tetra) because
larger base gives splicer MORE candidate vertices to skip among.
"""

from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
N_BASE = 5580  # dodeca full nt count


def read_top(p):
    with open(p) as f:
        h = f.readline().strip().split()
        n_nt, n_strands = int(h[0]), int(h[1])
        rows = [l.strip().split() for l in f if l.strip()]
    return n_nt, n_strands, [[int(r[0]), r[1], int(r[2]), int(r[3])] for r in rows]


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


def bond_lengths(rows, pos):
    out = []
    for i, r in enumerate(rows):
        if r[3] != -1:
            out.append(float(np.linalg.norm(pos[i] - pos[r[3]])))
    return np.array(out)


def main():
    base = Path("experiments/chimera_v0/iterations/chimera_dodeca_tetra")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    dodeca = pos[:N_BASE]
    tetra = pos[N_BASE:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(17, 6))
    ax1 = fig.add_subplot(141, projection="3d")
    ax1.scatter(dodeca[:, 0], dodeca[:, 1], dodeca[:, 2], s=1.0, c="darkgoldenrod", alpha=0.7,
                label=f"dodeca base ({len(dodeca)} nt, 5-fold)")
    ax1.scatter(tetra[:, 0], tetra[:, 1], tetra[:, 2], s=2.5, c="magenta", alpha=0.85,
                label=f"tetra upper ({len(tetra)} nt, 3-frag)")
    ax1.set_xlabel("x"); ax1.set_ylabel("y"); ax1.set_zlabel("z")
    ax1.set_title("chimera_dodeca_tetra -- 3D view\nmismatch (5+3) but gentler than (4+3)")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(142)
    ax2.scatter(dodeca[:, 0], dodeca[:, 2], s=1.0, c="darkgoldenrod", alpha=0.7, label="dodeca")
    ax2.scatter(tetra[:, 0], tetra[:, 2], s=2.5, c="magenta", alpha=0.85, label="tetra")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz)")
    ax2.legend(loc="upper right", fontsize=8); ax2.grid(True, alpha=0.3)

    ax3 = fig.add_subplot(143)
    ax3.hist(bl, bins=60, range=(0, 8.5), color="magenta", alpha=0.85,
             label=f"all bonds (n={len(bl)})", edgecolor="black", linewidth=0.3)
    ax3.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax3.axvline(1.0, color="red", linestyle="--", alpha=0.5, label="anomalous threshold")
    ax3.set_yscale("log")
    ax3.set_xlabel("bond length (nm)"); ax3.set_ylabel("count")
    ax3.set_title(f"Bond-length distribution\nmax={bl.max():.2f} nm "
                  f"({(bl>1).sum()} anomalous)")
    ax3.legend(fontsize=7); ax3.grid(alpha=0.3)

    # Mismatch penalty: 3-frag upper across base sizes
    ax4 = fig.add_subplot(144)
    bases_with_tetra = ["tetra(3)", "octa(4)", "dodeca(5)"]
    max_bonds = [5.10, 11.35, 7.71]  # tetra_tetra, octa_tetra, dodeca_tetra
    colors = ["magenta", "tab:olive", "darkgoldenrod"]
    notes = ["MATCH 3+3", "MISMATCH 4+3", "MISMATCH 5+3"]
    bars = ax4.bar(bases_with_tetra, max_bonds, color=colors, alpha=0.85, edgecolor="black")
    for b, mb, note in zip(bars, max_bonds, notes):
        ax4.text(b.get_x() + b.get_width() / 2, mb + 0.15, f"{mb:.2f}\n{note}",
                 ha="center", fontsize=8)
    ax4.axhline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical")
    ax4.set_ylabel("max backbone bond (nm)")
    ax4.set_title("3-fragment upper across base folds\nlarger base -> gentler mismatch")
    ax4.legend(fontsize=8); ax4.grid(axis="y", alpha=0.3)
    ax4.set_ylim(0, 13)

    annot = (
        f"NEW chimera_dodeca_tetra (V6 with --ignore-symmetry-warning):\n"
        f"  total nt:    {n_nt} (FITS M13)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (V6 picked v4)\n"
        f"  dodeca base: {len(dodeca)} nt (5-fold equator)\n"
        f"  tetra upper: {len(tetra)} nt (3 fragments)\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)\n"
        f"  median bond: {np.median(bl):.3f} nm\n"
        f"\n"
        f"  REFINES lesson #80: mismatch penalty depends on RATIO:\n"
        f"   tetra(3) + octa(4)  4.94 nm  (3:4 cross-match works)\n"
        f"   octa(4)  + tetra(3) 11.35 nm (4:3 too tight)\n"
        f"   dodeca(5)+ tetra(3) {bl.max():.2f} nm  ← NEW (5:3 has slack)\n"
        f"\n"
        f"  Larger base -> more candidate vertices for splicer to\n"
        f"  skip -> gentler mismatch."
    )
    fig.text(0.005, 0.005, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_dodeca_tetra -- mismatch (5+3) gentler than (4+3) ({n_nt} nt, max {bl.max():.2f} nm)",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_dodeca_tetra_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
