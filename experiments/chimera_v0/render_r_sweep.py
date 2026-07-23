"""Render dnaxis hemisphere R-sweep (R=15,18,20,22,25) + budget comparison."""

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401


def read_oxdna_positions(p):
    pos = []
    with open(p) as f:
        for i, l in enumerate(f):
            if i < 3:
                continue
            v = l.strip().split()
            if len(v) >= 3:
                pos.append([float(v[0]), float(v[1]), float(v[2])])
    return np.array(pos) * 0.8518


def main():
    radii = [15, 18, 20, 22, 25]
    paths = [
        f"experiments/chimera_v0/iterations/dnaxis_hemi{'_R' + str(R) if R != 20 else ''}/hemisphere.conf"
        for R in radii
    ]
    nt_counts = []
    structures = []
    for R, p in zip(radii, paths):
        if not os.path.exists(p):
            print(f"MISSING: {p}")
            continue
        pos = read_oxdna_positions(p)
        nt_counts.append((R, len(pos)))
        structures.append((R, pos))

    J34_NT = 8520
    P8064 = 8064
    M13 = 7249

    fig = plt.figure(figsize=(20, 9))
    gs = fig.add_gridspec(2, len(structures), height_ratios=[3, 2], hspace=0.35, wspace=0.25)

    for i, (R, pos) in enumerate(structures):
        ax = fig.add_subplot(gs[0, i], projection="3d")
        # Flip to bowl-down for chimera orientation
        z_flipped = -pos[:, 2]
        ax.scatter(pos[:, 0], pos[:, 1], z_flipped, s=0.4, c="tab:blue", alpha=0.5)
        ax.set_title(f"R={R}nm\n{len(pos)} nt", fontsize=11)
        ax.set_xlabel("x", fontsize=8)
        ax.set_ylabel("y", fontsize=8)
        ax.set_zlabel("z", fontsize=8)
        ax.set_box_aspect((1, 1, 0.7))
        ax.view_init(elev=20, azim=30)
        # equal limits
        rng = max(pos[:, 0].max() - pos[:, 0].min(),
                  pos[:, 1].max() - pos[:, 1].min(),
                  pos[:, 2].max() - pos[:, 2].min()) / 2
        cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), z_flipped.mean()
        ax.set_xlim(cx - rng, cx + rng)
        ax.set_ylim(cy - rng, cy + rng)
        ax.set_zlim(cz - rng, cz + rng)

    # Bottom: budget bar chart
    ax_bot = fig.add_subplot(gs[1, :])
    Rs = [r for r, _ in nt_counts]
    hemi_nts = [n for _, n in nt_counts]
    chimera_nts = [n + J34_NT for n in hemi_nts]
    x = np.arange(len(Rs))
    bw = 0.35
    b1 = ax_bot.bar(x - bw / 2, hemi_nts, bw, label=f"hemisphere only", color="tab:blue", edgecolor="black")
    b2 = ax_bot.bar(x + bw / 2, chimera_nts, bw, label=f"hemisphere + J34 dome ({J34_NT} nt)", color="tab:purple", edgecolor="black")
    for bar, n in zip(b1, hemi_nts):
        ax_bot.text(bar.get_x() + bar.get_width() / 2, n + 100, str(n), ha="center", fontsize=9)
    for bar, n in zip(b2, chimera_nts):
        ax_bot.text(bar.get_x() + bar.get_width() / 2, n + 100, str(n), ha="center", fontsize=9, color="purple")
    ax_bot.axhline(P8064, color="orange", linestyle="--", lw=1.5, label=f"p8064 limit ({P8064} nt)")
    ax_bot.axhline(2 * P8064, color="red", linestyle="--", lw=1.5, label=f"2 × p8064 limit ({2 * P8064} nt)")
    ax_bot.axhline(M13, color="purple", linestyle=":", lw=1, alpha=0.5, label=f"M13 limit ({M13} nt)")
    ax_bot.axhline(M13 + P8064, color="darkred", linestyle=":", lw=1, alpha=0.5, label=f"M13+p8064 ({M13+P8064} nt)")
    ax_bot.set_xticks(x)
    ax_bot.set_xticklabels([f"R={R}nm" for R in Rs])
    ax_bot.set_ylabel("nucleotide count")
    ax_bot.set_title("Scaffold budget: hemisphere alone vs full chimera (with J34 dome 8520 nt)", fontsize=12)
    ax_bot.legend(loc="upper left", fontsize=9, ncol=2)
    ax_bot.grid(True, axis="y", alpha=0.3)

    # Annotate which R best matches J34
    closest_R, closest_n = min(nt_counts, key=lambda x: abs(x[1] - J34_NT))
    ax_bot.annotate(f"closest match to J34: R={closest_R}\n({closest_n} nt vs 8520 nt — gap {J34_NT - closest_n})",
                    xy=(Rs.index(closest_R) - bw / 2, closest_n),
                    xytext=(Rs.index(closest_R) - 1, J34_NT + 1500),
                    arrowprops=dict(arrowstyle="->", color="green"),
                    fontsize=10, color="green", fontweight="bold")

    plt.suptitle("dnaxis hemisphere R-sweep — chimera scaffold budget analysis", fontsize=14)
    plt.tight_layout(rect=(0, 0, 1, 0.97))
    out = "figures/r_sweep_2026-05-05.png"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    plt.savefig(out, dpi=120, bbox_inches="tight")
    print(f"\nWrote {out}")
    print(f"\nClosest to J34 (8520 nt): R={closest_R}nm at {closest_n} nt")
    print(f"All chimera totals fit in 2*p8064 = {2*P8064} nt:")
    for R, n in nt_counts:
        print(f"  R={R}: hemi={n}, chimera={n + J34_NT}, fits 2xp8064: {n + J34_NT < 2*P8064}, fits M13+p8064: {n + J34_NT < M13 + P8064}")


if __name__ == "__main__":
    main()
