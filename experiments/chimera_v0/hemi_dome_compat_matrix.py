#!/usr/bin/env python3
"""AFK62-T1: Hemisphere <-> DOME equator-splice compatibility matrix.

The literal AFK goal is a hemisphere + DOME equator splice. The autonomous
explorer never built one because explore_runpod_cron.discover_components()
globs only dnaxis_hemi* + J34, NOT the dome dirs. This script computes the
effective base-ring radius (effective_radius.inner_ring_nm = the open equator
rim) of every hemisphere and every dome cap, builds the |dR_eff| matrix for
all hemi x dome pairs, marks pairs within the V14 routability window, and
names the single best pair to splice in T2.

Pair distance ~= |R_eff_hemi - R_eff_dome| (lesson #122/#125 inner-ring snap).
V14 pre-flight rejects dR_eff >= 5 nm; the cron's tighter screen is dR <= 2 nm.

Usage: python hemi_dome_compat_matrix.py
Outputs:
  - figures/hemi_dome_compat_matrix_2026-05-27.png
  - prints the R_eff table + best pair to stdout
"""
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

EXP = Path(__file__).resolve().parent
ITER = EXP / "iterations"
REPO = EXP.parent.parent
FIG = REPO / "figures" / "hemi_dome_compat_matrix_2026-05-27.png"

sys.path.insert(0, str(EXP))
from effective_radius import effective_radius  # noqa: E402

V14_WINDOW_NM = 5.0   # V14 pre-flight hard reject at/above this dR_eff
CRON_WINDOW_NM = 2.0  # tighter screen the hourly explorer uses

DOMES = ["chimera_cube_dome", "chimera_octa_dome", "chimera_dodeca_dome"]


def hemi_components():
    out = {}
    for d in sorted(ITER.glob("dnaxis_hemi*"), key=lambda p: _rkey(p.name)):
        top = d / "hemisphere.top"
        conf = d / "hemisphere.oxdna"
        if not conf.exists():
            conf = d / "hemisphere.conf"
        if top.exists() and conf.exists():
            out[d.name] = (top, conf)
    return out


def dome_components():
    out = {}
    for name in DOMES:
        d = ITER / name
        top, conf = d / "chimera.top", d / "chimera.oxdna"
        if top.exists() and conf.exists():
            out[name] = (top, conf)
    return out


def _rkey(name):
    """Sort dnaxis_hemi_R12 -> 12; bare dnaxis_hemi -> -1 (front)."""
    tail = name.replace("dnaxis_hemi", "").lstrip("_")
    if tail.startswith("R") and tail[1:].isdigit():
        return int(tail[1:])
    return -1


def reff(top, conf) -> float:
    """Inner-ring radius (nm); NaN if it can't be measured (filtered downstream)."""
    try:
        info = effective_radius(str(top), str(conf))
        return float(info["inner_ring_nm"]) if info else float("nan")
    except Exception as e:
        print(f"  ! effective_radius failed for {top}: {e}")
        return float("nan")


def main():
    hemis = hemi_components()
    domes = dome_components()
    print(f"Found {len(hemis)} hemispheres, {len(domes)} domes\n")

    import math
    hemi_r = {n: reff(*c) for n, c in hemis.items()}
    dome_r = {n: reff(*c) for n, c in domes.items()}

    # Drop any that failed to measure (NaN sentinel)
    hemi_names = [n for n in hemis if not math.isnan(hemi_r[n])]
    dome_names = [n for n in domes if not math.isnan(dome_r[n])]

    print(f"{'component':22s} {'R_eff_inner_nm':>14s}")
    print("=" * 38)
    for n in hemi_names:
        print(f"{n:22s} {hemi_r[n]:14.2f}")
    print("-" * 38)
    for n in dome_names:
        print(f"{n:22s} {dome_r[n]:14.2f}")

    # |dR_eff| matrix : rows = hemis (by ascending R_eff), cols = domes
    hemi_names.sort(key=lambda n: hemi_r[n])
    M = np.array([[abs(hemi_r[h] - dome_r[d]) for d in dome_names]
                  for h in hemi_names])

    # Best (minimum dR) pair
    bi, bj = (int(x) for x in np.unravel_index(np.argmin(M), M.shape))
    best_hemi, best_dome, best_dr = hemi_names[bi], dome_names[bj], M[bi, bj]

    n_routable = int((M < V14_WINDOW_NM).sum())
    n_tight = int((M < CRON_WINDOW_NM).sum())
    print(f"\nPairs within V14 window (<{V14_WINDOW_NM} nm): {n_routable}/{M.size}")
    print(f"Pairs within cron window (<{CRON_WINDOW_NM} nm): {n_tight}/{M.size}")
    print(f"BEST PAIR: {best_hemi} + {best_dome}  ->  dR_eff = {best_dr:.3f} nm "
          f"(R_eff {hemi_r[best_hemi]:.2f} vs {dome_r[best_dome]:.2f})")

    # ---- figure: heatmap of |dR_eff| with annotations ----
    fig, ax = plt.subplots(figsize=(7.5, max(4.5, 0.42 * len(hemi_names) + 1.5)))
    im = ax.imshow(M, aspect="auto", cmap="RdYlGn_r", vmin=0, vmax=V14_WINDOW_NM * 2)
    ax.set_xticks(range(len(dome_names)))
    ax.set_xticklabels([d.replace("chimera_", "").replace("_dome", "\ndome")
                        for d in dome_names], fontsize=9)
    ax.set_yticks(range(len(hemi_names)))
    ax.set_yticklabels([f"{h.replace('dnaxis_hemi','hemi')}\n({hemi_r[h]:.1f} nm)"
                        for h in hemi_names], fontsize=8)
    ax.set_xlabel("DOME cap  (upper)", fontsize=10)
    ax.set_ylabel("hemisphere  (lower) — sorted by R_eff", fontsize=10)
    ax.set_title("Hemisphere $\\leftrightarrow$ Dome equator-splice compatibility\n"
                 "cell = $|\\Delta R_{eff}|$ (nm); green = routable (<5 nm)", fontsize=11)

    for i in range(len(hemi_names)):
        for j in range(len(dome_names)):
            val = M[i, j]
            routable = val < V14_WINDOW_NM
            txt = f"{val:.2f}"
            ax.text(j, i, txt, ha="center", va="center", fontsize=8,
                    color="black" if routable else "white",
                    fontweight="bold" if (i == bi and j == bj) else "normal")
    # star the best pair
    ax.add_patch(Rectangle((bj - 0.5, bi - 0.5), 1, 1, fill=False,
                           edgecolor="blue", lw=3))
    ax.text(bj, bi - 0.34, "BEST", ha="center", va="center", fontsize=7,
            color="blue", fontweight="bold")
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label("$|\\Delta R_{eff}|$ (nm)", fontsize=9)
    fig.tight_layout()
    FIG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG, dpi=150)
    print(f"\nfigure -> {FIG}")

    # Persist a machine-readable sidecar for T2+ to consume deterministically
    import json
    sidecar = EXP / "hemi_dome_compat.json"
    routable_pairs = [
        {"hemi": h, "dome": d, "dR_eff_nm": round(float(M[i, j]), 3)}
        for i, h in enumerate(hemi_names) for j, d in enumerate(dome_names)
        if M[i, j] < V14_WINDOW_NM
    ]
    routable_pairs.sort(key=lambda p: p["dR_eff_nm"])
    sidecar.write_text(json.dumps({
        "hemi_R_eff_nm": {n: round(hemi_r[n], 3) for n in hemi_names},
        "dome_R_eff_nm": {n: round(dome_r[n], 3) for n in dome_names},
        "best": {"hemi": best_hemi, "dome": best_dome, "dR_eff_nm": round(float(best_dr), 3)},
        "routable_pairs": routable_pairs,
        "v14_window_nm": V14_WINDOW_NM,
    }, indent=2))
    print(f"sidecar -> {sidecar}")

    # Emit a machine-readable best-pair line for T2 to consume
    print(f"\nBEST_PAIR\t{best_hemi}\t{best_dome}\t{best_dr:.3f}")
    return best_hemi, best_dome


if __name__ == "__main__":
    main()
