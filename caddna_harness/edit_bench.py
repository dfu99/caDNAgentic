"""Post-generation PRECISE-EDIT benchmark — the axis that measures whether the harness can EDIT an
existing cadnano design correctly, not just generate one from a prompt.

Every generation benchmark (benchmark.py / ab.py) answers "can we BUILD shape X?". This one answers a
different, harder question the PI called out: given a built design, can we make a *precise* change to it
— move a hole, resize a cavity, change a helix length, re-break the staples — such that (a) the change
lands where asked (a GEOMETRIC assertion) and (b) the design stays structurally valid (scaffold still
one closed loop, cadnano-decodable). It is $0 and fully native (no LLM), using the in-package edit
primitives: cadnano_cavity.move_cavity / resize_cavity, cadnano_ops.resize, cadnano_staples.add_staples.

An item PASSES only if BOTH the structural invariant is preserved AND the geometric goal is hit within
tolerance — so it cannot be gamed by an edit that "succeeds" but silently corrupts the strand routing.

CLI:  cadnagentic edit-bench [--out DIR] [--items ID,ID,...]
"""
import json
import os
import time

from . import cadnano_ops as ops
from . import cadnano_cavity as cav
from . import cadnano_verify as cv
from . import cadnano_generate as cg

try:
    from . import cadnano_staples as staples
except Exception:                                     # pragma: no cover
    staples = None

EMPTY = [-1, -1, -1, -1]


# ------------------------------------------------------------------ base-design providers
def _template(name):
    from .paths import REPO
    return ops.load(os.path.join(REPO, "templates", name))


def _base(spec):
    """Materialise a base design from a spec string. Cavity templates are the verified substrate for
    hole edits; a plain honeycomb bundle is the substrate for length / staple edits."""
    if spec == "template_2x22":
        return _template("design_2x22_centered_v2.json")
    if spec == "template_2x12":
        return _template("2x12_rectangle_cavity.json")
    if spec.startswith("bundle_"):                    # bundle_<helices>x<length>
        h, L = spec[len("bundle_"):].split("x")
        return cg.honeycomb_rectangle(max(2, int(h)), max(42, int(L)))
    raise ValueError("unknown base spec: %s" % spec)


# ------------------------------------------------------------------ staple tracing (for length asserts)
def _staple_oligos(design):
    """Trace staple strands into oligos; return list of oligo lengths (bp)."""
    seg = {}                                          # (num,idx) -> [vh5,i5,vh3,i3]
    starts = []
    for v in design["vstrands"]:
        num = v["num"]
        for i, e in enumerate(v["stap"]):
            if e == EMPTY:
                continue
            seg[(num, i)] = e
            if e[0] < 0 or e[1] < 0:                  # no 5' neighbour -> oligo start (linear staple)
                starts.append((num, i))
    lengths, seen = [], set()
    # linear oligos from their 5' start
    for s in starts:
        n = 0
        cur = s
        while cur in seg and cur not in seen:
            seen.add(cur)
            n += 1
            e = seg[cur]
            cur = (e[2], e[3]) if e[2] >= 0 and e[3] >= 0 else None
            if cur is None:
                break
        if n:
            lengths.append(n)
    # any remaining bases form circular oligos
    for k in seg:
        if k in seen:
            continue
        n = 0
        cur = k
        while cur in seg and cur not in seen:
            seen.add(cur)
            n += 1
            e = seg[cur]
            cur = (e[2], e[3]) if e[2] >= 0 and e[3] >= 0 else None
            if cur is None:
                break
        if n:
            lengths.append(n)
    return lengths


def _median(xs):
    xs = sorted(xs)
    n = len(xs)
    if not n:
        return 0
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0


# ------------------------------------------------------------------ edit ops + geometric assertions
def _apply(design, edit):
    op = edit["op"]
    if op == "move_cavity":
        return cav.move_cavity(design, edit["target_center_col"])
    if op == "resize_cavity":
        if "target_width_nm" in edit:
            return cav.resize_cavity(design, target_width_nm=edit["target_width_nm"])
        return cav.resize_cavity(design, target_gap_bp=edit["target_gap_bp"])
    if op == "resize_helix":
        return ops.resize(ops.copy(design), edit["new_length"])
    if op == "restaple":
        if staples is None:
            raise RuntimeError("cadnano_staples unavailable")
        return staples.add_staples(ops.copy(design), target_bp=edit["target_bp"], min_leg=3)
    raise ValueError("unknown edit op: %s" % op)


def _assert_geometry(design, item):
    """Return (geometry_ok, achieved, expected) for the item's asserted property."""
    a = item["assert"]
    op = item["edit"]["op"]
    if op == "move_cavity":
        got = cav.cavity_info(design)["center_col"]
        exp = a["center_col"]
        return abs(got - exp) <= a.get("tol", 3), {"center_col": got}, {"center_col": exp, "tol": a.get("tol", 3)}
    if op == "resize_cavity":
        info = cav.cavity_info(design)
        if "width_nm" in a:
            got, exp, tol = info["width_nm"], a["width_nm"], a.get("tol_nm", 2.5)
            return abs(got - exp) <= tol, {"width_nm": got}, {"width_nm": exp, "tol_nm": tol}
        got, exp, tol = info["width_bp"], a["width_bp"], a.get("tol_bp", 6)
        return abs(got - exp) <= tol, {"width_bp": got}, {"width_bp": exp, "tol_bp": tol}
    if op == "resize_helix":
        got = ops.describe(design)["length"]
        return got == a["length"], {"length": got}, {"length": a["length"]}
    if op == "restaple":
        lens = _staple_oligos(design)
        med = _median(lens)
        exp, tol = a["median_bp"], a.get("tol_bp", 8)
        ok = len(lens) >= a.get("n_min", 2) and abs(med - exp) <= tol
        return ok, {"n_staples": len(lens), "median_bp": med}, {"median_bp": exp, "tol_bp": tol, "n_min": a.get("n_min", 2)}
    return False, {}, {}


# ------------------------------------------------------------------ one item
def run_edit(item):
    t0 = time.time()
    row = {"id": item["id"], "class": item.get("class", ""), "base": item["base"],
           "edit": item["edit"]}
    try:
        base = _base(item["base"])
    except Exception as e:
        row.update(ok=False, structural_ok=False, geometry_ok=False, reason="base build failed: %s" % e,
                   wall_s=round(time.time() - t0, 2))
        return row
    bdesc = ops.describe(base)
    row["base_valid"] = bdesc["cadnano_valid"]
    try:
        edited = _apply(base, item["edit"])
    except Exception as e:
        row.update(ok=False, structural_ok=False, geometry_ok=False,
                   reason="edit raised (guarded): %s" % e, wall_s=round(time.time() - t0, 2))
        return row
    edesc = ops.describe(edited)
    # structural invariant: scaffold stays ONE closed loop, and validity does not regress vs the base
    structural_ok = (edesc["scaffold_oligos"] == 1) and (edesc["cadnano_valid"] or not bdesc["cadnano_valid"])
    geometry_ok, achieved, expected = _assert_geometry(edited, item)
    row.update(
        ok=bool(structural_ok and geometry_ok),
        structural_ok=bool(structural_ok),
        geometry_ok=bool(geometry_ok),
        edited_valid=edesc["cadnano_valid"],
        scaffold_oligos=edesc["scaffold_oligos"],
        achieved=achieved, expected=expected,
        reason="" if (structural_ok and geometry_ok) else
               ("scaffold broke (%d oligos)" % edesc["scaffold_oligos"] if not structural_ok else "geometry off target"),
        wall_s=round(time.time() - t0, 2),
    )
    return row


# ------------------------------------------------------------------ the item set
def default_items():
    """~16 precise-edit items across the four edit families the PI named: move a hole, resize a feature,
    change lengths (helix + staple). Targets are chosen inside each primitive's proven-safe range."""
    items = []
    # --- MOVE A HOLE (translate the cavity) — 2x22 (safe: center 98..138) and 2x12 (wider range) ---
    for base, center in [("template_2x22", 98), ("template_2x22", 128), ("template_2x22", 138),
                         ("template_2x12", 97), ("template_2x12", 137), ("template_2x12", 88)]:
        items.append({"id": "move_%s_c%d" % (base[-4:], center), "class": "move hole", "base": base,
                      "edit": {"op": "move_cavity", "target_center_col": center},
                      "assert": {"center_col": center, "tol": 4}})
    # --- RESIZE A FEATURE (cavity width sweep) — the classic width variant edit ---
    for base in ("template_2x22", "template_2x12"):
        for nm in (30, 40, 45, 50):
            items.append({"id": "resize_%s_%dnm" % (base[-4:], nm), "class": "resize cavity", "base": base,
                          "edit": {"op": "resize_cavity", "target_width_nm": nm},
                          "assert": {"width_nm": nm, "tol_nm": 2.5}})
    # --- CHANGE HELIX LENGTH (extend / trim every helix) — on a plain bundle ---
    for L in (300, 210):
        items.append({"id": "helixlen_%d" % L, "class": "change length", "base": "bundle_6x252",
                      "edit": {"op": "resize_helix", "new_length": L},
                      "assert": {"length": L}})
    # --- CHANGE STAPLE LENGTHS (re-break to a target) — smaller target => shorter staples ---
    for tgt in (32, 21):
        items.append({"id": "restaple_%dbp" % tgt, "class": "change length", "base": "bundle_6x252",
                      "edit": {"op": "restaple", "target_bp": tgt},
                      "assert": {"median_bp": tgt, "tol_bp": 10, "n_min": 2}})
    return items


# ------------------------------------------------------------------ runner + report
def run(items=None, out_dir=None):
    items = items or default_items()
    out_dir = out_dir or os.path.join(os.getcwd(), "edit_bench_out")
    os.makedirs(out_dir, exist_ok=True)
    rows = [run_edit(it) for it in items]
    by_class = {}
    for r in rows:
        c = by_class.setdefault(r["class"], {"n": 0, "ok": 0})
        c["n"] += 1
        c["ok"] += 1 if r.get("ok") else 0
    summary = {
        "n": len(rows), "n_ok": sum(1 for r in rows if r.get("ok")),
        "n_structural_ok": sum(1 for r in rows if r.get("structural_ok")),
        "n_geometry_ok": sum(1 for r in rows if r.get("geometry_ok")),
        "pass_pct": round(100.0 * sum(1 for r in rows if r.get("ok")) / max(1, len(rows)), 1),
        "by_class": by_class, "out_dir": out_dir,
    }
    with open(os.path.join(out_dir, "edit_bench_results.jsonl"), "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    with open(os.path.join(out_dir, "edit_bench_summary.json"), "w") as f:
        json.dump(summary, f, indent=2)
    _html(rows, summary, os.path.join(out_dir, "edit_bench_report.html"))
    return summary, rows


def _html(rows, summary, path):
    def cell(v):
        return "✓" if v else "✗"
    trs = []
    for r in rows:
        ach = json.dumps(r.get("achieved", {}))
        exp = json.dumps(r.get("expected", {}))
        trs.append(
            "<tr class='%s'><td>%s</td><td>%s</td><td><code>%s</code></td>"
            "<td>%s</td><td>%s</td><td>%s</td><td><small>%s → %s</small></td><td><small>%s</small></td></tr>"
            % ("ok" if r.get("ok") else "bad", r["id"], r["class"], json.dumps(r["edit"]),
               cell(r.get("structural_ok")), cell(r.get("geometry_ok")), cell(r.get("ok")),
               exp, ach, r.get("reason", "")))
    html = """<!doctype html><meta charset=utf-8><title>Edit-bench</title>
<style>body{font:14px system-ui;margin:2rem;color:#111}table{border-collapse:collapse;width:100%%}
td,th{border:1px solid #ddd;padding:5px 8px;text-align:left}th{background:#f4f4f4}
tr.ok td:nth-child(6){color:#0a0;font-weight:700}tr.bad td:nth-child(6){color:#c00;font-weight:700}
code{font-size:12px}</style>
<h1>Post-generation precise-edit benchmark</h1>
<p><b>%d/%d passed (%.1f%%)</b> — structural-ok %d, geometry-ok %d. Each item passes only if the edit
preserves a single closed scaffold loop AND lands the geometric target within tolerance.</p>
<table><tr><th>Item</th><th>Class</th><th>Edit</th><th>Struct</th><th>Geom</th><th>Pass</th>
<th>expected → achieved</th><th>note</th></tr>%s</table>""" % (
        summary["n_ok"], summary["n"], summary["pass_pct"],
        summary["n_structural_ok"], summary["n_geometry_ok"], "".join(trs))
    with open(path, "w") as f:
        f.write(html)
    return path
