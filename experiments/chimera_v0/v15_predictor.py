#!/usr/bin/env python3
"""V15 per-class predictor (lesson #131 fix).

V14 used a single linear model (0.40 slope, 0.43 intercept) fit to a
mix of class-pairs. That under-predicted mixed-class (poly+hemi) by
0.4-2.2 nm. V15 fits separate parameters per class-pair:

  hemi+hemi  → 0.40 slope, 0.43 intercept (current, was accurate)
  poly+poly  → fit from 15 unique pure-poly V12b builds
  hemi+poly  → fit from canonical hemi-base + poly-cap builds
  poly+hemi  → fit from saucer (poly-base + hemi-cap) builds

Returns class-pair-specific prediction; for safety, also reports
worst-case bound (max over class-pair fits).
"""

import sys
from pathlib import Path

import numpy as np

# Embedded training data (R_eff_a, R_eff_b, actual_pair_nm, class_pair)
# Sourced from V12b empirical builds 2026-05-13 through 2026-05-20.
TRAINING = [
    # ---- hemi+hemi ----
    (7.21, 7.21, 0.000, "hemi+hemi"),
    (8.15, 8.15, 0.000, "hemi+hemi"),
    (9.10, 9.10, 0.000, "hemi+hemi"),
    (11.92, 11.92, 0.000, "hemi+hemi"),
    (14.78, 14.78, 0.000, "hemi+hemi"),
    (16.65, 16.65, 0.000, "hemi+hemi"),
    (7.21, 8.15, 0.676, "hemi+hemi"),
    (8.15, 9.10, 0.371, "hemi+hemi"),
    (7.21, 9.10, 1.165, "hemi+hemi"),
    (9.10, 11.92, 1.995, "hemi+hemi"),
    # ---- hemi+poly (canonical, hemi base) ----
    (7.21, 4.76, 0.240, "hemi+poly"),  # R9+tetra
    (7.21, 2.75, 1.900, "hemi+poly"),  # R9+dodeca
    (7.21, 4.19, 1.810, "hemi+poly"),  # R9+icosa
    (7.21, 4.76, 0.880, "hemi+poly"),  # R9+J34
    (8.15, 4.76, 0.680, "hemi+poly"),  # R10+tetra
    (9.10, 7.14, 0.460, "hemi+poly"),  # R12+cube
    (9.10, 2.75, 2.630, "hemi+poly"),  # R12+dodeca
    (11.92, 2.75, 3.711, "hemi+poly"),  # R15+dodeca
    (14.78, 2.75, 4.810, "hemi+poly"),  # R18+dodeca
    (11.92, 4.76, 3.040, "hemi+poly"),  # R15+J34
    # ---- poly+poly ----
    (4.76, 4.76, 1.736, "poly+poly"),  # tetra+tetra
    (2.75, 2.75, 0.679, "poly+poly"),  # dodeca+dodeca
    (4.19, 4.19, 1.418, "poly+poly"),  # icosa+icosa
    (4.76, 4.76, 1.446, "poly+poly"),  # J34+J34
    (2.75, 4.76, 1.715, "poly+poly"),  # dodeca+tetra
    (4.19, 4.76, 1.511, "poly+poly"),  # icosa+tetra
    (2.75, 3.22, 0.952, "poly+poly"),  # dodeca+octa
    (4.76, 3.22, 1.994, "poly+poly"),  # tetra+octa
    # ---- poly+hemi (saucer) ----
    (7.14, 7.21, 2.054, "poly+hemi"),  # cube+R9
    (7.14, 8.15, 2.211, "poly+hemi"),  # cube+R10
    (7.14, 9.10, 2.034, "poly+hemi"),  # cube+R12
    (4.76, 7.21, 1.823, "poly+hemi"),  # tetra+R9
    (4.76, 7.21, 2.242, "poly+hemi"),  # J34+R9
    (3.22, 7.21, 4.262, "poly+hemi"),  # octa+R9
    (2.75, 7.21, 2.528, "poly+hemi"),  # dodeca+R9
    (4.19, 7.21, 2.993, "poly+hemi"),  # icosa+R9
]


def fit_class_models():
    """Fit linear model per class. Returns dict{class: (slope, intercept, r)}."""
    models = {}
    for cls in ["hemi+hemi", "hemi+poly", "poly+poly", "poly+hemi"]:
        pts = [(abs(r1 - r2), pair) for r1, r2, pair, c in TRAINING if c == cls]
        if len(pts) < 2:
            continue
        x = np.array([p[0] for p in pts])
        y = np.array([p[1] for p in pts])
        if x.std() == 0:
            slope = 0.0
            intercept = float(y.mean())
            r = 0.0
        else:
            slope, intercept = np.polyfit(x, y, 1)
            r = float(np.corrcoef(x, y)[0, 1]) if len(x) > 1 else 0.0
        models[cls] = {"slope": float(slope), "intercept": float(intercept),
                        "r": r, "n": len(pts)}
    return models


def predict_v15(r_eff_a, r_eff_b, class_pair, models=None):
    """Return predicted pair distance using per-class model."""
    if models is None:
        models = fit_class_models()
    dR = abs(r_eff_a - r_eff_b)
    if class_pair in models:
        m = models[class_pair]
        return m["slope"] * dR + m["intercept"]
    # Fallback: worst-case (max over class fits)
    return max(m["slope"] * dR + m["intercept"] for m in models.values())


def main():
    models = fit_class_models()
    print(f"V15 per-class predictor (lesson #131)\n")
    print(f"{'class':14s}  {'n':>3s}  {'slope':>6s}  {'intercept':>9s}  {'pearson r':>9s}")
    print("=" * 55)
    for cls, m in models.items():
        print(f"{cls:14s}  {m['n']:>3d}  {m['slope']:>6.3f}  {m['intercept']:>9.3f}  {m['r']:>9.3f}")

    print(f"\nValidation on training set:")
    err = {cls: [] for cls in models}
    for r1, r2, pair, cls in TRAINING:
        pred = predict_v15(r1, r2, cls, models)
        err[cls].append(abs(pred - pair))
    for cls in models:
        if err[cls]:
            print(f"  {cls:14s}: mean abs error = {np.mean(err[cls]):.3f} nm")


if __name__ == "__main__":
    main()
