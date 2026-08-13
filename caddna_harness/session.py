"""Design / Session / Registry — the stateful editing layer.

The design workflow (create/import -> edit -> export/simulate) is a state machine. This provides the
substrate the LLM planner (planner.py) drives:

  * Design   — a tagged container: a cadnano LATTICE (the editable master, if the design maps to a
               lattice) and/or an oxDNA MOLECULAR form, plus a lazily-parsed 3D Structure (structure.py)
               and provenance. representation() is LATTICE or MOLECULAR.
  * Registry — the OPS (the graph's edges). Each op declares which representation it applies to and
               whether it mutates; the op functions are the ones already in the package.
  * Session  — holds the CURRENT design + history. apply() snapshots then runs an op (undo/redo free);
               import_/export are edges too; ops() returns only the ops valid for the current design.

Nothing here re-implements DNA logic — it wires up cadnano_cavity / cadnano_ops / cadnano_staples /
cadnano_verify / cadnano_oxdna / structure. Pure Python.
"""
import copy
import os

LATTICE = "lattice"
MOLECULAR = "molecular"


class Design:
    _counter = 0

    def __init__(self, lattice=None, oxdna_dir=None, name=None, provenance=None):
        Design._counter += 1
        self.id = "d%d" % Design._counter
        self.name = name or self.id
        self.lattice = lattice                 # cadnano dict (editable master) or None
        self.oxdna_dir = oxdna_dir             # dir with a .top + .oxdna, or None
        self.provenance = provenance or {}
        self._structure = None
        self._metrics = {}

    def representation(self):
        return LATTICE if self.lattice is not None else MOLECULAR

    def copy_lattice(self):
        return copy.deepcopy(self.lattice) if self.lattice is not None else None

    def structure(self, work_dir=None):
        """The 3D Structure — parsed from the oxDNA form, converting the lattice to oxDNA first if needed.
        Cached; call invalidate() after an edit."""
        if self._structure is not None:
            return self._structure
        from . import structure as _st
        d = self.oxdna_dir
        if d is None and self.lattice is not None:
            from . import cadnano_oxdna as _cox
            d = work_dir or os.path.join("/tmp", "sess_%s" % self.id)
            os.makedirs(d, exist_ok=True)
            _cox.cadnano_to_oxdna(self.lattice, d)
            self.oxdna_dir = d
        top = _find(d, ".top"); conf = _find(d, ".oxdna") or _find(d, ".conf")
        if not (top and conf):
            return None
        self._structure = _st.Structure.from_oxdna(top, conf)
        return self._structure

    def invalidate(self):
        self._structure = None
        self._metrics = {}
        # a lattice edit makes any previously-derived oxDNA stale
        if self.lattice is not None:
            self.oxdna_dir = None

    def describe(self):
        out = {"id": self.id, "name": self.name, "representation": self.representation(),
               "provenance": self.provenance}
        if self.lattice is not None:
            from . import cadnano_ops as _ops
            d = _ops.describe(self.lattice)
            out.update(n_helices=d["n_helices"], length=d["length"], scaffold_bp=d["scaffold_bp"],
                       staple_bp=d["staple_bp"], cadnano_valid=d["cadnano_valid"])
        return out


def _find(d, ext):
    if not d or not os.path.isdir(d):
        return None
    import glob
    for base in ("design", "cadnano"):
        p = os.path.join(d, base + ext)
        if os.path.exists(p):
            return p
    g = glob.glob(os.path.join(d, "*" + ext))
    return g[0] if g else None


# --------------------------------------------------------------------- op registry (the edges)
class Op:
    def __init__(self, name, applies_to, mutating, fn, params, help):
        self.name = name; self.applies_to = set(applies_to); self.mutating = mutating
        self.fn = fn; self.params = params; self.help = help

    def spec(self):
        return {"name": self.name, "applies_to": sorted(self.applies_to), "mutating": self.mutating,
                "params": self.params, "help": self.help}


def _op_move_cavity(design, target_center_col):
    from . import cadnano_cavity as cav
    return cav.move_cavity(design.copy_lattice(), int(target_center_col))


def _op_resize_cavity(design, target_width_nm):
    from . import cadnano_cavity as cav
    return cav.resize_cavity(design.copy_lattice(), target_width_nm=float(target_width_nm))


def _op_resize_helix(design, new_length):
    from . import cadnano_ops as ops
    return ops.resize(design.copy_lattice(), int(new_length))


def _op_add_staples(design, target_bp=42, min_leg=3):
    from . import cadnano_staples as cs
    return cs.add_staples(design.copy_lattice(), target_bp=int(target_bp), min_leg=int(min_leg))


def _op_full_crossover(design, a_num, b_num, idx):
    from . import cadnano_ops as ops
    lat = design.copy_lattice()
    return ops.full_crossover(lat, int(a_num), int(b_num), int(idx))


REGISTRY = {op.name: op for op in [
    Op("analyze", [LATTICE, MOLECULAR], False, None,
       {}, "3D structural report: helices, base pairs, crossovers, cavity (via Structure)"),
    Op("verify", [LATTICE], False, None, {}, "cadnano structural verification (8 failure modes)"),
    Op("move_cavity", [LATTICE], True, _op_move_cavity,
       {"target_center_col": "int"}, "translate the cavity so its centre sits at a target column"),
    Op("resize_cavity", [LATTICE], True, _op_resize_cavity,
       {"target_width_nm": "float"}, "widen/narrow the cavity to a target width in nm"),
    Op("resize_helix", [LATTICE], True, _op_resize_helix,
       {"new_length": "int"}, "extend/trim every helix to a new array length"),
    Op("add_staples", [LATTICE], True, _op_add_staples,
       {"target_bp": "int=42", "min_leg": "int=3"}, "generate staples + break to a target length"),
    Op("full_crossover", [LATTICE], True, _op_full_crossover,
       {"a_num": "int", "b_num": "int", "idx": "int"}, "add a full (double) crossover between two helices"),
]}


# --------------------------------------------------------------------- session (the state machine)
class Session:
    def __init__(self, work_dir=None):
        self.current = None
        self.history = []          # past Designs (undo)
        self.redo_stack = []
        self.work_dir = work_dir or os.path.join(os.path.expanduser("~"), ".cadnagentic", "session")
        os.makedirs(self.work_dir, exist_ok=True)

    # -- create / import (entry edges) ------------------------------------
    def new(self, prompt, backend="native"):
        """Generate a design from a prompt via the router; make it current."""
        from .generate import generate
        res = generate(prompt, backend=backend, out_dir=os.path.join(self.work_dir, "gen"))
        if not res.ok:
            raise RuntimeError("generation failed: %s" % (res.notes or "")[:120])
        lat = None
        js = _find(res.design_dir, ".json")
        if js:
            from . import cadnano_ops as ops
            lat = ops.load(js)
        d = Design(lattice=lat, oxdna_dir=res.design_dir if lat is None else None,
                   name=prompt[:40], provenance={"op": "new", "prompt": prompt, "backend": res.model})
        self._set(d)
        return d

    def import_(self, path):
        """Import cadnano JSON (-> LATTICE, editable) or an oxDNA design dir/.top (-> MOLECULAR, 3D)."""
        if path.endswith(".json"):
            from . import cadnano_ops as ops
            d = Design(lattice=ops.load(path), name=os.path.basename(path),
                       provenance={"op": "import", "format": "cadnano", "path": path})
        else:
            d = os.path.dirname(path) if os.path.isfile(path) else path
            des = Design(oxdna_dir=d, name=os.path.basename(path),
                         provenance={"op": "import", "format": "oxdna", "path": path})
            des_note = "oxDNA import is MOLECULAR — 3D edits/analysis yes, lattice ops no (no routing)"
            des.provenance["note"] = des_note
            self._set(des)
            return des
        self._set(d)
        return d

    # -- edit (self-edges) ------------------------------------------------
    def ops(self):
        """Ops valid for the current design's representation."""
        if self.current is None:
            return []
        rep = self.current.representation()
        return [op.spec() for op in REGISTRY.values() if rep in op.applies_to]

    def apply(self, op_name, **kw):
        """Snapshot the current design, run op_name(**kw), make the result current. Undo-able."""
        if self.current is None:
            raise RuntimeError("no current design")
        op = REGISTRY.get(op_name)
        if op is None:
            raise KeyError("unknown op: %s" % op_name)
        if self.current.representation() not in op.applies_to:
            raise ValueError("op %r does not apply to a %s design" % (op_name, self.current.representation()))
        if not op.mutating:
            return self.analyze() if op_name == "analyze" else self.verify()
        new_lat = op.fn(self.current, **kw)
        d = Design(lattice=new_lat, name=self.current.name,
                   provenance={"op": op_name, "params": kw, "parent": self.current.id})
        self._set(d)
        return d

    # -- read-only reports ------------------------------------------------
    def analyze(self):
        st = self.current.structure(work_dir=os.path.join(self.work_dir, self.current.id))
        return st.summary() if st is not None else {"error": "no structure"}

    def verify(self):
        if self.current.representation() != LATTICE:
            return {"error": "verify needs a lattice design"}
        from . import cadnano_verify as cv
        ok, report = cv.verify_design(self.current.lattice)
        return {"cadnano_valid": ok, "report": report}

    # -- export (exit edges) ----------------------------------------------
    def export(self, fmt, out_path):
        d = self.current
        if fmt == "cadnano":
            if d.representation() != LATTICE:
                raise ValueError("cannot export a MOLECULAR design to cadnano (no lattice/routing)")
            from . import cadnano_ops as ops
            return ops.save(d.lattice, out_path)
        if fmt in ("oxdna", "pdb"):
            st_dir = os.path.dirname(out_path) or "."
            os.makedirs(st_dir, exist_ok=True)
            d.structure(work_dir=st_dir)                 # ensures oxdna exists
            from .exporters import export as _export
            return _export(d.oxdna_dir, st_dir, formats=[fmt])
        raise ValueError("unknown export format: %s (cadnano|oxdna|pdb)" % fmt)

    # -- undo / redo ------------------------------------------------------
    def undo(self):
        if not self.history:
            return None
        self.redo_stack.append(self.current)
        self.current = self.history.pop()
        return self.current

    def redo(self):
        if not self.redo_stack:
            return None
        self.history.append(self.current)
        self.current = self.redo_stack.pop()
        return self.current

    def _set(self, design):
        if self.current is not None:
            self.history.append(self.current)
        self.redo_stack.clear()
        self.current = design

    def state(self):
        return {"current": self.current.describe() if self.current else None,
                "history_depth": len(self.history), "can_redo": bool(self.redo_stack),
                "available_ops": [o["name"] for o in self.ops()]}
