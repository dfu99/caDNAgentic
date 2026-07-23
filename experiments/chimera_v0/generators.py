#!/usr/bin/env python3
"""generators.py — the GENERATOR REGISTRY for the generalized explore queue (PI 2026-06-06).

The old queue (mapelites_sor.py) explored exactly ONE structure grammar: surfaces of revolution
(emit_hemisphere_dnaxis). That is why it "kept emptying out" — the SoR grammar is small and
saturates. This module generalizes the queue to ANY structure by turning each design-generation
strategy into a small plugin behind one interface:

    seeds()        -> list[genotype]   breadth pool (cold-start + never-empty fuel)
    mutate(g)      -> list[genotype]   exploit neighbourhood of an elite
    label(g)       -> str              canonical, unique, filesystem-safe (== iteration dir name)
    emit(g, dir)   -> (top, oxdna)     produce DNA-origami oxDNA files, STAGED as chimera.{top,oxdna}
    featurize(g)   -> np.array | None  optional feature vector for the explore surrogate

Every genotype is a plain dict carrying a "gen" tag. The crucial design property: emit() always
stages `chimera.{top,oxdna}` (+ sequences.csv) in the output dir — the exact format
run_md_runpod.sh expects — so EVERYTHING downstream (MD -> disassoc -> shape_fidelity -> render ->
archive+prune) is SHARED and generator-agnostic. Adding a new structure family = adding one
plugin with an emit(); the queue, the archive, the daemon, the pruning all just work.

Three generators are registered:
  sor      surfaces of revolution (DNAxiS)          — ellipsoid/sphere/capsule/cone/paraboloid/superquadric
  mesh     wireframe polyhedra/tori/free-form (DAEDALUS/PERDIX/TALOS/vHelix via pyDAEDALUS) — 54-mesh library
  chimera  curved-cap + polygonal-body splice       — the cross-tool technique (DNAxiS x DAEDALUS)

The behaviour descriptors the archive bins on (Rg0 size, kappa2_0 anisotropy) are MEASURED from the
relaxed structure and are family-agnostic, so a tetrahedron and an ellipsoid compete for the same
cell — one quality-diversity map over the whole design space, exactly "explore any structure."
"""
import shutil
import subprocess
from pathlib import Path

EXP = Path(__file__).resolve().parent
REPO = EXP.parent.parent
ITER = EXP / "iterations"
PLY_DIR = REPO / ".repos/pyDAEDALUS/PLY_Files"
CUSTOM_PLY_DIR = EXP / "custom_ply"          # hand-authored meshes (stars/…); see gen_custom_ply.py


def _clamp(x, lo, hi):
    return max(lo, min(hi, x))


# ----------------------------------------------------------------------------- SoR generator
class SorGenerator:
    """Surfaces of revolution via DNAxiS (emit_hemisphere_dnaxis.py). Single-valued r(z) shapes."""
    name = "sor"
    inspiration = "DNAxiS surface-of-revolution (single-tool)"
    FAMILIES = ["ellipsoid", "sphere", "capsule", "cone", "paraboloid", "superquadric"]
    R_MIN, R_MAX = 8, 19
    A_MIN, A_MAX = 1.0, 3.0
    N_MIN, N_MAX = 2.0, 8.0

    def label(self, g):
        prefix = "ellipsoid_prolate" if g["shape"] == "ellipsoid" else g["shape"]
        s = f"sor_{prefix}_R{int(round(g['radius']))}"
        a = g.get("aspect", 1.0)
        if abs(a - 1.0) > 1e-6:
            s += "_a" + ("%g" % a).replace(".", "p")
        if "exponent" in g:
            s += "_n" + ("%g" % g["exponent"]).replace(".", "p")
        return s

    def seeds(self):
        out = []
        for r in (10, 12, 14, 16):
            out.append({"gen": "sor", "shape": "sphere", "radius": float(r), "aspect": 1.0})
        for r in (10, 12, 14):
            for a in (1.6, 2.0, 2.6):
                out.append({"gen": "sor", "shape": "ellipsoid", "radius": float(r), "aspect": a})
        for r in (11, 14):
            out.append({"gen": "sor", "shape": "capsule", "radius": float(r), "aspect": 1.6})
            out.append({"gen": "sor", "shape": "cone", "radius": float(r), "aspect": 2.0})
            out.append({"gen": "sor", "shape": "paraboloid", "radius": float(r), "aspect": 2.0})
        out.append({"gen": "sor", "shape": "superquadric", "radius": 12.0, "aspect": 1.0, "exponent": 4.0})
        return out

    def mutate(self, g):
        cands = []
        for dr in (-4, -2, 2, 4):
            cands.append({**g, "radius": _clamp(g["radius"] + dr, self.R_MIN, self.R_MAX)})
        if g["shape"] != "sphere":
            for da in (-0.4, -0.2, 0.2, 0.4):
                cands.append({**g, "aspect": round(_clamp(g.get("aspect", 1.0) + da, self.A_MIN, self.A_MAX), 2)})
        if "exponent" in g:
            for de in (-2, 2):
                cands.append({**g, "exponent": _clamp(g["exponent"] + de, self.N_MIN, self.N_MAX)})
        return cands

    def featurize(self, g):
        import numpy as np
        return np.array([g["radius"] / 10.0, g.get("aspect", 1.0)]
                        + [1.0 if g["shape"] == s else 0.0 for s in self.FAMILIES])

    def emit(self, g, out_dir):
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        cmd = ["python", str(EXP / "emit_hemisphere_dnaxis.py"),
               "--shape", g["shape"], "--radius", str(g["radius"]),
               "--aspect", str(g.get("aspect", 1.0)), "--out", str(out_dir)]
        if "exponent" in g:
            cmd += ["--exponent", str(g["exponent"])]
        subprocess.run(cmd, check=True, timeout=600)
        htop = out_dir / "hemisphere.top"
        hconf = out_dir / "hemisphere.oxdna"
        if not hconf.exists():
            hconf = out_dir / "hemisphere.conf"
        if not (htop.exists() and hconf.exists()):
            raise RuntimeError("SoR emit produced no hemisphere.{top,oxdna}")
        shutil.copy(htop, out_dir / "chimera.top")
        shutil.copy(hconf, out_dir / "chimera.oxdna")
        return out_dir / "chimera.top", out_dir / "chimera.oxdna"


# ----------------------------------------------------------------------------- Mesh generator
class MeshGenerator:
    """Wireframe DNA origami over arbitrary PLY meshes via pyDAEDALUS+tacoxDNA (emit_mesh_pydaedalus).

    This is the breadth engine: the pyDAEDALUS library ships 54 meshes — Platonic/Archimedean/
    Catalan/Johnson solids, tori, a helix, a rod, even a Stanford bunny — so the queue can keep
    minting genuinely new topologies long after the SoR grammar saturates. genotype = {ply, turns}.
    mutate() bumps helical turns (a larger/stiffer variant of the same mesh -> a different Rg cell).
    """
    name = "mesh"
    inspiration = "DAEDALUS/PERDIX/TALOS/vHelix DX-wireframe (pyDAEDALUS route)"
    # turns=3 (A-form min_edge 33 bp) is BELOW the pyDAEDALUS routing floor — it emit_fails before MD
    # (lesson #226: 30/31 fails were t3). Floor at 4; mutate() only grows from there.
    TURNS_MIN, TURNS_MAX = 4, 6

    def _stem(self, ply):
        s = Path(ply).stem                  # "03_octahedron"
        if "_" in s and s.split("_", 1)[0].isdigit():
            s = s.split("_", 1)[1]          # drop NN_ index prefix
        return s.replace("(", "").replace(")", "").replace(" ", "_")

    def label(self, g):
        s = f"mesh_{self._stem(g['ply'])}"
        if int(g.get("turns", 4)) != 4:
            s += f"_t{int(g['turns'])}"
        return s

    def _default_turns(self, ply):
        return 4    # uniform A-form floor; big meshes that OOM in MD are caught by the attempting-claim

    def seeds(self):
        """All library meshes (numeric-prefix order, simple -> complex) + custom-authored meshes
        (stars/letters etc. from custom_ply/). Custom plys keep their dir in the genotype path."""
        out = []
        for ply in sorted(PLY_DIR.glob("*.ply")):
            out.append({"gen": "mesh", "ply": ply.name, "turns": self._default_turns(ply)})
        for ply in sorted(CUSTOM_PLY_DIR.glob("*.ply")):
            if ply.name.startswith("chimera_"):
                continue                       # chimera_*.ply belong to the ChimeraGenerator
            out.append({"gen": "mesh", "ply": f"custom_ply/{ply.name}", "turns": 4})
        return out

    def mutate(self, g):
        cands = []
        for dt in (1, -1):
            t = int(_clamp(int(g.get("turns", 4)) + dt, self.TURNS_MIN, self.TURNS_MAX))
            if t != int(g.get("turns", 4)):
                cands.append({**g, "turns": t})
        return cands

    def featurize(self, g):
        return None      # no cheap genotype->(Rg,kappa2) surrogate for meshes; breadth covers them

    def emit(self, g, out_dir):
        from emit_mesh_pydaedalus import emit as mesh_emit
        ply_path = Path(g["ply"])
        if not ply_path.is_absolute():
            ply_path = (EXP / g["ply"]) if "/" in g["ply"] else (PLY_DIR / g["ply"])
        return mesh_emit(ply_path, out_dir, turns=int(g.get("turns", 4)), aform=True)


# ----------------------------------------------------------------------------- Chimera generator
class ChimeraGenerator:
    """Cross-tool CHIMERA realized as a SINGLE routable manifold (PI 2026-06-09: "make splices;
    utilize dnaxis, magicdna, polyhedral"). Rather than oxDNA-coordinate-splicing two separate parts
    (the old V19 cap+body path — only MARGINAL, 10-22% shed, because the glued seam is weak), each
    chimera is ONE mesh whose lateral profile r(z) is a DNAxiS surface-of-revolution that is STRAIGHT
    over a polygonal prism body and CURVES over a dome cap — the MagicDNA edge-gradient/vertex-angle
    law applied smoothly across the junction. Routed through pyDAEDALUS like any wireframe, so it
    inherits the 0%-shed stability of that family (lesson #226). The meshes live in
    custom_ply/chimera_*.ply (authored by gen_chimera_ply.py); emit() routes them via the SAME
    emit_mesh_pydaedalus path as the mesh generator."""
    name = "chimera"
    inspiration = "Chimeric single-manifold splice: DNAxiS curved cap x polyhedral prism body (pyDAEDALUS route)"

    def label(self, g):
        s = Path(g["ply"]).stem           # already 'chimera_<shape>' -> matches the chimera_* dir convention
        if int(g.get("turns", 4)) != 4:
            s += f"_t{int(g['turns'])}"
        return s

    def seeds(self):
        out = []
        for ply in sorted(CUSTOM_PLY_DIR.glob("chimera_*.ply")):
            out.append({"gen": "chimera", "ply": f"custom_ply/{ply.name}", "turns": 4})
        return out

    def mutate(self, g):
        cands = []
        for dt in (1,):                   # a larger (more-turns) variant of the same splice
            t = int(_clamp(int(g.get("turns", 4)) + dt, 4, 6))
            if t != int(g.get("turns", 4)):
                cands.append({**g, "turns": t})
        return cands

    def featurize(self, g):
        return None

    def emit(self, g, out_dir):
        from emit_mesh_pydaedalus import emit as mesh_emit
        ply_path = Path(g["ply"])
        if not ply_path.is_absolute():
            ply_path = (EXP / g["ply"]) if "/" in g["ply"] else (CUSTOM_PLY_DIR / g["ply"])
        return mesh_emit(ply_path, out_dir, turns=int(g.get("turns", 4)), aform=True)


# ----------------------------------------------------------------------------- registry
_GENERATORS = {g.name: g for g in (SorGenerator(), MeshGenerator(), ChimeraGenerator())}


def get(name):
    return _GENERATORS[name]


def all_generators():
    return list(_GENERATORS.values())


def label_of(g):
    return _GENERATORS[g["gen"]].label(g)


def all_seeds():
    """Concatenated breadth pool across every generator (the never-empty fuel)."""
    out = []
    for gen in _GENERATORS.values():
        out.extend(gen.seeds())
    return out


def infer_genotype(label):
    """Best-effort genotype reconstruction from an iteration-dir name (for cold-start ingest of
    dirs evaluated before the ledger existed). The ledger is authoritative when present."""
    if label.startswith("mesh_"):
        rest = label[len("mesh_"):]
        turns = 4
        if "_t" in rest and rest.rsplit("_t", 1)[1].isdigit():
            rest, t = rest.rsplit("_t", 1)
            turns = int(t)
        # find the PLY whose stem matches (library first, then custom-authored meshes)
        for ply in PLY_DIR.glob("*.ply"):
            if MeshGenerator()._stem(ply.name) == rest:
                return {"gen": "mesh", "ply": ply.name, "turns": turns}
        for ply in CUSTOM_PLY_DIR.glob("*.ply"):
            if MeshGenerator()._stem(ply.name) == rest:
                return {"gen": "mesh", "ply": f"custom_ply/{ply.name}", "turns": turns}
        return {"gen": "mesh", "ply": rest + ".ply", "turns": turns}
    if label.startswith("chimera_"):
        rest = label
        turns = 4
        if "_t" in rest and rest.rsplit("_t", 1)[1].isdigit():
            rest, t = rest.rsplit("_t", 1); turns = int(t)
        for ply in CUSTOM_PLY_DIR.glob("chimera_*.ply"):
            if ply.stem == rest:
                return {"gen": "chimera", "ply": f"custom_ply/{ply.name}", "turns": turns}
        return {"gen": "chimera", "ply": f"custom_ply/{rest}.ply", "turns": turns}
    # SoR (dir name "sor_<fam>...") or bare DNAxiS label
    s = label[len("sor_"):] if label.startswith("sor_") else label
    import re
    fams = ["ellipsoid_prolate", "sphere", "capsule", "cone", "paraboloid", "superquadric", "ellipsoid"]
    fam = next((f for f in fams if s.startswith(f)), None)
    if fam is None:
        return None
    rest = s[len(fam):]
    m = re.search(r"R(\d+(?:p\d+)?)", rest)
    am = re.search(r"_a(\d+(?:p\d+)?)", rest)
    nm = re.search(r"_n(\d+(?:p\d+)?)", rest)
    g = {"gen": "sor", "shape": "ellipsoid" if fam.startswith("ellipsoid") else fam,
         "radius": float(m.group(1).replace("p", ".")) if m else 12.0,
         "aspect": float(am.group(1).replace("p", ".")) if am else 1.0}
    if nm:
        g["exponent"] = float(nm.group(1).replace("p", "."))
    return g
