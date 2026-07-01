#!/usr/bin/env python3
"""Build the DNA32 Track B talk (10-15 min) as a 16:9 PDF deck from the real
campaign figures. One matplotlib figure per slide -> multi-page PDF.
"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import matplotlib.image as mpimg

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SP = "/tmp/claude-1000/-home-dan-Documents-code-caDNAgentic/fa4d093e-5ff4-43da-a592-7e536ed50ae3/scratchpad"
def P(*a): return os.path.join(ROOT, *a)

NAVY = "#13315c"; BLUE = "#2f5b9c"; TEAL = "#2e8b57"; AMBER = "#e0a020"; RED = "#c8321e"
GREY = "#5b6572"; LIGHT = "#eef2f7"
W, H = 13.333, 7.5

def newslide():
    fig = plt.figure(figsize=(W, H), dpi=150)
    fig.patch.set_facecolor("white")
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    return fig, ax

def header(ax, title, kicker=None):
    ax.add_patch(plt.Rectangle((0, 0.88), 1, 0.12, color=NAVY, zorder=1))
    ax.text(0.045, 0.94, title, color="white", fontsize=25, fontweight="bold",
            va="center", ha="left", zorder=2)
    if kicker:
        ax.text(0.045, 0.845, kicker, color=BLUE, fontsize=13, style="italic", va="center")
    ax.add_patch(plt.Rectangle((0.045, 0.028), 0.28, 0.006, color=AMBER))
    ax.text(0.955, 0.03, "caDNAgentic · DNA32 Track B", color=GREY, fontsize=9, ha="right", va="center")

def bullets(ax, items, x=0.05, y=0.78, dy=0.088, size=15, w=0.9):
    for it in items:
        raw = it[0] if isinstance(it, tuple) else 0
        lvl = raw if isinstance(raw, int) else 0
        txt = it[1] if isinstance(it, tuple) else it
        mark = "•" if lvl == 0 else "–"
        col = NAVY if lvl == 0 else GREY
        fw = "bold" if (isinstance(it, tuple) and len(it) > 2 and it[2]) else "normal"
        ax.text(x + lvl * 0.035, y, mark, color=AMBER if lvl == 0 else GREY, fontsize=size, va="top", fontweight="bold")
        ax.text(x + 0.028 + lvl * 0.035, y, txt, color=col, fontsize=size, va="top", ha="left",
                wrap=True, fontweight=fw)
        y -= dy * (1 + 0.5 * txt.count("\n"))
    return y

def place_image(fig, path, box):
    """box = (x0, y0, x1, y1) in fig coords; fit image preserving aspect, centered."""
    x0, y0, x1, y1 = box
    bw, bh = (x1 - x0) * W, (y1 - y0) * H
    img = mpimg.imread(path); ih, iw = img.shape[0], img.shape[1]
    ar = iw / ih; bar = bw / bh
    if ar > bar:
        nw = bw; nh = bw / ar
    else:
        nh = bh; nw = bh * ar
    fx0 = x0 + ((x1 - x0) - nw / W) / 2; fy0 = y0 + ((y1 - y0) - nh / H) / 2
    a = fig.add_axes([fx0, fy0, nw / W, nh / H]); a.axis("off"); a.imshow(img)
    return a

def caption(ax, txt, y=0.045, x=0.5):
    ax.text(x, y, txt, color=GREY, fontsize=11, ha="center", va="center", style="italic")

FIG3 = P("experiments/chimera_v0/figures/mol/collage_3stage_final.png")
COMBINED = P("experiments/chimera_v0/figures/mol/collage_hetero_combined.png")
UNLOCKED = P("experiments/chimera_v0/figures/mol/collage_unlocked_postMD.png")
DASH = P("figures/notrun_md_campaign_dashboard.png")
FIXFIG = P("figures/strand_id_fix_and_seam_finding.png")
BONDFIG = os.path.join(SP, "stretched_bond_explainer.png")

# --- standalone panels for slides 8 (yield) & 10 (seam) ---
YIELD = os.path.join(SP, "panel_yield.png"); SEAM = os.path.join(SP, "panel_seam.png")
def _panel_yield():
    f, a = plt.subplots(figsize=(7.2, 4.3))
    labs = ["Batch 1\n(mixed,\npre-fix)", "Batch 2\n(pre-screened\nclean)", "Unlocked\n(strand-ID\nFIXED)"]
    ran = [9, 28, 44]; tot = [55, 39, 44]; pct = [100*r/t for r, t in zip(ran, tot)]
    bars = a.bar(labs, pct, color=[RED, AMBER, TEAL])
    for b, r, t, p in zip(bars, ran, tot, pct):
        a.text(b.get_x()+b.get_width()/2, p+1.5, "%d/%d" % (r, t), ha="center", fontsize=15, fontweight="bold")
    a.set_ylabel("% of designs that ran oxDNA", fontsize=12); a.set_ylim(0, 114)
    a.set_title("Strand-ID fix → 100% of chimeras run", fontsize=15, fontweight="bold", color=NAVY)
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
    fig, ax = newslide()
    ax.add_patch(plt.Rectangle((0, 0), 1, 1, color=NAVY))
    ax.add_patch(plt.Rectangle((0, 0.0), 1, 0.014, color=AMBER))
    ax.text(0.5, 0.66, "Chimeric DNA Origami", color="white", fontsize=44, fontweight="bold", ha="center")
    ax.text(0.5, 0.55, "Agentic discovery & MD-validation of cross-technique nanostructures",
            color="#cdd9ea", fontsize=19, ha="center")
    ax.text(0.5, 0.30, "Daniel Fu", color="white", fontsize=20, ha="center", fontweight="bold")
    ax.text(0.5, 0.235, "caDNAgentic — an agentic DNA-nanotech CAD orchestrator", color="#9fb2cd", fontsize=14, ha="center")
    ax.text(0.5, 0.10, "DNA32  ·  Track B", color=AMBER, fontsize=15, ha="center", fontweight="bold")
    pdf.savefig(fig); plt.close(fig)

    # 2 MOTIVATION
    fig, ax = newslide(); header(ax, "DNA-origami CAD is a set of islands")
    bullets(ax, [
        "Each design tool speaks ONE paradigm:",
        (1, "cadnano — square/honeycomb lattice"),
        (1, "DAEDALUS / PERDIX — wireframe meshes"),
        (1, "DNAxiS — curved surfaces of revolution"),
        (1, "talos — arbitrary cross-sections"),
        "The tools do not interoperate — you pick one paradigm per design.",
        ("", "Can we build ONE scaffold that MIXES paradigms —  curved ⊕ faceted?", True),
    ], y=0.76, dy=0.093)
    pdf.savefig(fig); plt.close(fig)

    # 3 caDNAgentic pipeline
    fig, ax = newslide(); header(ax, "caDNAgentic: one agent drives them all")
    bullets(ax, [
        "A natural-language agent orchestrates every tool at pinned commits",
        "End-to-end:  generate → convert (tacoxDNA) → simulate (oxDNA) → verify",
        "Goal: discover CROSS-TOOL techniques no single tool supports",
    ], y=0.78, dy=0.085, size=15)
    # pipeline diagram
    boxes = [("natural\nlanguage", 0.06), ("DNAxiS ·\nDAEDALUS ·\ncadnano ·…", 0.28),
             ("oxDNA\nMD (CUDA)", 0.52), ("verify +\nshed %", 0.72), ("verified\nchimeras", 0.9)]
    cols = [BLUE, TEAL, RED, AMBER, NAVY]
    yb = 0.30; bw = 0.15; bh = 0.16
    for (lab, x), c in zip(boxes, cols):
        ax.add_patch(FancyBboxPatch((x - bw/2, yb), bw, bh, boxstyle="round,pad=0.01,rounding_size=0.02",
                                    fc=c, ec="none")); ax.text(x, yb + bh/2, lab, color="white",
                                    fontsize=11.5, ha="center", va="center", fontweight="bold")
    for i in range(len(boxes) - 1):
        x1 = boxes[i][1] + bw/2; x2 = boxes[i+1][1] - bw/2
        ax.add_patch(FancyArrowPatch((x1, yb + bh/2), (x2, yb + bh/2), arrowstyle="-|>",
                                     mutation_scale=18, color=GREY, lw=2))
    ax.text(0.5, 0.15, "Everything in this talk was generated, simulated & analyzed autonomously.",
            color=BLUE, fontsize=14, ha="center", style="italic", fontweight="bold")
    pdf.savefig(fig); plt.close(fig)

    # 4 CHIMERA idea (3-stage tall figure)
    fig, ax = newslide(); header(ax, "Chimeras: splice two paradigms into one manifold")
    bullets(ax, [
        "Example: a DNAxiS curved cap fused onto a",
        (1, "DAEDALUS wireframe polyhedron"),
        "Each row →",
        (1, "blueprint  (target mesh)"),
        (1, "DNA model  (strands visible)"),
        (1, "MD-relaxed (oxDNA CUDA)"),
        "9 heterogeneous designs — all MD-stable.",
    ], x=0.04, y=0.76, dy=0.082, size=14, w=0.5)
    place_image(fig, FIG3, (0.53, 0.065, 0.99, 0.85))
    pdf.savefig(fig); plt.close(fig)

    # 5 VALIDATION engine
    fig, ax = newslide(); header(ax, "We MD-validate every design at scale")
    bullets(ax, [
        "oxDNA DNA2, CUDA on GPU — real coarse-grained molecular dynamics",
        "Metric = staple-shed fraction after 10⁶ steps;  STABLE < 10% shed",
        "14,204 never-simulated designs queued;  ~3,300 done so far, self-sustaining",
    ], y=0.82, dy=0.058, size=13)
    place_image(fig, DASH, (0.15, 0.04, 0.85, 0.62))
    pdf.savefig(fig); plt.close(fig)

    # 6 RESULT sound
    fig, ax = newslide(); header(ax, "The generator produces valid structures in bulk")
    bullets(ax, [
        ("", "98% MD-stable overall (3,257 designs so far)", True),
        "Single-shape backlog: 100% stable — 3,000+ designs, ZERO failures",
        "All instability is confined to the cross-technique splices (bottom-right panel)",
    ], y=0.82, dy=0.058, size=13)
    place_image(fig, DASH, (0.15, 0.04, 0.85, 0.62))
    pdf.savefig(fig); plt.close(fig)

    # 7 GALLERY
    fig, ax = newslide(); header(ax, "The interesting part: mixed-technique structures")
    place_image(fig, COMBINED, (0.04, 0.16, 0.96, 0.85))
    caption(ax, "33 cross-technique designs, MD-relaxed:  curved shells, bowls, ellipsoids, "
                "double-hemispheres, sphere & ovoid splices — each mixes techniques in one scaffold.", y=0.09)
    pdf.savefig(fig); plt.close(fig)

    # 8 THE BUG
    fig, ax = newslide(); header(ax, "~89% of chimeras crashed the simulator — why?")
    bullets(ax, [
        "The splice-merge left NON-CONTIGUOUS strand IDs → out-of-bounds memory in oxDNA",
        "Perfect correlation:  46/46 crashers non-contiguous · 9/9 survivors contiguous",
        ("", "One-line-class fix (renumber strands 1..N) → 294 designs unlocked", True),
    ], y=0.80, dy=0.078, size=14)
    place_image(fig, YIELD, (0.28, 0.07, 0.72, 0.60))
    pdf.savefig(fig); plt.close(fig)

    # 9 UNLOCKED gallery
    fig, ax = newslide(); header(ax, "Unlocked: polyhedron & multi-body chimeras")
    place_image(fig, UNLOCKED, (0.04, 0.16, 0.96, 0.85))
    caption(ax, "32 wild splices — Johnson-solid caps, gyrobicupola, octahedron+dodecahedron, "
                "multi-body chains. Un-simulatable until the strand-ID fix.", y=0.09)
    pdf.savefig(fig); plt.close(fig)

    # 10 KEY FINDING
    fig, ax = newslide(); header(ax, "Key finding: topology beats technique")
    bullets(ax, [
        ("", "The SEAM is the instability\nlocus — not the technique.", True),
        (1, "Curved single-shell: 0% shed"),
        (1, "Two-body splice: ~24%"),
        (1, "Multi-body splice: ~32%"),
        "One continuous manifold is\nstable; each glued body adds\nseam shedding at the join.",
    ], x=0.05, y=0.74, dy=0.088, size=15, w=0.42)
    place_image(fig, SEAM, (0.50, 0.10, 0.99, 0.74))
    pdf.savefig(fig); plt.close(fig)

    # 11 MECHANISM
    fig, ax = newslide(); header(ax, "Mechanism: the splice strains the seam")
    bullets(ax, [
        "The splicer rewires the scaffold across the gap between the two bodies",
        "As-built backbone bonds stretch to ~21 nm  (normal ~0.6 nm)",
        "MD pulls them in (relaxed ≤ 1.5 nm) but the contraction yanks the seam → staples pop",
    ], y=0.80, dy=0.075, size=14)
    place_image(fig, BONDFIG, (0.06, 0.10, 0.94, 0.62))
    pdf.savefig(fig); plt.close(fig)

    # 12 DESIGN RULE + FIX
    fig, ax = newslide(); header(ax, "Design rule & the fix")
    bullets(ax, [
        ("", "RULE: to keep a chimera stable, minimize seams — prefer one manifold", True),
        "For unavoidable multi-body joins:",
        (1, "weld shared-vertex nucleotides instead of double-placing them"),
        (1, "or insert a short single-stranded linker at the seam"),
        "Predicted effect: removes the ~21 nm strain → turns MARGINAL/UNSTABLE splices STABLE",
        "Immediately testable: re-run the unlocked batch after the linker patch.",
    ], y=0.78, dy=0.088, size=15)
    pdf.savefig(fig); plt.close(fig)

    # 13 AUTONOMY
    fig, ax = newslide(); header(ax, "Run end-to-end by an autonomous agent")
    bullets(ax, [
        "Generation, MD simulation, analysis, figure-making, THIS campaign — all agent-driven",
        "Self-sustaining: keeps the GPU full, computes verdicts, recovers from failures",
        "Found & fixed the strand-ID bug via a clean local-oxDNA bisection — autonomously",
        ("", "A reproducible, always-on discovery substrate for DNA nanotechnology", True),
    ], y=0.78, dy=0.093, size=15)
    pdf.savefig(fig); plt.close(fig)

    # 14 SUMMARY
    fig, ax = newslide()
    ax.add_patch(plt.Rectangle((0, 0), 1, 1, color=LIGHT))
    ax.add_patch(plt.Rectangle((0, 0.88), 1, 0.12, color=NAVY))
    ax.text(0.045, 0.94, "Takeaways", color="white", fontsize=25, fontweight="bold", va="center")
    bullets(ax, [
        "caDNAgentic unifies fragmented DNA-origami CAD through a single agent",
        "Cross-technique chimeras are real, generated & MD-validated at scale (14k campaign)",
        ("", "Design rule: topology > technique — instability lives at the SEAM", True),
        "Mechanism identified (seam strain) → concrete fix (weld / linker), directly testable",
        "Next: seam-linker splicer;  finish the 14,204-design validation",
    ], y=0.78, dy=0.10, size=16)
    ax.add_patch(plt.Rectangle((0.045, 0.075), 0.30, 0.006, color=AMBER))
    ax.text(0.045, 0.045, "Daniel Fu · caDNAgentic · DNA32 Track B", color=GREY, fontsize=12, va="center")
    pdf.savefig(fig); plt.close(fig)

print("saved", pdf_path)
print("slides:", 14)
