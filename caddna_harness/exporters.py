"""Export a generated design to interoperable formats.

- oxdna : native. The emitters already produce oxDNA (.oxdna topology + .top conf);
          export standardizes the filenames and drops a small manifest.
- pdb   : atomistic model via tacoxDNA's oxDNA_PDB.py (real, works on any oxDNA design).
- cadnano: cadnano is a *lattice* editor (square / honeycomb). The curved DNAxiS and
          faceted wireframe designs this toolkit makes are NOT lattice-native, so there
          is no faithful cadnano JSON for them (documented limitation, not a stub bug).
          tacoxDNA converts cadnano -> oxDNA, not the reverse. For lattice-native designs
          the closing step is to have the emitter also write the cadnano file at design
          time; for curved/mesh designs, PDB/oxView is the interoperable bridge.
"""
import os, json, shutil, subprocess

REPO = os.environ.get("CADDNA_REPO") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TACO = os.path.join(REPO, ".repos", "tacoxDNA", "src")
CONDA = os.environ.get("CADDNA_PYTHON") or __import__("sys").executable

def export_oxdna(design_dir, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    top = os.path.join(design_dir, "chimera.top"); conf = os.path.join(design_dir, "chimera.oxdna")
    if not (os.path.exists(top) and os.path.exists(conf)):
        raise FileNotFoundError("no oxDNA design in %s" % design_dir)
    shutil.copy(top, os.path.join(out_dir, "design.top"))
    shutil.copy(conf, os.path.join(out_dir, "design.oxdna"))
    json.dump({"format": "oxDNA", "topology": "design.top", "configuration": "design.oxdna",
               "note": "load in oxView (https://sulcgroup.github.io/oxdna-viewer/) or oxDNA"},
              open(os.path.join(out_dir, "oxdna_manifest.json"), "w"), indent=1)
    return os.path.join(out_dir, "design.oxdna")

def export_pdb(design_dir, out_dir):
    """Atomistic PDB via tacoxDNA oxDNA_PDB.py — the interoperable structural export."""
    os.makedirs(out_dir, exist_ok=True)
    top = os.path.join(design_dir, "chimera.top"); conf = os.path.join(design_dir, "chimera.oxdna")
    script = os.path.join(TACO, "oxDNA_PDB.py")
    if not os.path.exists(script):
        raise FileNotFoundError("tacoxDNA oxDNA_PDB.py not found at %s" % script)
    r = subprocess.run([CONDA, script, top, conf, "35"], cwd=out_dir, capture_output=True, text=True, timeout=600)
    pdb = None
    for f in os.listdir(out_dir):
        if f.endswith(".pdb"):
            pdb = os.path.join(out_dir, f); break
    if not pdb:
        raise RuntimeError("PDB export failed: " + (r.stderr or r.stdout or "")[-300:])
    return pdb

def export_cadnano(design_dir, out_dir):
    raise NotImplementedError(
        "cadnano export is only meaningful for lattice-native designs. The DNAxiS/wireframe "
        "emitters here produce 3D curved/faceted geometry with no square/honeycomb-lattice "
        "representation. Use export_oxdna or export_pdb; see module docstring.")

EXPORTERS = {"oxdna": export_oxdna, "pdb": export_pdb, "cadnano": export_cadnano}

def export(design_dir, out_dir, formats=("oxdna",)):
    out = {}
    for fmt in formats:
        fn = EXPORTERS.get(fmt)
        if fn is None:
            out[fmt] = "unknown format"; continue
        try:
            out[fmt] = fn(design_dir, out_dir)
        except Exception as e:
            out[fmt] = "ERROR: %s" % e
    return out
