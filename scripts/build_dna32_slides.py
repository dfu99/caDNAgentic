#!/usr/bin/env python3
"""DNA32 Track B talk (10-15 min) — THESIS: coding agents as a mechanism to
FORMALIZE and SCALE automated DNA nanostructure design. The chimera science is
evidence/proof-of-capability. 16:9 PDF, one matplotlib figure per slide.
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SP = "/tmp/claude-1000/-home-dan-Documents-code-caDNAgentic/fa4d093e-5ff4-43da-a592-7e536ed50ae3/scratchpad"
def P(*a): return os.path.join(ROOT, *a)

NAVY = "#13315c"; BLUE = "#2f5b9c"; TEAL = "#2e8b57"; AMBER = "#e0a020"; RED = "#c8321e"
GREY = "#5b6572"; LIGHT = "#eef2f7"
W, H = 13.333, 7.5

def newslide():
    fig = plt.figure(figsize=(W, H), dpi=150); fig.patch.set_facecolor("white")
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    return fig, ax

def header(ax, title, tag=None):
    ax.add_patch(plt.Rectangle((0, 0.88), 1, 0.12, color=NAVY, zorder=1))
    ax.text(0.045, 0.94, title, color="white", fontsize=24, fontweight="bold", va="center", zorder=2)
    if tag:
        tc = {"FORMALIZE": TEAL, "SCALE": AMBER, "EVIDENCE": BLUE, "AUTONOMY": RED}.get(tag, BLUE)
        ax.add_patch(FancyBboxPatch((0.80, 0.905, ), 0.155, 0.05, boxstyle="round,pad=0.006,rounding_size=0.02",
                                    fc=tc, ec="none", zorder=3, mutation_aspect=0.5))
        ax.text(0.8775, 0.93, tag, color="white", fontsize=12, ha="center", va="center", fontweight="bold", zorder=4)
    ax.add_patch(plt.Rectangle((0.045, 0.028), 0.28, 0.006, color=AMBER))
    ax.text(0.955, 0.03, "caDNAgentic · DNA32 Track B", color=GREY, fontsize=9, ha="right", va="center")

def bullets(ax, items, x=0.05, y=0.78, dy=0.088, size=15):
    for it in items:
        raw = it[0] if isinstance(it, tuple) else 0
        lvl = raw if isinstance(raw, int) else 0
        txt = it[1] if isinstance(it, tuple) else it
        bold = isinstance(it, tuple) and len(it) > 2 and it[2]
        mark = "•" if lvl == 0 else "–"
        ax.text(x + lvl*0.035, y, mark, color=AMBER if lvl == 0 else GREY, fontsize=size, va="top", fontweight="bold")
        ax.text(x + 0.028 + lvl*0.035, y, txt, color=NAVY if lvl == 0 else GREY, fontsize=size, va="top",
                fontweight="bold" if bold else "normal")
        y -= dy * (1 + 0.55 * txt.count("\n"))
    return y

def place_image(fig, path, box):
    import matplotlib.image as mpimg
    x0, y0, x1, y1 = box; bw, bh = (x1-x0)*W, (y1-y0)*H
    img = mpimg.imread(path); ih, iw = img.shape[0], img.shape[1]; ar = iw/ih
    if ar > bw/bh: nw, nh = bw, bw/ar
    else: nh, nw = bh, bh*ar
    fx0 = x0 + ((x1-x0) - nw/W)/2; fy0 = y0 + ((y1-y0) - nh/H)/2
    a = fig.add_axes([fx0, fy0, nw/W, nh/H]); a.axis("off"); a.imshow(img); return a

def caption(ax, txt, y=0.05):
    ax.text(0.5, y, txt, color=GREY, fontsize=11, ha="center", va="center", style="italic")

def box(ax, x, y, w, h, text, fc, tc="white", fs=12, bold=True):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.008,rounding_size=0.02", fc=fc, ec="none"))
    ax.text(x+w/2, y+h/2, text, color=tc, fontsize=fs, ha="center", va="center", fontweight="bold" if bold else "normal")

# figures (real campaign data)
FIG3 = P("experiments/chimera_v0/figures/mol/collage_3stage_final.png")
COMBINED = P("experiments/chimera_v0/figures/mol/collage_hetero_combined.png")
DASH = P("figures/notrun_md_campaign_dashboard.png")

# standalone panels
YIELD = os.path.join(SP, "panel_yield.png"); SEAM = os.path.join(SP, "panel_seam.png")
def _panel_yield():
    f, a = plt.subplots(figsize=(7.2, 4.3))
    labs = ["Batch 1\n(pre-fix)", "Batch 2\n(screened)", "after\nAGENT FIX"]
    ran = [9, 28, 44]; tot = [55, 39, 44]; pct = [100*r/t for r, t in zip(ran, tot)]
    bars = a.bar(labs, pct, color=[RED, AMBER, TEAL])
    for b, r, t, p in zip(bars, ran, tot, pct):
        a.text(b.get_x()+b.get_width()/2, p+1.5, "%d/%d" % (r, t), ha="center", fontsize=15, fontweight="bold")
    a.set_ylabel("% of chimeras that ran oxDNA", fontsize=12); a.set_ylim(0, 114)
    a.set_title("Agent-found strand-ID fix → 100% run", fontsize=15, fontweight="bold", color=NAVY)
    for s in ["top", "right"]: a.spines[s].set_visible(False)
    a.tick_params(labelsize=11); f.tight_layout(); f.savefig(YIELD, dpi=150); plt.close(f)
def _panel_seam():
    f, a = plt.subplots(figsize=(7.2, 4.3))
    labs = ["curved\nsingle-shell", "two-body\nsplice", "multi-body\nsplice"]
    h = [0.4, 24, 32]; lab = ["0%", "24%", "32%"]; ns = [22, 25, 47]
    bars = a.bar(labs, h, color=[TEAL, AMBER, RED])
    for b, hh, l, nn in zip(bars, h, lab, ns):
        a.text(b.get_x()+b.get_width()/2, hh+0.9, "%s\n(n=%d)" % (l, nn), ha="center", fontsize=14, fontweight="bold")
    a.set_ylabel("mean % staples shed  (10⁶ steps)", fontsize=12); a.set_ylim(0, 40)
    a.set_title("The seam is the instability locus", fontsize=15, fontweight="bold", color=NAVY)
    for s in ["top", "right"]: a.spines[s].set_visible(False)
    a.tick_params(labelsize=11); f.tight_layout(); f.savefig(SEAM, dpi=150); plt.close(f)
_panel_yield(); _panel_seam()

pdf_path = os.path.join(SP, "DNA32_TrackB_caDNAgentic.pdf")
with PdfPages(pdf_path) as pdf:

    # 1 TITLE
    fig, ax = newslide(); ax.add_patch(plt.Rectangle((0, 0), 1, 1, color=NAVY))
    ax.add_patch(plt.Rectangle((0, 0), 1, 0.014, color=AMBER))
    ax.text(0.5, 0.70, "Coding Agents for", color="white", fontsize=40, fontweight="bold", ha="center")
    ax.text(0.5, 0.60, "DNA Nanostructure Design", color="white", fontsize=40, fontweight="bold", ha="center")
    ax.text(0.5, 0.485, "A mechanism to  formalize  and  scale  automated design",
            color=AMBER, fontsize=20, ha="center", style="italic")
    ax.text(0.5, 0.26, "Daniel Fu", color="white", fontsize=20, ha="center", fontweight="bold")
    ax.text(0.5, 0.20, "caDNAgentic", color="#9fb2cd", fontsize=14, ha="center")
    ax.text(0.5, 0.09, "DNA32  ·  Track B", color=AMBER, fontsize=15, ha="center", fontweight="bold")
    pdf.savefig(fig); plt.close(fig)

    # 2 PROBLEM
    fig, ax = newslide(); header(ax, "DNA nanostructure design doesn't scale")
    bullets(ax, [
        "Design today is artisanal and fragmented:",
        (1, "dozens of disjoint tools — cadnano, DAEDALUS, PERDIX, DNAxiS, talos, oxDNA…"),
        (1, "each needs expertise;  they don't interoperate"),
        (1, "the know-how (what works, what breaks) lives in people's heads"),
        (1, "validation is manual, one design at a time"),
        ("", "Throughput ≈ a handful of designs per expert-month.", True),
    ], y=0.76, dy=0.098, size=16)
    pdf.savefig(fig); plt.close(fig)

    # 3 THESIS
    fig, ax = newslide(); ax.add_patch(plt.Rectangle((0, 0), 1, 1, color=LIGHT))
    ax.add_patch(plt.Rectangle((0, 0.86), 1, 0.14, color=NAVY))
    ax.text(0.5, 0.93, "Thesis", color="white", fontsize=22, fontweight="bold", ha="center")
    ax.text(0.5, 0.72, "A coding agent is a mechanism to", color=NAVY, fontsize=23, ha="center")
    ax.text(0.5, 0.635, "formalize  and  scale", color=RED, fontsize=30, ha="center", fontweight="bold")
    ax.text(0.5, 0.55, "automated DNA nanostructure design.", color=NAVY, fontsize=23, ha="center")
    box(ax, 0.07, 0.14, 0.40, 0.30, "", TEAL); box(ax, 0.53, 0.14, 0.40, 0.30, "", AMBER)
    ax.text(0.27, 0.385, "FORMALIZE", color="white", fontsize=18, ha="center", fontweight="bold")
    ax.text(0.27, 0.27, "turn tacit design know-how\ninto executable, versioned,\ninspectable CODE",
            color="white", fontsize=13.5, ha="center", va="center")
    ax.text(0.73, 0.385, "SCALE", color="white", fontsize=18, ha="center", fontweight="bold")
    ax.text(0.73, 0.27, "run generation + simulation\n+ analysis autonomously —\nthousands of designs",
            color="white", fontsize=13.5, ha="center", va="center")
    pdf.savefig(fig); plt.close(fig)

    # 4 THE MECHANISM — agent loop
    fig, ax = newslide(); header(ax, "The mechanism: an autonomous agent loop")
    ax.text(0.5, 0.80, "One agent is the orchestration + memory layer over the disjoint tools.",
            color=NAVY, fontsize=15, ha="center")
    nodes = [("natural-language\nintent", 0.09, BLUE), ("orchestrate tools\n(pinned commits)", 0.30, NAVY),
             ("simulate\noxDNA · GPU", 0.51, RED), ("verify\n(shed metric)", 0.71, TEAL),
             ("codify\nlessons · evals", 0.905, AMBER)]
    yb = 0.42; bw = 0.155; bh = 0.19
    for lab, x, c in nodes:
        box(ax, x-bw/2, yb, bw, bh, lab, c, fs=12)
    for i in range(len(nodes)-1):
        x1 = nodes[i][1]+bw/2; x2 = nodes[i+1][1]-bw/2
        ax.add_patch(FancyArrowPatch((x1, yb+bh/2), (x2, yb+bh/2), arrowstyle="-|>", mutation_scale=18, color=GREY, lw=2))
    # feedback loop: codify -> orchestrate
    ax.add_patch(FancyArrowPatch((0.905, yb), (0.30, yb), connectionstyle="arc3,rad=0.32",
                                 arrowstyle="-|>", mutation_scale=18, color=AMBER, lw=2.2))
    ax.text(0.6, 0.19, "learns & re-runs — self-sustaining, recovers from failures, no human in the loop",
            color=AMBER, fontsize=13.5, ha="center", style="italic", fontweight="bold")
    pdf.savefig(fig); plt.close(fig)

    # 5 FORMALIZE
    fig, ax = newslide(); header(ax, "Formalize: expertise → code artifacts", tag="FORMALIZE")
    ax.text(0.27, 0.79, "tacit / in-your-head", color=GREY, fontsize=15, ha="center", style="italic")
    for i, t in enumerate(["“this design looks right”", "“watch out for the honeycomb\nparity gotcha”",
                           "“did the scaffold close?”", "one-off scripts, lost by Monday"]):
        box(ax, 0.08, 0.60 - i*0.135, 0.38, 0.10, t, "white", tc=GREY, fs=12.5, bold=False)
        ax.add_patch(FancyBboxPatch((0.08, 0.60 - i*0.135), 0.38, 0.10, boxstyle="round,pad=0.008,rounding_size=0.02",
                                    fc="none", ec=GREY, lw=1.2))
    ax.add_patch(FancyArrowPatch((0.485, 0.42), (0.545, 0.42), arrowstyle="-|>", mutation_scale=26, color=RED, lw=3))
    ax.text(0.515, 0.47, "agent", color=RED, fontsize=11, ha="center", fontweight="bold")
    ax.text(0.75, 0.79, "executable / versioned", color=TEAL, fontsize=15, ha="center", fontweight="bold")
    for i, t in enumerate(["pure-JSON verifier — 8 failure modes", "MD shed-metric — “does it hold together?”",
                           "lessons.md + deterministic evals/hooks", "pinned, reproducible pipelines"]):
        box(ax, 0.56, 0.60 - i*0.135, 0.40, 0.10, t, TEAL, fs=12.5)
    ax.text(0.5, 0.05, "Expertise stops being tacit — it becomes inspectable, re-runnable, enforced.",
            color=NAVY, fontsize=13, ha="center", style="italic", fontweight="bold")
    pdf.savefig(fig); plt.close(fig)

    # 6 SCALE — validate everything
    fig, ax = newslide(); header(ax, "Scale: MD-validate the entire library", tag="SCALE")
    bullets(ax, [
        "The agent simulates EVERY design (oxDNA DNA2, GPU) — autonomous, session-independent",
        "14,204 never-tested designs queued;  ~3,300 done, 98% stable, self-sustaining",
        ("", "A human validates a handful; the agent validates the whole library.", True),
    ], y=0.82, dy=0.058, size=13)
    place_image(fig, DASH, (0.15, 0.04, 0.85, 0.62))
    pdf.savefig(fig); plt.close(fig)

    # 7 EVIDENCE — cross-tool technique
    fig, ax = newslide(); header(ax, "What the substrate enables: cross-tool techniques", tag="EVIDENCE")
    bullets(ax, [
        "With tools formalized behind one\nagent, it can COMPOSE them into\ntechniques no single tool supports:",
        ("", "chimeras — curved (DNAxiS)\n⊕ faceted (DAEDALUS),\nin ONE scaffold.", True),
        "Each row: blueprint →\nDNA model → MD-relaxed.",
    ], x=0.04, y=0.75, dy=0.10, size=15)
    place_image(fig, FIG3, (0.53, 0.065, 0.99, 0.85))
    pdf.savefig(fig); plt.close(fig)

    # 8 SCALE 2 — design space
    fig, ax = newslide(); header(ax, "A design space no human could sweep by hand", tag="SCALE")
    place_image(fig, COMBINED, (0.04, 0.17, 0.96, 0.85))
    caption(ax, "Hundreds of cross-technique chimeras generated & MD-validated by the agent — "
                "curved shells, splices, double-hemispheres, ovoids — each mixes techniques in one scaffold.", y=0.10)
    pdf.savefig(fig); plt.close(fig)

    # 9 AUTONOMY — the agent debugs
    fig, ax = newslide(); header(ax, "The agent does real debugging science", tag="AUTONOMY")
    bullets(ax, [
        "~89% of chimeras crashed the simulator. The agent — unattended —",
        (1, "built a clean LOCAL oxDNA repro, ruled out red herrings, bisected the cause"),
        (1, "root cause: non-contiguous strand IDs (46/46 crashers vs 9/9 survivors)"),
        ("", "fixed it at source + post-hoc, codified a lesson → 294 designs unlocked", True),
    ], y=0.80, dy=0.070, size=14)
    place_image(fig, YIELD, (0.29, 0.06, 0.71, 0.58))
    pdf.savefig(fig); plt.close(fig)

    # 10 EVIDENCE — a real result
    fig, ax = newslide(); header(ax, "…and produces a genuine scientific result", tag="EVIDENCE")
    bullets(ax, [
        ("", "Topology beats technique —", True),
        ("", "the SEAM is the weak point.", True),
        (1, "curved single-shell: 0% shed"),
        (1, "two-body splice: ~24%"),
        (1, "multi-body splice: ~32%"),
        "A design rule, autonomously",
        "derived and reproducible.",
    ], x=0.05, y=0.74, dy=0.086, size=15)
    place_image(fig, SEAM, (0.50, 0.10, 0.99, 0.74))
    pdf.savefig(fig); plt.close(fig)

    # 11 WHY coding agents
    fig, ax = newslide(); header(ax, "Why coding agents are the right mechanism")
    bullets(ax, [
        ("", "Code is the formalization substrate", True),
        (1, "versioned, reproducible, inspectable — unlike GUI clicks or intuition"),
        ("", "General orchestration", True),
        (1, "composes tools it was never built for, at pinned commits"),
        ("", "Always-on & self-improving", True),
        (1, "lessons accumulate, evals enforce — the system gets better unattended"),
    ], y=0.78, dy=0.096, size=16)
    pdf.savefig(fig); plt.close(fig)

    # 12 TAKEAWAYS
    fig, ax = newslide(); ax.add_patch(plt.Rectangle((0, 0), 1, 1, color=LIGHT))
    ax.add_patch(plt.Rectangle((0, 0.88), 1, 0.12, color=NAVY))
    ax.text(0.045, 0.94, "Takeaways", color="white", fontsize=24, fontweight="bold", va="center")
    bullets(ax, [
        ("", "A coding agent formalizes AND scales DNA nanostructure design", True),
        (1, "formalize: verifiers, metrics, lessons, evals → expertise becomes code"),
        (1, "scale: a 14k-design autonomous MD-validation campaign"),
        "The chimera science — the “topology > technique” seam rule — falls OUT of the substrate",
        "Reproducible · always-on · self-improving",
    ], y=0.78, dy=0.105, size=16)
    ax.add_patch(plt.Rectangle((0.045, 0.075), 0.30, 0.006, color=AMBER))
    ax.text(0.045, 0.045, "Daniel Fu · caDNAgentic · DNA32 Track B", color=GREY, fontsize=12, va="center")
    pdf.savefig(fig); plt.close(fig)

print("saved", pdf_path); print("slides:", 12)
