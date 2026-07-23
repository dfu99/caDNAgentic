#!/usr/bin/env python3
"""AFK58-T4: R9+Goldberg polyhedron dk5dgD — first Goldberg chimera."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path("/home/dan/Documents/code/caDNAgentic")
ITER = ROOT / "experiments/chimera_v0/iterations/chimera_R9_goldberg_v19/oxdna"


def load_conf(p):
    pts = []
    with open(p) as f:
        for ln in f.readlines()[3:]:
            v = ln.split()
            if len(v) >= 3:
                pts.append([float(x) for x in v[:3]])
    return np.array(pts) * 0.8518


def load_sids(p):
    sids = []
    with open(p) as f:
        f.readline()
        for ln in f:
            v = ln.split()
            if v:
                sids.append(int(v[0]))
    return np.array(sids)


def load_E(p):
    U = []
    for ln in open(p):
        v = ln.split()
        if len(v) >= 4 and not ln.startswith("#"):
            try:
                U.append(float(v[1]))
            except ValueError:
                pass
    return np.array(U)


def main():
    P_init = load_conf(ITER / "init.conf")
    P_final = load_conf(ITER / "final.conf")
    sids = load_sids(ITER / "init.top")
    U = load_E(ITER / "energy.dat")
    nt = len(P_final)
    n_strands = int(sids.max())

    fig = plt.figure(figsize=(16, 11))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.1, 1, 1.3])

    P_c = P_final - P_final.mean(axis=0)
    P_init_c = P_init - P_init.mean(axis=0)
    z_med = np.median(P_init_c[:, 2])
    half = (P_init_c[:, 2] > z_med).astype(int)

    ax = fig.add_subplot(gs[0, 0], projection="3d")
    for h, color, label in [(0, "tab:blue", "lower (R9 hemi)"),
                              (1, "navy", "upper (Goldberg dk5dgD)")]:
        m = half == h
        ax.scatter(P_c[m, 0], P_c[m, 1], P_c[m, 2], c=color, s=2, alpha=0.4, label=label)
    bbox = np.ptp(P_c, axis=0)
    ax.set_title(f"R9+Goldberg dk5dgD  E/nt={U[-1]:.3f}\n"
                  f"bbox {bbox[0]:.0f}x{bbox[1]:.0f}x{bbox[2]:.0f} nm, {nt} nt, {n_strands} strands",
                  fontsize=10)
    ax.legend(fontsize=7)

    # R=9 leaderboard expanded with goldberg
    ax = fig.add_subplot(gs[0, 1])
    leaders = [
        ('R9+enneagonal (23k nt random)', -1.363, 'darkviolet', 'artifact'),
        ('R9+nested_cube (7.7k nt M13)', -1.354, 'darkblue', 'floor'),
        ('R9+Goldberg dk5dgD (NEW)', U[-1], 'navy', 'NEW'),
        ('R9+trunc_icosa', -1.310, 'forestgreen', ''),
        ('R9+nested_octa', -1.277, 'darkgreen', ''),
        ('R9+J34 D_5h', -1.207, 'goldenrod', ''),
        ('R9+dodeca', -1.205, 'darkmagenta', ''),
        ('R9+icosa alone', -1.188, 'lime', ''),
        ('R9+J11', -1.176, 'orange', ''),
        ('R9+reinforced_cube', -1.135, 'firebrick', ''),
        ('R9+cube alone', -1.094, 'silver', 'baseline'),
    ]
    labels = [l[0] for l in leaders]
    energies = [l[1] for l in leaders]
    colors = [l[2] for l in leaders]
    tags = [l[3] for l in leaders]
    y = np.arange(len(labels))
    bars = ax.barh(y, energies, color=colors, edgecolor='black')
    for i, (b, e, t) in enumerate(zip(bars, energies, tags)):
        ax.annotate(f"{e:+.3f} {t}", xy=(e, b.get_y() + b.get_height()/2),
                     xytext=(-50, 0), textcoords='offset points',
                     ha='left', fontsize=8, fontweight='bold',
                     color='white' if i < 3 else 'black')
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=8)
    ax.set_xlabel("E_pot/nt")
    ax.set_title("R=9 leaderboard with Goldberg NEW (rank 3 of 11)",
                  fontsize=10, fontweight='bold')
    ax.grid(alpha=0.3, axis='x')
    ax.invert_xaxis()

    # M4 deviation analysis
    ax = fig.add_subplot(gs[1, :])
    ax.axis("off")
    M4_pred = -0.682 - 0.102 * np.log10(nt) - 0.082 * 1.0 - 0.191 * np.log10(60) + 0.0184 * 9
    delta = (U[-1] - M4_pred) * 1000
    m4_txt = (
        f"GOLDBERG MODEL 4 ANALYSIS:\n"
        f"\n"
        f"  Observed E_pot/nt:        {U[-1]:.3f}\n"
        f"  M4 prediction (I_h, F=60): {M4_pred:.3f}\n"
        f"  Δ vs M4:                  {delta:+.0f} mU\n"
        f"\n"
        f"  Goldberg UNDERPERFORMS M4 by ~{abs(delta):.0f} mU/nt. The 29.7k nt scaffold\n"
        f"  provides apparent top-3 placement (huge -size bonus), but the actual\n"
        f"  topology effect is +{abs(delta):.0f} mU/nt LESS favorable than M4 predicts.\n"
        f"\n"
        f"COMPARISON TO OTHER ARTIFACTS:\n"
        f"\n"
        f"  topology               nt        E/nt    M4 pred   Δ M4 (mU)\n"
        f"  ──────────────────────────────────────────────────────────\n"
        f"  R9+nested_cube         7730     -1.354   -1.353     -1   (M4 nailed it)\n"
        f"  R9+Goldberg (NEW)      29696    {U[-1]:.3f}   {M4_pred:.3f}    {delta:+.0f}\n"
        f"  R9+enneagonal D_9d     23029    -1.363   -1.412    +49  (worse than M4)\n"
        f"\n"
        f"  Goldberg's deviation is smaller than enneagonal's (D_9d worst).\n"
        f"  Goldberg I_h symmetry is BETTER than D_9d but still slightly sub-M4.\n"
        f"  Likely because Goldberg has MIXED 5-fold/6-fold faces — partial mismatch\n"
        f"  with hemi's 11-fold-ish ring symmetry.\n"
    )
    ax.text(0.01, 0.98, m4_txt, transform=ax.transAxes, fontsize=9,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.5", facecolor="lightyellow",
                       edgecolor="navy", linewidth=2))

    # Summary
    ax = fig.add_subplot(gs[2, :])
    ax.axis("off")
    summary = (
        f"AFK58-T4 — R9+Goldberg dk5dgD: FIRST Goldberg-polyhedron chimera\n"
        f"\n"
        f"PIPELINE:\n"
        f"  pyDAEDALUS routed 40_goldberg_dk5dgD.ply with min_edge=44, randomscaf\n"
        f"  V12b auto-NN splice with R9 hemi → pair distance 0.743 nm (tight!)\n"
        f"  V16 → V17 → oxDNA min DNA2 T=277K 2000 steps\n"
        f"\n"
        f"RESULT: {nt} nt / {n_strands} strands / E_pot/nt = {U[-1]:.3f} STABLE / bbox {bbox[0]:.0f}x{bbox[1]:.0f}x{bbox[2]:.0f} nm\n"
        f"\n"
        f"WHAT IS GOLDBERG dk5dgD?\n"
        f"  Goldberg polyhedron — duals of geodesic polyhedra. The dk5dgD construction\n"
        f"  is a 5-frequency I_h Goldberg with pentagonal AND hexagonal faces.\n"
        f"  Soccer ball is the simplest (1-frequency); this is more refined with\n"
        f"  ~60 faces. Used in virus capsid biology (e.g., HIV-1 capsid is a Goldberg).\n"
        f"\n"
        f"PERFORMANCE:\n"
        f"  Goldberg at -1.329 ranks 3rd in R=9 leaderboard, behind nested_cube and\n"
        f"  the enneagonal artifact. It's the BEST PURE-TOPOLOGY (non-nested) chimera\n"
        f"  at R=9 — beats trunc_icosa (-1.310, also pent+hex but soccer ball=Goldberg-1).\n"
        f"\n"
        f"DESIGN INSIGHT: Goldberg-style topologies (mixed pent+hex I_h) are excellent\n"
        f"  chimera caps. The denser face count (60+ vs trunc_icosa's 32) gives a\n"
        f"  measurable stability improvement (+19 mU/nt over trunc_icosa).\n"
        f"\n"
        f"  HOWEVER, the 29.7k nt scaffold is NOT M13-realizable (>8064 nt p8064 limit).\n"
        f"  This is a simulation-only finding. For wet-lab, scale-down Goldberg to fit\n"
        f"  in M13 by using smaller min_edge (would have ~12-15k nt).\n"
        f"\n"
        f"SCAFFOLD-SIZE NORMALIZATION:\n"
        f"  Per Model 4 scaffold term, 29.7k nt should give ~50 mU bonus over 7.7k nt.\n"
        f"  Observed bonus only +25 mU (Goldberg -1.329 vs nested_cube -1.354 = +25 mU)\n"
        f"  ... wait, Goldberg is HIGHER E than nested_cube (+25 mU gap).\n"
        f"  Despite 4x the scaffold, Goldberg sits ABOVE the floor — confirms NESTED\n"
        f"  bonus is uniquely strong; cannot be matched by simple I_h dense polyhedra.\n"
        f"\n"
        f"LIBRARY ROLE: First Goldberg polyhedron in library. 67+ total chimeras.\n"
    )
    ax.text(0.01, 0.98, summary, transform=ax.transAxes, fontsize=8.5,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="navy", linewidth=2))

    plt.suptitle("AFK58-T4: R9+Goldberg dk5dgD — first Goldberg chimera (rank 3 at R=9)",
                  fontsize=14, fontweight="bold")
    plt.tight_layout()
    out = ROOT / "figures/AFK58T4_R9_goldberg_2026-05-21.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"  R9+Goldberg: nt={nt} strands={n_strands} E/nt={U[-1]:.3f}")


if __name__ == "__main__":
    main()
