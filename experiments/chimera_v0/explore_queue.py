#!/usr/bin/env python3
"""explore_queue.py — the GENERALIZED quality-diversity proposer (PI 2026-06-06).

Supersedes mapelites_sor.py's single-grammar (SoR-only) proposer. Same MAP-Elites machinery, but
the genotype space is now the UNION of every registered generator (generators.py): surfaces of
revolution + the 54-mesh wireframe library + chimeric splices. One archive, family-agnostic
behaviour descriptors (Rg0 size x kappa2_0 anisotropy), so every structure — sphere, dodecahedron,
torus, bunny, curved-to-polygonal tube — competes in the same map. This is the literal answer to
"the queue keeps emptying out": the breadth pool alone is 60+ untried structures, and adding a new
family is one plugin.

One run = ingest results -> (re)build the archive -> emit the next batch of genotypes. Three
variation strategies, blended by --mode mix (default):
  breadth  inject UNTRIED seeds, prioritizing generators/cells with no elite yet  (never-empty fuel)
  exploit  mutate the highest-fitness elites via each one's own generator         (refine what holds)
  explore  kNN surrogate -> predicted empty cell, SoR families only               (targeted novelty)

Fitness = shape FIDELITY = 1 - RMSD_final/Rg0 (shape_fidelity.py): does the relaxed structure still
look like what we designed? Deterministic: same archive in -> same batch out (the repeatability the
PI asked for; no LLM in the inner loop).

Outputs (consumed by explore_generation.py / explore_daemon.sh):
  explore_archive.json    the current elite map
  explore_proposals.json  the next batch (each entry: {label, genotype, parent})
  explore_genotypes.json  label -> genotype ledger (so mesh/chimera genotypes survive re-ingest)

Usage:
  explore_queue.py                 # ingest + propose 12 (mix), write archive heatmap
  explore_queue.py --propose 16 --mode breadth
  explore_queue.py --plot figures/explore_archive.png
"""
import argparse
import json
from pathlib import Path

import generators as G

EXP = Path(__file__).resolve().parent
REPO = EXP.parent.parent
ITER = EXP / "iterations"

ARCHIVE = EXP / "explore_archive.json"
PROPOSALS = EXP / "explore_proposals.json"
LEDGER = EXP / "explore_genotypes.json"
STATE = EXP / "explore_state.json"
LEGACY_SOR_FID = EXP / "sor_fidelity.json"

# Wider behaviour grid than the SoR-only map: it must hold tiny SoR caps AND big wireframe cages.
# size Rg0 (nm): 6 -> 40 spans an R8 sphere to a turns-4 truncated icosahedron (~16.7k nt).
RG_EDGES = [6, 9, 12, 15, 18, 22, 28, 40]        # 7 size cells
K2_EDGES = [0.0, 0.03, 0.06, 0.10, 0.15, 0.25, 0.5]  # 6 anisotropy cells (sphere .. rod)


def cell_of(rg0, k2):
    def b(edges, x):
        for i in range(len(edges) - 1):
            if x < edges[i + 1]:
                return i
        return len(edges) - 2
    return (b(RG_EDGES, rg0), b(K2_EDGES, k2))


# --------------------------------------------------------------------------------- ingest
def load_ledger():
    if LEDGER.exists():
        try:
            return json.loads(LEDGER.read_text())
        except Exception:
            pass
    return {}


def load_state():
    if STATE.exists():
        try:
            return json.loads(STATE.read_text())
        except Exception:
            pass
    return {"done": {}}


def ingest_fidelity():
    """Collect MEASURED fidelity for every evaluated structure across all families.

    Primary source: each iteration dir's cached md_pi/fidelity.json (survives traj pruning).
    Also folds the legacy sor_fidelity.json (re-keyed to sor_<label>) so the SoR archive built
    before the unified ledger isn't lost. Returns {label -> fidelity-dict}."""
    fid = {}
    for d in sorted(ITER.glob("*")):
        f = d / "md_pi" / "fidelity.json"
        if f.is_file():
            try:
                fid[d.name] = json.loads(f.read_text())
            except Exception:
                pass
    if LEGACY_SOR_FID.exists():
        try:
            for lab, fv in json.loads(LEGACY_SOR_FID.read_text()).items():
                key = lab if lab.startswith("sor_") else f"sor_{lab}"
                fid.setdefault(key, fv)        # dir cache wins if both present
        except Exception:
            pass
    return fid


def build_archive(fid, ledger):
    """Place each evaluated structure in its (Rg0, kappa2_0) cell, keeping the highest-fitness elite.
    Genotype comes from the ledger (authoritative) or is inferred from the label as a fallback."""
    archive = {}
    for lab, fv in fid.items():
        if "rg0" not in fv or "rmsd_final_frac" not in fv:
            continue
        g = ledger.get(lab) or G.infer_genotype(lab)
        fitness = 1.0 - fv["rmsd_final_frac"]
        cell = cell_of(fv["rg0"], fv["kappa2_0"])
        key = f"{cell[0]},{cell[1]}"
        cur = archive.get(key)
        if cur is None or fitness > cur["fitness"]:
            archive[key] = {"cell": list(cell), "label": lab, "genotype": g,
                            "gen": (g or {}).get("gen", "?"),
                            "fitness": round(fitness, 4),
                            "rg0": round(fv["rg0"], 2), "kappa2_0": round(fv["kappa2_0"], 4),
                            "rmsd_final_frac": round(fv["rmsd_final_frac"], 4),
                            "verdict_shed": fv.get("staple_shed_frac")}
    return archive


# --------------------------------------------------------------------------------- proposers
def breadth_propose(seen, archive, n):
    """Inject UNTRIED seeds. Priority: (1) generators with zero elites, (2) round-robin across
    generators. This is what makes the queue 'never empty out' — 60+ library structures wait here."""
    elite_gens = {e["gen"] for e in archive.values()}
    buckets = {}                                  # gen -> [untried seeds]
    for gen in G.all_generators():
        for s in gen.seeds():
            lab = gen.label(s)
            if lab in seen:
                continue
            buckets.setdefault(gen.name, []).append({"label": lab, "genotype": s,
                                                     "parent": f"breadth:{gen.name}"})
    # order generators: those with no elite first (cover new families), then the rest
    order = sorted(buckets, key=lambda gn: (gn in elite_gens, gn))
    batch, seen2 = [], set(seen)
    while len(batch) < n and any(buckets[gn] for gn in order):
        for gn in order:
            if not buckets[gn]:
                continue
            cand = buckets[gn].pop(0)
            if cand["label"] in seen2:
                continue
            seen2.add(cand["label"])
            batch.append(cand)
            if len(batch) >= n:
                break
    return batch


def exploit_propose(archive, seen, n):
    """Mutate the highest-fitness elites, each via its own generator's mutate()."""
    elites = sorted(archive.values(), key=lambda e: -e["fitness"])
    batch, seen2 = [], set(seen)
    for elite in elites:
        g = elite.get("genotype")
        if not g or g.get("gen") not in {gen.name for gen in G.all_generators()}:
            continue
        for cand in G.get(g["gen"]).mutate(g):
            lab = G.label_of(cand)
            if lab in seen2:
                continue
            seen2.add(lab)
            batch.append({"label": lab, "genotype": cand, "parent": elite["label"]})
            if len(batch) >= n:
                return batch
    return batch


def explore_propose(archive, fid, ledger, seen, n, k=3):
    """Surrogate-guided EXPLORE for the SoR families (the only ones with a cheap genotype->shape
    map). kNN over evaluated SoR shapes predicts (Rg0,kappa2) -> cell; keep one candidate per empty
    cell. Mesh/chimera novelty is covered by breadth instead."""
    import numpy as np
    sor = G.get("sor")
    ev = []
    for lab, fv in fid.items():
        g = ledger.get(lab) or G.infer_genotype(lab)
        if g and g.get("gen") == "sor" and "rg0" in fv:
            ev.append((g, fv))
    if len(ev) < 4:
        return []
    X = np.array([sor.featurize(g) for g, _ in ev])
    Y = np.array([[fv["rg0"], fv["kappa2_0"]] for _, fv in ev])
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Xn = (X - mu) / sd

    def predict_cell(g):
        fn = (sor.featurize(g) - mu) / sd
        idx = np.argsort(np.linalg.norm(Xn - fn, axis=1))[:k]
        rg, k2 = Y[idx].mean(0)
        return cell_of(rg, k2)

    pool = []
    for shape, aspects in [("ellipsoid", [1.3, 1.6, 2.0, 2.5, 3.0]), ("sphere", [1.0]),
                           ("capsule", [1.0, 1.3, 1.6, 2.0]), ("cone", [1.5, 2.0, 2.5]),
                           ("paraboloid", [1.5, 2.0, 2.5]), ("superquadric", [1.0, 1.2])]:
        for r in (9, 10, 11, 12, 13, 14, 15, 16, 17):
            for a in aspects:
                g = {"gen": "sor", "shape": shape, "radius": float(r), "aspect": a}
                if shape == "superquadric":
                    g["exponent"] = 4.0
                pool.append(g)

    filled = {tuple(e["cell"]) for e in archive.values()}
    targeted = {}
    for g in pool:
        lab = sor.label(g)
        if lab in seen:
            continue
        c = predict_cell(g)
        if c in filled or c in targeted:
            continue
        targeted[c] = {"label": lab, "genotype": g, "parent": f"explore->cell{c[0]},{c[1]}"}
    return list(targeted.values())[:n]


def propose(archive, fid, ledger, seen, n, mode):
    if mode == "breadth":
        return breadth_propose(seen, archive, n)
    if mode == "exploit":
        return exploit_propose(archive, seen, n)
    if mode == "explore":
        return explore_propose(archive, fid, ledger, seen, n)
    # mix: breadth-led (while untried seeds remain) + exploit + explore, de-duplicated
    nb = max(1, n // 2)
    batch = breadth_propose(seen, archive, nb)
    s2 = set(seen) | {b["label"] for b in batch}
    batch += exploit_propose(archive, s2, max(1, (n - len(batch)) // 2))
    s3 = set(seen) | {b["label"] for b in batch}
    batch += explore_propose(archive, fid, ledger, s3, n - len(batch))
    return batch[:n]


# --------------------------------------------------------------------------------- plot
def make_plot(archive, out, n_proposed):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    nx, ny = len(RG_EDGES) - 1, len(K2_EDGES) - 1
    grid = np.full((ny, nx), np.nan)
    tags = {}
    for e in archive.values():
        cx, cy = e["cell"]
        grid[cy, cx] = e["fitness"]
        tags[(cy, cx)] = e
    fig, ax = plt.subplots(figsize=(11, 6.5))
    im = ax.imshow(grid, origin="lower", aspect="auto", cmap="viridis", vmin=0.1, vmax=0.75)
    gcolor = {"sor": "#ffd166", "mesh": "#06d6a0", "chimera": "#ef476f", "?": "white"}
    for (cy, cx), e in tags.items():
        short = e["label"].replace("sor_ellipsoid_prolate", "ellip").replace("sor_", "") \
            .replace("mesh_", "▿").replace("superquadric", "sq").replace("chimera_", "✶")
        ax.text(cx, cy, short[:16], ha="center", va="center", fontsize=6,
                color=gcolor.get(e["gen"], "white"), fontweight="bold")
    ax.set_xticks(range(nx)); ax.set_xticklabels([f"{RG_EDGES[i]:.0f}-{RG_EDGES[i+1]:.0f}" for i in range(nx)])
    ax.set_yticks(range(ny)); ax.set_yticklabels([f"{K2_EDGES[i]:.2f}-{K2_EDGES[i+1]:.2f}" for i in range(ny)])
    ax.set_xlabel("size  Rg₀ (nm)"); ax.set_ylabel("shape anisotropy  κ²₀  (0=sphere → rod)")
    cov = len(archive)
    fams = {}
    for e in archive.values():
        fams[e["gen"]] = fams.get(e["gen"], 0) + 1
    famstr = " ".join(f"{k}:{v}" for k, v in sorted(fams.items()))
    ax.set_title(f"Generalized explore archive — {cov}/{nx*ny} cells "
                 f"({100*cov/(nx*ny):.0f}%) across families [{famstr}]\n"
                 f"fitness = shape fidelity (1 − RMSD/Rg₀);  {n_proposed} genotypes queued next\n"
                 f"colour of label = generator: sor(gold) mesh(green) chimera(pink)",
                 fontsize=10.5, fontweight="bold")
    cb = fig.colorbar(im, ax=ax); cb.set_label("fitness (higher = holds designed shape)")
    plt.tight_layout()
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out, dpi=130); plt.close()


# --------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--propose", type=int, default=12)
    ap.add_argument("--mode", choices=["breadth", "exploit", "explore", "mix"], default="mix")
    ap.add_argument("--plot", default=str(REPO / "figures" / "explore_archive.png"))
    args = ap.parse_args()

    fid = ingest_fidelity()
    ledger = load_ledger()
    # fold any newly-seen labels into the ledger (infer genotype once; proposals overwrite below)
    for lab in fid:
        if lab not in ledger:
            g = G.infer_genotype(lab)
            if g:
                ledger[lab] = g

    archive = build_archive(fid, ledger)

    # "seen" = evaluated + everything already attempted/failed (so we never re-queue a dead shape)
    state = load_state()
    seen = set(fid.keys()) | set(state.get("done", {}).keys())

    batch = propose(archive, fid, ledger, seen, args.propose, args.mode)

    # record proposed genotypes in the ledger (authoritative for mesh/chimera placement later)
    for b in batch:
        ledger[b["label"]] = b["genotype"]

    ARCHIVE.write_text(json.dumps(archive, indent=2))
    PROPOSALS.write_text(json.dumps(batch, indent=2))
    LEDGER.write_text(json.dumps(ledger, indent=2))

    nx, ny = len(RG_EDGES) - 1, len(K2_EDGES) - 1
    fams = {}
    for e in archive.values():
        fams[e["gen"]] = fams.get(e["gen"], 0) + 1
    print(f"archive: {len(archive)}/{nx*ny} cells ({100*len(archive)/(nx*ny):.0f}%)  families={fams}")
    if archive:
        best = max(archive.values(), key=lambda e: e["fitness"])
        print(f"best elite: {best['label']} ({best['gen']})  fitness={best['fitness']}")
    print(f"\nnext batch ({len(batch)}, mode={args.mode}):")
    for b in batch:
        print(f"  [{b['genotype'].get('gen','?'):7s}] {b['label']:34s} <- {b['parent']}")
    print(f"\nwrote {PROPOSALS.name}, {ARCHIVE.name}, {LEDGER.name}")
    if args.plot and archive:
        make_plot(archive, args.plot, len(batch))
        print(f"wrote {args.plot}")


if __name__ == "__main__":
    main()
