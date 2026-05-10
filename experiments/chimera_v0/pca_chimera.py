"""PCA shape analysis on the chimera variants.

For each verified chimera, compute:
- PC1, PC2, PC3 lengths (sqrt of eigenvalues × 2 for end-to-end span equivalent)
- Flatness ratio = PC3 / PC1 (length-vs-thickness; flat sheet ~0.058, sphere ~1)
- Cross-section circularity = PC3 / PC2 (axisymmetric tower ~ 1; flat sheet < 1)
- Planarity RMS = sqrt(eigenvalue3) (mean distance off the PC1-PC2 plane)
- N nucleotides

Per CLAUDE.md PCA reference: PC1=length, PC2=cross-section, PC3=thickness.

Outputs:
- figures/chimera_pca_2026-05-10.png  (bar chart per variant)
- figures/chimera_pca.csv             (table)
"""

import csv
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OXDNA_NM = 0.8518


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
    """Return (eigenvalues_descending, pc1_axis, pc2_axis, pc3_axis)."""
    centered = pos - pos.mean(axis=0)
    cov = np.cov(centered, rowvar=False)
    eigvals, eigvecs = np.linalg.eigh(cov)
    order = np.argsort(eigvals)[::-1]
    eigvals = eigvals[order]
    eigvecs = eigvecs[:, order]
    return eigvals, eigvecs


def shape_metrics(pos):
    eigvals, eigvecs = pca(pos)
    # span = projected range along each PC axis
    centered = pos - pos.mean(axis=0)
    spans = []
    for k in range(3):
        proj = centered @ eigvecs[:, k]
        spans.append(proj.max() - proj.min())
    pc1, pc2, pc3 = spans
    flatness = pc3 / pc1 if pc1 > 0 else float("nan")
    circularity = pc3 / pc2 if pc2 > 0 else float("nan")
    # Planarity RMS: RMS distance from the best-fit PC1-PC2 plane = sqrt(eigval3)
    planarity_rms = float(np.sqrt(max(eigvals[2], 0.0)))
    return {
        "n_nt": len(pos),
        "pc1_nm": pc1,
        "pc2_nm": pc2,
        "pc3_nm": pc3,
        "flatness": flatness,
        "circularity": circularity,
        "planarity_rms_nm": planarity_rms,
        "eigval1": float(eigvals[0]),
        "eigval2": float(eigvals[1]),
        "eigval3": float(eigvals[2]),
    }


def main():
    variants = [
        ("hemi_R15", "experiments/chimera_v0/iterations/dnaxis_hemi_R15/hemisphere.conf"),
        ("hemi_R18", "experiments/chimera_v0/iterations/dnaxis_hemi_R18/hemisphere.conf"),
        ("hemi_R20", "experiments/chimera_v0/iterations/dnaxis_hemi/hemisphere.conf"),
        ("hemi_R22", "experiments/chimera_v0/iterations/dnaxis_hemi_R22/hemisphere.conf"),
        ("hemi_R25", "experiments/chimera_v0/iterations/dnaxis_hemi_R25/hemisphere.conf"),
        ("J34_dome_full", "experiments/chimera_v0/iterations/j34_singleXO/22_pentagonal_orthobirotunda_(J34)_33_scaf_full_M13_singleXOVs_2026-05-03.cndo.oxdna"),
        ("chim_R15+J34", "experiments/chimera_v0/iterations/chimera_R15/chimera.conf"),
        ("chim_R18+J34", "experiments/chimera_v0/iterations/chimera_R18/chimera.conf"),
        ("chim_R20+J34", "experiments/chimera_v0/iterations/chimera_spliced/chimera.conf"),
        ("chim_R22+J34", "experiments/chimera_v0/iterations/chimera_R22/chimera.conf"),
        ("chim_R25+J34", "experiments/chimera_v0/iterations/chimera_R25/chimera.conf"),
        ("chim_R20+icosa", "experiments/chimera_v0/iterations/chimera_icosa/chimera.conf"),
    ]

    rows = []
    for name, path in variants:
        if not Path(path).exists():
            print(f"  skip {name}: missing {path}")
            continue
        pos = read_pos(path)
        m = shape_metrics(pos)
        m["name"] = name
        rows.append(m)
        print(f"  {name:20s}: nt={m['n_nt']:5d}  PC1={m['pc1_nm']:5.1f} PC2={m['pc2_nm']:5.1f} PC3={m['pc3_nm']:5.1f} nm  flat={m['flatness']:.3f}  circ={m['circularity']:.3f}  planRMS={m['planarity_rms_nm']:.2f}")

    # Save CSV
    fig_dir = Path("figures")
    fig_dir.mkdir(exist_ok=True)
    csv_path = fig_dir / "chimera_pca.csv"
    with open(csv_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["name", "n_nt", "pc1_nm", "pc2_nm", "pc3_nm",
                                          "flatness", "circularity", "planarity_rms_nm",
                                          "eigval1", "eigval2", "eigval3"])
        w.writeheader()
        for r in rows:
            w.writerow(r)
    print(f"Wrote {csv_path}")

    # Plot
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    names = [r["name"] for r in rows]
    cols = ["tab:blue" if "hemi" in n else "tab:orange" if "dome" in n else "tab:green"
            for n in names]
    x = np.arange(len(rows))
    width = 0.25

    ax = axes[0, 0]
    ax.bar(x - width, [r["pc1_nm"] for r in rows], width, label="PC1 (length)", color="tab:red")
    ax.bar(x, [r["pc2_nm"] for r in rows], width, label="PC2 (cross-section)", color="tab:purple")
    ax.bar(x + width, [r["pc3_nm"] for r in rows], width, label="PC3 (thickness)", color="tab:brown")
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("axis span (nm)")
    ax.set_title("PCA axis spans (PC1 / PC2 / PC3)")
    ax.legend(fontsize=9)
    ax.grid(axis="y", alpha=0.3)

    ax = axes[0, 1]
    ax.bar(x, [r["flatness"] for r in rows], color=cols)
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("PC3 / PC1")
    ax.set_title("Flatness (PC3/PC1)\n0=line, ~1=isotropic blob; flat sheet ~0.06")
    ax.axhline(0.058, color="k", linestyle=":", alpha=0.5, label="flat sheet ref")
    ax.axhline(1.0, color="grey", linestyle=":", alpha=0.5, label="sphere ref")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.3)

    ax = axes[1, 0]
    ax.bar(x, [r["circularity"] for r in rows], color=cols)
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("PC3 / PC2")
    ax.set_title("Cross-section circularity (PC3/PC2)\n~1=axisymmetric, <1=flattened")
    ax.grid(axis="y", alpha=0.3)

    ax = axes[1, 1]
    ax.bar(x, [r["planarity_rms_nm"] for r in rows], color=cols)
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("planarity RMS (nm)")
    ax.set_title("Planarity RMS (sqrt of smallest eigenvalue)\nDistance off PC1-PC2 plane")
    ax.grid(axis="y", alpha=0.3)

    plt.suptitle("PCA shape analysis: chimera variants vs constituent halves",
                 fontsize=14, fontweight="bold")
    plt.tight_layout()
    out = fig_dir / "chimera_pca_2026-05-10.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
