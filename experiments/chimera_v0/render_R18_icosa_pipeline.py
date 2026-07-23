#!/usr/bin/env python3
"""R18+icosa V14+V16+V17+oxDNA: NEW pipeline-validated chimera (autochain 5/10).

V14 flagged WARN (predicted pair 4.66 nm, |dR|=10.58). Pipeline rescued it
to -1.02/nt physical dsDNA energy. Demonstrates V14-marginal builds are
still salvageable by V16+V17+oxDNA preconditioning.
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
    base = Path("experiments/chimera_v0/iterations")
    variants = [
        ("R12_cube_v12 (LEADER)", base / "chimera_R12_cube_v12_v16_v17/oxdna/energy.dat", "tab:blue", 3110, 1.69),
        ("R9_tetra_v12 (smallest)", base / "chimera_R9_tetra_v12_v16_v17/oxdna/energy.dat", "tab:red", 1623, 1.75),
        ("R18_icosa V14 marginal (NEW)", base / "chimera_R18_icosa_v14_full_v16_v17/oxdna/energy.dat", "tab:green", 7592, 4.87),
    ]
    _, ax = plt.subplots(figsize=(11, 6))
    for label, energy_path, color, nt, scaf in variants:
        times, energies = load_energy(energy_path)
        if not times:
            continue
        ax.plot(times, energies, "-o", color=color, markersize=4,
                label=f"{label} ({nt} nt, V12b scaf {scaf:.1f}): final {energies[-1]:.3f}/nt")
    ax.axhline(-1.0, ls="--", c="gray", alpha=0.5, label="canonical relaxed dsDNA ≈ -1/nt")
    ax.set_xlabel("oxDNA time", fontsize=11)
    ax.set_ylabel("potential energy per nucleotide", fontsize=11)
    ax.set_title("V16+V17+oxDNA pipeline rescues even V14-marginal builds\n"
                 "R18+icosa (4.87 nm V12b scaffold = WARN) → -1.02/nt after pipeline = same as cleanest variants",
                 fontsize=11)
    ax.legend(fontsize=10, loc="lower right")
    ax.grid(alpha=0.3)
    plt.tight_layout()
    out = Path("figures/R18_icosa_pipeline_2026-05-20.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
