"""PCA shape analysis on the chimera variants (full library scan).

For each chimera_*/chimera.conf in iterations/, compute:
- PC1, PC2, PC3 spans (projected min-to-max along each principal axis)
- Flatness = PC3 / PC1 (flat sheet ~0.06, sphere ~1)
- Cross-section circularity = PC3 / PC2 (axisymmetric tower ~1, flat sheet < 1)
- Planarity RMS = sqrt(eigval3) (RMS distance off PC1-PC2 plane)

Per CLAUDE.md PCA reference: PC1=length, PC2=cross-section, PC3=thickness.

Outputs:
- figures/chimera_pca_2026-05-12.png  (4-panel summary + family scatter)
- figures/chimera_pca.csv             (per-variant table)
"""

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OXDNA_NM = 0.8518
ITER = Path("experiments/chimera_v0/iterations")
FIG_DIR = Path("figures")


def read_pos(p):
    pos = []
    with open(p) as f:
        for i, l in enumerate(f):
            if i < 3:
                continue
            v = l.strip().split()
            if len(v) >= 3:
                pos.append([float(v[0]), float(v[1]), float(v[2])])
    return np.array(pos) * OXDNA_NM


def pca(pos):
    centered = pos - pos.mean(axis=0)
    cov = np.cov(centered, rowvar=False)
    eigvals, eigvecs = np.linalg.eigh(cov)
    order = np.argsort(eigvals)[::-1]
    return eigvals[order], eigvecs[:, order]


def shape_metrics(pos):
    eigvals, eigvecs = pca(pos)
    centered = pos - pos.mean(axis=0)
    spans = [float(np.ptp(centered @ eigvecs[:, k])) for k in range(3)]
    pc1, pc2, pc3 = spans
    flatness = pc3 / pc1 if pc1 > 0 else float("nan")
    circularity = pc3 / pc2 if pc2 > 0 else float("nan")
    planarity_rms = float(np.sqrt(max(eigvals[2], 0.0)))
    return {
        "n_nt": len(pos),
        "pc1_nm": float(pc1),
        "pc2_nm": float(pc2),
        "pc3_nm": float(pc3),
        "flatness": float(flatness),
        "circularity": float(circularity),
        "planarity_rms_nm": planarity_rms,
        "eigval1": float(eigvals[0]),
        "eigval2": float(eigvals[1]),
        "eigval3": float(eigvals[2]),
    }


def family_of(name):
    if name.startswith("chimera_v5"):
        return ("v5_K (frag)", "tab:red")
    if name.startswith("chimera_v6"):
        return ("v6_K (P2-glue)", "darkred")
    if name.startswith("chimera_v4") and "octa" in name:
        return ("v4 + poly", "lime")
    if name.startswith("chimera_v4") and "tetra" in name:
        return ("v4 + poly", "lime")
    if name.startswith("chimera_v4"):
        return ("v4 R-sweep + J34", "tab:green")
    if name.startswith("chimera_v3"):
        return ("v3", "tab:olive")
    if name.startswith("chimera_v2"):
        return ("v2", "tab:orange")
    if name.startswith("chimera_3tier"):
        return ("3-tier", "tab:purple")
    if name.startswith("chimera_R") and ("tetra" in name or "octa" in name):
        return ("R + small poly", "tab:cyan")
    if name in ("chimera_octa_dome", "chimera_cube_dome", "chimera_dodeca_dome"):
        return ("R20 + poly", "tab:olive")
    if name in ("chimera_octa_icosa", "chimera_tetra_icosa"):
        return ("pure-poly", "magenta")
    if name == "chimera_icosa":
        return ("R20 + icosa", "tab:cyan")
    if name == "chimera_spliced":
        return ("R20 + J34 (v1)", "tab:blue")
    if name.startswith("chimera_R"):
        return ("R-sweep + J34", "navy")
    if name == "chimera_tetra":
        return ("R20 + tetra", "tab:cyan")
    return ("other", "grey")


def main():
    variants = sorted(d for d in ITER.iterdir()
                      if d.is_dir() and d.name.startswith("chimera_")
                      and (d / "chimera.conf").exists())
    print(f"PCA on {len(variants)} chimera variants")

    rows = []
    for vd in variants:
        name = vd.name
        pos = read_pos(vd / "chimera.conf")
        m = shape_metrics(pos)
        m["name"] = name
        m["family"] = family_of(name)[0]
        rows.append(m)
        print(f"  {name:24s} nt={m['n_nt']:5d} PC1={m['pc1_nm']:5.1f} "
              f"PC2={m['pc2_nm']:5.1f} PC3={m['pc3_nm']:5.1f} nm "
              f"flat={m['flatness']:.3f} circ={m['circularity']:.3f} "
              f"planRMS={m['planarity_rms_nm']:.2f}")

    FIG_DIR.mkdir(exist_ok=True)
    csv_path = FIG_DIR / "chimera_pca.csv"
    with open(csv_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["name", "family", "n_nt", "pc1_nm", "pc2_nm",
                                          "pc3_nm", "flatness", "circularity",
                                          "planarity_rms_nm",
                                          "eigval1", "eigval2", "eigval3"])
        w.writeheader()
        for r in rows:
            w.writerow(r)
    print(f"Wrote {csv_path}")

    # Plot: 4 panels (axes / flatness / circularity / family scatter)
    _, axes = plt.subplots(2, 2, figsize=(18, 12))
    names = [r["name"] for r in rows]
    cols = [family_of(n)[1] for n in names]
    x = np.arange(len(rows))
    width = 0.27

    ax = axes[0, 0]
    ax.bar(x - width, [r["pc1_nm"] for r in rows], width, label="PC1 (length)", color="tab:red", alpha=0.85)
    ax.bar(x,         [r["pc2_nm"] for r in rows], width, label="PC2 (cross-section)", color="tab:purple", alpha=0.85)
    ax.bar(x + width, [r["pc3_nm"] for r in rows], width, label="PC3 (thickness)", color="tab:brown", alpha=0.85)
    ax.set_xticks(x); ax.set_xticklabels(names, rotation=80, ha="right", fontsize=6)
    ax.set_ylabel("axis span (nm)")
    ax.set_title("PCA axis spans (PC1 length / PC2 cross-section / PC3 thickness)")
    ax.legend(fontsize=8); ax.grid(axis="y", alpha=0.3)

    ax = axes[0, 1]
    ax.bar(x, [r["flatness"] for r in rows], color=cols, alpha=0.85)
    ax.set_xticks(x); ax.set_xticklabels(names, rotation=80, ha="right", fontsize=6)
    ax.set_ylabel("PC3 / PC1")
    ax.set_title("Flatness (PC3/PC1)\nflat sheet ~0.06; sphere ~1.0; tube ~0.15")
    ax.axhline(0.058, color="k", linestyle=":", alpha=0.5, label="flat-sheet ref")
    ax.axhline(1.0, color="grey", linestyle=":", alpha=0.5, label="sphere ref")
    ax.legend(fontsize=8); ax.grid(axis="y", alpha=0.3)

    ax = axes[1, 0]
    ax.bar(x, [r["circularity"] for r in rows], color=cols, alpha=0.85)
    ax.set_xticks(x); ax.set_xticklabels(names, rotation=80, ha="right", fontsize=6)
    ax.set_ylabel("PC3 / PC2")
    ax.set_title("Cross-section circularity (PC3/PC2)\n~1 axisymmetric tower; <1 flattened")
    ax.grid(axis="y", alpha=0.3)

    ax = axes[1, 1]
    fam_seen = set()
    for r in rows:
        fam, c = family_of(r["name"])
        label = fam if fam not in fam_seen else None
        ax.scatter(r["pc1_nm"], r["pc2_nm"], s=80, c=c, alpha=0.85, edgecolors="black", linewidth=0.5, label=label)
        fam_seen.add(fam)
    for r in rows:
        ax.annotate(r["name"].replace("chimera_", ""),
                    (r["pc1_nm"], r["pc2_nm"]),
                    xytext=(3, 3), textcoords="offset points", fontsize=6, alpha=0.7)
    ax.set_xlabel("PC1 (length, nm)")
    ax.set_ylabel("PC2 (cross-section, nm)")
    ax.set_title("Shape space: PC1 vs PC2 colored by family")
    ax.legend(fontsize=7, loc="best"); ax.grid(alpha=0.3)

    plt.suptitle(f"PCA shape analysis -- {len(rows)} chimera variants (full library)",
                 fontsize=14, fontweight="bold")
    plt.tight_layout()
    out = FIG_DIR / "chimera_pca_2026-05-12.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")

    # Print extreme variants
    print("\nMost-flat (lowest flatness, looks 2D):")
    for r in sorted(rows, key=lambda x: x["flatness"])[:3]:
        print(f"  {r['name']:24s} flat={r['flatness']:.3f}")
    print("Most-spherical (highest flatness, looks 3D):")
    for r in sorted(rows, key=lambda x: -x["flatness"])[:3]:
        print(f"  {r['name']:24s} flat={r['flatness']:.3f}")
    print("Most-elongated (highest PC1/PC2 ratio):")
    for r in sorted(rows, key=lambda x: -x["pc1_nm"]/x["pc2_nm"])[:3]:
        print(f"  {r['name']:24s} PC1/PC2={r['pc1_nm']/r['pc2_nm']:.2f}")


if __name__ == "__main__":
    main()
