#!/usr/bin/env python3
"""report_single -- a minimal, self-contained per-design report/infographic.

Reads the standard native oxDNA layout for one design directory (design.oxdna +
design.top, or the chimera.* fallback), computes the two numbers the PI cares about
(total nucleotide count and the scaffold length = single longest strand), renders the
nucleotide point-cloud as projected 2D views, and emits ONE self-contained HTML page
with the PNG embedded as a base64 data URI.

Pure Python + matplotlib + numpy. No repo layout, no scripts/ shell-out, no network,
no headless-Chrome dependency (the multi-column PDF report in the original relied on
Chrome; this standalone version writes HTML directly).

Public API:
    build_report(design_dir, prompt='', shape='', fidelity=None, out_html=None)
        -> {'html': <path>, 'png': <path>}
"""
import os
import base64
import datetime

__all__ = ["build_report", "scaffold_len_from_top", "load_positions"]


# --------------------------------------------------------------------------- IO
def _pick(*cands):
    """First candidate path that exists and is non-trivial in size."""
    for c in cands:
        if c and os.path.exists(c) and os.path.getsize(c) > 40:
            return c
    return None


def scaffold_len_from_top(top):
    """(scaffold_nt, total_nt) from an oxDNA .top file.

    oxDNA topology format: line 1 = '<N_nucleotides> <n_strands>'; each subsequent
    row = '<strand_id> <base> <3'_neighbor> <5'_neighbor>'. The scaffold is the single
    LONGEST strand (in nt); the total is the header count (or the row count if absent).
    Returns (None, None) on any failure.
    """
    try:
        counts = {}
        total = None
        with open(top) as f:
            hdr = f.readline().split()
            if hdr:
                try:
                    total = int(hdr[0])
                except ValueError:
                    total = None
            rows = 0
            for line in f:
                p = line.split()
                if p:
                    counts[p[0]] = counts.get(p[0], 0) + 1
                    rows += 1
        scaf = max(counts.values()) if counts else None
        if total is None:
            total = rows or None
        return scaf, total
    except Exception:
        return None, None


def load_positions(conf):
    """Nx3 numpy array of nucleotide center-of-mass positions from a .oxdna/.conf file.

    oxDNA configuration format: 3 header lines (t=..., b=..., E=...), then one line per
    nucleotide with 15 floats; the first 3 are the position. Lines that don't parse as
    >=3 floats are skipped, so stray headers are tolerated. Returns an empty array on
    failure.
    """
    import numpy as np
    pts = []
    try:
        with open(conf) as f:
            for line in f:
                s = line.split()
                if len(s) < 3:
                    continue
                try:
                    xyz = (float(s[0]), float(s[1]), float(s[2]))
                except ValueError:
                    # header line (t = 0, b = .., E = ..) -> skip
                    continue
                pts.append(xyz)
    except Exception:
        return np.zeros((0, 3))
    return np.asarray(pts, dtype=float) if pts else np.zeros((0, 3))


# ----------------------------------------------------------------------- render
def render_views(P, out, color="#2b6cb0"):
    """Render the nucleotide cloud P (Nx3) as a 3D scatter plus 3 orthographic
    projections (XY / XZ / YZ) into a single PNG. Returns out or None."""
    import numpy as np
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d import Axes3D  # noqa: F401  (registers 3d projection)

    if P is None or len(P) == 0:
        return None

    # center + scale to oxDNA length units (1 unit ~= 0.8518 nm)
    c = P.mean(axis=0)
    Q = P - c
    span = float(np.abs(Q).max()) or 1.0

    fig = plt.figure(figsize=(8.0, 2.6), dpi=120)
    fig.patch.set_facecolor("white")

    ax0 = fig.add_subplot(1, 4, 1, projection="3d")
    ax0.scatter(Q[:, 0], Q[:, 1], Q[:, 2], s=2, c=color, alpha=0.55, linewidths=0)
    ax0.set_title("3D", fontsize=8)
    ax0.set_box_aspect((1, 1, 1))
    ax0.set_xlim(-span, span); ax0.set_ylim(-span, span); ax0.set_zlim(-span, span)
    ax0.view_init(elev=18, azim=35)
    ax0.set_xticks([]); ax0.set_yticks([]); ax0.set_zticks([])

    for idx, (i, j, lbl) in enumerate([(0, 1, "XY"), (0, 2, "XZ"), (1, 2, "YZ")], start=2):
        ax = fig.add_subplot(1, 4, idx)
        ax.scatter(Q[:, i], Q[:, j], s=2, c=color, alpha=0.55, linewidths=0)
        ax.set_title(lbl, fontsize=8)
        ax.set_aspect("equal", "box")
        ax.set_xlim(-span, span); ax.set_ylim(-span, span)
        ax.set_xticks([]); ax.set_yticks([])

    fig.tight_layout(pad=0.4)
    fig.savefig(out, dpi=120, facecolor="white")
    plt.close(fig)
    return out if (os.path.exists(out) and os.path.getsize(out) > 500) else None


def _b64_png(path):
    if not path or not os.path.exists(path):
        return None
    return "data:image/png;base64," + base64.b64encode(open(path, "rb").read()).decode()


def _esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


# ------------------------------------------------------------------------ HTML
_CSS = """<style>
 * { box-sizing: border-box; }
 body { font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif; color:#1a1a1a;
        margin:0; padding:28px; background:#f7f9fc; }
 .card { max-width:900px; margin:0 auto; background:#fff; border:1px solid #e2e7ee;
         border-radius:10px; padding:24px 28px; box-shadow:0 1px 4px rgba(20,50,90,.06); }
 h1 { font-size:20px; color:#12335c; margin:0 0 2px; }
 .sub2 { color:#666; font-size:12px; margin:0 0 16px; }
 .prompt { background:#eef3fb; border-left:4px solid #12335c; padding:10px 14px;
           border-radius:4px; font-style:italic; color:#233; font-size:13px; margin:0 0 16px; }
 .stats { display:flex; flex-wrap:wrap; gap:14px; margin:0 0 18px; }
 .stat { flex:1 1 140px; background:#f2f6fc; border:1px solid #dde6f3; border-radius:8px;
         padding:10px 14px; }
 .stat .k { font-size:10px; text-transform:uppercase; letter-spacing:.04em; color:#5a6b82; }
 .stat .v { font-size:20px; font-weight:700; color:#12335c; margin-top:2px; }
 .stat .u { font-size:11px; color:#7a8698; font-weight:400; }
 .fig img { max-width:100%; border:1px solid #e2e7ee; border-radius:6px; }
 .na { color:#b33; font-style:italic; }
 .foot { color:#8a94a3; font-size:10px; margin-top:16px; }
</style>"""


def _html_page(title, subtitle, prompt, shape, scaf, nnt, fidelity, img_uri):
    def stat(k, v, u=""):
        vv = v if v not in (None, "") else "<span class='na'>&mdash;</span>"
        uu = ("<span class='u'> %s</span>" % u) if (u and v not in (None, "")) else ""
        return "<div class='stat'><div class='k'>%s</div><div class='v'>%s%s</div></div>" % (k, vv, uu)

    stats = [
        stat("Nucleotides", nnt, "nt total"),
        stat("Scaffold", scaf, "nt (longest strand)"),
        stat("Shape", _esc(shape) if shape else None),
    ]
    if fidelity is not None:
        stats.append(stat("Fidelity", fidelity))

    prompt_html = ("<div class='prompt'>&ldquo;%s&rdquo;</div>" % _esc(prompt)) if prompt else ""
    fig_html = ("<div class='fig'><img src='%s' alt='nucleotide positions'></div>" % img_uri
                if img_uri else "<div class='fig na'>no coordinates to render</div>")

    return ("<!doctype html><html lang='en'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width, initial-scale=1'>"
            "<title>%s</title>%s</head><body><div class='card'>"
            "<h1>%s</h1><p class='sub2'>%s</p>%s"
            "<div class='stats'>%s</div>%s"
            "<p class='foot'>caDNAgentic &middot; report_single &middot; %s</p>"
            "</div></body></html>") % (
                _esc(title), _CSS, _esc(title), _esc(subtitle),
                prompt_html, "".join(stats), fig_html,
                datetime.date.today().isoformat())


# ------------------------------------------------------------------------- API
def build_report(design_dir, prompt="", shape="", fidelity=None, out_html=None):
    """Build a self-contained single-design HTML report + PNG.

    Reads design_dir/design.oxdna + design.top (falls back to chimera.*), computes the
    total nt count and scaffold length (longest strand), renders the nucleotide cloud as
    projected views, and writes a standalone HTML page with the PNG embedded.

    Returns {'html': <path or None>, 'png': <path or None>}.
    """
    d = os.path.abspath(design_dir)
    top = _pick(os.path.join(d, "design.top"), os.path.join(d, "chimera.top"))
    conf = _pick(os.path.join(d, "design.oxdna"), os.path.join(d, "chimera.oxdna"),
                 os.path.join(d, "design.conf"), os.path.join(d, "chimera.conf"))

    scaf, nnt = scaffold_len_from_top(top) if top else (None, None)
    stem = os.path.basename(d.rstrip(os.sep)) or "design"

    png = None
    if conf:
        P = load_positions(conf)
        png_path = os.path.join(d, "report_single_%s.png" % stem)
        png = render_views(P, png_path)

    if out_html is None:
        out_html = os.path.join(d, "report_single_%s.html" % stem)

    title = "Design report -- %s" % stem
    subtitle = ("One design, native oxDNA layout: prompt, resolved shape, scaffold length. %s"
                % datetime.date.today().isoformat())
    html = _html_page(title, subtitle, prompt, shape, scaf, nnt, fidelity, _b64_png(png))

    with open(out_html, "w") as f:
        f.write(html)

    return {"html": out_html, "png": png}


if __name__ == "__main__":
    import argparse
    import json
    ap = argparse.ArgumentParser(description="single-design oxDNA report/infographic")
    ap.add_argument("design_dir")
    ap.add_argument("--prompt", default="")
    ap.add_argument("--shape", default="")
    ap.add_argument("--fidelity", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    print(json.dumps(build_report(a.design_dir, prompt=a.prompt, shape=a.shape,
                                  fidelity=a.fidelity, out_html=a.out), indent=2))
