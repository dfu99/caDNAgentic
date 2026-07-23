#!/usr/bin/env python3
"""AFK65 — lesson #205 generalization: nested-chimera R-radius sweep.

12 designs at full 1e7 CUDA DNA2 MD on RunPod (RTX 2000 Ada):
  R9-R16 × {cube, octa}-cap nested wireframe chimeras (DNAxiS hemi + nested
  faceted polyhedron, NON-equator join — the lesson #205 mechanism).

Reads each design's md_pi/disassoc_1e7.json, computes both metrics:
  % staples disassociated  (the verdict — topology-dependent)
  % shed-NT mass            (the invariant metric, lesson #206)

Plots both as line series vs hemi radius, side by side, with the dome+dome
equator splice band as reference, and marks STABLE/MARGINAL/UNSTABLE bands.
"""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPO = Path(__file__).resolve().parent.parent.parent
FIG = REPO / "figures"
ITER = REPO / "experiments" / "chimera_v0" / "iterations"


# (R_radius, cap, design_dir_under_iterations)
DESIGNS = [
    (9,  "cube", "chimera_R9_nested_cube_v19"),
    (10, "cube", "chimera_R10_nested_cube_v19_v16_v17"),
    (11, "cube", "chimera_R11_nested_cube_v19_v16_v17"),
    (12, "cube", "chimera_R12_nested_cube_v19_v16_v17"),
    (13, "cube", "chimera_R13_nested_cube_v19_v16_v17"),
    (14, "cube", "chimera_R14_nested_cube_v19_v16_v17"),
    (15, "cube", "chimera_R15_nested_cube_v19_v16_v17"),
    (16, "cube", "chimera_R16_nested_cube_v19_v16_v17"),
    (10, "octa", "chimera_R10_nested_octa_v19_v16_v17"),
    (11, "octa", "chimera_R11_nested_octa_v19_v16_v17"),
    (13, "octa", "chimera_R13_nested_octa_v19_v16_v17"),
    (14, "octa", "chimera_R14_nested_octa_v19_v16_v17"),
    (15, "octa", "chimera_R15_nested_octa_v19_v16_v17"),
    (16, "octa", "chimera_R16_nested_octa_v19_v16_v17"),
]


def read_metrics(design_dir):
    for fname in ("disassoc_1e7.json", "disassoc.json"):
        p = ITER / design_dir / "md_pi" / fname
        if p.exists():
            d = json.loads(p.read_text())
            per = d["final"]["per_staple"]
            total = sum(v["n_nt"] for v in per.values())
            shed = sum(v["n_nt"] for v in per.values() if v["disassociated"])
            n_off = sum(1 for v in per.values() if v["disassociated"])
            n_st = len(per)
            return {
                "frac_staples": 100 * n_off / n_st if n_st else None,
                "frac_nt": 100 * shed / total if total else None,
                "n_off": n_off, "n_st": n_st,
                "shed_nt": shed, "total_nt": total,
            }
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(FIG / "nested_R_sweep_2026-05-31.png"))
    args = ap.parse_args()

    data = {"cube": [], "octa": []}
    for R, cap, design in DESIGNS:
        m = read_metrics(design)
        if m is None:
            print(f"  missing: {design}")
            continue
        data[cap].append((R, m))
        print(f"R{R:2d} {cap}: {m['n_off']:2d}/{m['n_st']:2d} = "
              f"{m['frac_staples']:5.1f}% stap, {m['frac_nt']:5.1f}% nt "
              f"({m['shed_nt']:3d}/{m['total_nt']})")
    data["cube"].sort(); data["octa"].sort()

    fig, axes = plt.subplots(1, 2, figsize=(14, 6.5), sharey=True)

    for ax, metric_key, title in [
        (axes[0], "frac_staples", "(A) % staples disassociated (topology-dependent)"),
        (axes[1], "frac_nt", "(B) % shed-NT mass (invariant — lesson #206 metric)"),
    ]:
        for cap, color, marker in [("cube", "tab:blue", "o"), ("octa", "tab:green", "s")]:
            pts = data[cap]
            if not pts:
                continue
            Rs = [r for r, _ in pts]
            ys = [m[metric_key] for _, m in pts]
            ax.plot(Rs, ys, marker=marker, color=color, lw=2, markersize=10,
                    label=f"nested {cap} cap")
        # Verdict bands
        ax.axhspan(0, 10, color="#2ca02c", alpha=0.12, label="STABLE (≤10%)" if ax is axes[0] else None)
        ax.axhspan(10, 30, color="#ff7f0e", alpha=0.10, label="MARGINAL (10–30%)" if ax is axes[0] else None)
        ax.axhspan(30, 100, color="#d62728", alpha=0.08, label="UNSTABLE (>30%)" if ax is axes[0] else None)
        # Reference: dome+dome equator splice band 11–26% MARGINAL
        ax.axhline(11, ls=":", color="#666", alpha=0.6)
        ax.axhline(26, ls=":", color="#666", alpha=0.6)
        ax.text(15.7, 18.5, "dome+dome equator\nband (11–26%)", fontsize=8,
                ha="right", color="#666", style="italic")

        ax.set_xlabel("DNAxiS hemi radius (R)")
        ax.set_xticks(list(range(9, 17)))
        ax.set_xlim(8.5, 16.5)
        ax.set_ylim(0, 45)
        ax.set_title(title, fontsize=11)
        ax.grid(alpha=0.3)
        ax.legend(loc="upper left", fontsize=9)
    axes[0].set_ylabel("disassociation (%)")

    fig.suptitle(
        "Lesson #205 generalization — nested hemi+dome chimeras at full 1e7 CUDA DNA2 (RunPod RTX 2000 Ada, 14 designs across R9-R16, both cube + octa caps)\n"
        "R9_cube and R11_octa are the MARGINAL sweet spots (~11–12%); both caps cross UNSTABLE at the top end (cube at R15, octa at R16).",
        fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=140)
    print(f"\nfigure -> {args.out}")


if __name__ == "__main__":
    main()
