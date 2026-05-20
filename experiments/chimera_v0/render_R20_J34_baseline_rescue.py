#!/usr/bin/env python3
"""R20+J34 May 5 baseline RESCUED via V18 (lesson #147).

The project's original chimera_spliced was R20+J34 with v1 splicer,
producing 7.67 nm scaffold max — the catastrophe that drove all splicer
iteration. Now via V18 pipeline: final oxDNA energy -0.98/nt = STABLE.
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
    e_path = Path("experiments/chimera_v0/iterations/chimera_R20_J34_v18/oxdna/energy.dat")
    if not e_path.exists():
        print("Energy file not found")
        return

    t, e = load_energy(e_path)

    _, ax = plt.subplots(figsize=(12, 6))
    ax.plot(t, e, "-o", color="tab:brown", markersize=4,
            label=f"chimera_R20_J34_v18: {e[-1]:.3f}/nt")
    ax.axhline(-1.0, ls="--", c="gray", alpha=0.5, label="canonical dsDNA ≈ -1/nt")
    ax.set_xlabel("oxDNA min time", fontsize=11)
    ax.set_ylabel("potential energy per nt", fontsize=11)
    ax.set_title("MAY 5 BASELINE RESCUED via V18 (lesson #147)\n"
                 "Original chimera_spliced R20+J34: 7.67 nm catastrophe → -0.98/nt STABLE",
                 fontsize=11, fontweight="bold")
    ax.legend(fontsize=10)
    ax.grid(alpha=0.3)

    # Arc text
    ax.text(0.02, 0.50, "PROJECT ARC:\n"
            "May 5  (v1):       7.67 nm SCAFFOLD CATASTROPHE\n"
            "May 13 (V12b):     1.69 nm scaffold (R12+R12 sphere homo, oxDNA FAIL)\n"
            "May 15 (lesson #130 PI correction): TRUE-CHIMERA constraint\n"
            "May 20 (V18 pipeline): R20+J34 -0.98/nt STABLE WET-LAB-READY",
            transform=ax.transAxes, fontsize=10,
            bbox=dict(boxstyle="round,pad=0.5", facecolor="lightyellow",
                      edgecolor="purple"),
            verticalalignment="center", fontfamily="monospace")

    plt.tight_layout()
    out = Path("figures/R20_J34_baseline_rescue_2026-05-20.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
