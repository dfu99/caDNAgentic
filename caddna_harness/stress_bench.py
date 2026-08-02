"""Modality stress-test benchmark — every generation MODALITY x a broad shape matrix.

Where `benchmark.py` asks "does the router build shape X?" (one winning modality per prompt), THIS asks
"what does EACH modality do with shape X — in its native domain AND out of distribution?". It force-drives
a specific construction (bypassing the router's applicability gate) so we can compare, e.g.:

    a 40 nm sphere via RING routing (DNAxiS-style)   vs
    a 40 nm sphere via 2-helix DX wireframe (pyDAEDALUS) vs 6-helix bundle (TALOS) vs relaxation (vHelix)

Coverage (native + OOD cells): sphere size sweep (20/25/30/35/40 nm), ellipsoids, capsule/cylinder/cone/
paraboloid, a waisted (dumbbell-like) SoR; the 5 Platonic + cuboctahedron by EDGE type (1-helix / 2-helix
DX / 6-helix bundle / relaxation); flat honeycomb sheets & rectangles at varying helix-bundle width
(2..24) + a cavity rectangle; 2D wireframe glyphs. Optionally appends the full 89-shape A/B corpus,
routed normally, so every A/B structure is covered too.

Output is the CANONICAL 7-column design-infographic (report_single format): Trial·notes | Prompt |
Token cost | bp (scaffold) | Schematic | DNA-origami design | Relaxed — one row per matrix cell,
grouped into sections. Also writes stress_matrix.jsonl + a text scorecard.

    cadnagentic stress                 # matrix only, canonical HTML + jsonl
    cadnagentic stress --corpus        # also run + include all 89 A/B shapes
    cadnagentic stress --no-render     # skip 3D renders (fast; table + jsonl only)
"""
import os
import json
import time
import tempfile

from . import methods as _methods
from . import fidelity_target as _fid
from . import report_single as _rep

NATIVE_TOKEN = "0 tok &middot; $0 &middot; native (no LLM)"


# ---------------------------------------------------------------- modalities (forced constructions)
def _build_wireframe(kind_module, V, F, out_dir, **kw):
    """Drive a native wireframe module (mesh_dx / vhelix_relax / talos_bundle) on (V,F) -> BuildResult."""
    kind_module(V, F, out_dir, **kw)
    return _methods._normalize(out_dir, "native", None)


def _emit_rings(spec, out_dir):
    from . import dnaxis_rings
    dnaxis_rings.rings_to_oxdna(spec["shape"], out_dir, radius=spec.get("radius", 14),
                                aspect=float(spec.get("aspect", 1.0)),
                                exponent=float(spec.get("exponent", 2.0)))
    return _methods._normalize(out_dir, "native_rings_sor", None)


def _emit_atrail(spec, out_dir):
    from .route import route_ply
    route_ply(_ply_for(spec, out_dir), out_dir, min_edge_bp=42)
    return _methods._normalize(out_dir, "native_mesh", None)


def _emit_dx(spec, out_dir):
    from . import mesh_dx
    from .fidelity_target import _parse_ply
    V, F = _parse_ply(_ply_for(spec, out_dir))
    return _build_wireframe(mesh_dx.mesh_dx_to_oxdna, V, F, out_dir, min_edge_bp=44)


def _emit_vhelix(spec, out_dir):
    from . import vhelix_relax
    from .fidelity_target import _parse_ply
    V, F = _parse_ply(_ply_for(spec, out_dir))
    return _build_wireframe(vhelix_relax.relax_mesh_to_oxdna, V, F, out_dir, min_edge_bp=42)


def _emit_bundle(spec, out_dir):
    from . import talos_bundle
    from .fidelity_target import _parse_ply
    V, F = _parse_ply(_ply_for(spec, out_dir))
    return _build_wireframe(talos_bundle.bundle_mesh_to_oxdna, V, F, out_dir, min_edge_bp=44)


def _emit_glyph(spec, out_dir):
    from . import perdix2d
    perdix2d.wireframe2d_to_oxdna(spec.get("glyph", "A"), out_dir, edge_bp=spec.get("edge_bp", 44))
    return _methods._normalize(out_dir, "native_wireframe2d", None)


def _emit_lattice(spec, out_dir):
    """Honeycomb rectangle / cavity -> cadnano2 JSON -> oxDNA (tacoxDNA-style native converter)."""
    from . import cadnano_generate as gen, cadnano_oxdna, cadnano_verify
    n, L = spec.get("helices", 12), spec.get("length", 168)
    if spec.get("cavity"):
        ch = spec["cavity"]
        dd = gen.rectangle_with_cavity(n, L, ch, L // 3, L // 3)
    else:
        dd = gen.honeycomb_rectangle(n, L)
    js = os.path.join(out_dir, "design.json")
    gen.save(dd, js)
    ok_v, _ = cadnano_verify.verify_design(dd)
    cadnano_oxdna.cadnano_to_oxdna(js, out_dir)
    br = _methods._normalize(out_dir, "cadnano_lattice", None)
    br._verifier_ok = ok_v          # attach the cadnano-verifier verdict (the lattice fidelity proxy)
    return br


# id -> (label, edge/construction description, emit fn, native families)
MODALITIES = {
    "rings":  ("ring-based (DNAxiS)",        "concentric rings, surface of revolution", _emit_rings,  {"curved"}),
    "wf1":    ("1-helix wireframe (A-trail)", "1 duplex per edge",                       _emit_atrail, {"poly"}),
    "dx2":    ("2-helix DX wireframe (pyDAEDALUS)", "2 antiparallel helices per edge",   _emit_dx,     {"poly"}),
    "vhelix": ("relaxation wireframe (vHelix)", "spring-relaxed, integer-half-turn edges", _emit_vhelix, {"poly"}),
    "hb6":    ("6-helix bundle (TALOS)",     "6-helix honeycomb bundle per edge",       _emit_bundle, {"poly"}),
    "wf2d":   ("2D planar wireframe (PERDIX)", "planar DX glyph outline",                _emit_glyph,  {"glyph"}),
    "lattice":("dense honeycomb lattice (cadnano2)", "solid honeycomb sheet/bundle",    _emit_lattice, {"flat"}),
}


# ---------------------------------------------------------------- shape -> geometry
def _ply_for(spec, out_dir):
    """Target-surface .ply for a shape spec (SoR revolve or polyhedron), cached in out_dir's parent."""
    from . import proc_mesh
    fam = spec["family"]
    cache = os.path.join(os.path.dirname(out_dir.rstrip("/")), "_ply")
    os.makedirs(cache, exist_ok=True)
    out = os.path.join(cache, spec["id"] + ".ply")
    if os.path.exists(out):
        return out
    if fam == "poly":
        return proc_mesh.polyhedron_ply(spec["shape"], out)
    return proc_mesh.sor_ply(spec["shape"], out, aspect=float(spec.get("aspect", 1.0)),
                             exponent=float(spec.get("exponent", 2.0)), n_sub=spec.get("n_sub", 1))


def _target_for(spec):
    fam = spec["family"]
    if fam == "curved":
        return _fid.build_target({"kind": "sor", "shape": spec["shape"], "aspect": spec.get("aspect", 1.0)})
    if fam == "poly":
        return _fid.build_target({"kind": "mesh", "ply": _ply_for(spec, os.path.join(tempfile.mkdtemp(), "x"))})
    if fam == "glyph":
        return _fid.build_target({"kind": "wireframe2d", "glyph": spec.get("glyph", "A")})
    return None                                          # flat/lattice: no SoR/mesh target


def _render_glyph_schematic(char, out):
    """Goal-shape schematic for a 2D wireframe trial: the filled target glyph."""
    try:
        import numpy as np, matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from . import glyph2d
        g = np.asarray(glyph2d.glyph_raster(char, 72), float)
        fig = plt.figure(figsize=(2.6, 2.6)); ax = fig.add_subplot(111)
        ax.imshow(g, cmap="Blues", origin="lower", interpolation="nearest", vmin=0, vmax=1.3)
        ax.axis("off"); fig.subplots_adjust(0, 0, 1, 1)
        fig.savefig(out, dpi=100, facecolor="white"); plt.close(fig)
        return out if os.path.exists(out) else None
    except Exception:
        return None


def _render_sheet_schematic(n_helices, cavity, out):
    """Goal-shape schematic for a lattice trial: a flat sheet of n parallel helices (honeycomb bundle),
    drawn as stacked rounded bars; a cavity is shown as a gap in the middle rows."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.patches import FancyBboxPatch
        fig = plt.figure(figsize=(2.6, 2.6)); ax = fig.add_subplot(111)
        cav = set(cavity or [])
        for i in range(n_helices):
            xr = (0.30, 0.55) if i in cav else (0.06, 0.94)     # cavity rows are cut short (a gap)
            ax.add_patch(FancyBboxPatch((xr[0], i + 0.12), xr[1] - xr[0], 0.72,
                         boxstyle="round,pad=0.02,rounding_size=0.28",
                         fc="#7fb3ff" if i not in cav else "#dfe8f5",
                         ec="#33507a", lw=0.8))
            if i in cav:                                          # second half-bar on the far side of the gap
                ax.add_patch(FancyBboxPatch((0.72, i + 0.12), 0.22, 0.72,
                             boxstyle="round,pad=0.02,rounding_size=0.28",
                             fc="#dfe8f5", ec="#33507a", lw=0.8))
        ax.set_xlim(0, 1); ax.set_ylim(-0.2, n_helices + 0.2); ax.axis("off")
        ax.set_aspect(1.0 / max(n_helices, 6) * 4)
        fig.subplots_adjust(0.02, 0.02, 0.98, 0.98)
        fig.savefig(out, dpi=100, facecolor="white"); plt.close(fig)
        return out if os.path.exists(out) else None
    except Exception:
        return None


def _schematic(spec, cache):
    fam = spec["family"]
    out = os.path.join(cache, "sch_%s.png" % spec["id"])
    if fam == "curved":
        return _rep.render_ideal(spec["shape"], out)
    if fam == "poly":
        return _rep.render_polyhedron_schematic(spec["shape"], out)
    if fam == "glyph":
        return _render_glyph_schematic(spec.get("glyph", "A"), out)
    if fam == "flat":
        return _render_sheet_schematic(spec.get("helices", 12), spec.get("cavity"), out)
    return None


# ---------------------------------------------------------------- the matrix
def _nm_radius(nm):
    return max(8, min(22, int(round(nm / 2.5))))         # same mapping the router uses


def shape_matrix():
    """Every (shape, modality, in/out-of-distribution) cell, grouped into report sections."""
    cells = []

    def add(section, spec, modality, prompt, in_dist):
        cells.append({"section": section, "spec": spec, "modality": modality,
                      "prompt": prompt, "in_dist": in_dist})

    # ---- Section 1: cross-modality showcase (the headline: same shape, every modality) ----
    sph = {"id": "sphere_40", "family": "curved", "shape": "sphere", "radius": _nm_radius(40)}
    add("1. Cross-modality — a 40 nm sphere through every routing", sph, "rings",
        "a sphere, 40 nm diameter — ring-based routing", True)
    for mod in ("dx2", "vhelix", "hb6", "wf1"):
        add("1. Cross-modality — a 40 nm sphere through every routing",
            {**sph, "id": "sphere_40_%s" % mod},
            mod, "a sphere, 40 nm diameter — %s" % MODALITIES[mod][0], False)
    cube = {"id": "cube", "family": "poly", "shape": "cube"}
    for mod in ("wf1", "dx2", "hb6", "vhelix"):
        add("1. Cross-modality — a cube through every wireframe edge type",
            {**cube, "id": "cube_%s" % mod}, mod,
            "a cube — %s" % MODALITIES[mod][1], True)
    add("1. Cross-modality — a cube through every wireframe edge type",
        {"id": "cube_rings", "family": "curved", "shape": "sphere", "radius": 14}, "rings",
        "a cube via ring routing (out of distribution — rings can't face a polyhedron)", False)

    # ---- Section 2: SoR size sweep + curved variety (rings native, wireframe OOD) ----
    for nm in (20, 25, 30, 35):
        s = {"id": "sphere_%d" % nm, "family": "curved", "shape": "sphere", "radius": _nm_radius(nm)}
        add("2. Surfaces of revolution — sphere size sweep & curved variety", s, "rings",
            "a sphere, %d nm diameter" % nm, True)
        add("2. Surfaces of revolution — sphere size sweep & curved variety",
            {**s, "id": "sphere_%d_dx2" % nm}, "dx2",
            "a sphere, %d nm diameter — 2-helix DX wireframe (OOD)" % nm, False)
    for sid, shp, kw, pr in [
        ("ellipsoid_a2", "ellipsoid", {"aspect": 2.0}, "an ellipsoid, aspect ratio 2"),
        ("ellipsoid_a3", "ellipsoid", {"aspect": 3.0}, "an ellipsoid, aspect ratio 3 (asymmetric)"),
        ("capsule",      "capsule",   {}, "a capsule / stadium"),
        ("cylinder",     "cylinder",  {}, "a cylinder / tube"),
        ("cone",         "cone",      {}, "a cone (open, asymmetric)"),
        ("paraboloid",   "paraboloid",{}, "a paraboloid dish (open bowl)"),
        ("vase",         "vase",      {}, "a waisted vase / dumbbell profile (asymmetric)")]:
        s = {"id": sid, "family": "curved", "shape": shp, **kw}
        add("2. Surfaces of revolution — sphere size sweep & curved variety", s, "rings", pr, True)
    # a couple of OOD wireframings of curved targets
    add("2. Surfaces of revolution — sphere size sweep & curved variety",
        {"id": "ellipsoid_a2_dx2", "family": "curved", "shape": "ellipsoid", "aspect": 2.0}, "dx2",
        "an ellipsoid, aspect 2 — 2-helix DX wireframe (OOD)", False)
    add("2. Surfaces of revolution — sphere size sweep & curved variety",
        {"id": "capsule_hb6", "family": "curved", "shape": "capsule"}, "hb6",
        "a capsule — 6-helix bundle wireframe (OOD)", False)

    # ---- Section 3: polyhedra by EDGE type (1-helix / 2-helix DX / 6-helix bundle / relaxation) ----
    for shp in ("tetrahedron", "octahedron"):
        for mod in ("wf1", "dx2", "hb6", "vhelix"):
            add("3. Polyhedra — edge-type comparison (1-helix / DX / 6-helix bundle / relaxation)",
                {"id": "%s_%s" % (shp, mod), "family": "poly", "shape": shp}, mod,
                "a %s — %s" % (shp, MODALITIES[mod][1]), True)
    for shp, pr in [("dodecahedron", "a dodecahedron"), ("icosahedron", "an icosahedron"),
                    ("cuboctahedron", "a cuboctahedron (mixed faces)")]:
        for mod in ("dx2", "hb6"):
            add("3. Polyhedra — edge-type comparison (1-helix / DX / 6-helix bundle / relaxation)",
                {"id": "%s_%s" % (shp, mod), "family": "poly", "shape": shp}, mod,
                "%s — %s" % (pr, MODALITIES[mod][1]), True)

    # ---- Section 4: flat sheets, rectangles, helix bundles (honeycomb lattice, varying width) ----
    for n in (2, 4, 6, 8, 12, 24):
        add("4. Flat sheets, rectangles & helix bundles (honeycomb lattice)",
            {"id": "rect_%dhelix" % n, "family": "flat", "helices": n, "length": 168},
            "lattice",
            "a flat honeycomb sheet, %d helices wide (%d-helix bundle)" % (n, n), True)
    add("4. Flat sheets, rectangles & helix bundles (honeycomb lattice)",
        {"id": "rect_cavity", "family": "flat", "helices": 24, "length": 168,
         "cavity": [8, 9, 10, 11, 12, 13, 14, 15]}, "lattice",
        "a 2x12 rectangle with a central cavity (the PI template)", True)

    # ---- Section 5: 2D planar wireframe glyphs ----
    for g, pr in [("A", "letter A"), ("H", "letter H"), ("X", "glyph X"), ("8", "digit 8 (two loops)")]:
        add("5. 2D planar wireframe glyphs (PERDIX-style)",
            {"id": "glyph_%s" % g, "family": "glyph", "glyph": g}, "wf2d",
            "a 2D wireframe of the %s" % pr, True)
    return cells


# ---------------------------------------------------------------- run one cell
def _score_cell(spec, build):
    """Return (verdict_str, score_float_or_None, note). Lattice uses the cadnano verifier as its proxy."""
    if spec["family"] == "flat":
        ok = getattr(build, "_verifier_ok", None)
        return ("VERIFIER PASS" if ok else ("VERIFIER FAIL" if ok is False else "-")), None, \
               "cadnano2-valid" if ok else ""
    try:
        target = _target_for(spec)
    except Exception:
        target = None
    if not build.ok:
        return "NO_DESIGN", None, ""
    if target is None:
        return "LOW_CONF", None, "no target"
    v = _fid.score(build.oxdna, target) or {}
    s = None
    for k in ("iou", "egi_corr", "chamfer"):
        if isinstance(v.get(k), (int, float)):
            s = round(float(v[k]), 3); break
    return v.get("verdict", "-"), s, ""


def relax_cell(build, out_dir, min_timeout=60, relax_timeout=45):
    """Run the built design through the LOCAL oxDNA build: energy-MIN (handles wireframe overstretch),
    then a short MD relax for modest sizes. Bounded by step count + timeout so a 52-cell batch is
    tractable. Returns (conf_path_or_None, label). oxDNA writes lastconf on SIGTERM, so a timed-out
    stage still leaves a usable snapshot."""
    import subprocess
    from . import oxdna, oxdna_input
    if not (build and build.ok):
        return None, "no design"
    if not oxdna.available():
        return None, "no local oxDNA"
    nt = build.n_nt or 0
    min_steps = 2000 if nt < 8000 else (1000 if nt < 25000 else 400)
    oxdna_input.write_min_input(out_dir, steps=min_steps,
                                print_conf_interval=max(200, min_steps // 4))
    try:
        subprocess.run([oxdna.OXDNA, "input_min"], cwd=out_dir, capture_output=True, timeout=min_timeout)
    except subprocess.TimeoutExpired:
        pass
    minc = os.path.join(out_dir, "min_last.conf")
    if not os.path.exists(minc):
        return None, "oxDNA min: no conf in %ds (nt=%d)" % (min_timeout, nt)
    conf, label = minc, "oxDNA energy-min (%d nt)" % nt
    if nt <= 15000:                                       # a short MD relax only for tractable sizes
        oxdna_input.write_relax_input(out_dir, conf="min_last.conf", steps=30000,
                                      print_conf_interval=5000)
        try:
            subprocess.run([oxdna.OXDNA, "input_relax"], cwd=out_dir, capture_output=True, timeout=relax_timeout)
        except subprocess.TimeoutExpired:
            pass
        rc = os.path.join(out_dir, "relaxed.conf")
        if os.path.exists(rc):
            conf, label = rc, "oxDNA MD-relaxed (%d nt)" % nt
    return conf, label


def run_cell(cell, root, do_render=True, cache=None, do_relax=False):
    spec, mod_id = cell["spec"], cell["modality"]
    label, edge_desc, emit_fn, native_fams = MODALITIES[mod_id]
    odir = os.path.join(root, "%s__%s" % (spec["id"], mod_id))
    os.makedirs(odir, exist_ok=True)
    t0 = time.time()
    note = ""
    try:
        build = emit_fn(spec, odir)
    except Exception as e:
        build = _methods.BuildResult(False, mod_id, odir, note="%s: %s" % (type(e).__name__, str(e)[:120]))
    verdict, score, fnote = _score_cell(spec, build)
    note = fnote or (build.note[:80] if not build.ok else "")
    design_png = relaxed_png = schematic = None
    relax_label = ""
    cache = cache or tempfile.mkdtemp(prefix="stress_")
    if do_render:
        try:                                             # schematic for EVERY trial (goal shape)
            schematic = _schematic(spec, cache)
        except Exception:
            schematic = None
    if do_render and build.ok:
        design_png = _rep.render_structure(build.top, build.oxdna,
                                            os.path.join(cache, "d_%s_%s.png" % (spec["id"], mod_id)))
    if do_relax and build.ok:
        conf, relax_label = relax_cell(build, odir)
        if conf and do_render:
            relaxed_png = _rep.render_structure(build.top, conf,
                                                os.path.join(cache, "r_%s_%s.png" % (spec["id"], mod_id)))
    dist = "native" if cell["in_dist"] else "OUT-of-distribution"
    trial = "%s &middot; %s" % (spec["id"], label)
    notes = "%s &middot; %s &middot; %s%s" % (edge_desc, dist,
                                              ("fidelity %s%s" % (verdict, "" if score is None else " %.3f" % score)),
                                              (" &middot; " + relax_label) if relax_label else "")
    row = {
        "trial": trial, "notes": notes, "prompt": cell["prompt"],
        "token_cost": NATIVE_TOKEN,
        "scaffold_nt": build.scaffold_nt, "n_nt": build.n_nt,
        "schematic": schematic, "design": design_png, "relaxed": relaxed_png,  # relaxed: MD not run
        # machine fields:
        "_section": cell["section"], "_shape": spec["id"], "_modality": mod_id,
        "_in_dist": cell["in_dist"], "_built": bool(build.ok),
        "_verdict": verdict, "_score": score, "_wall_s": round(time.time() - t0, 1), "_note": note,
    }
    return row


# ---------------------------------------------------------------- corpus (all 89 A/B shapes, routed)
def run_corpus(root, log=lambda *a: None):
    from . import benchmark, router
    rows = []
    for sh in benchmark.corpus_shapes():
        odir = os.path.join(root, "corpus_" + sh["id"])
        os.makedirs(odir, exist_ok=True)
        try:
            res = router.route(router.resolve_intent(sh["prompt"]), out_dir=odir,
                               wall_budget=30, log=lambda *a: None)
        except Exception as e:
            res = {"ok": False, "reason": "%s: %s" % (type(e).__name__, str(e)[:80])}
        w = res.get("winner") or {}
        rows.append({"id": sh["id"], "category": sh.get("category"), "prompt": sh["prompt"],
                     "ok": bool(res.get("ok")), "modality": w.get("method"),
                     "scaffold_nt": w.get("scaffold_nt"), "n_nt": w.get("n_nt"),
                     "verdict": (w.get("fidelity") or {}).get("verdict"),
                     "reason": res.get("reason", "")})
        log("  corpus %-22s %s %s" % (sh["id"], "OK " if res.get("ok") else "-- ", w.get("method") or ""))
    return rows


# ---------------------------------------------------------------- report + scorecard
def _sections_html(rows):
    from collections import OrderedDict
    secs = OrderedDict()
    for r in rows:
        secs.setdefault(r["_section"], []).append(r)
    html = ""
    for title, rs in secs.items():
        built = sum(1 for r in rs if r["_built"])
        html += ('<h2 style="color:#12335c;margin:16px 0 4px;font-size:14px">%s '
                 '<span style="color:#888;font-weight:400;font-size:11px">(%d/%d built)</span></h2>'
                 % (title, built, len(rs)))
        html += _rep._THEAD + "".join(_rep._row_html(r) for r in rs) + "</tbody></table>"
    return html


def _corpus_table(crows):
    from collections import defaultdict
    bycat = defaultdict(lambda: [0, 0])
    for r in crows:
        bycat[r["category"]][0] += 1
        bycat[r["category"]][1] += 1 if r["ok"] else 0
    n_ok = sum(1 for r in crows if r["ok"])
    rows = "".join(
        "<tr><td>%s</td><td style='text-align:center'>%d/%d</td></tr>" % (c, ok, n)
        for c, (n, ok) in sorted(bycat.items()))
    return ("<h2 style='color:#12335c;margin:18px 0 4px;font-size:14px'>6. A/B corpus coverage "
            "<span style='color:#888;font-weight:400;font-size:11px'>(%d/%d shapes built, routed to their "
            "best modality)</span></h2>"
            "<table style='width:auto'><thead><tr><th>category</th><th>built</th></tr></thead>"
            "<tbody>%s</tbody></table>" % (n_ok, len(crows), rows))


def build_html(rows, corpus_rows, out_html):
    import datetime
    _rep.TODAY = datetime.date.today().isoformat()
    built = sum(1 for r in rows if r["_built"])
    title = "caDNAgentic modality stress test"
    subtitle = ("Every generation MODALITY across a broad shape matrix — native domain <b>and</b> "
                "out-of-distribution — in the canonical 7-column format. %d/%d matrix cells built. %s."
                % (built, len(rows), _rep.TODAY))
    caveats = list(_rep.COLS_DOC) + [
        "<b>This report</b>: each row FORCES one construction (bypassing the router) so modalities can be "
        "compared on the same shape. <b>native</b> = the modality's home domain; <b>OUT-of-distribution</b> "
        "= deliberately routing a shape the modality was not designed for (e.g. a sphere as a DX wireframe) "
        "to probe graceful degradation. All builds are PRE-RELAXATION native geometry (Relaxed = MD not run)."]
    body = _sections_html(rows) + (_corpus_table(corpus_rows) if corpus_rows else "")
    html = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>' + title + '</title>'
            + _rep._CSS + '</head><body><h1>' + title + '</h1><p class="sub2">' + subtitle + '</p>'
            + '<div class="caveat"><b>How to read every row</b> &mdash; columns are fixed across all '
              'caDNAgentic reports:<ul>' + "".join("<li>" + c + "</li>" for c in caveats) + '</ul></div>'
            + body
            + '<p class="foot">caDNAgentic &middot; modality stress test &middot; ' + _rep.TODAY
            + ' &middot; bp = single scaffold strand (staple-hybridized dsDNA NOT double-counted).</p>'
            + '</body></html>')
    with open(out_html, "w") as f:
        f.write(html)
    return out_html


def scorecard_text(rows):
    from collections import defaultdict
    lines = ["MODALITY STRESS TEST — matrix scorecard", "=" * 78,
             "%-26s %-9s %-5s %-8s %-9s %s" % ("shape", "modality", "dist", "built", "verdict", "scaffold_nt")]
    lines.append("-" * 78)
    bymod = defaultdict(lambda: [0, 0])
    for r in rows:
        bymod[r["_modality"]][0] += 1
        bymod[r["_modality"]][1] += 1 if r["_built"] else 0
        lines.append("%-26s %-9s %-5s %-8s %-9s %s" % (
            r["_shape"][:26], r["_modality"], "nat" if r["_in_dist"] else "OOD",
            "✓" if r["_built"] else "✗", (r["_verdict"] or "-")[:9],
            r["scaffold_nt"] if r["scaffold_nt"] else "-"))
    lines.append("-" * 78)
    lines.append("per-modality built: " + " | ".join(
        "%s %d/%d" % (m, ok, n) for m, (n, ok) in sorted(bymod.items())))
    n_ok = sum(1 for r in rows if r["_built"])
    lines.append("TOTAL: %d/%d matrix cells built" % (n_ok, len(rows)))
    return "\n".join(lines)


def _cell_fidelity(oxdna, spec):
    if not (oxdna and os.path.exists(oxdna)) or spec["family"] == "flat":
        return None
    try:
        v = _fid.score(oxdna, _target_for(spec)) or {}
        for k in ("iou", "egi_corr"):
            if isinstance(v.get(k), (int, float)):
                return round(float(v[k]), 3)
    except Exception:
        return None
    return None


def integrity_scorecard(out_dir, log=print):
    """Scan an existing stress run dir and apply the PHYSICAL-integrity evals (structure_evals) plus a
    POST-MD fidelity re-score to every built cell. This is the check the shape-fidelity gate does not do:
    a design can have the right outline yet be physically unsound (over-stretched bonds, comes apart under
    MD). Writes integrity_report.html and returns the summary. Reveals shape-OK-but-physically-broken cells."""
    from . import structure_evals as se
    rows = []
    for cell in shape_matrix():
        spec, mod = cell["spec"], cell["modality"]
        d = os.path.join(out_dir, "%s__%s" % (spec["id"], mod))
        if not os.path.isdir(d) or not os.path.exists(os.path.join(d, "design.oxdna")):
            continue
        ig = se.integrity(d)
        rc = None
        for c in ("relaxed.conf", "min_last.conf"):
            if os.path.exists(os.path.join(d, c)):
                rc = os.path.join(d, c); break
        fd = _cell_fidelity(os.path.join(d, "design.oxdna"), spec)
        fr = _cell_fidelity(rc, spec)
        rows.append({"shape": spec["id"], "modality": mod, "fid_design": fd, "fid_relaxed": fr,
                     "integrity": ig, "in_dist": cell["in_dist"]})
    n_fidok = sum(1 for r in rows if r["fid_design"] is not None and r["fid_design"] >= 0.72)
    flips = [r for r in rows if r["fid_design"] is not None and r["fid_design"] >= 0.72
             and not r["integrity"]["passed"]]
    _write_integrity_html(rows, len(flips), n_fidok, os.path.join(out_dir, "integrity_report.html"))
    log("physical-integrity: %d/%d built cells pass; of %d shape-fidelity-OK designs, %d FAIL integrity"
        % (sum(1 for r in rows if r["integrity"]["passed"]), len(rows), n_fidok, len(flips)))
    return {"n": len(rows), "n_pass": sum(1 for r in rows if r["integrity"]["passed"]),
            "n_fidelity_ok": n_fidok, "n_flips": len(flips),
            "html": os.path.join(out_dir, "integrity_report.html"),
            "flips": [(r["shape"], r["modality"]) for r in flips]}


def _write_integrity_html(rows, n_flips, n_fidok, out_html):
    import datetime
    def cell(v, good):
        c = "#1a5b34" if good else "#b33"
        return "<td style='text-align:center;color:%s;font-weight:600'>%s</td>" % (c, v)
    body = []
    # flips (shape-OK but integrity-FAIL) first, then the rest
    order = sorted(rows, key=lambda r: (r["integrity"]["passed"],
                   -(r["fid_design"] or 0) if r["fid_design"] else 0))
    for r in order:
        ig = r["integrity"]; b = ig["bond"]; md = ig["md"]
        fd, fr = r["fid_design"], r["fid_relaxed"]
        flip = (fd is not None and fd >= 0.72 and not ig["passed"])
        drop = (fd is not None and fr is not None and (fd - fr) >= 0.15)
        rowbg = "background:#fff3f3" if flip else ""
        p99 = b.get("p99_nm"); rgg = ("%+.0f%%" % (100 * md["rg_growth"])) if md.get("ran") else "—"
        body.append(
            "<tr style='%s'><td><b>%s</b></td><td>%s</td>" % (rowbg, r["shape"], r["modality"])
            + cell(fd if fd is not None else "—", fd is not None and fd >= 0.72)
            + cell((fr if fr is not None else "—"), not drop)
            + cell("%.2f" % p99 if p99 is not None else "—", p99 is not None and p99 <= 1.3)
            + cell(rgg, (not md.get("ran")) or abs(md.get("rg_growth", 0)) <= 0.08)
            + ("<td style='text-align:center;font-weight:700;color:%s'>%s</td>"
               % (("#1a5b34" if ig["passed"] else "#c0392b"), "PASS" if ig["passed"] else "FAIL"))
            + "<td style='font-size:9px;color:#555'>%s</td></tr>" % ("; ".join(ig["reasons"])[:90]))
    css = ("<style>body{font-family:-apple-system,Segoe UI,Arial,sans-serif;margin:22px;color:#1a1a1a;font-size:12px}"
           "h1{color:#12335c;margin:0 0 4px} .sub{color:#555;margin:0 0 12px}"
           ".banner{background:#fbecec;border-left:5px solid #c0392b;padding:10px 14px;border-radius:5px;margin:10px 0 16px}"
           "table{border-collapse:collapse;width:100%} th{background:#12335c;color:#fff;padding:6px 8px;text-align:left;font-size:11px}"
           "td{border:1px solid #dde3ec;padding:4px 8px} .leg{color:#666;font-size:10px;margin-top:10px}</style>")
    banner = ("<div class='banner'><b>Shape-fidelity is necessary but not sufficient.</b> Of <b>" + str(n_fidok)
              + "</b> designs that passed the shape-fidelity gate as-designed, <b>" + str(n_flips)
              + "</b> FAIL physical integrity (over-stretched connections and/or coming apart under MD) &mdash; "
              "including every DNAxiS ring surface. Rows highlighted red are these false passes.</div>")
    leg = ("<p class='leg'>Green/red = passes/fails that column's check. <b>fidelity (post-MD)</b>: the shape-gate "
           "re-scored on the relaxed structure &mdash; a large drop means the shape did not survive MD. "
           "<b>bond p99</b>: 99th-percentile backbone bond; healthy &le;1.3 nm (a real crossover is &le;~1 nm, "
           "and oxDNA's FENE bond diverges past ~0.9 nm). <b>Rg growth</b>: radius-of-gyration expansion under "
           "light MD; &gt;8&#37; = coming apart. Thresholds are heuristics calibrated on the native corpus.</p>")
    html = ("<!doctype html><html><head><meta charset='utf-8'><title>Physical-integrity scorecard</title>"
            + css + "</head><body><h1>caDNAgentic — physical-integrity scorecard</h1>"
            "<p class='sub'>The checks shape-fidelity does NOT do: backbone-bond stretch, strand stability, and "
            "survival under light oxDNA MD. " + datetime.date.today().isoformat() + ".</p>"
            + banner
            + "<table><thead><tr><th>shape</th><th>modality</th><th>fidelity<br>(as-designed)</th>"
              "<th>fidelity<br>(post-MD)</th><th>bond p99<br>(nm)</th><th>Rg growth<br>(light MD)</th>"
              "<th>integrity</th><th>reason</th></tr></thead><tbody>" + "".join(body) + "</tbody></table>"
            + leg + "</body></html>")
    with open(out_html, "w") as f:
        f.write(html)
    return out_html


def run(out_dir=None, do_corpus=False, do_render=True, do_relax=False, log=print):
    out_dir = out_dir or os.path.join(os.getcwd(), "stress_bench_out")
    os.makedirs(out_dir, exist_ok=True)
    cache = tempfile.mkdtemp(prefix="stress_render_")
    cells = shape_matrix()
    log("[stress] %d matrix cells across %d modalities%s%s" % (
        len(cells), len(MODALITIES), " + 89 corpus" if do_corpus else "",
        " + oxDNA relax" if do_relax else ""))
    rows = []
    jl = os.path.join(out_dir, "stress_matrix.jsonl")
    open(jl, "w").close()
    for i, cell in enumerate(cells, 1):
        r = run_cell(cell, out_dir, do_render=do_render, cache=cache, do_relax=do_relax)
        rows.append(r)
        with open(jl, "a") as f:
            f.write(json.dumps({k: v for k, v in r.items() if k.startswith("_") or k in
                                ("scaffold_nt", "n_nt", "prompt")}, default=str) + "\n")
        log("[%2d/%d] %s %-26s %-9s %-4s %s" % (
            i, len(cells), "✓" if r["_built"] else "✗", r["_shape"][:26], r["_modality"],
            "nat" if r["_in_dist"] else "OOD",
            "%s%s" % (r["_verdict"], "" if r["_score"] is None else " %.3f" % r["_score"])))
    corpus_rows = run_corpus(out_dir, log=log) if do_corpus else []
    integ = integrity_scorecard(out_dir, log=log) if do_relax else None   # physical-integrity pass
    html = build_html(rows, corpus_rows, os.path.join(out_dir, "stress_report.html"))
    score_txt = scorecard_text(rows)
    with open(os.path.join(out_dir, "scorecard.txt"), "w") as f:
        f.write(score_txt + "\n")
    log("\n" + score_txt)
    n_ok = sum(1 for r in rows if r["_built"])
    return {"out_dir": out_dir, "html": html, "jsonl": jl, "n_cells": len(rows), "n_built": n_ok,
            "corpus": {"n": len(corpus_rows), "n_ok": sum(1 for r in corpus_rows if r["ok"])} if corpus_rows else None,
            "integrity": integ}
