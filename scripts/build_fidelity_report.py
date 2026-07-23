#!/usr/bin/env python3
"""Build the 'how an LLM reasons about shape fidelity' report as a collision-free HTML page
(rendered to PDF via headless Chrome — CSS auto-layout, no hand-placed text/objects).
Embeds the fidelity figures as data URIs so the PDF is self-contained.
"""
import os, base64
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "figures")

def dataimg(name):
    p = os.path.join(FIG, name)
    if not os.path.exists(p):
        return ""
    b = base64.b64encode(open(p, "rb").read()).decode()
    return "data:image/png;base64," + b

SHAPES = [
 ("Rectangle", "a flat panel",
  "a 2-layer lattice, W&times;H nm; scaffold serpentines row by row",
  "wrap a <b>bounding box</b> around the nucleotide cloud &rarr; read its 3 dimensions (W&times;H&times;~2&nbsp;nm), planarity RMS, layer count",
  "passes. Identity of a rectangle <i>is</i> its bounding box, so my proxy is exact. (This is the case you first pointed to.)", "ok"),
 ("Sphere", "a ball",
  "surface of revolution r(z)=&radic;(R&sup2;&minus;z&sup2;); radially symmetric; closed genus-0 shell",
  "radial profile (a symmetric equatorial bulge), cross-section circularity, closure/genus",
  "mostly ok &mdash; but a truncated <i>half</i>-dome that the pipeline mirrors also yields a symmetric bulge, which is how it got confused with the paraboloid.", "warn"),
 ("Ellipsoid", "an egg",
  "a sphere with polar axis = aspect&middot;R",
  "anisotropy: long-axis extent &divide; short-axis extent should equal the aspect ratio",
  "ok, but at low aspect it is nearly a sphere and hard to separate.", "ok"),
 ("Cone", "a funnel",
  "SoR r(z)=R(1&minus;z/H): a straight taper to a single point",
  "radius should decrease <b>monotonically</b> from a wide base to one apex",
  "FAILS in this pipeline: the closed-shell router mirrors the taper into a symmetric bulge, so my 'does it taper?' check ran on an already-symmetrized shape and passed it.", "fail"),
 ("Paraboloid (dish)", "a bowl",
  "SoR r(z)=R&radic;(z/H): an <b>open bowl</b> &mdash; empty at the base, wide at the rim",
  "one-sided monotonic radius (0 at base &rarr; R at rim) and <b>open</b> (a disk-like surface with a mouth)",
  "THE mistake. My stored predicate was only 'a curved surface of revolution that tapers' &mdash; which a sphere <i>also</i> satisfies. I was missing the discriminating predicate 'open &amp; one-sided', so my check accepted a sphere as a paraboloid.", "fail"),
 ("Capsule", "a pill",
  "a cylinder of length L capped by two hemispheres of radius R",
  "a constant-radius section plus rounded ends",
  "ok &mdash; constant radius is trivially measurable.", "ok"),
 ("Cylinder / tube", "a tube",
  "constant radius r, open ends, genus-1",
  "radius constant along the axis; a through-hole",
  "ok.", "ok"),
 ("Torus", "a ring / donut",
  "genus-1 ring with major radius R and minor radius r",
  "<b>topology</b>: is there a hole through the middle? (a closed loop of the axis) &mdash; not appearance",
  "I verify connectivity/genus, never a picture. A pinched or self-touching ring can satisfy the loop test yet look wrong.", "warn"),
 ("Polyhedra (cube, octa, tetra, icosa)", "the solid",
  "a <b>wireframe mesh</b>: V vertices + E edges routed as DNA struts (pyDAEDALUS)",
  "vertex count, edge lengths, and the edge <i>graph</i> compared to the named solid's V/E/F",
  "I reason on the mesh graph, not the 3-D form. Wrong routing gives extra/missing edges that graph checks can catch, but the graph passing does not guarantee it <i>looks</i> right.", "warn"),
 ("Letters (T, L, ...)", "the glyph",
  "a composition of rectangles meeting at junctions",
  "decompose the bounding box into arms; measure each arm's W&times;H and the junction angle",
  "an L and its mirror image measure identically &mdash; my arm-measurements are blind to chirality/orientation.", "warn"),
 ("Helix bundle (6/12/24-HB)", "a rod",
  "N parallel double helices packed in a lattice",
  "count parallel helices; check the cross-sectional packing",
  "ok &mdash; a count is measurable.", "ok"),
]

BADGE = {"ok":("#1e8449","faithful"), "warn":("#b9770e","proxy-limited"), "fail":("#c0392b","conflated / mis-verified")}

rows = ""
for name, cant, recipe, proxy, verdict, st in SHAPES:
    col, lab = BADGE[st]
    rows += f"""<tr>
      <td class="shape">{name}<br><span class="badge" style="background:{col}">{lab}</span></td>
      <td>{recipe}</td>
      <td>{proxy}</td>
      <td>{verdict}</td>
    </tr>"""

HTML = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Shape Fidelity Report</title>
<style>
  @page {{ size: A4; margin: 16mm 14mm; }}
  * {{ box-sizing: border-box; }}
  body {{ font-family: -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif; color:#1a1a1a; line-height:1.5; font-size:11.2px; margin:0; }}
  h1 {{ font-size:23px; margin:0 0 2px; color:#12335c; }}
  h2 {{ font-size:15px; color:#12335c; border-bottom:2px solid #12335c; padding-bottom:3px; margin:22px 0 8px; }}
  .sub {{ color:#555; font-size:12px; margin:0 0 4px; }}
  .lede {{ background:#eef3fb; border-left:4px solid #12335c; padding:10px 14px; border-radius:4px; margin:10px 0; }}
  table {{ border-collapse:collapse; width:100%; margin:8px 0; }}
  th {{ background:#12335c; color:#fff; text-align:left; padding:6px 8px; font-size:10.5px; }}
  td {{ border:1px solid #dde3ec; padding:6px 8px; vertical-align:top; }}
  td.shape {{ font-weight:700; width:16%; color:#12335c; }}
  .badge {{ display:inline-block; color:#fff; font-weight:600; font-size:8.7px; padding:1px 6px; border-radius:8px; margin-top:3px; }}
  figure {{ margin:10px 0 4px; text-align:center; break-inside:avoid; }}
  figure img {{ max-width:100%; border:1px solid #dde3ec; border-radius:5px; }}
  figcaption {{ font-size:9.6px; color:#555; margin-top:3px; }}
  .grid2 {{ display:grid; grid-template-columns:1fr 1fr; gap:14px; align-items:start; }}
  .cardnote {{ font-size:10.4px; }}
  code {{ background:#f2f4f7; padding:0 3px; border-radius:3px; font-size:10px; }}
  .foot {{ color:#888; font-size:9px; margin-top:16px; border-top:1px solid #ddd; padding-top:6px; }}
</style></head><body>

<h1>Designing shapes I cannot see</h1>
<p class="sub">How an LLM reasons about DNA-origami <b>shape fidelity</b> without any real geometric perception &mdash; caDNAgentic, 2026-07-10. (Companion to, not a replacement for, the Fable-vs-Opus per-shape infographic.)</p>

<div class="lede">
<b>The paradox you pointed at.</b> I have no eyes and no mental picture. When you say &ldquo;sphere,&rdquo; &ldquo;torus,&rdquo; or &ldquo;L-shape,&rdquo; nothing is rendered in my head. Yet I produce designs and I check them &mdash; and I recently got one <i>wrong</i> (paraboloid came out identical to a sphere). This report lays out exactly the trick I use, and exactly why it failed.
</div>

<h2>The mechanism: a name becomes a bundle of measurable predicates</h2>
<p>I never form an image. I convert the shape's <b>name</b> into a set of <b>predicates</b> &mdash; statements that are true of the shape and that I can test with plain arithmetic on the molecule's coordinates. &ldquo;Rectangle&rdquo; becomes <code>{{bounding box &asymp; W&times;H&times;2nm, planar, 2 layers}}</code>. &ldquo;Sphere&rdquo; becomes <code>{{radial profile is a symmetric bulge, circular cross-section, closed}}</code>. Then:</p>
<ul>
<li><b>Generate</b> = choose emitter parameters that <i>should</i> satisfy those predicates.</li>
<li><b>Verify fidelity</b> = measure whether the predicates actually hold (bounding box, radial profile, symmetry, genus/topology, edge graph &mdash; all numbers, never a look).</li>
</ul>
<p>So my fidelity is <b>exactly as good as my predicate set is complete and discriminating.</b> When two different shapes satisfy the same predicates I have on hand, I cannot tell them apart &mdash; I have no independent picture to fall back on.</p>

<h2>Case study: how I got the paraboloid wrong</h2>
<div class="grid2">
  <figure><img src="{dataimg('fidelity_solid_2026-07-09.png')}"><figcaption>Solid renders of the actual DNA structures (left) vs. the corrected target (right). Sphere, paraboloid and cone all came out as the <i>same</i> symmetric bulge; only the capsule (a true cylinder) survived.</figcaption></figure>
  <figure><img src="{dataimg('geometry_check_2026-07-08.png')}"><figcaption>The discriminating measurement I was missing: the radial profile r(z). A real paraboloid is a one-sided <i>bowl</i> (right); the pipeline produced a symmetric bulge (left) &mdash; the same curve as a sphere.</figcaption></figure>
</div>
<p class="cardnote">My predicate for &ldquo;paraboloid&rdquo; was only <i>&ldquo;a curved surface of revolution that tapers.&rdquo;</i> A sphere satisfies that too. I was missing the one predicate that separates them &mdash; <b>&ldquo;open and one-sided: radius 0 at the base, wide at the rim.&rdquo;</b> Because that predicate wasn't in my check, the verifier accepted a sphere-like bulge as a paraboloid. The fix was not &ldquo;learn what a paraboloid looks like&rdquo; (I still can't see it) &mdash; it was to <b>add the missing measurement</b> (<code>scripts/geometry_check.py</code>, radial-profile monotonicity). This is the whole story of AI shape fidelity: blind spots are missing predicates, and the fix is a new measurement, not new vision.</p>

<h2>Every shape we've made &mdash; the exact reasoning, per shape</h2>
<table>
<tr><th>Shape (what I can't see)</th><th>My recipe (name &rarr; parameters)</th><th>My fidelity proxy (what I measure)</th><th>Verdict / failure mode</th></tr>
{rows}
</table>

<h2>Corrected designs (re-run on the honest fidelity picture)</h2>
<figure><img src="{dataimg('fidelity_regen_2026-07-10.png')}"><figcaption>Regenerated reference set, solid-rendered. <b>Faithful:</b> sphere, ellipsoid, capsule, cylinder &mdash; the closed / tube shapes, which the surface-of-revolution pipeline builds distinctly and correctly. <b>Still conflated:</b> cone (far right) &mdash; the closed-shell router cannot make an open, asymmetric shape, so cone and paraboloid genuinely need a different emitter (a faceted/mesh route), not a parameter tweak.</figcaption></figure>
<p class="cardnote">Honest boundary: &ldquo;reliable generation&rdquo; and &ldquo;correct geometry&rdquo; are different claims. The earlier repeatability study measured the first (same prompt &rarr; same output &mdash; still valid). This pass measured the second and found the pipeline is faithful for spheres/ellipsoids/capsules/cylinders and <i>structurally</i> unable to make open bowls or pointed cones. I did not fake a fix by tweaking parameters; where the tool can't make the shape, I say so.</p>

<h2>The takeaway</h2>
<p>My &ldquo;understanding&rdquo; of a shape is a <b>list of measurable predicates attached to a word</b>. I can design and self-check impressively well when that list is complete &mdash; that's why the rectangle-bounding-box trick works and why spheres come out right. I fail silently when the list is <i>missing the predicate that distinguishes two shapes</i> &mdash; that's the paraboloid. The cure is always the same: find the measurement that separates the shapes, and add it to the verifier. I get more geometrically competent not by seeing, but by <b>accumulating better measurements.</b></p>

<p class="foot">caDNAgentic &middot; shape-fidelity report &middot; figures reproducible via scripts/geometry_check.py, fidelity_render.py, regen_fidelity.py. The Fable-vs-Opus per-shape infographic is preserved separately and unchanged.</p>
</body></html>"""

out_html = os.path.join(FIG, "fidelity_report_2026-07-10.html")
open(out_html, "w").write(HTML)
print("wrote", out_html, "(%d KB)" % (len(HTML)//1024))
