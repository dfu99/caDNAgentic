#!/usr/bin/env python3
"""design-infographic — the CANONICAL per-trial DNA-origami infographic report.

Codifies the report format the PI wants (2026-07-13) so it is reproducible instead of
living in memory. ONE row per trial; columns in this FIXED order:

  1. Trial / notes  — trial name + free notes  ("shape fidelity pass · sphere · trial 1")
  2. Prompt         — the verbatim natural-language request
  3. Token cost     — LLM generation cost (output tok · $ Opus-equiv), or an honest N/A
  4. bp (scaffold)  — SCAFFOLD strand length in nt ONLY (the single longest strand);
                      never the doubled dsDNA nt count formed once staples hybridize
  5. Schematic      — the target/goal shape (ideal surface-of-revolution or target mesh)
  6. Design model   — the as-designed DNA origami, rendered from its oxDNA coordinates
  7. Relaxed model  — the oxDNA-relaxed DNA origami (or an explicit "MD not run")

Rendered as a COLLISION-FREE HTML table -> PDF via headless Chrome (CSS auto-layout — no
hand-placed text/objects, which is where matplotlib assembly went wrong). Images are embedded
as base64 data URIs so each PDF is self-contained.

Run:
  python scripts/design_infographic.py --experiment ab        # Fable vs Opus A/B (88 shapes x 2 models)
  python scripts/design_infographic.py --experiment fidelity  # shape-fidelity pass (5 corrected refs)
  python scripts/design_infographic.py --experiment permute   # prompt-permutation 5x (10 shapes x 5)
  python scripts/design_infographic.py --experiment all
Writes figures/report_<experiment>_<date>.{html,pdf}.

To report a NEW experiment: write an adapter that returns a manifest (list of row dicts with
the keys in ROW_KEYS) plus a title/subtitle/caveats, then call build_report(). See the three
adapters below (adapter_ab / adapter_fidelity / adapter_permute) for the pattern.
"""
import os, sys, csv, glob, json, base64, subprocess, datetime, textwrap, re, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
FIG = os.path.join(ROOT, "figures")
CACHE = os.path.join(FIG, "report_cache"); os.makedirs(CACHE, exist_ok=True)
AB = os.path.join(ROOT, "experiments", "ab_test")
sys.path.insert(0, SCRIPTS); sys.path.insert(0, ROOT)
TODAY = datetime.date.today().isoformat()

def find_browser():
    """Locate a Chromium-family browser for the headless HTML->PDF render, portably.
    Override with $CADDNA_CHROME; otherwise probe the common binary names and the macOS
    .app bundles so reports render on Linux and macOS clones alike (not just this dev box,
    where it was hardcoded to `google-chrome`). Returns a path/name or None."""
    override = os.environ.get("CADDNA_CHROME")
    if override:
        return override
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
                 "chrome", "microsoft-edge", "microsoft-edge-stable"):
        p = shutil.which(name)
        if p:
            return p
    for app in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                "/Applications/Chromium.app/Contents/MacOS/Chromium",
                "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"):
        if os.path.exists(app):
            return app
    return None

ROW_KEYS = ("group", "trial", "notes", "prompt", "token_cost",
            "scaffold_nt", "n_nt", "schematic", "design", "relaxed")

# ----------------------------------------------------------------------------- primitives
def scaffold_len_from_top(top):
    """bp size the PI asked for: the SINGLE longest strand (the scaffold), in nt — NOT the
    doubled dsDNA count. oxDNA .top: line1 = '<N> <n_strands>'; each row = '<strand> <base>..'."""
    try:
        counts, total = {}, None
        with open(top) as f:
            hdr = f.readline().split()
            total = int(hdr[0]) if hdr else None
            for line in f:
                p = line.split()
                if p:
                    counts[p[0]] = counts.get(p[0], 0) + 1
        return (max(counts.values()) if counts else None), total
    except Exception:
        return None, None

def _b64(path, maxw=220):
    """Embed a PNG as a data URI, downsampled to maxw px (cells display <=150px, so full-res
    renders just bloat the PDF). Falls back to the raw bytes if Pillow is unavailable."""
    if not path or not os.path.exists(path) or os.path.getsize(path) < 200:
        return None
    data = open(path, "rb").read()
    try:
        import io
        from PIL import Image
        im = Image.open(io.BytesIO(data))
        if im.width > maxw:
            h = max(1, int(im.height * maxw / im.width))
            im = im.convert("RGB").resize((maxw, h), Image.LANCZOS)
            buf = io.BytesIO(); im.save(buf, format="PNG", optimize=True); data = buf.getvalue()
    except Exception:
        pass
    return "data:image/png;base64," + base64.b64encode(data).decode()

def render_structure(top, conf, out):
    """As-designed / relaxed oxDNA render (reuses the project's collage_bunny.backbone)."""
    if os.path.exists(out) and os.path.getsize(out) > 2500:
        return out
    if not (top and conf and os.path.exists(top) and os.path.exists(conf)):
        return None
    try:
        from collage_bunny import backbone
        backbone(top, conf, out)
        return out if os.path.exists(out) and os.path.getsize(out) > 2500 else None
    except Exception as e:
        print("  render_structure FAIL %s: %s" % (os.path.basename(out), type(e).__name__))
        return None

def ideal_profile(shape, R=10.0):
    """Ideal surface-of-revolution profile r(z) for the SCHEMATIC (goal-shape) column."""
    import numpy as np
    s = shape.lower()
    if "ellip" in s:
        a = 2.0; z = np.linspace(-a*R, a*R, 48); r = R*np.sqrt(np.maximum(1-(z/(a*R))**2, 0))
    elif "capsule" in s:
        L = 1.4*R; z = np.linspace(-L-R, L+R, 64)
        r = np.where(np.abs(z) <= L, R, np.sqrt(np.maximum(R*R-(np.abs(z)-L)**2, 0)))
    elif "cyl" in s or "tube" in s:
        L = 2.0*R; z = np.linspace(-L, L, 40); r = np.full_like(z, R)
    elif "cone" in s:
        H = 2.2*R; z = np.linspace(0, H, 44); r = R*np.maximum(1-z/H, 0)
    elif "parab" in s:
        H = 2.0*R; z = np.linspace(0, H, 44); r = R*np.sqrt(np.maximum(z/H, 0))   # OPEN bowl
    else:  # sphere (default)
        z = np.linspace(-R, R, 44); r = np.sqrt(np.maximum(R*R-z*z, 0))
    return z, r

def render_ideal(shape, out, color="#7fb3ff"):
    """Solid-revolved ideal schematic for curved shapes (matches fidelity_render style)."""
    if os.path.exists(out) and os.path.getsize(out) > 2500:
        return out
    import numpy as np, matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # noqa
    z, r = ideal_profile(shape)
    th = np.linspace(0, 2*np.pi, 60); Z, T = np.meshgrid(z, th); Rr = np.tile(r, (len(th), 1))
    fig = plt.figure(figsize=(2.6, 2.6)); ax = fig.add_subplot(111, projection="3d")
    ax.plot_surface(Rr*np.cos(T), Rr*np.sin(T), Z, color=color, alpha=0.92, linewidth=0, shade=True)
    m = max(abs(z).max(), r.max()) or 1
    ax.set_xlim(-m, m); ax.set_ylim(-m, m); ax.set_zlim(z.min(), z.max())
    ax.set_box_aspect((1, 1, (z.max()-z.min())/(2*m)+0.01)); ax.axis("off"); ax.view_init(elev=12, azim=35)
    fig.subplots_adjust(0, 0, 1, 1); fig.savefig(out, dpi=100, facecolor="white"); plt.close(fig)
    return out if os.path.exists(out) else None

def _pick(*cands):
    for c in cands:
        if c and os.path.exists(c) and os.path.getsize(c) > 40:
            return c
    return None

# ----------------------------------------------------------------------------- HTML report
def build_report(manifest, title, subtitle, caveats, out_stem, page_break_group=False):
    """manifest: list of dicts with ROW_KEYS. Emits collision-free HTML -> PDF (Chrome).
    page_break_group=True starts every shape group on a fresh page (PI rule for the itemized report)."""
    def imgcell(path, na):
        u = _b64(path)
        return ('<img src="%s">' % u) if u else ('<span class="na">%s</span>' % na)

    body = []
    last_group = None
    first_group = True
    for row in manifest:
        g = row.get("group")
        if g and g != last_group:
            cls = "grouprow" + (" firstgroup" if first_group else "")
            body.append('<tr class="%s"><td colspan="7">%s</td></tr>' % (cls, g))
            last_group = g
            first_group = False
        scaf = row.get("scaffold_nt"); nnt = row.get("n_nt")
        bp = ("<b>%s</b> nt" % scaf) if scaf else "&mdash;"
        bp_sub = ("<span class='sub'>ds ~%s nt total</span>" % nnt) if nnt else ""
        notes = row.get("notes") or ""
        body.append(
            "<tr>"
            '<td class="trial"><b>%s</b>%s</td>'
            '<td class="prompt">%s</td>'
            '<td class="tok">%s</td>'
            '<td class="bp">%s%s</td>'
            '<td class="img">%s</td>'
            '<td class="img">%s</td>'
            '<td class="img">%s</td>'
            "</tr>" % (
                row.get("trial", ""),
                ("<br><span class='notes'>%s</span>" % notes) if notes else "",
                row.get("prompt", "") or "<span class='na'>&mdash;</span>",
                row.get("token_cost", "") or "<span class='na'>&mdash;</span>",
                bp, ("<br>" + bp_sub) if bp_sub else "",
                imgcell(row.get("schematic"), "n/a"),
                imgcell(row.get("design"), "no design"),
                imgcell(row.get("relaxed"), "MD not run"),
            ))

    cav = "".join("<li>" + c + "</li>" for c in caveats)
    CSS = """<style>
 @page { size: A4 landscape; margin: 10mm 8mm 12mm; }
 * { box-sizing: border-box; }
 body { font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif; color:#1a1a1a; margin:0; font-size:10px; }
 h1 { font-size:19px; color:#12335c; margin:0 0 2px; }
 .sub2 { color:#555; font-size:11px; margin:0 0 6px; }
 .caveat { background:#eef3fb; border-left:4px solid #12335c; padding:7px 12px; border-radius:4px; margin:6px 0 10px; font-size:10px; }
 .caveat ul { margin:3px 0 0; padding-left:18px; } .caveat li { margin:1px 0; }
 table { border-collapse:collapse; width:100%; table-layout:fixed; }
 col.c-trial{width:14%} col.c-prompt{width:15%} col.c-tok{width:8%} col.c-bp{width:7%}
 col.c-img{width:18.66%}
 thead th { background:#12335c; color:#fff; text-align:left; padding:5px 6px; font-size:9.5px; }
 td { border:1px solid #dde3ec; padding:5px 6px; vertical-align:top; }
 tr { break-inside:avoid; page-break-inside:avoid; }
 td.trial { font-size:9.6px; color:#12335c; }
 td.prompt { font-size:9.4px; color:#233; font-style:italic; }
 td.tok { font-size:9.4px; font-weight:600; color:#7a4d00; }
 td.bp { font-size:10px; color:#1a5b34; text-align:center; }
 td.img { text-align:center; padding:3px; }
 td.img img { max-width:100%; max-height:150px; border:1px solid #e2e7ee; border-radius:4px; }
 .na { color:#b33; font-size:9px; font-style:italic; }
 .notes { color:#666; font-size:9px; font-style:normal; }
 .sub { color:#888; font-size:8px; }
 tr.grouprow td { background:#dce6f5; color:#12335c; font-weight:700; font-size:11px; padding:5px 8px; }
 .foot { color:#888; font-size:8.5px; margin-top:10px; }
</style>"""
    THEAD = ('<table><colgroup><col class="c-trial"><col class="c-prompt"><col class="c-tok">'
             '<col class="c-bp"><col class="c-img"><col class="c-img"><col class="c-img"></colgroup>'
             '<thead><tr><th>Trial &middot; notes</th><th>Prompt</th><th>Token cost</th>'
             '<th>bp (scaffold&nbsp;only)</th><th>Schematic (goal)</th><th>DNA-origami design</th>'
             '<th>Relaxed (oxDNA MD)</th></tr></thead><tbody>')
    pb_css = ("<style> tr.grouprow{page-break-before:always;} tr.grouprow.firstgroup{page-break-before:avoid;}</style>"
              if page_break_group else "")
    html = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>' + title + '</title>'
            + CSS + pb_css + '</head><body>'
            + '<h1>' + title + '</h1>'
            + '<p class="sub2">' + subtitle + '</p>'
            + '<div class="caveat"><b>How to read every row</b> &mdash; columns are fixed across all '
              'caDNAgentic reports:<ul>' + cav + '</ul></div>'
            + THEAD + "".join(body) + '</tbody></table>'
            + '<p class="foot">caDNAgentic &middot; design-infographic skill &middot; ' + TODAY
            + ' &middot; bp = single scaffold strand (staple-hybridized dsDNA NOT double-counted). '
              'Reproducible: <code>python scripts/design_infographic.py</code></p>'
            + '</body></html>')

    out_html = os.path.join(FIG, out_stem + ".html")
    open(out_html, "w").write(html)
    out_pdf = os.path.join(FIG, out_stem + ".pdf")
    browser = find_browser()
    if not browser:
        print("  [FAIL] no Chromium-family browser found for PDF render — install "
              "Chrome/Chromium/Edge or set $CADDNA_CHROME. HTML is still written: " + out_html)
        return None
    cmd = [browser, "--headless", "--disable-gpu", "--no-sandbox",
           "--no-pdf-header-footer", "--print-to-pdf=" + out_pdf, "file://" + out_html]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    ok = os.path.exists(out_pdf) and os.path.getsize(out_pdf) > 3000
    print("  wrote %s (%d KB html) -> pdf %s (%d KB)" % (
        os.path.basename(out_html), len(html)//1024, "OK" if ok else "FAIL",
        (os.path.getsize(out_pdf)//1024) if ok else 0))
    if not ok:
        print("  chrome stderr:", (r.stderr or "")[-300:])
    return out_pdf if ok else None

# ----------------------------------------------------------------------------- adapters
BP_RULE = "<b>bp (scaffold only)</b>: the single longest strand in nt. Staples that hybridize to the scaffold form dsDNA but are the SAME base pairs &mdash; not double-counted."
COLS_DOC = [
    "<b>Trial &middot; notes</b>: experiment &middot; shape &middot; trial, plus a one-line note (verdict / model choice).",
    "<b>Prompt</b>: the verbatim natural-language request that produced the design.",
    "<b>Token cost</b>: LLM output tokens &middot; Opus-equivalent $ for generating this design (where metered).",
    BP_RULE,
    "<b>Schematic</b>: the goal shape (ideal surface-of-revolution or target mesh) &mdash; what was asked for.",
    "<b>DNA-origami design</b>: the as-designed structure rendered from its oxDNA coordinates.",
    "<b>Relaxed</b>: the same structure after oxDNA molecular-dynamics relaxation (or 'MD not run').",
]

def adapter_ab():
    corpus = {c["id"]: c for c in json.load(open(os.path.join(SCRIPTS, "ab_corpus.json")))}
    sp = _pick(os.path.join(AB, "ab_scores.json"), os.path.join(ROOT, "data", "ab_test", "ab_scores.json"))
    scores = {(s["shape_id"], s["model"]): s for s in json.load(open(sp))["scores"]}
    abcache = os.path.join(FIG, "ab_infographic_cache")
    shapes = sorted({sid for (sid, m) in scores})
    MODLAB = {"fable": "Fable-5", "opus": "Opus-4.8"}
    manifest = []
    for sid in shapes:
        meta = corpus.get(sid, {})
        for model in ("fable", "opus"):
            s = scores.get((sid, model))
            if not s:
                continue
            d = os.path.join(AB, model, sid)
            tgt = _pick(os.path.join(abcache, "%s__target.png" % sid))
            prod = _pick(os.path.join(abcache, "%s__%s_prod.png" % (sid, model)))
            relax = _pick(os.path.join(abcache, "%s__%s_relax.png" % (sid, model)))
            # fall back to live render off the WD_BLACK design/relaxed files if cache missing
            if not prod:
                prod = render_structure(_pick(os.path.join(d, "design.top")),
                                        _pick(os.path.join(d, "design.oxdna")),
                                        os.path.join(CACHE, "ab_%s_%s_prod.png" % (sid, model)))
            f, o = scores.get((sid, "fable")), scores.get((sid, "opus"))
            win = ""
            if f and o and f.get("combined") is not None and o.get("combined") is not None:
                win = ("Fable wins" if f["combined"] > o["combined"]
                       else "Opus wins" if o["combined"] > f["combined"] else "tie")
            note = "%s &middot; %s &middot; combined %s/120%s" % (
                meta.get("category", ""), meta.get("difficulty", ""), s.get("combined", "?"),
                (" &middot; " + win) if win else "")
            manifest.append({
                "group": "%s  &mdash;  %s" % (sid, meta.get("prompt", "")),
                "trial": "A/B &middot; %s &middot; %s" % (MODLAB[model], sid),
                "notes": note,
                "prompt": meta.get("prompt", ""),
                "token_cost": "not metered<br><span class='sub'>(A/B predates the token harness)</span>",
                "scaffold_nt": s.get("scaffold_len"), "n_nt": s.get("n_nt"),
                "schematic": tgt, "design": prod, "relaxed": relax,
            })
    cav = COLS_DOC + ["<b>This report</b>: 88 shapes &times; 2 models. Relaxed = oxDNA <code>relaxed.conf</code> (~94% of trials). "
                      "Token cost was not recorded for the A/B run (it predates the metering harness); it is reconstructable from per-agent transcripts but not shown to avoid unverified numbers."]
    return manifest, ("Fable-5 vs Opus-4.8 &mdash; per-shape DNA-origami A/B infographic",
                      "Every shape, both models: prompt &rarr; schematic &rarr; as-designed &rarr; oxDNA-relaxed, with scaffold bp. caDNAgentic %s." % TODAY,
                      cav, "report_ab_%s" % TODAY)

def _perms_for(sid, base):
    from caddna_harness import permute
    return permute(base, 5, include_original=False)

def adapter_permute():
    PROMPTS = {
        "sphere_30": "Make a sphere with a diameter of 30 nm.", "sphere_45": "Make a sphere with a diameter of 45 nm.",
        "sphere_24": "Make a small sphere, 24 nm in diameter.", "ellipsoid_40": "Make an ellipsoid, roughly 40 by 20 by 20 nm.",
        "ellipsoid_50": "Make a prolate ellipsoid, about 50 nm long and 25 nm wide.", "capsule_40": "Make a capsule, about 40 nm long.",
        "capsule_60": "Make a capsule (rounded cylinder), roughly 60 nm long.", "cone_40": "Make a cone, about 40 nm tall.",
        "cone_25": "Make a small cone, ~25 nm tall.", "paraboloid_40": "Make a paraboloid dish, about 40 nm across."}
    ORDER = ["sphere_30", "sphere_45", "paraboloid_40", "cone_40", "capsule_40", "capsule_60",
             "ellipsoid_50", "ellipsoid_40", "sphere_24", "cone_25"]
    rows = {}
    with open(os.path.join(ROOT, "data", "ab_test", "study_results.csv")) as f:
        for r in csv.DictReader(f):
            rows[(r["shape_id"], r["mode"], int(r["trial"]))] = r
    scache = os.path.join(FIG, "study_render_cache")
    manifest = []
    for sid in ORDER:
        base = PROMPTS[sid]
        perms = _perms_for(sid, base)
        family = sid.split("_")[0]
        sch = render_ideal(family, os.path.join(CACHE, "ideal_%s.png" % family))
        for t in range(5):
            r = rows.get((sid, "permute", t))
            valid = bool(r) and str((r or {}).get("ok")) in ("True", "true", "1")
            design = _pick(os.path.join(scache, "%s_permute_%d.png" % (sid, t)))
            if valid and r:
                out = r.get("output_tokens") or "?"
                try: cost = "$%.2f" % float(r.get("cost_usd"))
                except Exception: cost = ""
                tok = "%s tok<br><span class='sub'>%s</span>" % (out, cost)
                note = "chose %s R%s" % (r.get("chosen_shape", "?"), r.get("chosen_radius", "?"))
                scaf, nnt = (int(r["scaffold_nt"]) if r.get("scaffold_nt") else None,
                             int(r["n_nt"]) if r.get("n_nt") else None)
            else:
                out = (r or {}).get("output_tokens") or "?"
                tok = "%s tok<br><span class='sub'>(failed)</span>" % out
                note = "FAILED (no design produced)"; scaf = nnt = None; design = None
            manifest.append({
                "group": "%s  &mdash;  &ldquo;%s&rdquo;" % (sid, base),
                "trial": "permute &middot; %s &middot; v%d" % (sid, t+1),
                "notes": note, "prompt": perms[t], "token_cost": tok,
                "scaffold_nt": scaf, "n_nt": nnt,
                "schematic": sch, "design": design, "relaxed": None,
            })
    cav = COLS_DOC + ["<b>This report</b>: 10 curved shapes &times; 5 diction-permutations of the same request (robustness). "
                      "Token cost IS metered here (per-agent transcripts, Opus-equivalent $). MD relaxation was out of scope for this run, so Relaxed = 'MD not run'."]
    return manifest, ("Prompt-permutation robustness &mdash; 5&times; per shape",
                      "Same meaning, 5 rewordings each: does the pipeline produce the same design? With per-trial token cost. caDNAgentic %s." % TODAY,
                      cav, "report_permute_%s" % TODAY)

def adapter_fidelity():
    # corrected reference set regenerated by regen_fidelity.py (deterministic emitter call)
    REF = [("sphere", "Make a sphere, ~24 nm in diameter.", "#0072B2",
            "FIXED (full build) &mdash; hull-IoU 0.43&rarr;0.81; a whole ball now, not a half-dome"),
           ("ellipsoid", "Make a prolate ellipsoid, ~36 nm long, 20 nm wide.", "#3a9fd6",
            "FIXED &mdash; hull-IoU 0.43&rarr;0.89; a whole prolate ellipsoid"),
           ("capsule", "Make a capsule (rounded cylinder), ~32 nm long.", "#8e44ad",
            "FIXED &mdash; hull-IoU 0.83&rarr;0.92; cylinder body with BOTH rounded caps"),
           ("cylinder", "Make an open tube, ~20 nm across.", "#16a085",
            "already correct &mdash; hull-IoU 0.86; constant radius survives truncation"),
           ("cone", "Make a cone, ~30 nm tall.", "#2ca02c",
            "IMPROVED but truncated &mdash; hull-IoU ~0.60; DNA can't route a sharp apex &amp; DNAxiS caps ~6 rings, so it stays a frustum")]
    manifest = []
    for i, (shape, prompt, col, verdict) in enumerate(REF):
        # prefer the corrected full-object build (/tmp/fidelity_full); fall back to the half set
        d = os.path.join("/tmp", "fidelity_full", shape)
        if not os.path.exists(os.path.join(d, "chimera.top")):
            d = os.path.join("/tmp", "fidelity_ref", shape)
        top = _pick(os.path.join(d, "chimera.top"))
        conf = _pick(os.path.join(d, "chimera.oxdna"))
        scaf, nnt = scaffold_len_from_top(top) if top else (None, None)
        sch = render_ideal(shape, os.path.join(CACHE, "ideal_%s.png" % shape), color=col)
        design = render_structure(top, conf, os.path.join(CACHE, "fid_%s_design.png" % shape))
        manifest.append({
            "group": "%s%s" % (shape, "  (see note: needs a different emitter)" if shape == "cone" else ""),
            "trial": "shape-fidelity &middot; %s &middot; trial 1" % shape,
            "notes": verdict, "prompt": prompt,
            "token_cost": "n/a<br><span class='sub'>(deterministic regen; see permute report for LLM cost)</span>",
            "scaffold_nt": scaf, "n_nt": nnt,
            "schematic": sch, "design": design, "relaxed": None,
        })
    cav = COLS_DOC + ["<b>This report</b>: the shape-fidelity set REBUILT with the whole-object <code>--full</code> emitter fix (2026-07-13). "
                      "The old build stacked rings from the equator UP only &mdash; a half-dome; only a constant-radius cylinder survived that. "
                      "Verified with the PI's convex-hull method (project to 2D &rarr; hull &rarr; IoU vs target): sphere/ellipsoid/capsule jumped to 0.81&ndash;0.92; "
                      "the cone stays a truncated frustum (a sharp DNA apex is un-routable). Deterministic regen, so no per-design LLM token cost; MD not run."]
    return manifest, ("Shape-fidelity targets &mdash; corrected (whole-object) reference set",
                      "Rebuilt so a sphere is a whole ball, not a half-dome &mdash; verified by convex-hull silhouette IoU. caDNAgentic %s." % TODAY,
                      cav, "report_fidelity_%s" % TODAY)

def _fidelity_wf_dirs():
    """ALL workflow transcript dirs that fed experiments/ab_test_fidelity/ — the original fidelity
    A/B (schema has 'used_full_flag') AND the benchmark-completion run (schema has 'strategy_used').
    A dir is relevant iff any agent transcript references the ab_test_fidelity output path. Returned
    oldest->newest so a later run's (shape,model) overrides an earlier one on merge."""
    # Claude Code encodes the repo's absolute path with '/' -> '-'. Derive it rather than hardcoding
    # the original dev host, so this still works if transcripts DO exist on another machine.
    base = os.path.expanduser("~/.claude/projects/" + ROOT.replace(os.sep, "-"))
    dirs = []
    for d in glob.glob(os.path.join(base, "*", "subagents", "workflows", "wf_*")):
        hit = False
        for f in sorted(glob.glob(os.path.join(d, "agent-*.jsonl")))[:2]:
            try:
                if "ab_test_fidelity" in open(f).read().replace("\\/", "/"):
                    hit = True; break
            except Exception:
                pass
        if hit:
            dirs.append(d)
    return sorted(dirs, key=lambda d: os.path.getmtime(os.path.join(d, "journal.jsonl")))

def _find_fidelity_wf():
    """Newest single fidelity/benchmark workflow dir (back-compat); prefer _fidelity_wf_dirs()."""
    ds = _fidelity_wf_dirs()
    return ds[-1] if ds else None

WF_CACHE = os.path.join(ROOT, "benchmark", "workflow_results.json")


def _scan_workflow_transcripts():
    """Raw scan of the local Claude Code transcripts (dev host only). Merge workflow_results across
    ALL workflows that fed ab_test_fidelity, later runs overriding earlier for the same (shape, model)."""
    out = {}
    for d in _fidelity_wf_dirs():
        try:
            out.update(workflow_results(d))
        except Exception:
            pass
    return out


def workflow_results_merged():
    """Per-(shape, model) Workflow-regime results, PORTABLY.

    Prefers the committed cache `benchmark/workflow_results.json` so the ab_fidelity / 3way / 4way
    reports regenerate on ANY machine. Falls back to scanning local Claude Code transcripts, which
    exist only on the host that ran the Workflow A/B — that fallback is why these reports used to be
    un-reproducible on a fresh clone. Refresh the cache with scripts/export_workflow_results.py.
    """
    if os.path.isfile(WF_CACHE):
        try:
            raw = json.load(open(WF_CACHE)).get("results", {})
            out = {}
            for k, v in raw.items():
                sid, _, model = k.partition("|")
                if sid and model:
                    out[(sid, model)] = v
            if out:
                return out
        except Exception:
            pass
    return _scan_workflow_transcripts()

_ABF_PATH_RE = re.compile(r"ab_test_fidelity/(fable|opus)/([A-Za-z0-9_]+)")

def workflow_results(wf_dir):
    """{(shape_id, model): result-dict + out_tokens + cost_usd} from a workflow transcript dir.

    Identity (shape_id, model) comes from the OUTPUT PATH baked into each agent's prompt
    (experiments/ab_test_fidelity/{model}/{shape}/) — the authoritative A/B arm. We do NOT trust
    the journal 'result' record's `model` (it is None: added post-hoc in the JS `.then()`, so it is
    never recorded) nor the transcript `message.model` (always the parent session model, an
    artifact — verified across 1911 subagent messages, all opus). Token cost = that agent's
    transcript usage summed, priced at the arm's model."""
    from caddna_harness import CostMeter, Usage
    res_by_aid = {}
    for l in open(os.path.join(wf_dir, "journal.jsonl")):
        try: r = json.loads(l)
        except Exception: continue
        if r.get("type") == "result":
            res = r.get("result") or {}; aid = r.get("agentId") or res.get("agentId")
            if aid: res_by_aid[aid] = res
    out = {}
    for f in glob.glob(os.path.join(wf_dir, "agent-*.jsonl")):
        aid = os.path.basename(f)[6:-6]
        model = sid = None; usages = []; ot = 0
        for l in open(f):
            if model is None:
                mo = _ABF_PATH_RE.search(l.replace("\\/", "/"))
                if mo: model, sid = mo.group(1), mo.group(2)
            try: mm = json.loads(l)
            except Exception: continue
            u = (mm.get("message") or {}).get("usage") or mm.get("usage")
            if u:
                usages.append(u); ot += u.get("output_tokens", 0) or 0
        if not (model and sid):
            continue
        mk = "claude-opus-4-8" if model == "opus" else "claude-fable-5"
        m = CostMeter(mk)
        for u in usages:
            m.add(Usage(input_tokens=u.get("input_tokens", 0) or 0, output_tokens=u.get("output_tokens", 0) or 0,
                        cache_creation_input_tokens=u.get("cache_creation_input_tokens", 0) or 0,
                        cache_read_input_tokens=u.get("cache_read_input_tokens", 0) or 0))
        d = dict(res_by_aid.get(aid, {})); d["out_tokens"] = ot; d["cost_usd"] = m.cost_usd
        out[(sid, model)] = d
    return out

def _hull_iou(design_dir, shape_id, target):
    """Objective shape-fidelity via the PI's convex-hull method (scripts/hull_fidelity.py): project the
    design's oxDNA coords to a 2D meridian silhouette, convex-hull it, IoU vs the ideal outline.
    Sphere/ellipsoid/capsule use the REQUESTED proportions (a squished 'sphere' MUST fail — this is
    how the half-dome bug shows up); tube/cone use the design's MEASURED aspect (any length is a valid
    cylinder / apex-truncated frustum). Dome/paraboloid/vase/torus have no clean SoR target -> None.
    Returns (iou, topbot_sym) or None; never raises."""
    ox = os.path.join(design_dir, "design.oxdna")
    if not os.path.isfile(ox):
        return None
    try:
        if SCRIPTS not in sys.path: sys.path.insert(0, SCRIPTS)
        import hull_fidelity as hf
        s = shape_id.lower()
        if s.startswith("sphere"):
            shape, aspect, measure = "sphere", 1.0, False
        elif s.startswith("ellip"):
            ax = (target or {}).get("axes_nm") or []
            aspect = (max(ax) / min(ax)) if (ax and min(ax) > 0) else 2.0
            shape, measure = "ellipsoid", False
        elif s.startswith("tube"):
            shape, aspect, measure = "cylinder", None, True
        elif "capsule" in s:
            shape, aspect, measure = "capsule", 1.0, False
        elif "cone" in s:
            shape, aspect, measure = "cone", None, True
        else:
            return None
        P = hf.load(ox)
        if len(P) < 20:
            return None
        d = hf.design_norm(hf.side_silhouette(P))
        if measure:
            aspect = max((d[:, 1].max() - d[:, 1].min()) / (abs(d[:, 0]).max() or 1.0), 0.5)
        t = hf.target_unit(shape, aspect, base_sign=-1)
        return hf.iou_sym(hf.hull_poly(d), hf.hull_poly(t))
    except Exception:
        return None

def adapter_ab_fidelity():
    corpus = {c["id"]: c for c in json.load(open(os.path.join(SCRIPTS, "ab_corpus.json")))}
    root = os.path.join(ROOT, "experiments", "ab_test_fidelity")
    results = workflow_results_merged()
    MODLAB = {"fable": "Fable-5", "opus": "Opus-4.8"}
    shapes = sorted({sid for (sid, m) in results} |
                    ({d for d in os.listdir(os.path.join(root, "opus"))} if os.path.isdir(os.path.join(root, "opus")) else set()))
    manifest = []
    for sid in shapes:
        meta = corpus.get(sid, {})
        for model in ("fable", "opus"):
            d = os.path.join(root, model, sid)
            res = results.get((sid, model), {})
            dt = _pick(os.path.join(d, "design.top"), os.path.join(d, "init.top"))
            dc = _pick(os.path.join(d, "design.oxdna"), os.path.join(d, "init.conf"))
            rt = _pick(os.path.join(d, "relaxed.top"), dt)
            rc = _pick(os.path.join(d, "relaxed.conf"), os.path.join(d, "min_last.conf"), os.path.join(d, "last_conf.dat"))
            if not (dt or res):
                continue
            scaf, nnt = scaffold_len_from_top(dt) if dt else (res.get("n_nt"), res.get("n_nt"))
            sch = _pick(os.path.join(d, "schematic.png"))
            design = render_structure(dt, dc, os.path.join(CACHE, "abf_%s_%s_prod.png" % (sid, model))) if (dt and dc) else None
            relax = render_structure(rt, rc, os.path.join(CACHE, "abf_%s_%s_relax.png" % (sid, model))) if (rt and rc and rc != dc) else None
            if res:
                tok = "%s tok<br><span class='sub'>$%.2f</span>" % (res.get("out_tokens", "?"), res.get("cost_usd", 0))
            else:
                tok = "not recorded"
            full = res.get("used_full_flag"); sil = res.get("silhouette_matches_target"); lvl = res.get("success_level", "?")
            hi = _hull_iou(d, sid, meta.get("target", {})) if (dt and dc) else None
            iou_tag = ""
            if hi is not None:
                col = "#1a7f37" if hi[0] >= 0.75 else ("#9a6700" if hi[0] >= 0.6 else "#b3261e")
                iou_tag = " &middot; <b style='color:%s'>hull-IoU %.2f</b>" % (col, hi[0])
            note = "%s &middot; %s &middot; %s%s%s%s" % (
                MODLAB[model], meta.get("difficulty", ""), lvl,
                (" &middot; --full" if full else (" &middot; NO --full" if full is False else "")),
                (" &middot; silhouette&#10003;" if sil else (" &middot; silhouette&#10007;" if sil is False else "")),
                iou_tag)
            if res.get("shape_fidelity_note"):
                note += "<br><span class='sub'>%s</span>" % str(res["shape_fidelity_note"])[:120]
            manifest.append({
                "group": "%s  &mdash;  %s" % (sid, meta.get("prompt", "")),
                "trial": "A/B-fidelity &middot; %s &middot; %s" % (MODLAB[model], sid),
                "notes": note, "prompt": meta.get("prompt", ""), "token_cost": tok,
                "scaffold_nt": scaf, "n_nt": nnt, "schematic": sch, "design": design, "relaxed": relax,
            })
    cav = COLS_DOC + ["<b>This report</b>: the Fable-vs-Opus A/B RERUN on the curved (surface-of-revolution) shapes with the "
                      "whole-object <code>--full</code> fidelity fix integrated into the pipeline (2026-07-15). Separate from the "
                      "original A/B (<code>experiments/ab_test/</code>, preserved). Token cost IS metered here (per-agent "
                      "transcripts; Fable-5 is the premium tier at 2&times; Opus/token, so equal work costs Fable ~2&times;). "
                      "Flat &amp; polyhedral shapes are unaffected by the fix and remain in the original A/B.",
                      "<b>hull-IoU</b> (in Trial&middot;notes) is the OBJECTIVE shape-fidelity score from the PI's convex-hull "
                      "method (<code>scripts/hull_fidelity.py</code>): the design's 3D coords projected to a 2D meridian "
                      "silhouette, convex-hulled, IoU vs the ideal outline. Sphere/ellipsoid/capsule are scored at their "
                      "REQUESTED proportions (so the old half-dome would score ~0.43 vs a full ball's ~0.83); tube/cone use the "
                      "design's own aspect (any length is a valid cylinder / apex-truncated frustum). "
                      "<span style='color:#1a7f37'>green &ge;0.75</span>, "
                      "<span style='color:#9a6700'>amber 0.60&ndash;0.75</span>, "
                      "<span style='color:#b3261e'>red &lt;0.60</span>. Dome/paraboloid/vase/torus have no clean SoR target &rarr; "
                      "agent self-report only."]
    return manifest, ("Fable-5 vs Opus-4.8 &mdash; shape-fidelity A/B (curved shapes, --full fix)",
                      "Rerun of the curved A/B with the whole-object emitter fix integrated. Original A/B preserved separately. caDNAgentic %s." % TODAY,
                      cav, "report_ab_fidelity_%s" % TODAY)

# ----------------------------------------------------------------------------- CLI
def _sonnet_costs():
    """{shape_id: row} for Sonnet from the lean headless runner (ab_results.jsonl), last-wins."""
    p = os.path.join(ROOT, "experiments", "ab_test_fidelity", "ab_results.jsonl")
    out = {}
    if os.path.exists(p):
        for l in open(p):
            l = l.strip()
            if not l:
                continue
            try:
                r = json.loads(l)
            except Exception:
                continue
            if r.get("model") == "claude-sonnet-5" and r.get("shape_id"):
                out[r["shape_id"]] = r
    return out


def _qwen_results():
    """{shape_id: row} for the local Qwen run (ollama_results.jsonl), last-wins."""
    p = os.path.join(ROOT, "experiments", "ab_test_fidelity", "ollama_results.jsonl")
    out = {}
    if os.path.exists(p):
        for l in open(p):
            l = l.strip()
            if not l:
                continue
            try:
                r = json.loads(l)
            except Exception:
                continue
            if r.get("model_tag") == "ollama_qwen3_4b" and r.get("shape_id"):
                out[r["shape_id"]] = r
    return out


_VTAG = {"PASS": "<b style='color:#1a7f37'>size&#10003;</b>",
         "SIZE_OFF": "<b style='color:#9a6700'>size-off</b>",
         "FAIL": "<b style='color:#b3261e'>fail</b>"}


def _model_row(sid, meta, model, mlab, root, wf, scost, qcost, scores):
    """One (shape, model) row for the itemized report. Design is a real oxDNA render where a design
    exists; relaxed where the MD batch has run. Cost source depends on the model's run regime."""
    d = os.path.join(root, model, sid)
    dt = _pick(os.path.join(d, "design.top"))
    dc = _pick(os.path.join(d, "design.oxdna"))
    rt = _pick(os.path.join(d, "relaxed.top"), dt)
    rc = _pick(os.path.join(d, "relaxed.conf"), os.path.join(d, "min_last.conf"))
    scaf, nnt = scaffold_len_from_top(dt) if dt else (None, None)
    sch = _pick(os.path.join(d, "schematic.png"))
    design = render_structure(dt, dc, os.path.join(CACHE, "abf_%s_%s_prod.png" % (sid, model))) if (dt and dc) else None
    relax = render_structure(rt, rc, os.path.join(CACHE, "abf_%s_%s_relax.png" % (sid, model))) if (rt and rc and rc != dc) else None
    extra = ""
    if model == "sonnet":
        r = scost.get(sid, {})
        tok = ("%s tok<br><span class='sub'>$%.3f &middot; headless</span>" % (r.get("output_tokens", "?"), r.get("cost_usd") or 0)) if r.get("cost_metered") else "<span class='na'>n/a</span>"
    elif model == "ollama_qwen3_4b":
        r = qcost.get(sid, {})
        if r:
            tok = "local &middot; free<br><span class='sub'>%s turns &middot; %ss</span>" % (r.get("turns", "?"), int(r.get("wall_s", 0) or 0))
            extra = " &middot; %s" % ("built a design" if r.get("design_ok") else "%d tool calls, narrated" % (r.get("tool_calls", 0) or 0))
        else:
            tok = "<span class='na'>local &middot; pending</span>"
    else:
        r = wf.get((sid, model), {})
        tok = ("%s tok<br><span class='sub'>$%.2f &middot; Workflow</span>" % (r.get("out_tokens", "?"), r.get("cost_usd") or 0)) if r else "<span class='na'>n/a</span>"
    sc = scores.get(sid, {}).get(model, {})
    iou = sc.get("iou")
    ioutag = ""
    if iou is not None:
        col = "#1a7f37" if iou >= 0.75 else ("#9a6700" if iou >= 0.6 else "#b3261e")
        ioutag = " &middot; <b style='color:%s'>hull-IoU %.2f</b>" % (col, iou)
    note = "%s &middot; %s &middot; %s%s%s" % (mlab, meta.get("difficulty", ""),
                                               _VTAG.get(sc.get("struct_verdict"), ""), ioutag, extra)
    return {"group": "%s  &mdash;  %s" % (sid, meta.get("prompt", "")),
            "trial": "%s &middot; %s" % (mlab, sid),
            "notes": note, "prompt": meta.get("prompt", ""), "token_cost": tok,
            "scaffold_nt": scaf, "n_nt": nnt, "schematic": sch, "design": design, "relaxed": relax}


def _itemized(MODELS, stem, title, subtitle, extra_cav):
    """Parameterized itemized report over MODELS = [(dir_key, label), ...], one row per (shape, model)."""
    corpus = {c["id"]: c for c in json.load(open(os.path.join(SCRIPTS, "ab_corpus.json")))}
    root = os.path.join(ROOT, "experiments", "ab_test_fidelity")
    wf = workflow_results_merged()
    scost = _sonnet_costs()
    qcost = _qwen_results()
    try:
        scores = json.load(open(os.path.join(root, "score_3way.json")))["results"]
    except Exception:
        scores = {}
    # shape set = intersection of the FRONTIER model dirs (qwen may lag / never build a given shape)
    frontier = [m for m, _ in MODELS if m in ("opus", "fable", "sonnet")]
    dirs = {m: set(os.listdir(os.path.join(root, m))) for m in frontier if os.path.isdir(os.path.join(root, m))}
    shapes = sorted(set.intersection(*dirs.values())) if dirs else []
    shapes = [s for s in shapes if s in corpus]
    manifest = []
    for sid in shapes:
        meta = corpus.get(sid, {})
        for model, mlab in MODELS:
            manifest.append(_model_row(sid, meta, model, mlab, root, wf, scost, qcost, scores))
    return manifest, (title, subtitle, COLS_DOC + extra_cav, stem)


_CAV_COST = ("<b>Token-cost regimes differ &mdash; do NOT compare $ across them.</b> Opus/Fable were the in-session "
             "run (cost reconstructed from per-agent transcripts, tagged <i>Workflow</i>, ~$5&ndash;10/design); Sonnet "
             "was the headless runner (metered $, tagged <i>headless</i>, ~$0.3&ndash;0.5/design); Qwen3-4b ran LOCALLY "
             "(no $ &mdash; wall-clock + turns shown instead). The regime, not the model, drives the absolute dollars.")
_CAV_IOU = ("<b>hull-IoU</b> (in Trial&middot;notes) is the objective convex-hull shape-fidelity score for the "
            "surface-of-revolution shapes (<code>scripts/hull_fidelity.py</code>): "
            "<span style='color:#1a7f37'>green &ge;0.75</span>, <span style='color:#9a6700'>amber 0.60&ndash;0.75</span>, "
            "<span style='color:#b3261e'>red &lt;0.60</span>. n/a for mesh/raster/chimera classes.")


def adapter_3way():
    return _itemized(
        [("opus", "Opus-4.8"), ("fable", "Fable-5"), ("sonnet", "Sonnet-5")],
        "report_3way_%s" % TODAY,
        "Opus-4.8 vs Fable-5 vs Sonnet-5 &mdash; full itemized design report (88 shapes &times; 3 models)",
        "Every shape, every model, the 7 fixed columns. Companion to the three-way scorecard. caDNAgentic %s." % TODAY,
        ["<b>This report</b>: the full 88-shape corpus built by all three models, one row per (shape, model); "
         "every DNA-origami-design cell is a real oxDNA render.", _CAV_COST, _CAV_IOU])


def adapter_4way():
    return _itemized(
        [("opus", "Opus-4.8"), ("fable", "Fable-5"), ("sonnet", "Sonnet-5"), ("ollama_qwen3_4b", "Qwen3-4b (local)")],
        "report_4way_%s" % TODAY,
        "Opus-4.8 vs Fable-5 vs Sonnet-5 vs Qwen3-4b &mdash; full itemized design report (88 shapes &times; 4 models)",
        "Every shape, every model INCLUDING a local 4B model, the 7 fixed columns. One shape per page. caDNAgentic %s." % TODAY,
        ["<b>This report</b>: the full 88-shape corpus across four models &mdash; three frontier agents plus a LOCAL "
         "qwen3:4b run through the same harness. A 'no design' Qwen cell is the honest result (the 4B model narrates "
         "instead of calling tools); its notes show tool-calls + wall-clock. MD is run for every built design.",
         _CAV_COST, _CAV_IOU])


ADAPTERS = {"ab": adapter_ab, "fidelity": adapter_fidelity, "permute": adapter_permute,
            "ab_fidelity": adapter_ab_fidelity, "3way": adapter_3way, "4way": adapter_4way}

def run(which):
    print("== building %s report ==" % which)
    manifest, (title, subtitle, cav, stem) = ADAPTERS[which]()
    print("  %d rows" % len(manifest))
    # PI rule: the itemized reports start each shape on a fresh page.
    return build_report(manifest, title, subtitle, cav, stem, page_break_group=(which in ("3way", "4way")))

if __name__ == "__main__":
    exp = sys.argv[sys.argv.index("--experiment")+1] if "--experiment" in sys.argv else "all"
    todo = list(ADAPTERS) if exp == "all" else [exp]
    made = [run(w) for w in todo]
    print("done:", [os.path.basename(m) for m in made if m])
