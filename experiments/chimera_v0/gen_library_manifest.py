"""Generate experiments/chimera_v0/LIBRARY_MANIFEST.md from the chimera library.

Walks all chimera_*/ subdirectories of iterations/, computes per-variant
stats (max bond, scaf loops, bbox, etc.), classifies family per V9 splicer
rules + topology lessons, and emits a markdown table sorted by max bond.
"""

from collections import Counter
from pathlib import Path

import numpy as np

OXDNA_NM = 0.8518
ITER = Path("experiments/chimera_v0/iterations")


def load_top(p):
    with open(p) as f:
        h = f.readline().strip().split()
        n_nt, n_strands = int(h[0]), int(h[1])
        rows = [[int(v[0]), v[1], int(v[2]), int(v[3])]
                for v in (l.strip().split() for l in f) if len(v) >= 4]
    return n_nt, n_strands, rows


def load_pos(p):
    pos = []
    with open(p) as f:
        for i, l in enumerate(f):
            if i < 3:
                continue
            v = l.strip().split()
            if len(v) >= 3:
                pos.append([float(v[0]), float(v[1]), float(v[2])])
    return np.array(pos) * OXDNA_NM


def scaf_components(rows, sid):
    idx = [i for i, r in enumerate(rows) if r[0] == sid]
    visited = set()
    comps = []
    for s in idx:
        if s in visited:
            continue
        cur = s
        path = []
        while cur != -1 and cur not in visited:
            visited.add(cur)
            path.append(cur)
            cur = rows[cur][3]
        comps.append((len(path), cur == s))
    return comps


def family_of(name):
    if name.startswith("chimera_v5"):
        return "v5 K-frag"
    if name.startswith("chimera_v6"):
        return "v6 K-glue"
    if name.startswith("chimera_3tier"):
        return "3-tier"
    if name.startswith("chimera_v2"):
        return "v2 splicer"
    if name.startswith("chimera_v3"):
        return "v3 splicer"
    if "_octa_v4" in name:
        return "R+octa+v4"
    if "_cube_v4" in name:
        return "R+cube+v4"
    if "_dodeca_v4" in name:
        return "R+dodeca+v4"
    if name.startswith("chimera_v4"):
        return "v4 splicer"
    if name in ("chimera_octa_dome", "chimera_cube_dome",
                "chimera_dodeca_dome", "chimera_icosa", "chimera_tetra"):
        return "R20+poly v1"
    if name == "chimera_spliced":
        return "R20+J34 v1"
    if name == "chimera_R15_tetra":
        return "R15+tetra v1"
    pure_poly_names = {"chimera_tetra_octa", "chimera_tetra_tetra", "chimera_tetra_icosa",
                       "chimera_octa_octa", "chimera_octa_octa_v4", "chimera_octa_icosa",
                       "chimera_octa_dodeca", "chimera_octa_dodeca_v1", "chimera_octa_tetra",
                       "chimera_cube_octa", "chimera_cube_cube", "chimera_cube_icosa",
                       "chimera_dodeca_octa", "chimera_dodeca_dodeca", "chimera_dodeca_dodeca_v4",
                       "chimera_dodeca_tetra", "chimera_dodeca_cube",
                       "chimera_icosa_octa", "chimera_icosa_tetra", "chimera_icosa_icosa"}
    if name in pure_poly_names:
        return "pure-poly"
    if name.startswith("chimera_R"):
        return "R-sweep+J34 v1"
    return "other"


SPECIAL_NOTES = {
    "chimera_R15": "cleanest no-splice baseline",
    "chimera_R15_octa_v4": "BREAKTHROUGH hemi+poly",
    "chimera_tetra_octa": "LEADER pure-poly",
    "chimera_tetra_tetra": "SMALLEST in library",
    "chimera_3tier_J34_icosa_cap": "LARGEST in library",
    "chimera_dodeca_octa": "largest single-M13 fit",
    "chimera_octa_dodeca_v1": "v1 rescue (V9 confirmed)",
    "chimera_octa_dodeca": "WORST hemi+poly (V5 picked v4)",
    "chimera_dodeca_dodeca_v4": "v4 fails for dodeca (lesson #90)",
    "chimera_octa_octa_v4": "v4 loses for matched poly (lesson #92)",
    "chimera_cube_cube": "matched but cube upper fails (lesson #88)",
    "chimera_icosa_icosa": "matched but icosa upper fails (lesson #89)",
}


def main():
    variants = sorted(d for d in ITER.iterdir()
                      if d.is_dir() and d.name.startswith("chimera_")
                      and (d / "chimera.top").exists())

    rows_out = []
    for vd in variants:
        name = vd.name
        n_nt, n_str, top = load_top(vd / "chimera.top")
        pos = load_pos(vd / "chimera.conf")
        sid = Counter(r[0] for r in top).most_common(1)[0][0]
        comps = scaf_components(top, sid)
        n_comp = len(comps)
        longest, circ = max(comps, key=lambda x: x[0])
        bonds = []
        for i, r in enumerate(top):
            if r[3] != -1:
                bonds.append(float(np.linalg.norm(pos[i] - pos[r[3]])))
        bonds = np.array(bonds)
        bx = pos[:, 0].max() - pos[:, 0].min()
        by = pos[:, 1].max() - pos[:, 1].min()
        bz = pos[:, 2].max() - pos[:, 2].min()
        rows_out.append({
            "name": name,
            "family": family_of(name),
            "n_nt": n_nt,
            "n_strands": n_str,
            "scaf_len": longest,
            "comps": n_comp,
            "circular": circ,
            "bbox": f"{bx:.0f}x{by:.0f}x{bz:.0f}",
            "fits_M13": n_nt <= 7249,
            "max_bond": float(bonds.max()),
            "median_bond": float(np.median(bonds)),
            "n_anomalous": int((bonds > 1).sum()),
            "notes": SPECIAL_NOTES.get(name, ""),
        })

    rows_sorted = sorted(rows_out, key=lambda r: r["max_bond"])

    # Emit markdown
    lines = [
        "# CADNAgentic Chimera Library Manifest",
        "",
        "Generated 2026-05-12. All variants live under `experiments/chimera_v0/iterations/`.",
        f"Total: {len(rows_sorted)} variants. Sorted by max backbone bond ascending (lower = cleaner routing).",
        "",
        "## Library Statistics",
        "",
        f"- **Total variants**: {len(rows_sorted)}",
        f"- **Pass single-closed-loop scaffold**: {sum(1 for r in rows_sorted if r['comps']==1 and r['circular'])}/{len(rows_sorted)}",
        f"- **Fit pure M13** (≤7249 nt): {sum(1 for r in rows_sorted if r['fits_M13'])}/{len(rows_sorted)}",
        f"- **Need M13+p8064** (7250-15313 nt): {sum(1 for r in rows_sorted if not r['fits_M13'] and r['n_nt']<=15313)}/{len(rows_sorted)}",
        f"- **Smallest**: `{min(rows_sorted, key=lambda r: r['n_nt'])['name']}` ({min(r['n_nt'] for r in rows_sorted)} nt)",
        f"- **Largest**: `{max(rows_sorted, key=lambda r: r['n_nt'])['name']}` ({max(r['n_nt'] for r in rows_sorted)} nt)",
        f"- **Cleanest** (lowest max bond): `{rows_sorted[0]['name']}` ({rows_sorted[0]['max_bond']:.2f} nm)",
        "",
        "## All Variants (sorted by max backbone bond)",
        "",
        "| # | Variant | Family | nt | M13? | Scaf | Loops | Max bond | Median | Bbox (nm) | Notes |",
        "|---|---------|--------|---:|:----:|----:|:----:|---------:|-------:|-----------|-------|",
    ]
    for i, r in enumerate(rows_sorted, 1):
        m13 = "✓" if r["fits_M13"] else "p8064"
        loops = f"{r['comps']}{'*' if not r['circular'] else ''}"
        name_short = r["name"].replace("chimera_", "")
        lines.append(
            f"| {i} | `{name_short}` | {r['family']} | {r['n_nt']} | "
            f"{m13} | {r['scaf_len']} | {loops} | **{r['max_bond']:.2f}** | "
            f"{r['median_bond']:.3f} | {r['bbox']} | {r['notes']} |"
        )

    lines += [
        "",
        "*Loops marked with `*` are non-circular (open-ended fragments).*",
        "",
        "## V9 Splicer-Choice Rule (lessons #71-#93)",
        "",
        "| Base type | Upper cap | Splicer | Lesson |",
        "|-----------|-----------|---------|--------|",
        "| HEMI (dnaxis) | octa, tetra | **v4** | #77, #92 |",
        "| HEMI | cube, dodeca, icosa | v1 | #88-#90 |",
        "| HEMI | J34 | v1 | #77 |",
        "| POLY (pyDAEDALUS) | ANY | v1 | #92 |",
        "",
        "Production splicer: `experiments/chimera_v0/splice_chimera_v9_base_aware.py`",
        "",
        "## Splicer Versions",
        "",
        "| Version | Capability |",
        "|---------|-----------|",
        "| v1 | centroid splicer (`splice_chimera.py`) |",
        "| v2-v3 | early experiments (deprecated) |",
        "| v4 | pair-aware splicer (`splice_chimera_v4.py`) |",
        "| v5 | K-fragment cuts (deprecated) |",
        "| v6 | K-glue (deprecated for hemi+poly) |",
        "| V5-autopicker | avg-staple-length classifier (lesson #79; superseded) |",
        "| V6-smart | + symmetry-mismatch warning (lesson #80) |",
        "| V7-vertex | + alternative-base ranking (lesson #83+#84) |",
        "| V8-refined | + upper-cap-name lookup (lesson #91) |",
        "| **V9-base-aware** | + HEMI/POLY base detection (lesson #93) — PRODUCTION |",
        "",
    ]

    out = Path("experiments/chimera_v0/LIBRARY_MANIFEST.md")
    out.write_text("\n".join(lines))
    print(f"Wrote {out} ({len(rows_sorted)} variants, {len(lines)} lines)")


if __name__ == "__main__":
    main()
