#!/usr/bin/env python3
"""report_single -- the CANONICAL caDNAgentic design-infographic for ONE design, standalone.

Faithful reproduction of the fixed report format the PI codified in scripts/design_infographic.py
(2026-07-13) so it is reproducible instead of living in memory. ONE row, columns in this FIXED order:

  1. Trial / notes  -- trial name + one-line note (verdict / model choice)
  2. Prompt         -- the verbatim natural-language request
  3. Token cost     -- LLM generation cost (output tok · $ Opus-equiv), or an honest N/A
  4. bp (scaffold)  -- SCAFFOLD strand length in nt ONLY (single longest strand); ds ~total shown as a
                       sub-line, never double-counting the staple-hybridized dsDNA
  5. Schematic      -- the goal shape (ideal surface-of-revolution or target polyhedron)
  6. DNA-origami    -- the as-designed structure rendered from its oxDNA coordinates
  7. Relaxed        -- the oxDNA-MD-relaxed structure (or an explicit "MD not run")

Rendered as a collision-free HTML table with base64-embedded images, so the page is self-contained.
Standalone changes vs the repo script: the structure render is an in-package matplotlib render of the
oxDNA coordinates (no collage_bunny / repo dependency), the report is written next to the design, and
the PDF step (headless Chrome) is OPTIONAL -- the HTML (the deliverable the "report on it" convention
opens) is always written. Pure Python + numpy + matplotlib.

Public API (unchanged for callers):
    build_report(design_dir, prompt='', shape='', fidelity=None, token=None, trial=None, notes=None,
                 out_html=None, model=None) -> {'html', 'pdf', 'png', 'scaffold_nt', 'n_nt'}
"""
import os
import base64
import datetime
import tempfile

TODAY = None  # stamped at call time (Date.now() is fine here — not a resumable workflow)

# fixed column documentation, verbatim from the canonical format
BP_RULE = ("<b>bp (scaffold only)</b>: the single longest strand in nt. Staples that hybridize to the "
           "scaffold form dsDNA but are the SAME base pairs &mdash; not double-counted.")
COLS_DOC = [
    "<b>Trial &middot; notes</b>: experiment &middot; shape &middot; trial, plus a one-line note (verdict / model choice).",
    "<b>Prompt</b>: the verbatim natural-language request that produced the design.",
    "<b>Token cost</b>: LLM output tokens &middot; Opus-equivalent $ for generating this design (where metered).",
    BP_RULE,
    "<b>Schematic</b>: the goal shape (ideal surface-of-revolution or target mesh) &mdash; what was asked for.",
    "<b>DNA-origami design</b>: the as-designed structure rendered from its oxDNA coordinates.",
    "<b>Relaxed</b>: the same structure after oxDNA molecular-dynamics relaxation (or 'MD not run').",
]

_POLY = {"tetrahedron", "cube", "hexahedron", "octahedron", "dodecahedron", "icosahedron", "cuboctahedron"}


# ----------------------------------------------------------------------------- data
def scaffold_len_from_top(top):
    """bp the PI asked for: the SINGLE longest strand (the scaffold) in nt, plus the total nt from the
    header -- NOT the doubled dsDNA count. oxDNA .top: line1='<N> <n_strands>'; each row='<strand> ..'."""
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


def _pick(*cands):
    for c in cands:
        if c and os.path.exists(c) and os.path.getsize(c) > 40:
            return c
    return None


def _b64(path, maxw=220):
    """Embed a PNG as a data URI, downsampled to maxw px (Pillow optional)."""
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


# ----------------------------------------------------------------------------- renders
def ideal_profile(shape, R=10.0):
    """Ideal surface-of-revolution profile r(z) for the SCHEMATIC (goal-shape) column."""
    import numpy as np
    s = shape.lower()
    if "ellip" in s:
        a = 2.0; z = np.linspace(-a * R, a * R, 48); r = R * np.sqrt(np.maximum(1 - (z / (a * R)) ** 2, 0))
    elif "capsule" in s:
        L = 1.4 * R; z = np.linspace(-L - R, L + R, 64)
        r = np.where(np.abs(z) <= L, R, np.sqrt(np.maximum(R * R - (np.abs(z) - L) ** 2, 0)))
    elif "cyl" in s or "tube" in s:
        L = 2.0 * R; z = np.linspace(-L, L, 40); r = np.full_like(z, R)
    elif "cone" in s:
        H = 2.2 * R; z = np.linspace(0, H, 44); r = R * np.maximum(1 - z / H, 0)
    elif "parab" in s:
        H = 2.0 * R; z = np.linspace(0, H, 44); r = R * np.sqrt(np.maximum(z / H, 0))
    else:  # sphere (default)
        z = np.linspace(-R, R, 44); r = np.sqrt(np.maximum(R * R - z * z, 0))
    return z, r


def render_ideal(shape, out, color="#7fb3ff"):
    """Solid-revolved ideal schematic for curved shapes (matches the reference fidelity-render style)."""
    import numpy as np, matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    z, r = ideal_profile(shape)
    th = np.linspace(0, 2 * np.pi, 60); Z, T = np.meshgrid(z, th); Rr = np.tile(r, (len(th), 1))
    fig = plt.figure(figsize=(2.6, 2.6)); ax = fig.add_subplot(111, projection="3d")
    ax.plot_surface(Rr * np.cos(T), Rr * np.sin(T), Z, color=color, alpha=0.92, linewidth=0, shade=True)
    m = max(abs(z).max(), r.max()) or 1
    ax.set_xlim(-m, m); ax.set_ylim(-m, m); ax.set_zlim(z.min(), z.max())
    ax.set_box_aspect((1, 1, (z.max() - z.min()) / (2 * m) + 0.01)); ax.axis("off"); ax.view_init(elev=12, azim=35)
    fig.subplots_adjust(0, 0, 1, 1); fig.savefig(out, dpi=100, facecolor="white"); plt.close(fig)
    return out if os.path.exists(out) else None


def render_polyhedron_schematic(kind, out, color="#7fb3ff"):
    """Goal-shape schematic for a faceted target: the ideal polyhedron surface."""
    try:
        import numpy as np, matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection
        from . import polyhedra
        V, F = polyhedra.polyhedron(kind, R=10.0)
        V = np.asarray(V, float)
        polys = [[V[i] for i in f] for f in F]
        fig = plt.figure(figsize=(2.6, 2.6)); ax = fig.add_subplot(111, projection="3d")
        pc = Poly3DCollection(polys, facecolor=color, edgecolor="#33507a", alpha=0.92, linewidths=0.6)
        ax.add_collection3d(pc)
        m = float(np.abs(V).max()) or 1
        ax.set_xlim(-m, m); ax.set_ylim(-m, m); ax.set_zlim(-m, m); ax.set_box_aspect((1, 1, 1))
        ax.axis("off"); ax.view_init(elev=16, azim=35)
        fig.subplots_adjust(0, 0, 1, 1); fig.savefig(out, dpi=100, facecolor="white"); plt.close(fig)
        return out if os.path.exists(out) else None
    except Exception:
        return None


def render_bundle_schematic(out, n=6, color="#7fb3ff"):
    """Goal-shape schematic for a helix bundle / lattice: n parallel duplex rods (NOT a sphere)."""
    try:
        import numpy as np, matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig = plt.figure(figsize=(2.6, 2.6)); ax = fig.add_subplot(111, projection="3d")
        th = np.linspace(0, 2 * np.pi, 20); z = np.linspace(0, 6, 30)
        # hexagonal-ish packing of n rods
        import math
        for i in range(n):
            ang = 2 * math.pi * i / max(n, 1)
            cx, cy = (0.0, 0.0) if i == 0 and n <= 1 else (1.5 * math.cos(ang), 1.5 * math.sin(ang))
            Z, T = np.meshgrid(z, th)
            ax.plot_surface(cx + 0.5 * np.cos(T), cy + 0.5 * np.sin(T), Z, color=color, alpha=0.9,
                            linewidth=0, shade=True)
        ax.set_box_aspect((1, 1, 2)); ax.axis("off"); ax.view_init(elev=18, azim=30)
        fig.subplots_adjust(0, 0, 1, 1); fig.savefig(out, dpi=100, facecolor="white"); plt.close(fig)
        return out if os.path.exists(out) else None
    except Exception:
        return None


def _load_conf(conf):
    import numpy as np
    P, S = [], []
    for l in open(conf).read().splitlines()[3:]:
        p = l.split()
        if len(p) >= 3:
            try:
                P.append([float(p[0]), float(p[1]), float(p[2])])
            except Exception:
                pass
    return np.asarray(P) if P else None


def _strand_ids(top, n):
    ids = []
    try:
        with open(top) as f:
            next(f, None)
            for line in f:
                p = line.split()
                if p:
                    ids.append(int(p[0]))
    except Exception:
        pass
    return ids if len(ids) == n else None


def render_structure(top, conf, out):
    """In-package as-designed / relaxed render from oxDNA coordinates (no collage_bunny). The single
    longest strand (scaffold) is drawn in blue, staples in a warm hue, so the design reads at a glance."""
    if os.path.exists(out) and os.path.getsize(out) > 2500:
        return out
    if not (top and conf and os.path.exists(top) and os.path.exists(conf)):
        return None
    try:
        import numpy as np, matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        P = _load_conf(conf)
        if P is None or len(P) < 4 or not np.isfinite(P).all():
            return None
        C = P - P.mean(0)
        ids = _strand_ids(top, len(P))
        fig = plt.figure(figsize=(2.6, 2.6)); ax = fig.add_subplot(111, projection="3d")
        if ids:
            from collections import Counter
            scaf = Counter(ids).most_common(1)[0][0]
            mask = np.array([i == scaf for i in ids])
            ax.scatter(C[mask, 0], C[mask, 1], C[mask, 2], s=1.2, c="#2b6cb0", depthshade=True)
            ax.scatter(C[~mask, 0], C[~mask, 1], C[~mask, 2], s=0.8, c="#e08a3c", alpha=0.7, depthshade=True)
        else:
            ax.scatter(C[:, 0], C[:, 1], C[:, 2], s=1.0, c="#2b6cb0", depthshade=True)
        m = float(np.abs(C).max()) or 1
        ax.set_xlim(-m, m); ax.set_ylim(-m, m); ax.set_zlim(-m, m); ax.set_box_aspect((1, 1, 1))
        ax.axis("off"); ax.view_init(elev=16, azim=35)
        fig.subplots_adjust(0, 0, 1, 1); fig.savefig(out, dpi=100, facecolor="white"); plt.close(fig)
        return out if os.path.exists(out) and os.path.getsize(out) > 2500 else None
    except Exception:
        return None


# ----------------------------------------------------------------------------- HTML (canonical 7-col)
def _find_browser():
    import shutil
    env = os.environ.get("CADDNA_CHROME")
    if env and os.path.exists(env):
        return env
    for c in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge"):
        if shutil.which(c):
            return shutil.which(c)
    for app in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                "/Applications/Chromium.app/Contents/MacOS/Chromium",
                "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"):
        if os.path.exists(app):
            return app
    return None


_CSS = """<style>
 @page { size: A4 landscape; margin: 10mm 8mm 12mm; }
 * { box-sizing: border-box; }
 body { font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif; color:#1a1a1a; margin:0; font-size:10px; padding:14px 18px; }
 h1 { font-size:19px; color:#12335c; margin:0 0 2px; }
 .sub2 { color:#555; font-size:11px; margin:0 0 6px; }
 .caveat { background:#eef3fb; border-left:4px solid #12335c; padding:7px 12px; border-radius:4px; margin:6px 0 10px; font-size:10px; }
 .caveat ul { margin:3px 0 0; padding-left:18px; } .caveat li { margin:1px 0; }
 table { border-collapse:collapse; width:100%; table-layout:fixed; }
 col.c-trial{width:14%} col.c-prompt{width:15%} col.c-tok{width:8%} col.c-bp{width:7%}
 col.c-img{width:18.66%}
 thead th { background:#12335c; color:#fff; text-align:left; padding:5px 6px; font-size:9.5px; }
 td { border:1px solid #dde3ec; padding:5px 6px; vertical-align:top; }
 td.trial { font-size:9.6px; color:#12335c; }
 td.prompt { font-size:9.4px; color:#233; font-style:italic; }
 td.tok { font-size:9.4px; font-weight:600; color:#7a4d00; }
 td.bp { font-size:10px; color:#1a5b34; text-align:center; }
 td.img { text-align:center; padding:3px; }
 td.img img { max-width:100%; max-height:170px; border:1px solid #e2e7ee; border-radius:4px; }
 .na { color:#b33; font-size:9px; font-style:italic; }
 .notes { color:#666; font-size:9px; font-style:normal; }
 .sub { color:#888; font-size:8px; }
 .foot { color:#888; font-size:8.5px; margin-top:10px; }
</style>"""

_THEAD = ('<table><colgroup><col class="c-trial"><col class="c-prompt"><col class="c-tok">'
          '<col class="c-bp"><col class="c-img"><col class="c-img"><col class="c-img"></colgroup>'
          '<thead><tr><th>Trial &middot; notes</th><th>Prompt</th><th>Token cost</th>'
          '<th>bp (scaffold&nbsp;only)</th><th>Schematic (goal)</th><th>DNA-origami design</th>'
          '<th>Relaxed (oxDNA MD)</th></tr></thead><tbody>')


def _row_html(row):
    def imgcell(path, na):
        u = _b64(path)
        return ('<img src="%s">' % u) if u else ('<span class="na">%s</span>' % na)
    scaf, nnt = row.get("scaffold_nt"), row.get("n_nt")
    bp = ("<b>%s</b> nt" % scaf) if scaf else "&mdash;"
    bp_sub = ("<br><span class='sub'>ds ~%s nt total</span>" % nnt) if nnt else ""
    notes = row.get("notes") or ""
    return ("<tr>"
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
                bp, bp_sub,
                imgcell(row.get("schematic"), "n/a"),
                imgcell(row.get("design"), "no design"),
                imgcell(row.get("relaxed"), "MD not run")))


def _build_html(rows, title, subtitle, caveats, out_html, make_pdf=True):
    cav = "".join("<li>" + c + "</li>" for c in caveats)
    html = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>' + title + '</title>'
            + _CSS + '</head><body>'
            + '<h1>' + title + '</h1>'
            + '<p class="sub2">' + subtitle + '</p>'
            + '<div class="caveat"><b>How to read every row</b> &mdash; columns are fixed across all '
              'caDNAgentic reports:<ul>' + cav + '</ul></div>'
            + _THEAD + "".join(_row_html(r) for r in rows) + '</tbody></table>'
            + '<p class="foot">caDNAgentic &middot; design-infographic &middot; ' + TODAY
            + ' &middot; bp = single scaffold strand (staple-hybridized dsDNA NOT double-counted).</p>'
            + '</body></html>')
    with open(out_html, "w") as f:
        f.write(html)
    out_pdf = None
    if make_pdf:
        browser = _find_browser()
        if browser:
            import subprocess
            pdf = os.path.splitext(out_html)[0] + ".pdf"
            try:
                subprocess.run([browser, "--headless", "--disable-gpu", "--no-sandbox",
                                "--no-pdf-header-footer", "--print-to-pdf=" + pdf, "file://" + out_html],
                               capture_output=True, text=True, timeout=120)
                if os.path.exists(pdf) and os.path.getsize(pdf) > 3000:
                    out_pdf = pdf
            except Exception:
                pass
    return out_html, out_pdf


# ----------------------------------------------------------------------------- single-design adapter
def build_report(design_dir, prompt="", shape="", fidelity=None, token=None, trial=None, notes=None,
                 out_html=None, model=None):
    """The nominal caDNAgentic report on ONE design dir, in the canonical fixed 7-column format:
    Trial·notes | Prompt | Token cost | bp (scaffold) | Schematic (goal) | Design | Relaxed. Fills
    what exists and honestly marks what's missing ("no design" / "MD not run"). Writes a self-contained
    HTML next to the design (+ a PDF if a Chromium-family browser is present)."""
    global TODAY
    TODAY = datetime.date.today().isoformat()
    d = os.path.abspath(design_dir)
    stem = os.path.basename(d.rstrip("/")) or "design"
    cache = tempfile.mkdtemp(prefix="cadreport_")

    top = _pick(os.path.join(d, "design.top"), os.path.join(d, "chimera.top"))
    conf = _pick(os.path.join(d, "design.oxdna"), os.path.join(d, "chimera.oxdna"),
                 os.path.join(d, "design.conf"), os.path.join(d, "chimera.conf"))
    scaf, nnt = scaffold_len_from_top(top) if top else (None, None)

    # 5. schematic (goal shape): polyhedron target if faceted, else the ideal SoR profile
    sk = (shape or "").lower().split("_")[0]
    if sk in _POLY:
        sch = render_polyhedron_schematic(sk, os.path.join(cache, "ideal.png"))
    elif sk in ("bundle", "lattice", "rectangle", "sheet", "block", "cuboid", "helix"):
        n = 6
        try:
            import re as _re
            m = _re.search(r"(\d+)\s*[- ]?helix", prompt or "")
            if m:
                n = int(m.group(1))
        except Exception:
            pass
        sch = render_bundle_schematic(os.path.join(cache, "ideal.png"), n=n)
    else:
        sch = render_ideal(shape or "sphere", os.path.join(cache, "ideal.png"))
    # 6. as-designed model  7. relaxed model (only if MD has been run)
    design = render_structure(top, conf, os.path.join(cache, "design.png")) if (top and conf) else None
    rt = _pick(os.path.join(d, "relaxed.top"), top)
    rc = _pick(os.path.join(d, "relaxed.conf"), os.path.join(d, "relax_last.conf"),
               os.path.join(d, "min_last.conf"))
    relaxed = render_structure(rt, rc, os.path.join(cache, "relax.png")) if (rt and rc) else None

    note = notes
    if note is None:
        bits = []
        if fidelity:
            bits.append("fidelity %s" % fidelity)
        bits.append("as-designed" if relaxed else "MD not run yet")
        note = " &middot; ".join(bits)
    row = {
        "trial": trial or ("%s &middot; %s" % (stem, (sk or "design"))),
        "notes": note,
        "prompt": prompt or "&mdash;",
        "token_cost": token or ("0 tok &middot; $0 &middot; native (no LLM)" if not model
                                else "n/a"),
        "scaffold_nt": scaf, "n_nt": nnt,
        "schematic": sch, "design": design, "relaxed": relaxed,
    }
    caveats = list(COLS_DOC) + [
        "<b>This report</b>: one freshly-generated design in the fixed caDNAgentic format; columns with "
        "no data yet are marked honestly (\"no design\" / \"MD not run\") rather than left blank."]
    title = "Design report &mdash; %s" % stem
    subtitle = ("One design, the nominal caDNAgentic format: prompt &rarr; schematic &rarr; as-designed "
                "&rarr; relaxed, with scaffold bp. %s." % TODAY)
    out_html = out_html or os.path.join(d, "report_%s.html" % stem)
    html, pdf = _build_html([row], title, subtitle, caveats, out_html)
    return {"ok": bool(html), "html": html, "pdf": pdf, "png": design,
            "scaffold_nt": scaf, "n_nt": nnt,
            "design_rendered": bool(design), "relaxed_rendered": bool(relaxed)}
