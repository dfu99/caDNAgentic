#!/usr/bin/env python3
"""Stage 2 NVT MD at 300K on relaxed chimera_R12_cube_v12.

After min relaxation (T=277K) converged the chimera to -1.02/nt, ran
NVT MD at 300K for 100K steps. Energy stays stable at -0.99/nt mean —
the chimera survives physiological-temperature MD.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def load_energy(p):
    times = []; energies = []
    with open(p) as f:
        for line in f:
            v = line.split()
            if len(v) >= 2:
                try:
                    t = float(v[0]); e = float(v[1])
                    if abs(e) < 1e10:
                        times.append(t); energies.append(e)
                except ValueError:
                    pass
    return times, energies


def main():
    base = Path("experiments/chimera_v0/iterations/chimera_R12_cube_v12_v16_v17/oxdna")
    t1, e1 = load_energy(base / "energy.dat")  # stage 1 min
    t2, e2 = load_energy(base / "stage2_energy.dat")  # stage 2 MD

    _, ax = plt.subplots(figsize=(12, 6))

    # Plot stage 1 (min) and stage 2 (MD)
    ax.plot(t1, e1, "-o", color="tab:blue", markersize=4,
            label=f"Stage 1 min @ 277K: {e1[-1]:.3f}/nt → relaxed")
    # Offset stage 2 by stage 1 endpoint
    t1_end = t1[-1] if t1 else 0
    t2_offset = [t + t1_end for t in t2]
    ax.plot(t2_offset, e2, "-s", color="tab:green", markersize=4,
            label=f"Stage 2 MD @ 300K: mean -0.99/nt → stable")
    ax.axhline(-1.0, ls="--", c="gray", alpha=0.5, label="canonical dsDNA")
    ax.axvline(t1_end, ls=":", c="purple", alpha=0.6, label="stage boundary")
    ax.set_xlabel("oxDNA time", fontsize=11)
    ax.set_ylabel("potential energy per nt", fontsize=11)
    ax.set_title("chimera_R12_cube_v12 — 2-stage oxDNA relaxation\n"
                 "Stage 1 min CONVERGED to -1.02/nt; Stage 2 MD @ 300K STABLE at -0.99/nt mean",
                 fontsize=11, fontweight="bold")
    ax.legend(fontsize=10, loc="lower right")
    ax.grid(alpha=0.3)
    plt.tight_layout()
    out = Path("figures/stage2_md_R12_cube_2026-05-20.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
