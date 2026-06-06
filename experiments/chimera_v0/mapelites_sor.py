#!/usr/bin/env python3
"""mapelites_sor.py — deterministic quality-diversity search over the SoR shape grammar.

planning.md NEW TOP PRIORITY / tasks/conductor_assessment.md: the PI asked for a CODIFIED
pipeline so exploration is repeatable and high-variability instead of an LLM that freezes /
repeats / dodges "repeat." This is that pipeline's core — a MAP-Elites archive with NO LLM in
the inner loop:

  behavior descriptors  : (Rg0 size, kappa2_0 anisotropy)  — measured phenotype, binned to a grid
  fitness (quality)     : shape FIDELITY = 1 - RMSD_final/Rg0  (shape_fidelity.py; higher = holds design)
  variation operator    : deterministic perturbation of elites (radius/aspect/exponent) — reproducible,
                          so re-running proposes the SAME batch (the "just call it" property)

One iteration = ingest results -> (re)build archive -> propose the next batch of genotypes to
evaluate. The expensive evaluation (emit -> MD on the pod -> shape_fidelity) is the SAME proven
path explore_sor_standalone.do_shape already runs; this module only decides WHAT to try next and
WHERE each result belongs in the archive. The LLM's only role (optional) is to replace `mutate()`
with a "propose N diverse genotypes" node — exactly the one node Conductor would host.

Usage:
  mapelites_sor.py                       # seed archive from sor_fidelity.json + propose next batch
  mapelites_sor.py --propose 12          # how many new genotypes to queue
  mapelites_sor.py --plot fig.png        # write the archive heatmap
"""
import argparse
import json
import re
from pathlib import Path

FAMILIES = ["ellipsoid_prolate", "sphere", "capsule", "cone", "paraboloid", "superquadric"]

EXP = Path(__file__).resolve().parent
REPO = EXP.parent.parent
FIDELITY = EXP / "sor_fidelity.json"
ARCHIVE = EXP / "mapelites_archive.json"
PROPOSALS = EXP / "mapelites_proposals.json"

# Behavior grid: size (Rg0, nm) x shape-anisotropy (kappa2_0). Edges chosen to span the
# seed set (Rg0 8.3-16.2, kappa2_0 0.00-0.19) with a little headroom for growth.
RG_EDGES = [8, 9.5, 11, 12.5, 14, 15.5, 18]          # 6 size cells
K2_EDGES = [0.0, 0.04, 0.08, 0.12, 0.16, 0.25]       # 5 anisotropy cells

# Routability box (lesson #220: dnaxis wall ~R20; oblate aspect<1 KeyErrors). Mutation stays inside.
R_MIN, R_MAX = 8, 19
A_MIN, A_MAX = 1.0, 3.0
N_MIN, N_MAX = 2.0, 8.0  # superquadric exponent


def label_of(g):
    """Genotype -> explore_sor_standalone-style label (cosmetic; genotype dict is source of truth)."""
    shape = g["shape"]
    prefix = "ellipsoid_prolate" if shape == "ellipsoid" else shape
    s = f"{prefix}_R{int(round(g['radius']))}"
    a = g.get("aspect", 1.0)
    if abs(a - 1.0) > 1e-6:
        s += "_a" + ("%g" % a).replace(".", "p")
    if "exponent" in g:
        s += "_n" + ("%g" % g["exponent"]).replace(".", "p")
    return s


def cell_of(rg0, k2):
    def b(edges, x):
        for i in range(len(edges) - 1):
            if x < edges[i + 1]:
                return i
        return len(edges) - 2
    return (b(RG_EDGES, rg0), b(K2_EDGES, k2))


def parse_label(label):
    """Inverse of label_of: reconstruct {shape,radius,aspect,[exponent]} from a label.
    (Cell placement uses MEASURED Rg0/kappa2, so this genotype is metadata + explore-surrogate
    input only — robust enough that minor seed-label quirks don't affect archive coverage.)"""
    fam = next((f for f in FAMILIES if label.startswith(f)), None)
    if fam is None:
        return None
    rest = label[len(fam):]
    m = re.search(r"R(\d+(?:p\d+)?)", rest)
    am = re.search(r"_a(\d+(?:p\d+)?)", rest)
    nm = re.search(r"_n(\d+(?:p\d+)?)", rest)
    g = {"shape": "ellipsoid" if fam == "ellipsoid_prolate" else fam,
         "radius": float(m.group(1).replace("p", ".")) if m else 12.0,
         "aspect": float(am.group(1).replace("p", ".")) if am else 1.0}
    if nm:
        g["exponent"] = float(nm.group(1).replace("p", "."))
    return g


def build_archive(fidelity):
    """Place each evaluated shape in its behavior cell, keeping the highest-fitness elite.
    Genotype is reconstructed from the label so ALL evaluated shapes are placed (not just the
    16 GRID seeds — earlier this dropped every new shape and froze coverage at 43%)."""
    archive = {}
    for lab, fid in fidelity.items():
        g = parse_label(lab)
        if g is None:
            continue
        fitness = 1.0 - fid["rmsd_final_frac"]            # higher = more faithful to design
        cell = cell_of(fid["rg0"], fid["kappa2_0"])
        key = f"{cell[0]},{cell[1]}"
        cur = archive.get(key)
        if cur is None or fitness > cur["fitness"]:
            archive[key] = {"cell": cell, "label": lab, "genotype": g, "fitness": round(fitness, 4),
                            "rg0": round(fid["rg0"], 2), "kappa2_0": round(fid["kappa2_0"], 4),
                            "rmsd_final_frac": round(fid["rmsd_final_frac"], 4)}
    return archive


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


def mutate(g):
    """Deterministic neighbourhood of a genotype (radius ±2/±4, aspect ±0.2/±0.4, exp ±2)."""
    cands = []
    for dr in (-4, -2, 2, 4):
        cands.append({**g, "radius": clamp(g["radius"] + dr, R_MIN, R_MAX)})
    if g["shape"] != "sphere":   # a sphere is aspect-invariant — perturbing aspect just duplicates sphere_R*
        for da in (-0.4, -0.2, 0.2, 0.4):
            cands.append({**g, "aspect": round(clamp(g.get("aspect", 1.0) + da, A_MIN, A_MAX), 2)})
    if "exponent" in g:
        for de in (-2, 2):
            cands.append({**g, "exponent": clamp(g["exponent"] + de, N_MIN, N_MAX)})
    return cands


def propose(archive, evaluated_labels, n):
    """Generate the next batch: mutate elites (highest-fitness first), keep novel genotypes.
    Deterministic — same archive in => same batch out (repeatable, no LLM nagging)."""
    elites = sorted(archive.values(), key=lambda e: -e["fitness"])
    seen = set(evaluated_labels)
    batch = []
    for elite in elites:                       # round-robin-ish: best elites mutated first
        for cand in mutate(elite["genotype"]):
            lab = label_of(cand)
            if lab in seen:
                continue
            seen.add(lab)
            batch.append({"label": lab, "genotype": cand, "parent": elite["label"]})
            if len(batch) >= n:
                return batch
    return batch


def _featurize(g):
    """Genotype -> feature vector for the explore surrogate (family one-hot + radius + aspect)."""
    import numpy as np
    shapes = ["ellipsoid", "sphere", "capsule", "cone", "paraboloid", "superquadric"]
    return np.array([g["radius"] / 10.0, g.get("aspect", 1.0)] + [1.0 if g["shape"] == s else 0.0 for s in shapes])


def explore_propose(archive, evaluated_labels, fidelity, n, k=3):
    """Surrogate-guided EXPLORE: propose DIVERSE genotypes predicted to land in EMPTY cells.

    Pure exploit (mutate top elites) monocultures onto the best family once coverage saturates;
    this is the diversity operator that breaks that. A kNN surrogate over evaluated shapes maps a
    candidate genotype -> predicted (Rg0, kappa2) -> cell; we keep one candidate per empty cell,
    spanning all families. Deterministic (fixed candidate-pool order). This is exactly the role an
    LLM 'propose N diverse genotypes' node would play — here done with a cheap local surrogate."""
    import numpy as np
    ev = [(parse_label(l), fidelity[l]) for l in fidelity if parse_label(l)]
    X = np.array([_featurize(g) for g, _ in ev])
    Y = np.array([[f["rg0"], f["kappa2_0"]] for _, f in ev])
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Xn = (X - mu) / sd

    def predict_cell(g):
        fn = (_featurize(g) - mu) / sd
        idx = np.argsort(np.linalg.norm(Xn - fn, axis=1))[:k]
        rg, k2 = Y[idx].mean(0)
        return cell_of(rg, k2)

    # candidate pool: every family across the routable radius range (lesson #220: <=17 to dodge the wall)
    pool_families = [("ellipsoid", [1.3, 1.6, 2.0, 2.5, 3.0]), ("sphere", [1.0]),
                     ("capsule", [1.0, 1.3, 1.6, 2.0]), ("cone", [1.5, 2.0, 2.5]),
                     ("paraboloid", [1.5, 2.0, 2.5]), ("superquadric", [1.0, 1.2])]
    radii = [9, 10, 11, 12, 13, 14, 15, 16, 17]
    candidates = []
    for shape, aspects in pool_families:
        for r in radii:
            for a in aspects:
                g = {"shape": shape, "radius": float(r), "aspect": a}
                if shape == "superquadric":
                    g["exponent"] = 4.0
                candidates.append(g)

    filled = {tuple(e["cell"]) for e in archive.values()}
    seen = set(evaluated_labels)
    targeted = {}                          # empty-cell -> first candidate predicted to fill it
    for g in candidates:
        lab = label_of(g)
        if lab in seen:
            continue
        c = predict_cell(g)
        if c in filled or c in targeted:
            continue
        targeted[c] = {"label": lab, "genotype": g, "parent": f"explore->cell{c[0]},{c[1]}"}
    return list(targeted.values())[:n]


def mix_propose(archive, evaluated_labels, fidelity, n):
    """Half explore (new cells, diverse families) + half exploit (refine top elites). Balanced QD."""
    n_exp = n // 2
    explore = explore_propose(archive, evaluated_labels, fidelity, n_exp)
    seen = set(evaluated_labels) | {b["label"] for b in explore}
    exploit = propose(archive, seen, n - len(explore))
    return explore + exploit


def make_plot(archive, out, n_proposed):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    nx, ny = len(RG_EDGES) - 1, len(K2_EDGES) - 1
    grid = np.full((ny, nx), np.nan)
    for e in archive.values():
        cx, cy = e["cell"]
        grid[cy, cx] = e["fitness"]

    fig, ax = plt.subplots(figsize=(9, 6))
    im = ax.imshow(grid, origin="lower", aspect="auto", cmap="viridis", vmin=0.15, vmax=0.7)
    for e in archive.values():
        cx, cy = e["cell"]
        ax.text(cx, cy, e["label"].replace("ellipsoid_prolate", "ellip").replace("superquadric", "sq"),
                ha="center", va="center", fontsize=6.5, color="white", wrap=True)
    ax.set_xticks(range(nx)); ax.set_xticklabels([f"{RG_EDGES[i]:.0f}-{RG_EDGES[i+1]:.0f}" for i in range(nx)])
    ax.set_yticks(range(ny)); ax.set_yticklabels([f"{K2_EDGES[i]:.2f}-{K2_EDGES[i+1]:.2f}" for i in range(ny)])
    ax.set_xlabel("size  Rg₀ (nm)"); ax.set_ylabel("shape anisotropy  κ²₀")
    cov = len(archive)
    ax.set_title(f"MAP-Elites archive (seed): {cov}/{nx*ny} cells filled "
                 f"({100*cov/(nx*ny):.0f}% coverage)\nfitness = shape fidelity (1 − RMSD/Rg₀); "
                 f"{n_proposed} genotypes queued for next batch", fontsize=11, fontweight="bold")
    cb = fig.colorbar(im, ax=ax); cb.set_label("fitness (higher = holds designed shape)")
    plt.tight_layout()
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out, dpi=130)
    plt.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fidelity", default=str(FIDELITY))
    ap.add_argument("--propose", type=int, default=12)
    ap.add_argument("--mode", choices=["exploit", "explore", "mix"], default="mix",
                    help="exploit=mutate top elites; explore=fill empty cells (diverse); mix=half/half (default)")
    ap.add_argument("--plot", default=str(REPO / "figures" / "mapelites_archive_seed.png"))
    args = ap.parse_args()

    fidelity = json.loads(Path(args.fidelity).read_text())
    archive = build_archive(fidelity)
    labels = set(fidelity.keys())
    # also treat shapes already attempted (incl. failed/attempting in the sweep state) as "seen",
    # so the proposer never re-queues a genotype that emit/MD-failed -> the daemon converges.
    state_f = EXP / "sor_sweep_state.json"
    if state_f.exists():
        try:
            labels |= set(json.loads(state_f.read_text()).get("done", {}).keys())
        except Exception:
            pass
    if args.mode == "exploit":
        batch = propose(archive, labels, args.propose)
    elif args.mode == "explore":
        batch = explore_propose(archive, labels, fidelity, args.propose)
    else:
        batch = mix_propose(archive, labels, fidelity, args.propose)

    Path(ARCHIVE).write_text(json.dumps(archive, indent=2))
    Path(PROPOSALS).write_text(json.dumps(batch, indent=2))

    nx, ny = len(RG_EDGES) - 1, len(K2_EDGES) - 1
    print(f"archive: {len(archive)}/{nx*ny} cells filled ({100*len(archive)/(nx*ny):.0f}% coverage)")
    best = max(archive.values(), key=lambda e: e["fitness"])
    print(f"best elite: {best['label']}  fitness={best['fitness']}  (RMSD {100*best['rmsd_final_frac']:.0f}% Rg)")
    print(f"\nnext batch ({len(batch)} novel genotypes, mode={args.mode}, deterministic):")
    for b in batch:
        print(f"  {b['label']:32s}  <- {b['parent']}")
    print(f"\nwrote {ARCHIVE.name}, {PROPOSALS.name}")
    if args.plot:
        make_plot(archive, args.plot, len(batch))
        print(f"wrote {args.plot}")


if __name__ == "__main__":
    main()
