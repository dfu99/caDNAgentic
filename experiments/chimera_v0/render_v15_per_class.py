#!/usr/bin/env python3
"""V15 per-class predictor fit visualization."""

from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from v15_predictor import TRAINING, fit_class_models  # noqa: E402


def main():
    models = fit_class_models()
    _, axes = plt.subplots(2, 2, figsize=(13, 10))
    classes = ["hemi+hemi", "hemi+poly", "poly+poly", "poly+hemi"]
    colors = {"hemi+hemi": "tab:blue", "hemi+poly": "tab:orange",
              "poly+poly": "tab:green", "poly+hemi": "tab:purple"}

    for ax, cls in zip(axes.flatten(), classes):
        pts = [(abs(r1 - r2), pair) for r1, r2, pair, c in TRAINING if c == cls]
        x = np.array([p[0] for p in pts])
        y = np.array([p[1] for p in pts])
        m = models.get(cls)
        if m is None:
            continue
        ax.scatter(x, y, s=120, c=colors[cls], edgecolor="black", zorder=5)
        xs = np.linspace(0, max(x) + 0.5, 50)
        ax.plot(xs, m["slope"] * xs + m["intercept"], "-", color="red",
                lw=2, label=f"fit: {m['slope']:.2f}·|dR| + {m['intercept']:.2f}")
        ax.plot([0, max(x) + 0.5], [0, max(x) + 0.5], "--", color="gray",
                alpha=0.5, label="identity")
        ax.set_xlabel("|R_eff_a - R_eff_b| (nm)", fontsize=10)
        ax.set_ylabel("empirical pair distance (nm)", fontsize=10)
        ax.set_title(f"{cls}  (n={m['n']}, r={m['r']:.3f})",
                     fontsize=11, fontweight="bold")
        ax.legend(fontsize=9)
        ax.grid(alpha=0.3)

    plt.suptitle("V15 per-class predictor fits (AFK17-T1, lesson #133)\n"
                 "Hemi+hemi & hemi+poly excellent (r>0.96); poly-as-base noisy (r~0.5-0.6)",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "v15_per_class_fits_2026-05-20.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
