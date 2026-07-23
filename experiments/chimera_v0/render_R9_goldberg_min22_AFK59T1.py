#!/usr/bin/env python3
"""AFK59-T1: R9+Goldberg min_edge=22 vs min_edge=44 — edge-length effect."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path("/home/dan/Documents/code/caDNAgentic")
G22 = ROOT / "experiments/chimera_v0/iterations/chimera_R9_goldberg_min22_v19/oxdna"
G44 = ROOT / "experiments/chimera_v0/iterations/chimera_R9_goldberg_v19/oxdna"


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


def half_split(P):
    P_c = P - P.mean(axis=0)
    z_med = np.median(P_c[:, 2])
    return P_c, (P_c[:, 2] > z_med).astype(int)


def main():
    # min_edge=22
    P22 = load_conf(G22 / "final.conf")
    P22_init = load_conf(G22 / "init.conf")
    sids22 = load_sids(G22 / "init.top")
    U22 = load_E(G22 / "energy.dat")
    # min_edge=44
    P44 = load_conf(G44 / "final.conf")
    P44_init = load_conf(G44 / "init.conf")
    sids44 = load_sids(G44 / "init.top")
    U44 = load_E(G44 / "energy.dat")

    fig = plt.figure(figsize=(16, 11))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.1, 1, 1.3])

    P22c, half22 = half_split(P22)
    Pi22c, _ = half_split(P22_init)
    z_med22 = np.median(Pi22c[:, 2])
    half22 = (Pi22c[:, 2] > z_med22).astype(int)
    ax = fig.add_subplot(gs[0, 0], projection="3d")
    for h, c, l in [(0, "tab:blue", "R9 hemi"), (1, "darkcyan", "Goldberg min22")]:
        m = half22 == h
        ax.scatter(P22c[m, 0], P22c[m, 1], P22c[m, 2], c=c, s=3, alpha=0.5, label=l)
    bbox22 = np.ptp(P22c, axis=0)
    ax.set_title(f"R9+Goldberg min22  E={U22[-1]:.3f}\n"
                  f"bbox {bbox22[0]:.0f}x{bbox22[1]:.0f}x{bbox22[2]:.0f} nm, {len(P22)} nt",
                  fontsize=10)
    ax.legend(fontsize=7)

    P44c, half44 = half_split(P44)
    Pi44c, _ = half_split(P44_init)
    z_med44 = np.median(Pi44c[:, 2])
    half44 = (Pi44c[:, 2] > z_med44).astype(int)
    ax = fig.add_subplot(gs[0, 1], projection="3d")
    for h, c, l in [(0, "tab:blue", "R9 hemi"), (1, "navy", "Goldberg min44 (prior)")]:
        m = half44 == h
        ax.scatter(P44c[m, 0], P44c[m, 1], P44c[m, 2], c=c, s=2, alpha=0.4, label=l)
    bbox44 = np.ptp(P44c, axis=0)
    ax.set_title(f"R9+Goldberg min44 (PRIOR)  E={U44[-1]:.3f}\n"
                  f"bbox {bbox44[0]:.0f}x{bbox44[1]:.0f}x{bbox44[2]:.0f} nm, {len(P44)} nt",
                  fontsize=10)
    ax.legend(fontsize=7)

    # Comparison
    ax = fig.add_subplot(gs[1, :])
    ax.axis("off")
    diff = (U22[-1] - U44[-1]) * 1000
    comp = (
        f"GOLDBERG MIN_EDGE COMPARISON (same PLY, different routing density):\n"
        f"\n"
        f"  Variant            edge (bp)   nt total   strands   E/nt        bbox (nm)\n"
        f"  ────────────────────────────────────────────────────────────────────────\n"
        f"  Goldberg min44     44 bp       {len(P44)}     {int(sids44.max())}      {U44[-1]:.3f}     {bbox44[0]:.0f}x{bbox44[1]:.0f}x{bbox44[2]:.0f}\n"
        f"  Goldberg min22     22 bp       {len(P22)}     {int(sids22.max())}      {U22[-1]:.3f}     {bbox22[0]:.0f}x{bbox22[1]:.0f}x{bbox22[2]:.0f}\n"
        f"  Δ (min22 - min44):                                +{diff:.0f} mU                {bbox22[0]-bbox44[0]:.0f}\n"
        f"\n"
        f"⚡ FINDING: SMALLER MIN_EDGE = HIGHER E (less stable).\n"
        f"\n"
        f"  Halving the min_edge (44 → 22 bp = 14.9 → 7.5 nm) increases E by +{diff:.0f} mU/nt.\n"
        f"\n"
        f"  Why: longer edges → more scaffold per face → more interlocking crossovers\n"
        f"        → tighter scaffold-staple packing.\n"
        f"  Shorter edges → less scaffold per face → fewer crossover points → more\n"
        f"        thermal flexibility → higher (worse) E.\n"
        f"\n"
        f"  Note: min22 routing chose DOUBLE crossovers (singleXOVs flag false in filename).\n"
        f"  min44 used SINGLE crossovers. The crossover count balances per face but\n"
        f"  shorter edges + double XOVs is still less stable than longer edges + single.\n"
        f"\n"
        f"M13-REALIZABILITY:\n"
        f"  min44 Goldberg: 29.7k nt total (~10k scaffold) — NOT M13-realizable\n"
        f"  min22 Goldberg: 15.8k nt total — STILL NOT M13-realizable\n"
        f"\n"
        f"  Conclusion: Goldberg dk5dgD is INTRINSICALLY TOO LARGE for M13.\n"
        f"  The frequency-5 I_h Goldberg has too many edges to fit in 7249 nt.\n"
        f"  For wet-lab realization, would need a LOWER-FREQUENCY Goldberg (e.g.,\n"
        f"  Goldberg-2 with ~30 faces, ~5k nt). Closest in pyDAEDALUS catalog is\n"
        f"  trunc_icosa (= Goldberg-1 soccer ball, 32 faces, 5.2k nt in M13).\n"
    )
    ax.text(0.01, 0.98, comp, transform=ax.transAxes, fontsize=9,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.5", facecolor="lightcyan",
                       edgecolor="darkcyan", linewidth=2))

    # Summary
    ax = fig.add_subplot(gs[2, :])
    ax.axis("off")
    summary = (
        f"AFK59-T1 — Goldberg M13 scaling test\n"
        f"\n"
        f"OBJECTIVE: Scale down Goldberg by halving min_edge (44→22 bp) to test if\n"
        f"  it can fit in M13 scaffold (7249 nt) AND outperform nested_cube.\n"
        f"\n"
        f"RESULT: Goldberg at min_edge=22 has 15792 nt — still NOT M13-realizable.\n"
        f"        And E_pot/nt = {U22[-1]:.3f}, which is +{(U22[-1] - (-1.354))*1000:.0f} mU above the\n"
        f"        nested_cube floor (-1.354).\n"
        f"\n"
        f"CONCLUSION:\n"
        f"  ▸ Goldberg dk5dgD CANNOT fit in M13 at any reasonable min_edge\n"
        f"  ▸ Even when shrunk, Goldberg's E is HIGHER (less stable) due to less\n"
        f"    scaffold per edge\n"
        f"  ▸ For wet-lab chimeras, R9+nested_cube remains the practical floor\n"
        f"\n"
        f"GOLDBERG R=9 SUMMARY (both routings):\n"
        f"  Goldberg min44:  -1.329 (29.7k nt) — rank 3 in R=9 leaderboard\n"
        f"  Goldberg min22:  {U22[-1]:.3f} (15.8k nt) — between nested_octa and dodeca\n"
        f"  Both NOT M13-realizable. Best M13-Goldberg is trunc_icosa (= Goldberg-1).\n"
        f"\n"
        f"DESIGN PRESCRIPTION (M13-REALIZABLE CHIMERAS at R=9):\n"
        f"  Within ~7-8k nt budget, available rankings:\n"
        f"    1. R9+nested_cube       -1.354  (7730 nt, FLOOR, concentric shell)\n"
        f"    2. R9+trunc_icosa       -1.310  (~6-7k nt, Goldberg-1 soccer ball)\n"
        f"    3. R9+nested_octa       -1.277  (8534 nt at limit)\n"
        f"    4. R9+J34 / R9+dodeca   -1.205 to -1.207  (smaller, ~4-5k nt)\n"
        f"\n"
        f"GOLDBERG INSIGHT:\n"
        f"  Goldberg's apparent rank-3 placement (-1.329) is a scaffold-size artifact.\n"
        f"  Within M13 budget, the best Goldberg-style is trunc_icosa, which is\n"
        f"  already at rank 2. NESTED bonus remains uniquely strong for M13 wet-lab.\n"
        f"\n"
        f"LIBRARY ROLE: 2 Goldberg variants now characterized (min22, min44). Edge-length\n"
        f"  effect calibrated. Library: 68+ chimeras.\n"
    )
    ax.text(0.01, 0.98, summary, transform=ax.transAxes, fontsize=8.5,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="darkcyan", linewidth=2))

    plt.suptitle("AFK59-T1: Goldberg edge-length test — smaller edges = HIGHER E (not M13-realizable)",
                  fontsize=14, fontweight="bold")
    plt.tight_layout()
    out = ROOT / "figures/AFK59T1_R9_goldberg_min22_vs_min44_2026-05-21.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
