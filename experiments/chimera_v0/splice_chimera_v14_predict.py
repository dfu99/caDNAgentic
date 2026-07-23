#!/usr/bin/env python3
"""Splicer V14 (2026-05-15): V12b + predictive pre-flight check.

Before invoking the V12b NN-pair search, V14 calls effective_radius.py
on both inputs and predicts the splice quality via lesson #128's linear
model:
    predicted_pair_nm ≈ 0.40 · |R_eff_a − R_eff_b| + 0.43

Decision rules:
  - predicted_pair < 2.0 nm  → GO (likely scaffold-clean)
  - 2.0 ≤ predicted < 5.0    → WARN (marginal, will likely fail clean threshold)
  - predicted ≥ 5.0          → REJECT (geometric mismatch too large)
                                Override with --force.

After V12b runs, V14 compares predicted vs actual pair distance and
flags large deviations (> 1 nm).

Usage: same as V12b plus optional --force flag.
"""

import argparse
import subprocess
import sys
from pathlib import Path

# Re-import effective_radius logic
sys.path.insert(0, str(Path(__file__).parent))
from effective_radius import effective_radius  # noqa: E402


PRED_SLOPE = 0.40
PRED_INTERCEPT_NM = 0.43


def predict_pair(top_a, conf_a, top_b, conf_b):
    info_a = effective_radius(Path(top_a), Path(conf_a))
    info_b = effective_radius(Path(top_b), Path(conf_b))
    if info_a is None or info_b is None:
        return None
    r_a = info_a["inner_ring_nm"]
    r_b = info_b["inner_ring_nm"]
    dR = abs(r_a - r_b)
    predicted = PRED_SLOPE * dR + PRED_INTERCEPT_NM
    return {
        "r_eff_a": r_a, "r_eff_b": r_b, "dR_eff_nm": dR,
        "predicted_pair_nm": predicted,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hemi-conf", required=True)
    ap.add_argument("--hemi-top",  required=True)
    ap.add_argument("--upper-oxdna", required=True)
    ap.add_argument("--upper-top",   required=True)
    ap.add_argument("--out-dir",     required=True)
    ap.add_argument("--z-window", type=float, default=6.0)
    ap.add_argument("--force", action="store_true",
                    help="Run V12b even if predicted pair >= 5 nm")
    ap.add_argument("--require-chimera", action="store_true",
                    help="Reject if inputs are NOT a true chimera (must have "
                         "both DNAxiS hemi AND pyDAEDALUS poly). Codifies lesson #130.")
    args = ap.parse_args()

    # Pre-flight TRUE-CHIMERA check (lesson #130)
    if args.require_chimera:
        from is_true_chimera import detect_class_from_top
        cls_lower = detect_class_from_top(Path(args.hemi_top))
        cls_upper = detect_class_from_top(Path(args.upper_top))
        print(f"[V14 chimera-check] lower={cls_lower}, upper={cls_upper}")
        if cls_lower == cls_upper and cls_lower != "unknown":
            print(f"[V14 chimera-check] REJECTED: homo-pair ({cls_lower}+{cls_upper}). "
                  f"Per lesson #130, true chimera requires hemi + poly. "
                  f"Drop --require-chimera to override.")
            return 3

    # Pre-flight prediction
    pred = predict_pair(args.hemi_top, args.hemi_conf,
                         args.upper_top, args.upper_oxdna)
    if pred is None:
        print("[V14] WARNING: could not compute effective radii. Proceeding blindly.")
    else:
        print(f"[V14 pre-flight] R_eff_lower = {pred['r_eff_a']:.2f} nm")
        print(f"[V14 pre-flight] R_eff_upper = {pred['r_eff_b']:.2f} nm")
        print(f"[V14 pre-flight] |dR_eff|    = {pred['dR_eff_nm']:.2f} nm")
        print(f"[V14 pre-flight] predicted pair distance = {pred['predicted_pair_nm']:.2f} nm")
        if pred["predicted_pair_nm"] < 2.0:
            print(f"[V14 pre-flight] GO — likely scaffold-clean (< 2 nm pair)")
        elif pred["predicted_pair_nm"] < 5.0:
            print(f"[V14 pre-flight] WARN — marginal, may not be scaffold-clean")
        else:
            print(f"[V14 pre-flight] REJECT — predicted pair >= 5 nm (large geometric mismatch)")
            if not args.force:
                print(f"[V14 pre-flight] ABORTING. Use --force to override.")
                return 2
            print(f"[V14 pre-flight] --force given, proceeding anyway.")

    # Dispatch to V12b (resolve relative to THIS file, not cwd — the old
    # "experiments/chimera_v0/splice_chimera_v12_auto.py" only worked when run
    # from the repo root and silently failed-to-build from any other cwd).
    cmd = [
        "python", str(Path(__file__).parent / "splice_chimera_v12_auto.py"),
        "--hemi-conf", args.hemi_conf,
        "--hemi-top",  args.hemi_top,
        "--upper-oxdna", args.upper_oxdna,
        "--upper-top",   args.upper_top,
        "--out-dir",     args.out_dir,
        "--z-window",    str(args.z_window),
    ]
    print("\n[V14] Dispatching to V12b...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    print(result.stdout)
    if result.returncode != 0:
        print(result.stderr, file=sys.stderr)
        return result.returncode

    # Compare predicted vs actual
    if pred is not None:
        # Extract "pair distance = X.XXX nm" from V12b output
        actual_pair = None
        for line in result.stdout.splitlines():
            if "pair distance =" in line:
                try:
                    actual_pair = float(line.split("=")[-1].strip().rstrip(" nm"))
                except ValueError:
                    pass
        if actual_pair is not None:
            err = actual_pair - pred["predicted_pair_nm"]
            print(f"\n[V14 post-flight] predicted {pred['predicted_pair_nm']:.2f} vs "
                  f"actual {actual_pair:.2f}  (error {err:+.2f} nm)")
            if abs(err) > 1.5:
                print(f"[V14 post-flight] LARGE DEVIATION — predictor model may need refinement")
    return 0


if __name__ == "__main__":
    sys.exit(main())
