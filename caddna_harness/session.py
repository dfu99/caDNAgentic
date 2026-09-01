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
    """A multi-design workspace with undo/redo.

    Holds any number of named designs at once (`designs`), one of them ACTIVE. You can import/create
    several, `switch` between them, edit the active one, and `graft` pieces from one into another. Undo
    is a single command log across the whole workspace: every state change (add a design, mutate the
    active one, graft, close a slot) records (slot, before, after) so undo/redo revert exactly that step.

    Backward compatible: `current` is the active design, and a single import_/new leaves exactly that
    design active with the same `apply/analyze/verify/export/undo` behaviour as before."""

    def __init__(self, work_dir=None):
        self.designs = {}          # name -> Design (the workspace slots; insertion-ordered)
        self.active = None         # name of the active slot
        self._undo = []            # command log: (slot_name, before_Design_or_None, after_Design_or_None)
        self._redo = []
        self.work_dir = work_dir or os.path.join(os.path.expanduser("~"), ".cadnagentic", "session")
        os.makedirs(self.work_dir, exist_ok=True)

    # -- current-design compatibility shim --------------------------------
    @property
    def current(self):
        return self.designs.get(self.active)

    # -- workspace management ---------------------------------------------
    def _unique(self, base):
        base = (str(base) if base else "design").strip() or "design"
        name, i = base, 2
        while name in self.designs:
            name = "%s_%d" % (base, i); i += 1
        return name

    def _add(self, design, name):
        """Add `design` as a NEW workspace slot and make it active (undo-able)."""
        slot = self._unique(name)
        self.designs[slot] = design
        self._record(slot, None, design)
        self.active = slot
        return design

    def list_designs(self):
        out = []
        for n in self.designs:
            d = self.designs[n].describe()
            d["name"] = n; d["active"] = (n == self.active)   # slot name wins over the Design's own name
            out.append(d)
        return out

    def switch(self, name):
        """Make workspace slot `name` the active design."""
        if name not in self.designs:
            raise KeyError("no design named %r (have: %s)" % (name, ", ".join(self.designs) or "none"))
        self.active = name
        return self.current

    def rename(self, name, new):
        if name not in self.designs:
            raise KeyError(name)
        if new in self.designs:
            raise ValueError("name %r already in use" % new)
        # dict preserves order except for the moved key; rebuild to keep position stable
        self.designs = {new if k == name else k: v for k, v in self.designs.items()}
        if self.active == name:
            self.active = new
        # the command log references slots BY NAME, so rewrite the old name everywhere or undo/redo of
        # steps recorded before the rename would target a slot that no longer exists.
        self._undo = [(new if s == name else s, b, a) for (s, b, a) in self._undo]
        self._redo = [(new if s == name else s, b, a) for (s, b, a) in self._redo]
        return new                                        # a label change, not itself undo-able content

    def close(self, name):
        """Remove a slot from the workspace (undo-able)."""
        if name not in self.designs:
            raise KeyError(name)
        d = self.designs.pop(name)
        self._record(name, d, None)
        if self.active == name:
            self.active = next(iter(self.designs), None)
        return self.active

    # -- create / import (entry edges — each ADDS a slot) -----------------
    def new(self, prompt, backend="native", name=None):
        """Generate a design from a prompt via the router; add it to the workspace and make it active."""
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
        return self._add(d, name or prompt[:40])

    def import_(self, path, name=None):
        """Import cadnano JSON or scadnano .sc (-> LATTICE, editable) or an oxDNA design dir/.top
        (-> MOLECULAR, 3D). Adds a new workspace slot and makes it active."""
        if path.endswith((".sc", ".scadnano")):
            import json
            from . import cadnano_scadnano as csc
            with open(path) as f:
                lat = csc.scadnano_to_cadnano(json.load(f), name=os.path.basename(path))
            d = Design(lattice=lat, name=os.path.basename(path),
                       provenance={"op": "import", "format": "scadnano", "path": path})
        elif path.endswith(".json"):
            from . import cadnano_ops as ops
            d = Design(lattice=ops.load(path), name=os.path.basename(path),
                       provenance={"op": "import", "format": "cadnano", "path": path})
        else:
            base = os.path.dirname(path) if os.path.isfile(path) else path
            d = Design(oxdna_dir=base, name=os.path.basename(path),
                       provenance={"op": "import", "format": "oxdna", "path": path,
                                   "note": "oxDNA import is MOLECULAR — 3D edits/analysis yes, "
                                           "lattice ops no (no routing)"})
        return self._add(d, name or os.path.basename(path))

    # -- edit (mutate the active design) ----------------------------------
    def ops(self):
        """Ops valid for the current design's representation (plus `graft` when a source is available)."""
        if self.current is None:
            return []
        rep = self.current.representation()
        specs = [op.spec() for op in REGISTRY.values() if rep in op.applies_to]
        if rep == LATTICE and any(n != self.active and self.designs[n].representation() == LATTICE
                                  for n in self.designs):
            specs.append({"name": "graft", "applies_to": [LATTICE], "mutating": True,
                          "params": {"source": "design-name", "helices": "list[int]?",
                                     "bridge": "bool=False"},
                          "help": "copy another workspace design's helices into the active one"})
        return specs

    def apply(self, op_name, **kw):
        """Snapshot the active design, run op_name(**kw), make the result the active slot. Undo-able."""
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

    def graft(self, source, helices=None, bridge=False, name=None):
        """Move pieces BETWEEN designs: copy `source`'s helices into the ACTIVE design as new, renumbered,
        grid-shifted vstrands (a genuine two-design edit). `helices` selects a subset (default all);
        `bridge=True` also adds a scaffold crossover joining the two so they fold as one object. The
        result replaces the active slot (undo-able). Both designs must be LATTICE (cadnano)."""
        if self.current is None:
            raise RuntimeError("no current design")
        if self.current.representation() != LATTICE:
            raise ValueError("graft needs a LATTICE (cadnano) active design")
        src = self.designs.get(source)
        if src is None:
            raise KeyError("no design named %r (have: %s)" % (source, ", ".join(self.designs)))
        if src.representation() != LATTICE:
            raise ValueError("source %r is MOLECULAR (oxDNA) — graft needs a cadnano lattice" % source)
        from . import cadnano_compose as compose
        merged = compose.graft(self.current.copy_lattice(), src.lattice,
                               helices=helices, bridge=bridge)
        d = Design(lattice=merged, name=name or self.current.name,
                   provenance={"op": "graft", "source": source, "helices": helices, "bridge": bridge,
                               "parent": self.current.id})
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
        if fmt == "scadnano":
            if d.representation() != LATTICE:
                raise ValueError("cannot export a MOLECULAR design to scadnano (no lattice)")
            import json
            from . import cadnano_scadnano as csc
            with open(out_path, "w") as f:
                json.dump(csc.cadnano_to_scadnano(d.lattice), f, indent=2)
            return out_path
        if fmt in ("oxdna", "pdb"):
            st_dir = os.path.dirname(out_path) or "."
            os.makedirs(st_dir, exist_ok=True)
            d.structure(work_dir=st_dir)                 # ensures oxdna exists
            from .exporters import export as _export
            return _export(d.oxdna_dir, st_dir, formats=[fmt])
        raise ValueError("unknown export format: %s (cadnano|scadnano|oxdna|pdb)" % fmt)

    # -- undo / redo (single command log across the workspace) ------------
    def _record(self, slot, before, after):
        self._undo.append((slot, before, after))
        self._redo.clear()

    def _set(self, design):
        """Replace the ACTIVE slot's design (undo-able). If nothing is active yet, add it as a slot."""
        if self.active is None:
            self._add(design, design.name)
            return
        before = self.designs[self.active]
        self.designs[self.active] = design
        self._record(self.active, before, design)

    def _restore(self, slot, design):
        if design is None:
            self.designs.pop(slot, None)
            if self.active == slot:
                self.active = next(iter(self.designs), None)
        else:
            self.designs[slot] = design
            self.active = slot

    def undo(self):
        if not self._undo:
            return None
        slot, before, after = self._undo.pop()
        self._redo.append((slot, before, after))
        self._restore(slot, before)                       # revert to the pre-step state
        return self.current

    def redo(self):
        if not self._redo:
            return None
        slot, before, after = self._redo.pop()
        self._undo.append((slot, before, after))
        self._restore(slot, after)
        return self.current

    def state(self):
        return {"active": self.active,
                "current": self.current.describe() if self.current else None,
                "designs": self.list_designs(),
                "history_depth": len(self._undo), "can_undo": bool(self._undo),
                "can_redo": bool(self._redo),
                "available_ops": [o["name"] for o in self.ops()]}
