#!/usr/bin/env python3
"""Reproducible builder for the Fable-vs-Opus A/B target-shape corpus.
Families span the DNA-origami design space + eval axes the PI asked for:
prompt VERBOSITY (terse vs verbose), FEATURES (holes/cuts), and THICK multi-helix
structures (helix bundles, cuboids, boxes). Emits scripts/ab_corpus.json.
"""
import json, os
corpus = []

def add(cid, prompt, cat, target, diff, style="normal", features=None):
    corpus.append({"id": cid, "prompt": prompt, "category": cat, "target": target,
                   "difficulty": diff, "prompt_style": style, "features": features or []})

# ---------- single-layer rectangles ----------
for w, h in [(20, 30), (30, 40), (40, 60), (50, 50), (20, 80), (60, 90), (35, 70), (70, 100)]:
    add(f"rect_{w}x{h}", f"Make a single-layer flat rectangle, {w} by {h} nm.",
        "rectangle", {"bbox_nm": [w, h, 2], "genus": 0, "layers": 1}, "easy")
# ---------- multi-layer sheets / blocks ----------
for w, h, lay in [(30, 40, 2), (30, 40, 4), (30, 40, 6)]:
    add(f"sheet_{w}x{h}_{lay}L", f"Make a {lay}-layer flat rectangular sheet, {w} by {h} nm.",
        "multilayer_sheet", {"bbox_nm": [w, h, lay * 2.5], "genus": 0, "layers": lay}, "medium")
for w, h, k in [(20, 20, 10), (40, 30, 10), (25, 25, 25)]:
    add(f"block_{w}x{h}x{k}", f"Make a solid block, {w} by {h} by {k} nm.",
        "block", {"bbox_nm": [w, h, k], "genus": 0}, "medium")
# ---------- THICK: helix bundles ----------
for hb, L in [(6, 100), (12, 100), (18, 150), (24, 200), (24, 100)]:
    add(f"bundle_{hb}HB_{L}nm", f"Make a {hb}-helix bundle, {L} nm long.",
        "helix_bundle", {"helices": hb, "length_nm": L, "genus": 0, "thick": True}, "hard")
# ---------- THICK: cuboids / rods / boxes ----------
for w, h, k in [(20, 20, 20), (20, 20, 40), (30, 30, 30), (10, 10, 60)]:
    add(f"cuboid_{w}x{h}x{k}", f"Make a solid cuboid, {w} by {h} by {k} nm.",
        "cuboid", {"bbox_nm": [w, h, k], "genus": 0, "thick": True}, "hard")
add("box_hollow_30", "Make a closed hollow box, 30 nm on each side, with DNA-origami walls.",
    "box", {"bbox_nm": [30, 30, 30], "hollow": True, "genus": 0}, "hard")
add("box_opentop_30x30x20", "Make an open-top box, 30 by 30 by 20 nm.",
    "box", {"bbox_nm": [30, 30, 20], "hollow": True, "open_top": True, "genus": 0}, "hard")
# ---------- FEATURES: holes / cuts / notches ----------
add("feat_rect_center_hole", "Make a 50 by 50 nm square sheet with a round hole in the middle.",
    "featured", {"bbox_nm": [50, 50, 2], "genus": 1}, "medium", features=["central_hole"])
add("feat_rect_two_holes", "Make a 40 by 80 nm sheet with two round holes.",
    "featured", {"bbox_nm": [40, 80, 2], "genus": 2}, "hard", features=["two_holes"])
add("feat_frame_window", "Make a 60 by 60 nm square frame (a window — a border with a big empty center).",
    "featured", {"bbox_nm": [60, 60, 2], "genus": 1}, "medium", features=["window"])
add("feat_L_shape", "Make an L-shaped flat sheet (a 50 by 50 nm square with one 25 by 25 nm corner cut out).",
    "featured", {"bbox_nm": [50, 50, 2], "genus": 0}, "medium", features=["corner_cut"])
add("feat_plus_shape", "Make a plus/cross-shaped flat sheet, ~50 nm across.",
    "featured", {"bbox_nm": [50, 50, 2], "genus": 0}, "medium", features=["plus"])
add("feat_T_shape", "Make a T-shaped flat sheet, ~50 nm.",
    "featured", {"bbox_nm": [50, 50, 2], "genus": 0}, "medium", features=["T"])
add("feat_notch_corner", "Make a 40 by 60 nm rectangle with a small triangular notch cut from one corner.",
    "featured", {"bbox_nm": [40, 60, 2], "genus": 0}, "medium", features=["notch"])
add("feat_cuboid_cavity", "Make a 30 by 30 by 30 nm cuboid with a hollow cavity in the center.",
    "featured", {"bbox_nm": [30, 30, 30], "genus": 0, "cavity": True}, "hard", features=["cavity"])
# ---------- tubes / cylinders ----------
for d, l in [(10, 50), (15, 80), (20, 60), (25, 40)]:
    add(f"tube_d{d}_l{l}", f"Make a hollow tube, {d} nm diameter, {l} nm long.",
        "tube", {"diameter_nm": d, "length_nm": l, "genus": 1}, "medium")
# ---------- spheres ----------
for d in [200, 300, 400, 500]:
    add(f"sphere_{d}bp", f"Make a sphere with a diameter of {d} bp.",
        "sphere", {"diameter_bp": d, "genus": 0, "curved": True}, "hard")
for d in [20, 30, 40, 50]:
    add(f"sphere_{d}nm", f"Make a sphere with a diameter of {d} nm.",
        "sphere", {"diameter_nm": d, "genus": 0, "curved": True}, "hard")
# ---------- ellipsoids ----------
for a, b, c in [(40, 20, 20), (30, 30, 50), (25, 25, 60)]:
    add(f"ellip_{a}_{b}_{c}", f"Make an ellipsoid with semi-axes {a}, {b}, {c} nm.",
        "ellipsoid", {"axes_nm": [a, b, c], "genus": 0, "curved": True}, "hard")
# ---------- polyhedra ----------
for p in ["tetrahedron", "cube", "octahedron", "dodecahedron", "icosahedron",
          "truncated tetrahedron", "truncated cube", "cuboctahedron"]:
    add(f"poly_{p.split()[0].lower()}", f"Make a wireframe {p}, ~40 nm across.",
        "polyhedron", {"shape": p, "size_nm": 40, "genus": 0, "faceted": True}, "medium")
# ---------- curved shells / SoR ----------
for s, d in [("hemispherical dome", 40), ("cone", 50), ("paraboloid bowl", 45), ("vase", 60), ("capsule", 70)]:
    add(f"sor_{s.split()[0].lower()}", f"Make a {s}, about {d} nm tall.",
        "curved_shell", {"shape": s, "size_nm": d, "genus": 0, "curved": True}, "hard")
# ---------- tori ----------
for R, r in [(30, 8), (40, 10), (50, 12)]:
    add(f"torus_R{R}_r{r}", f"Make a torus (ring), major radius {R} nm, minor radius {r} nm.",
        "torus", {"major_nm": R, "minor_nm": r, "genus": 1, "curved": True}, "hard")
# ---------- letters / organic / chimeras ----------
for ch in ["A", "D", "N", "T"]:
    add(f"letter_{ch}", f"Make a flat DNA-origami letter '{ch}', ~50 nm tall.",
        "letter", {"glyph": ch, "size_nm": 50, "genus": 0}, "medium")
for o in ["Stanford bunny", "five-pointed star", "heart shape"]:
    add(f"organic_{o.split()[0].lower()}", f"Make a {o}, ~50 nm.",
        "organic", {"shape": o, "size_nm": 50}, "hard")
for name, desc in [("dome_on_hexprism", "a curved dome capping a hexagonal prism"),
                   ("cone_to_tube", "a cone transitioning into a polygonal tube"),
                   ("sphere_sphere", "two spheres fused into a peanut"),
                   ("hemi_octahedron", "a curved hemisphere fused onto an octahedron"),
                   ("cube_curved_cap", "a cube with a curved spherical cap"),
                   ("twin_hemispheres", "two stacked hemispheres of different radii")]:
    add(f"chimera_{name}", f"Make {desc}, ~50 nm.",
        "chimera", {"shape": desc, "size_nm": 50, "cross_technique": True}, "hard")

# ---------- VERBOSITY AXIS: terse vs verbose variants of representative shapes ----------
verb = {
    "rect_30x40": ("Make a 30x40 rectangle.",
                   "Design a single-layer flat rectangular DNA-origami sheet, 30 nm by 40 nm "
                   "(about 88 by 118 bp), scaffold serpentining across the full width on a lattice, "
                   "kept planar and fully closed.", {"bbox_nm": [30, 40, 2], "genus": 0}, "rectangle"),
    "sphere_400bp": ("Make a 400 bp sphere.",
                     "Design a spherical DNA-origami shell whose great-circle circumference is ~400 bp "
                     "(diameter ~43 nm), built as stacked rings of a surface-of-revolution with inter-ring "
                     "crossovers, closed at both poles.", {"diameter_bp": 400, "genus": 0, "curved": True}, "sphere"),
    "bundle_24HB": ("Make a 24-helix bundle, 100 nm.",
                    "Design a 24-helix bundle (honeycomb-packed 24 parallel double helices) 100 nm long "
                    "(~294 bp), a rigid rod-like brick.", {"helices": 24, "length_nm": 100, "thick": True}, "helix_bundle"),
    "poly_octahedron": ("Make an octahedron.",
                        "Design a wireframe DNA-origami octahedron ~40 nm across, each edge a two-helix "
                        "bundle, routed as a single scaffold with staples closing the 6 vertices.",
                        {"shape": "octahedron", "size_nm": 40, "faceted": True}, "polyhedron"),
    "feat_rect_center_hole": ("Square with a hole.",
                              "Design a 50 by 50 nm single-layer square sheet with a centered circular "
                              "aperture ~15 nm across (genus-1), scaffold routed around the hole.",
                              {"bbox_nm": [50, 50, 2], "genus": 1}, "featured"),
    "cuboid_20x20x20": ("Make a 20x20x20 cube.",
                        "Design a solid 20 by 20 by 20 nm cuboid DNA-origami brick, ~5 helical layers "
                        "each way, densely crossover-linked.", {"bbox_nm": [20, 20, 20], "thick": True}, "cuboid"),
}
for base, (terse, verbose, tgt, cat) in verb.items():
    add(f"{base}__terse", terse, cat, {**tgt, "curved": tgt.get("curved", False)}, "hard", style="terse")
    add(f"{base}__verbose", verbose, cat, {**tgt, "curved": tgt.get("curved", False)}, "hard", style="verbose")

out = os.path.join(os.path.dirname(__file__), "ab_corpus.json")
json.dump(corpus, open(out, "w"), indent=1)
import collections
print("corpus size:", len(corpus))
print("by category:", dict(collections.Counter(x["category"] for x in corpus)))
print("by difficulty:", dict(collections.Counter(x["difficulty"] for x in corpus)))
print("by prompt_style:", dict(collections.Counter(x["prompt_style"] for x in corpus)))
print("featured:", sum(1 for x in corpus if x["features"]), " thick:", sum(1 for x in corpus if x["target"].get("thick")))
