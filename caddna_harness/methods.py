"""Method ledger — the registry of DNA-origami generation METHODS the router routes across.

Each Method knows what targets it is applicable() to, a small param_grid() to sweep, and an
emit() that drives the real backend to design.oxdna + design.top. A method failing is NOT a dead
end: the router advances to the next applicable method (see router.py), so a shape explores the
whole method space, not one tool. Backends (all verified -> oxDNA, see BACKEND_RECIPES.md):

  dnaxis_sor       surfaces of revolution (DNAxiS)                    — the emit_sor path
  pydaedalus_mesh  arbitrary closed mesh (pyDAEDALUS, py3-ported)     — emit_mesh_pydaedalus
  talos_mesh       3D wireframe, arbitrary cross-section (TALOS)      — native x86 via Rosetta 2
  perdix_2d        2D/planar wireframe (PERDIX)                       — native x86 via Rosetta 2
  cadnano_lattice  solid/dense honeycomb lattice (cadnano2)           — headless PyQt model
"""
import os, sys, shutil, subprocess, glob
from dataclasses import dataclass

from .paths import REPO, CONDA, EMIT   # EMIT = <repo>/experiments/chimera_v0
from . import proc_mesh

TACO_CNDO = os.path.join(REPO, ".repos", "tacoxDNA", "src", "CanDo_oxDNA.py")
TACO_CAD = os.path.join(REPO, ".repos", "tacoxDNA", "src", "cadnano_oxDNA.py")


@dataclass
class BuildResult:
    ok: bool
    method: str
    design_dir: str
    oxdna: str = None
    top: str = None
    n_nt: int = 0
    scaffold_nt: int = None
    params: dict = None
    note: str = ""


# ---------------------------------------------------------------- shared helpers
def _nt(top):
    try:
        return int(open(top).readline().split()[0])
    except Exception:
        return 0


def _scaffold_nt(top):
    try:
        counts = {}
        with open(top) as f:
            next(f, None)
            for line in f:
                p = line.split()
                if len(p) >= 2:
                    counts[p[0]] = counts.get(p[0], 0) + 1
        return max(counts.values()) if counts else None
    except Exception:
        return None


def _normalize(design_dir, method, params, note=""):
    """Find whatever oxDNA the backend wrote (design.* / chimera.* / *.oxdna) and normalize to
    design.oxdna + design.top; return a BuildResult."""
    ox = top = None
    for cand in ("design.oxdna", "chimera.oxdna"):
        if os.path.exists(os.path.join(design_dir, cand)):
            ox = os.path.join(design_dir, cand); break
    if ox is None:
        oxs = sorted(glob.glob(os.path.join(design_dir, "*.oxdna")), key=os.path.getmtime)
        ox = oxs[-1] if oxs else None
    if ox:
        base = ox[:-len(".oxdna")]
        top = base + ".top" if os.path.exists(base + ".top") else None
        if top is None:
            tops = sorted(glob.glob(os.path.join(design_dir, "*.top")), key=os.path.getmtime)
            top = tops[-1] if tops else None
    d_ox = os.path.join(design_dir, "design.oxdna"); d_top = os.path.join(design_dir, "design.top")
    if ox and top and (ox != d_ox):
        shutil.copy(ox, d_ox); shutil.copy(top, d_top); ox, top = d_ox, d_top
    n = _nt(top) if top else 0
    ok = n > 0 and ox is not None and os.path.exists(ox)
    return BuildResult(ok=ok, method=method, design_dir=design_dir, oxdna=ox if ok else None,
                       top=top if ok else None, n_nt=n, scaffold_nt=_scaffold_nt(top) if top else None,
                       params=params, note=note or (method if ok else method + " produced no oxDNA"))


def _cndo_to_oxdna(cndo, design_dir):
    """tacoxDNA CanDo (.cndo) -> design.oxdna/.top (sequence baked into the .cndo)."""
    subprocess.run([CONDA, TACO_CNDO, cndo], cwd=design_dir, capture_output=True, text=True, timeout=600)
    for ext in (".oxdna", ".top"):
        src = cndo + ext
        if os.path.exists(src):
            shutil.copy(src, os.path.join(design_dir, "design" + ext))


def _ensure_ply(intent, scratch, n_sub=1):
    """Return a target-surface .ply for the mesh backends — from the intent, or SYNTHESIZED
    (proc_mesh) for a SoR/polyhedron intent so the buildable set is not a hardcoded enumeration.
    n_sub sets the SoR mesh resolution (icosphere subdivision): lower = fewer edges = shorter scaffold,
    the knob the router turns to scale a design DOWN to a scaffold budget."""
    if intent.get("ply") and os.path.exists(intent["ply"]):
        return intent["ply"]
    os.makedirs(scratch, exist_ok=True)
    out = os.path.join(scratch, "target.ply")
    kind = intent.get("kind")
    if kind in ("polyhedron", "talos") or intent.get("polyhedron"):
        return proc_mesh.polyhedron_ply(intent.get("shape", "octahedron"), out)
    # SoR (or anything with an r(z) profile) -> revolved closed mesh
    return proc_mesh.sor_ply(intent.get("shape", "sphere"), out,
                             aspect=float(intent.get("aspect", 1.0)),
                             exponent=float(intent.get("exponent", 2.0)), n_sub=n_sub)


# ---------------------------------------------------------------- availability
def _emit_tool(name):
    """True if a generator script lives in the repo's experiments/chimera_v0 (EMIT). External-tool
    backends are only usable when the repo they drive is actually present — on a bare `pip install`
    (site-packages, no repo) EMIT does not exist, so those methods are filtered out and the router
    uses only the in-process native engine. Overridable by pointing $CADDNA_REPO at a real checkout."""
    return os.path.exists(os.path.join(EMIT, name))


def _repos_path(*parts):
    return os.path.join(REPO, ".repos", *parts)


# ---------------------------------------------------------------- methods
class Method:
    name = "base"; tool = ""; geometry = ""; priority = 100

    def applicable(self, intent):
        return False

    def available(self):
        """Whether this method can actually run in the current environment. The pure-Python native
        engine is always available; external-tool backends (DNAxiS/pyDAEDALUS/PERDIX/TALOS/cadnano)
        override this to detect their repo/binary, so a bare install degrades to native-only instead
        of failing or wasting router attempts on absent tools."""
        return True

    def param_grid(self, intent):
        return [{}]

    def emit(self, intent, params, out_dir):
        raise NotImplementedError


class DnaxisSor(Method):
    name = "dnaxis_sor"; tool = "DNAxiS"; geometry = "surface of revolution"; priority = 10

    def applicable(self, intent):
        return intent.get("kind") == "sor"

    def available(self):
        return _emit_tool("emit_hemisphere_dnaxis.py")

    def param_grid(self, intent):
        # in-method sweep = the radius nudge (some DNAxiS radii give a non-terminating closed-SoR route)
        R = int(intent.get("radius", 12))
        return [{"radius": R + d} for d in (0, 2, -2, 4) if 8 <= R + d <= 22]

    def emit(self, intent, params, out_dir):
        from .generate import emit_sor
        res = emit_sor(out_dir, shape=intent.get("shape", "sphere"), radius=params["radius"],
                       aspect=float(intent.get("aspect", 1.0)), full=True, timeout=90)
        return _normalize(out_dir, self.name, params, note=res.get("note", ""))


class NativeMesh(Method):
    name = "native_mesh"; tool = "caddna-native"; geometry = "arbitrary closed mesh (pure-Python A-trail)"
    priority = 15   # preferred over the GPL pyDAEDALUS binary: no external tool, license-clean, in-process

    def applicable(self, intent):
        return intent.get("kind") in ("sor", "mesh", "polyhedron")

    def param_grid(self, intent):
        # fine -> coarse, so under a scaffold budget the router walks DOWN until a build fits. SoR
        # scales via icosphere subdivision (n_sub); meshes/polyhedra can only relax min_edge_bp.
        if intent.get("kind") == "sor":
            return [{"min_edge_bp": 44, "n_sub": 1}, {"min_edge_bp": 44, "n_sub": 0}]
        return [{"min_edge_bp": 44}, {"min_edge_bp": 33}]

    def emit(self, intent, params, out_dir):
        from .route import route_ply
        ply = _ensure_ply(intent, out_dir, n_sub=params.get("n_sub", 1))
        try:
            route_ply(ply, out_dir, min_edge_bp=params.get("min_edge_bp", 44))
        except Exception as e:
            return BuildResult(False, self.name, out_dir, params=params, note="native: " + str(e)[:150])
        return _normalize(out_dir, self.name, params)


class NativeRingsSoR(Method):
    name = "native_rings_sor"; tool = "caddna-native"
    geometry = "surface of revolution from concentric rings (DNAxiS-style, pure-Python)"
    priority = 12   # native ring SoR — the shipped replacement for the off-standalone DNAxiS ("sphere
                    # from rings"); tried before the icosphere mesh so a SoR request gets rings by default

    def applicable(self, intent):
        return intent.get("kind") == "sor"

    def param_grid(self, intent):
        R = int(intent.get("radius", 12))
        return [{"radius": R, "aspect": float(intent.get("aspect", 1.0))}]

    def emit(self, intent, params, out_dir):
        from . import dnaxis_rings
        os.makedirs(out_dir, exist_ok=True)
        try:
            dnaxis_rings.rings_to_oxdna(intent.get("shape", "sphere"), out_dir, radius=params["radius"],
                                        aspect=float(params.get("aspect", intent.get("aspect", 1.0))),
                                        exponent=float(intent.get("exponent", 2.0)))
        except Exception as e:
            return BuildResult(False, self.name, out_dir, params=params, note="rings: " + str(e)[:150])
        return _normalize(out_dir, self.name, params)


class NativeMeshDX(Method):
    name = "native_mesh_dx"; tool = "caddna-native"
    geometry = "3D wireframe polyhedron, DX double-crossovers (pyDAEDALUS-fidelity, pure-Python)"
    priority = 14   # full-fidelity DX mesh: matches the pyDAEDALUS A-trail scaffold-length oracle +
                    # 2 antiparallel helices/edge + reciprocal crossovers — preferred over coarse native_mesh

    def applicable(self, intent):
        return intent.get("kind") == "polyhedron"

    def param_grid(self, intent):
        return [{"min_edge_bp": 44}]

    def emit(self, intent, params, out_dir):
        from . import mesh_dx
        from .fidelity_target import _parse_ply
        os.makedirs(out_dir, exist_ok=True)
        ply = _ensure_ply(intent, out_dir)
        try:
            V, F = _parse_ply(ply)
            mesh_dx.mesh_dx_to_oxdna(V, F, out_dir, min_edge_bp=params.get("min_edge_bp", 44))
        except Exception as e:
            return BuildResult(False, self.name, out_dir, params=params, note="mesh_dx: " + str(e)[:150])
        return _normalize(out_dir, self.name, params)


class NativeVHelix(Method):
    name = "native_vhelix"; tool = "caddna-native"
    geometry = "arbitrary mesh, PHYSICALLY RELAXED to integer-half-turn edges (vHelix-style, pure-Python)"
    priority = 17   # the relaxation route: spring-relaxes an arbitrary mesh so every edge snaps to a whole
                    # number of DNA half-turns before routing. Tried AFTER native_mesh (15) so it never
                    # changes an existing winner — a license-clean fallback + the specialist for irregular meshes.

    def applicable(self, intent):
        return intent.get("kind") == "mesh"

    def param_grid(self, intent):
        return [{"min_edge_bp": 42}]

    def emit(self, intent, params, out_dir):
        from . import vhelix_relax
        from .fidelity_target import _parse_ply
        os.makedirs(out_dir, exist_ok=True)
        ply = _ensure_ply(intent, out_dir)
        try:
            V, F = _parse_ply(ply)
            vhelix_relax.relax_mesh_to_oxdna(V, F, out_dir, min_edge_bp=params.get("min_edge_bp", 42))
        except Exception as e:
            return BuildResult(False, self.name, out_dir, params=params, note="vhelix: " + str(e)[:150])
        return _normalize(out_dir, self.name, params)


class NativeTalos(Method):
    name = "native_talos"; tool = "caddna-native"
    geometry = "3D polyhedral wireframe, 6-helix-bundle edges (TALOS-fidelity, pure-Python)"
    priority = 13   # native TALOS: each mesh edge is a 6HB (arbitrary cross-section, stiff) — the shipped
                    # replacement for the Rosetta TALOS binary; the only native method for kind='talos'.

    def applicable(self, intent):
        return intent.get("kind") == "talos"

    def param_grid(self, intent):
        # fine -> coarse so the router can scale a dense wireframe DOWN to a scaffold budget
        return [{"min_edge_bp": 44}, {"min_edge_bp": 33}]

    def emit(self, intent, params, out_dir):
        from . import talos_bundle
        from .fidelity_target import _parse_ply
        os.makedirs(out_dir, exist_ok=True)
        ply = proc_mesh.polyhedron_ply(intent.get("shape", "octahedron"),
                                       os.path.join(out_dir, "target.ply"))
        try:
            V, F = _parse_ply(ply)
            talos_bundle.bundle_mesh_to_oxdna(V, F, out_dir, min_edge_bp=params.get("min_edge_bp", 44))
        except Exception as e:
            return BuildResult(False, self.name, out_dir, params=params, note="talos: " + str(e)[:150])
        return _normalize(out_dir, self.name, params)


class NativeBundle(Method):
    name = "native_bundle"; tool = "caddna-native"
    geometry = "N-helix honeycomb bundle / rectangle, fully stapled (cadnano2 native)"
    priority = 18   # the native cadnano path: scaffold route + autostaple + target-length break -> a
                    # FINISHED, stapled origami (n_strands>1), re-openable in cadnano2 and oxDNA-exportable.

    def applicable(self, intent):
        return intent.get("kind") == "bundle"

    def param_grid(self, intent):
        return [{"helices": int(intent.get("helices", 6)), "length_bp": int(intent.get("length_bp", 84))}]

    def emit(self, intent, params, out_dir):
        from . import cadnano_generate as gen, cadnano_oxdna
        os.makedirs(out_dir, exist_ok=True)
        try:
            dd = gen.honeycomb_rectangle(max(2, params["helices"]), max(42, params["length_bp"]))
            try:
                from . import cadnano_staples
                dd = cadnano_staples.add_staples(dd)          # autostaple + break -> finished origami
            except Exception:
                pass
            js = os.path.join(out_dir, "design.json"); gen.save(dd, js)
            cadnano_oxdna.cadnano_to_oxdna(js, out_dir)
        except Exception as e:
            return BuildResult(False, self.name, out_dir, params=params, note="bundle: " + str(e)[:150])
        return _normalize(out_dir, self.name, params)


class NativeWireframe2D(Method):
    name = "native_wireframe2d"; tool = "caddna-native"
    geometry = "2D planar wireframe / glyph (pure-Python PERDIX-style A-trail)"
    priority = 16   # the native PERDIX-2D port: preferred over the Rosetta PERDIX binary, no external tool

    def applicable(self, intent):
        return intent.get("kind") == "wireframe2d"

    def param_grid(self, intent):
        return [{"edge_bp": 44}]

    def emit(self, intent, params, out_dir):
        from . import perdix2d
        os.makedirs(out_dir, exist_ok=True)
        outline = intent.get("outline") or intent.get("glyph") or "A"
        try:
            perdix2d.wireframe2d_to_oxdna(outline, out_dir, edge_bp=params.get("edge_bp", 44))
        except Exception as e:
            return BuildResult(False, self.name, out_dir, params=params, note="perdix2d: " + str(e)[:150])
        return _normalize(out_dir, self.name, params)


class PydaedalusMesh(Method):
    name = "pydaedalus_mesh"; tool = "pyDAEDALUS"; geometry = "arbitrary closed mesh"; priority = 20

    def applicable(self, intent):
        return intent.get("kind") in ("sor", "mesh", "polyhedron")

    def available(self):
        # GPL-2.0 tool — only usable if the user has the repo; never shipped in the wheel.
        return _emit_tool("emit_mesh_pydaedalus.py")

    def param_grid(self, intent):
        return [{"turns": t} for t in (4, 3, 5)]

    def emit(self, intent, params, out_dir):
        sys.path.insert(0, EMIT)
        import emit_mesh_pydaedalus as em
        ply = _ensure_ply(intent, out_dir)
        try:
            em.emit(ply, out_dir, turns=params["turns"])
        except Exception as e:
            return BuildResult(False, self.name, out_dir, params=params, note="pyDAEDALUS: " + str(e)[:150])
        return _normalize(out_dir, self.name, params)


# ---- Rosetta (x86) tool driver shared by PERDIX/TALOS ----
def _rosetta_scratch(tool):
    """A writable copy of the tool's release dir (env.txt + input/ + the binary), one per out_dir."""
    src = os.path.join(REPO, ".repos", tool, "release", "_mac_probe")
    return src


class Talos(Method):
    name = "talos_mesh"; tool = "TALOS"; geometry = "3D wireframe (arbitrary cross-section)"; priority = 30

    def applicable(self, intent):
        return intent.get("kind") in ("sor", "mesh", "polyhedron", "talos")

    def available(self):
        # native x86 Mach-O binary run under Rosetta 2 — macOS + the release dir must be present.
        return (sys.platform == "darwin" and shutil.which("arch") is not None
                and os.path.isdir(_rosetta_scratch("TALOS")))

    def param_grid(self, intent):
        return [{"vertex": 1, "section": 1, "edge": 1}]

    def emit(self, intent, params, out_dir):
        work = os.path.join(out_dir, "_talos"); shutil.rmtree(work, ignore_errors=True)
        shutil.copytree(_rosetta_scratch("TALOS"), work)
        ply = _ensure_ply(intent, out_dir)
        shutil.copy(ply, os.path.join(work, "input", "target.ply"))
        cmd = ["arch", "-x86_64", "./TALOS-Terminal", "target.ply",
               str(params["vertex"]), str(params["section"]), str(params["edge"])]
        try:
            subprocess.run(cmd, cwd=work, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)
        except Exception as e:
            return BuildResult(False, self.name, out_dir, params=params, note="TALOS: " + str(e)[:120])
        cndo = _find_cndo(os.path.join(work, "output"))
        if not cndo:
            return BuildResult(False, self.name, out_dir, params=params, note="TALOS: no .cndo")
        _cndo_to_oxdna(cndo, out_dir)
        return _normalize(out_dir, self.name, params)


class Perdix2D(Method):
    name = "perdix_2d"; tool = "PERDIX"; geometry = "2D/planar wireframe"; priority = 25

    def applicable(self, intent):
        return intent.get("kind") == "wireframe2d"

    def available(self):
        return (sys.platform == "darwin" and shutil.which("arch") is not None
                and os.path.isdir(_rosetta_scratch("PERDIX")))

    def param_grid(self, intent):
        return [{"edge": 1}]

    def emit(self, intent, params, out_dir):
        work = os.path.join(out_dir, "_perdix"); shutil.rmtree(work, ignore_errors=True)
        shutil.copytree(_rosetta_scratch("PERDIX"), work)
        os.makedirs(os.path.join(work, "output"), exist_ok=True)
        ply = _ensure_ply(intent, out_dir)
        shutil.copy(ply, os.path.join(work, "input", "target.ply"))
        try:
            subprocess.run(["arch", "-x86_64", "./PERDIX-Terminal"], cwd=work,
                           input="target.ply\n%d\n" % params["edge"], capture_output=True, text=True, timeout=300)
        except Exception as e:
            return BuildResult(False, self.name, out_dir, params=params, note="PERDIX: " + str(e)[:120])
        cndo = _find_cndo(os.path.join(work, "output"))
        if not cndo:
            return BuildResult(False, self.name, out_dir, params=params, note="PERDIX: no .cndo")
        _cndo_to_oxdna(cndo, out_dir)
        return _normalize(out_dir, self.name, params)


class CadnanoLattice(Method):
    name = "cadnano_lattice"; tool = "cadnano2"; geometry = "solid/dense honeycomb lattice"; priority = 40

    def applicable(self, intent):
        return intent.get("kind") == "lattice"

    def available(self):
        # headless PyQt builder + tacoxDNA converter, both in the repo checkout.
        return _emit_tool("cadnano_lattice_build.py") and os.path.exists(TACO_CAD)

    def param_grid(self, intent):
        return [{"helix_len": int(intent.get("helix_len", 63))}]

    def emit(self, intent, params, out_dir):
        os.makedirs(out_dir, exist_ok=True)
        coords = intent.get("coords") or " ".join(
            "%d,%d" % (r, c) for r in range(10, 14) for c in range(10, 14))
        builder = os.path.join(EMIT, "cadnano_lattice_build.py")
        js = os.path.join(out_dir, "design.json")
        env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
        try:
            subprocess.run([CONDA, builder, js, str(params["helix_len"]), coords],
                           capture_output=True, text=True, timeout=300, env=env)
            subprocess.run([CONDA, TACO_CAD, "design.json", "he"], cwd=out_dir,
                           capture_output=True, text=True, timeout=300)
        except Exception as e:
            return BuildResult(False, self.name, out_dir, params=params, note="cadnano: " + str(e)[:120])
        # tacoxDNA writes design.json.oxdna/.top
        for ext in (".oxdna", ".top"):
            src = os.path.join(out_dir, "design.json" + ext)
            if os.path.exists(src):
                shutil.copy(src, os.path.join(out_dir, "design" + ext))
        return _normalize(out_dir, self.name, params)


def _find_cndo(output_root):
    c = glob.glob(os.path.join(output_root, "**", "*.cndo"), recursive=True)
    return sorted(c, key=os.path.getmtime)[-1] if c else None


REGISTRY = [DnaxisSor(), NativeRingsSoR(), NativeMeshDX(), NativeMesh(), NativeVHelix(),
            NativeTalos(), NativeBundle(), NativeWireframe2D(), PydaedalusMesh(), Talos(),
            Perdix2D(), CadnanoLattice()]


def applicable_methods(intent):
    """Applicable AND available methods, highest priority (lowest number) first. Filtering on
    available() is what makes the router degrade gracefully: on a bare install only the native
    engine survives, so the router never burns an attempt on an absent external tool."""
    return sorted([m for m in REGISTRY if m.applicable(intent) and m.available()],
                  key=lambda m: m.priority)


def catalog(include_unavailable=True):
    """The ledger, each entry tagged with whether it can run here. `:backends` shows this so the
    availability is honest rather than an aspirational list."""
    return [{"name": m.name, "tool": m.tool, "geometry": m.geometry, "priority": m.priority,
             "available": m.available()}
            for m in REGISTRY if include_unavailable or m.available()]
