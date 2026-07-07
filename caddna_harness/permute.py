"""Diction permutations of a prompt that preserve semantic intent.

The PI's ask: vary the *wording* (verb, sentence frame, register) while keeping the
target shape and its dimensions identical, to test whether generation is robust to
phrasing. This is a deterministic template engine (no LLM, reproducible): it keeps the
shape noun + numeric dimensions verbatim and only rephrases around them. An optional
LLM paraphrase mode (backend="sdk") is left as a hook for richer rewrites.
"""
import re

_VERBS = ["Make", "Design", "Create", "Build", "Generate", "Produce", "Construct"]
_FRAMES = [
    "{verb} a {body}.",
    "{verb} a DNA-origami {body}.",
    "I need a {body}.",
    "Please {verb_l} a {body}.",
    "Can you {verb_l} a {body}?",
    "Target shape: a {body}.",
    "{verb} me a {body}, using DNA origami.",
    "Design goal — a {body}.",
]
# truly-equivalent shape-noun synonyms (do NOT change geometry/topology)
_SYN = {
    "sphere": ["sphere", "spherical shell", "round shell"],
    "rectangle": ["rectangle", "rectangular sheet", "flat rectangular panel"],
    "cube": ["cube", "cubic box"],
    "octahedron": ["octahedron", "octahedral wireframe"],
    "tetrahedron": ["tetrahedron", "tetrahedral cage"],
    "torus": ["torus", "ring", "doughnut ring"],
    "ellipsoid": ["ellipsoid", "ellipsoidal shell"],
    "cone": ["cone", "conical shell"],
}

def _shape_noun(prompt):
    p = prompt.lower()
    for noun in _SYN:
        if noun in p:
            return noun
    m = re.search(r"\b(a|an)\s+([a-z\-]+)", p)
    return m.group(2) if m else None

def _body(prompt, shape, syn):
    """Rebuild the '<size> <shape>' descriptive body, keeping numeric dims verbatim."""
    dims = re.findall(r"\d+(?:\.\d+)?\s*(?:nm|bp|nanometers?)?(?:\s*(?:by|x|×)\s*\d+(?:\.\d+)?)*", prompt)
    dims = [d.strip() for d in dims if any(c.isdigit() for c in d)]
    size = (", ".join(dims)).strip()
    # keep original qualifiers like "single-layer", "hollow", "flat" if present
    quals = [q for q in ("single-layer", "hollow", "flat", "closed", "solid", "open-top")
             if q in prompt.lower()]
    qual = (" ".join(quals) + " ") if quals else ""
    if size:
        return "%s%s, %s" % (qual, syn, size) if shape else "%s%s" % (qual, prompt)
    return "%s%s" % (qual, syn)

def permute(prompt, n=5, include_original=True):
    """Return up to n semantic-preserving diction variants of `prompt`."""
    shape = _shape_noun(prompt)
    syns = _SYN.get(shape, [shape or "shape"])
    out = []
    if include_original:
        out.append(prompt)
    i = 0
    seen = {prompt.strip().lower()}
    while len(out) < n and i < len(_FRAMES) * len(_VERBS) * len(syns):
        frame = _FRAMES[i % len(_FRAMES)]
        verb = _VERBS[(i // len(_FRAMES)) % len(_VERBS)]
        syn = syns[(i // (len(_FRAMES) * len(_VERBS))) % len(syns)]
        body = _body(prompt, shape, syn)
        variant = frame.format(verb=verb, verb_l=verb.lower(), body=body)
        i += 1
        if variant.strip().lower() in seen:
            continue
        seen.add(variant.strip().lower())
        out.append(variant)
    return out[:n]
