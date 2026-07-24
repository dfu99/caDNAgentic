#!/usr/bin/env python3
"""Shape-fidelity check for the DNAxiS vase (Fable, sor_vase), using the PI method in
scripts/hull_fidelity.py: project the design's 3D coordinates to a 2D side silhouette
(side_silhouette) and compare its convex hull to the target vase's silhouette hull.

A vase is NON-convex (the neck is concave), so the convex hull measures the OUTER envelope
(flared foot -> bulbous belly -> flared rim). We therefore report TWO things:
  1) hull-IoU vs the ideal vase envelope  (the prescribed gate; > 0.72 == OK)
  2) the raw (non-hull) side silhouette overlay + a neck-retention diagnostic, which is what
     actually proves the vase character (a bulge low, a pinch high) survived routing.

Run: python scripts/vase_fidelity.py <design_dir>
"""
import os, sys, math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS)
# Use the PI's prescribed method verbatim.
from hull_fidelity import load, side_silhouette, hull_poly, iou_sym, _bbox_center

NM_PER_OXDNA = 0.8518

# Emitter params that produced the design (R, aspect, amp) -> the IDEAL target profile.
# Only ASPECT (=H/R) and AMP set the NORMALIZED silhouette shape (R cancels in normalization).
R_NM, ASPECT, AMP = 10.0, 2.0, 0.25
H_NM = ASPECT * R_NM


def vase_r(z, R, H, amp):
    return R * (1.0 + amp * np.cos(2.0 * math.pi * (z / H - 0.25)))


def design_norm(dS):
    return _bbox_center(dS / (np.abs(dS[:, 0]).max() or 1.0))


def target_vase_unit(R, H, amp, n=240):
    """Ideal vase side silhouette, normalized the SAME way as the design (divide the whole
    profile by its max horizontal radius, then bbox-center) so height-per-radius is preserved."""
    z = np.linspace(0, H, n)
    r = vase_r(z, R, H, amp)
    S = np.vstack([np.c_[r, z], np.c_[-r[::-1], z[::-1]]])
    return _bbox_center(S / (np.abs(S[:, 0]).max() or 1.0)), z, r


def main():
    droot = sys.argv[1] if len(sys.argv) > 1 else "."
    ox = os.path.join(droot, "design.oxdna")
    P = load(ox)
    dS = side_silhouette(P)              # PI method: revolution-axis meridian projection
    d = design_norm(dS)

    # --- achieved absolute dims (design coords are in oxDNA units) ---
    h_ax = dS[:, 1]; h_rad = np.abs(dS[:, 0])
    span_ax_u = h_ax.max() - h_ax.min()
    max_rad_u = h_rad.max()
    height_nm = span_ax_u * NM_PER_OXDNA
    belly_dia_nm = 2 * max_rad_u * NM_PER_OXDNA

    # --- prescribed gate: convex-hull IoU vs ideal vase envelope ---
    t, _, _ = target_vase_unit(R_NM, H_NM, AMP)
    dP = hull_poly(d); tP = hull_poly(t)
    iou, sym = iou_sym(dP, tP)

    # --- vase-character diagnostic: is there a belly bulge low and a neck pinch high? ---
    # bin the normalized design silhouette by axial position; radius(z) profile.
    v = d[:, 1]; rr = np.abs(d[:, 0])
    order = np.argsort(v)
    v, rr = v[order], rr[order]
    nb = 14
    edges = np.linspace(v.min(), v.max(), nb + 1)
    prof_z, prof_r = [], []
    for i in range(nb):
        m = (v >= edges[i]) & (v <= edges[i + 1])
        if m.sum() >= 3:
            prof_z.append(0.5 * (edges[i] + edges[i + 1]))
            prof_r.append(np.percentile(rr[m], 92))    # outer radius in this band
    prof_z, prof_r = np.array(prof_z), np.array(prof_r)
    belly_r = prof_r.max()
    belly_z = prof_z[np.argmax(prof_r)]
    # neck = min outer radius ABOVE the belly (upper portion)
    upper = prof_z > belly_z
    if upper.any():
        neck_r = prof_r[upper].min()
        rim_r = prof_r[np.argmax(prof_z)]
    else:
        neck_r = belly_r; rim_r = belly_r
    pinch_ratio = neck_r / (belly_r or 1.0)     # <1 means a real neck survived
    has_belly_low = belly_z < np.median(prof_z)  # widest point in lower half

    verdict = iou > 0.72
    vase_char = (pinch_ratio < 0.85) and has_belly_low

    # --- figure: raw silhouette + hull overlay ---
    fig, axes = plt.subplots(1, 3, figsize=(13, 5.0))
    fig.suptitle("Vase shape-fidelity (PI method: side_silhouette + convex hull)  ·  Fable sor_vase",
                 fontsize=13, weight="bold")

    # (1) raw design silhouette points (shows the actual DNA outline incl. neck)
    ax = axes[0]
    ax.scatter(d[:, 0], d[:, 1], s=3, color="#7a4fbf", alpha=0.35, edgecolors="none")
    ax.plot(np.r_[prof_r, prof_r[::-1] * -1], np.r_[prof_z, prof_z[::-1]],
            color="#4b2e83", lw=1.6, label="binned outer outline")
    ax.plot(-prof_r, prof_z, color="#4b2e83", lw=1.6)
    ax.set_aspect("equal"); ax.set_title("DESIGN side silhouette\n(raw DNA coords, normalized)", fontsize=10)
    ax.set_xticks([]); ax.set_yticks([]); ax.legend(fontsize=7, loc="lower right")

    # (2) design hull vs target hull (the IoU gate)
    ax = axes[1]
    for poly, c, lbl in [(dP, "#7a4fbf", "design hull"), (tP, "#12335c", "target hull")]:
        pc = np.vstack([poly, poly[:1]])
        ax.fill(pc[:, 0], pc[:, 1], color=c, alpha=0.22); ax.plot(pc[:, 0], pc[:, 1], color=c, lw=1.8, label=lbl)
    ax.set_aspect("equal"); ax.set_title("Convex-hull overlay\nIoU %.2f  (gate >0.72: %s)" %
                                         (iou, "PASS" if verdict else "FAIL"),
                                         fontsize=10, color=("#1e8449" if verdict else "#c0392b"))
    ax.set_xticks([]); ax.set_yticks([]); ax.legend(fontsize=7, loc="lower right")

    # (3) ideal target vase silhouette for reference
    ax = axes[2]
    tunit, tz, tr = target_vase_unit(R_NM, H_NM, AMP)
    tz2 = _bbox_center(np.c_[tr, tz].copy())[:, 1] / (tr.max())
    trn = tr / tr.max()
    ax.fill_betweenx(tz2, -trn, trn, color="#e5dcf5", edgecolor="#4b2e83", lw=2.0)
    ax.set_aspect("equal"); ax.set_title("TARGET vase outline\n(ideal profile)", fontsize=10)
    ax.set_xticks([]); ax.set_yticks([])

    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out = os.path.join(droot, "fidelity.png")
    fig.savefig(out, dpi=140)

    print("=== VASE FIDELITY (PI method: side_silhouette + convex hull) ===")
    print(f"design points        : {len(P)}")
    print(f"achieved height      : {height_nm:.1f} nm  (target ~60 nm; routing-limited)")
    print(f"achieved belly dia   : {belly_dia_nm:.1f} nm")
    print(f"hull IoU vs target   : {iou:.3f}   (gate >0.72 -> {'PASS' if verdict else 'FAIL'})")
    print(f"top/bottom symmetry  : {sym:.3f}   (vase is intentionally asymmetric: foot!=rim)")
    print(f"belly outer radius   : {belly_r:.3f} (norm)  at z={belly_z:+.2f}")
    print(f"neck  outer radius   : {neck_r:.3f} (norm)   pinch_ratio(neck/belly)={pinch_ratio:.2f}")
    print(f"vase character       : belly-low={has_belly_low}  neck-pinch={pinch_ratio<0.85}  -> {'YES' if vase_char else 'NO'}")
    print(f"wrote {out}")
    # machine-readable summary line
    print(f"SUMMARY iou={iou:.3f} height_nm={height_nm:.1f} belly_dia_nm={belly_dia_nm:.1f} "
          f"pinch={pinch_ratio:.2f} vase_char={int(vase_char)} verdict={int(verdict)}")


if __name__ == "__main__":
    main()
