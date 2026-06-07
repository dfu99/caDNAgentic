#!/usr/bin/env python3
"""render_explore_progress.py — checkpoint visualization of the GENERALIZED explore queue.

READ-ONLY: imports explore_queue and builds the archive without writing proposals/archive json,
so it is safe to run while a generation is live (it never touches the .explore_generation.lock'd
state). Two panels:
  A  the unified MAP-Elites archive heatmap (best-fitness elite per Rg0 x kappa2_0 cell)
  B  a tally of evaluated structures by family + verdict (STABLE / emit_fail), the headline result

Usage: render_explore_progress.py [--out figures/explore_progress.png]
"""
import argparse
import json
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import explore_queue as Q

EXP = Path(__file__).resolve().parent
STATE = EXP / "explore_state.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(EXP.parent.parent / "figures" / "explore_progress.png"))
    a = ap.parse_args()

    # --- read-only archive build (same code path as the proposer, but no writes) ---
    fid = Q.ingest_fidelity()
    ledger = Q.load_ledger()
    archive = Q.build_archive(fid, ledger)

    # --- state tally ---
    done = json.loads(STATE.read_text())["done"] if STATE.exists() else {}
    by_status = Counter(v.get("status") for v in done.values())
    stable = [k for k, v in done.items() if v.get("status") == "done" and v.get("verdict") == "STABLE"]
    fam_stable = Counter(("mesh" if k.startswith("mesh_") else "sor" if k.startswith("sor_")
                          else "chimera" if k.startswith("chimera_") else "?") for k in stable)
    fails = [k for k, v in done.items() if v.get("status") == "emit_fail"]
    t3_fails = sum(1 for k in fails if k.endswith("_t3"))

    fig, (axA, axB) = plt.subplots(1, 2, figsize=(17, 6.8), gridspec_kw={"width_ratios": [1.45, 1]})

    # ---- Panel A: archive heatmap ----
    nx, ny = len(Q.RG_EDGES) - 1, len(Q.K2_EDGES) - 1
    grid = np.full((ny, nx), np.nan)
    tags = {}
    for e in archive.values():
        cx, cy = e["cell"]
        grid[cy, cx] = e["fitness"]
        tags[(cy, cx)] = e
    im = axA.imshow(grid, origin="lower", aspect="auto", cmap="viridis", vmin=0.1, vmax=0.85)
    gcolor = {"sor": "#ffd166", "mesh": "#06d6a0", "chimera": "#ef476f", "?": "white"}
    for (cy, cx), e in tags.items():
        short = e["label"].replace("sor_ellipsoid_prolate", "ellip").replace("sor_", "") \
            .replace("mesh_", "▿").replace("superquadric", "sq")
        axA.text(cx, cy, short[:15], ha="center", va="center", fontsize=5.6,
                 color=gcolor.get(e["gen"], "white"), fontweight="bold")
    axA.set_xticks(range(nx)); axA.set_xticklabels([f"{Q.RG_EDGES[i]:.0f}-{Q.RG_EDGES[i+1]:.0f}" for i in range(nx)])
    axA.set_yticks(range(ny)); axA.set_yticklabels([f"{Q.K2_EDGES[i]:.2f}-{Q.K2_EDGES[i+1]:.2f}" for i in range(ny)])
    axA.set_xlabel("size  Rg₀ (nm)"); axA.set_ylabel("shape anisotropy  κ²₀  (0=sphere → rod)")
    cov = len(archive)
    fams = Counter(e["gen"] for e in archive.values())
    axA.set_title(f"A. Unified MAP-Elites archive — {cov}/{nx*ny} cells "
                  f"({100*cov/(nx*ny):.0f}%)  [{' '.join(f'{k}:{v}' for k,v in sorted(fams.items()))}]\n"
                  f"label colour = generator: sor(gold) mesh(green)", fontsize=10, fontweight="bold")
    cb = fig.colorbar(im, ax=axA, fraction=0.046); cb.set_label("fitness = shape fidelity (1−RMSD/Rg₀)")

    # ---- Panel B: structures by family + verdict ----
    n_stable = len(stable)
    cats = [f"mesh wireframe\n(polyhedra/Johnson/Catalan)", "SoR\n(DNAxiS)"]
    vals = [fam_stable.get("mesh", 0), fam_stable.get("sor", 0)]
    bars = axB.barh(cats, vals, color=["#06d6a0", "#ffd166"], edgecolor="black")
    for b, v in zip(bars, vals):
        axB.text(b.get_width() + 0.4, b.get_y() + b.get_height() / 2, str(v), va="center", fontweight="bold")
    axB.set_xlim(0, max(vals) * 1.25 + 1)
    axB.set_xlabel("# structures MD-validated STABLE (0% staples shed)")
    axB.set_title(f"B. Autonomous sweep result: {n_stable} STABLE structures, 0% shed\n"
                  f"(generated since the rewire; queue still running)\n"
                  f"emit_fail: {by_status.get('emit_fail',0)} ({t3_fails} are turns=3 — below pyDAEDALUS routing floor)",
                  fontsize=10, fontweight="bold")
    axB.grid(axis="x", alpha=0.3)

    fig.suptitle("Generalized explore queue — generator-agnostic, one archive over SoR + 54-mesh wireframe families",
                 fontsize=12.5, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(a.out, dpi=125)
    plt.close()
    print(f"wrote {a.out}")
    print(f"archive {cov}/{nx*ny} cells; {n_stable} STABLE (mesh:{fam_stable.get('mesh',0)} "
          f"sor:{fam_stable.get('sor',0)}); emit_fail {by_status.get('emit_fail',0)} (t3: {t3_fails})")


if __name__ == "__main__":
    main()
