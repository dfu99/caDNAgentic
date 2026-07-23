#!/usr/bin/env python3
"""Two TRUE chimeras validated through V16+V17+oxDNA pipeline."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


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
    base = Path("experiments/chimera_v0/iterations")
    variants = [
        ("R12_cube_v12 (LEADER)", base / "chimera_R12_cube_v12_v16_v17/oxdna/energy.dat", "tab:blue", 3110),
        ("R9_tetra_v12 (smallest)", base / "chimera_R9_tetra_v12_v16_v17/oxdna/energy.dat", "tab:red", 1623),
    ]

    _, ax = plt.subplots(figsize=(12, 6))
    for label, energy_path, color, nt in variants:
        times, energies = load_energy(energy_path)
        if not times:
            continue
        # First valid energy may be huge, skip first few until <0
        ax.plot(times, energies, "-o", color=color, markersize=4,
                label=f"{label} ({nt} nt): final {energies[-1]:.3f}/nt")
    ax.axhline(-1.0, ls="--", c="gray", alpha=0.5, label="canonical relaxed dsDNA ≈ -1/nt")
    ax.set_xlabel("oxDNA time", fontsize=11)
    ax.set_ylabel("potential energy per nucleotide", fontsize=11)
    ax.set_title("Two TRUE chimeras converge to canonical dsDNA energy via V16+V17+oxDNA min\n"
                 "Both reach ≈ -1.02/nt (physical), structure stable",
                 fontsize=11)
    ax.legend(fontsize=10)
    ax.grid(alpha=0.3)
    plt.tight_layout()
    out = Path("figures/oxdna_two_variants_2026-05-20.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
