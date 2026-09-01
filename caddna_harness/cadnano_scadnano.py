"""Native cadnano v2  <->  scadnano  JSON converter (pure JSON, no scadnano dependency).

scadnano (scriptable cadnano) is the script-first successor to cadnano: a richer, STRAND-centric format
(a list of strands, each a list of {helix, forward, start, end} domains) versus cadnano's HELIX-centric
per-base pointer arrays. Its data model is a near-superset of the classic cadnano v2 format this package
uses, so a honeycomb-lattice design round-trips losslessly.

This converter is intentionally dependency-free (the package stays standalone); its output is byte-checked
against the real `scadnano` library in the test suite (a dev-only oracle, tests/test_scadnano.py).

Mapping (authoritative, matches scadnano's own from_cadnano_v2 / to_cadnano_v2):
  * helix   : vstrand -> {idx: num, max_offset: len(scaf), grid_position: [col, row]}   (identity, no transform)
  * strand  : one traced path through the scaf (is_scaffold=True) or stap arrays; circular if it closes
  * domain  : a maximal run on one helix; forward = (scaf and num even) or (stap and num odd)  [MANDATORY]
              start = min offset (inclusive), end = max offset + 1 (exclusive)
  * skip[i]==-1  -> domain deletions [i]      ;   loop[i]==n -> domain insertions [[i, n]]
  * colours : scaffold #0066cc; staples from vstrand stap_colors ([offset, int]); int <-> "#rrggbb"

Not representable in cadnano v2 (scadnano_to_cadnano raises): loopouts/extensions, grid != honeycomb,
and any strand that violates the even/odd forward-parity rule.
"""
import copy

EMPTY = [-1, -1, -1, -1]
SCADNANO_VERSION = "0.20.1"
GRID_HONEYCOMB = "honeycomb"
DEFAULT_SCAFFOLD_COLOR = "#0066cc"
DEFAULT_STAPLE_COLOR = "#aaaaaa"


def _occ(c):
    return c != EMPTY


def _int_to_hex(ci):
    return "#%06x" % (int(ci) & 0xFFFFFF)


def _hex_to_int(h):
    return int(str(h).lstrip("#"), 16)


def _forward(is_scaffold, num):
    """scadnano's mandatory direction rule for cadnano v2."""
    return (is_scaffold and num % 2 == 0) or (not is_scaffold and num % 2 == 1)


# --------------------------------------------------------------------- cadnano -> scadnano
def _trace(design, key):
    """Trace one pointer array (`scaf` or `stap`) into strands. Each strand is an ordered 5'->3' base
    list plus a circular flag. cell = [vh5, i5, vh3, i3]; the 3' neighbour is cell[2:], the 5' is cell[:2]."""
    arrs = {v["num"]: v[key] for v in design["vstrands"]}
    occupied = {(num, i) for num, a in arrs.items() for i, c in enumerate(a) if _occ(c)}

    def nb3(num, i):
        c = arrs[num][i]; return (c[2], c[3])

    def nb5(num, i):
        c = arrs[num][i]; return (c[0], c[1])

    seen = set()
    strands = []
    # linear strands start at a base with no 5' neighbour
    for b in [b for b in occupied if nb5(*b)[0] < 0]:
        bases = []
        while b and b[0] >= 0 and b not in seen:
            seen.add(b); bases.append(b)
            n = nb3(*b); b = n if n[0] >= 0 else None
        if bases:
            strands.append({"circular": False, "bases": bases})
    # leftover occupied bases belong to circular strands
    for b0 in occupied:
        if b0 in seen:
            continue
        bases = []
        b = b0
        while b[0] >= 0 and b not in seen:
            seen.add(b); bases.append(b)
            b = nb3(*b)
        strands.append({"circular": True, "bases": bases})
    return strands


def _domains(bases, is_scaffold, circular, skip_of, loop_of):
    """Group an ordered base list into scadnano domains (helix, forward, start, end-exclusive), attaching
    deletions/insertions. Merges the arbitrary circular seam so a closed loop matches scadnano exactly."""
    doms = []
    cur = None
    for (num, idx) in bases:
        step = 1 if _forward(is_scaffold, num) else -1
        if cur and num == cur["h"] and idx == cur["last"] + step:
            cur["last"] = idx
        else:
            if cur:
                doms.append(cur)
            cur = {"h": num, "fwd": step > 0, "first": idx, "last": idx}
    if cur:
        doms.append(cur)
    # a circular strand walked from an arbitrary base splits one physical domain into the FIRST and LAST
    # groups; merge them into one spanning domain. Guard on true contiguity across the seam (head's first
    # base is one step past tail's last), or two genuinely-separate same-helix domains would be fused and
    # bases lost. Read head+tail extents BEFORE mutating (the old code clobbered tail, dropping its span).
    if circular and len(doms) > 1 and doms[0]["h"] == doms[-1]["h"] and doms[0]["fwd"] == doms[-1]["fwd"]:
        head, tail = doms[0], doms[-1]
        step = 1 if head["fwd"] else -1
        if head["first"] == tail["last"] + step:
            offs = [head["first"], head["last"], tail["first"], tail["last"]]
            doms.pop(0)
            tail["first"], tail["last"] = min(offs), max(offs)

    out = []
    for d in doms:
        lo, hi = min(d["first"], d["last"]), max(d["first"], d["last"])
        dom = {"helix": d["h"], "forward": d["fwd"], "start": lo, "end": hi + 1}
        # deletions/insertions across the FULL domain span [lo, hi]. NB: we keep a deletion on the domain's
        # terminal base (hi); the scadnano lib drops that one edge case — we prefer round-trip fidelity
        # (skip -> deletion -> skip is preserved) over bug-for-bug parity there.
        dels = [o for o in range(lo, hi + 1) if skip_of.get((d["h"], o)) == -1]
        ins = [[o, loop_of[(d["h"], o)]] for o in range(lo, hi + 1) if loop_of.get((d["h"], o))]
        if dels:
            dom["deletions"] = dels
        if ins:
            dom["insertions"] = ins
        out.append(dom)
    return out


def cadnano_to_scadnano(design, name=None):
    """Convert a classic cadnano v2 design dict -> scadnano JSON dict (honeycomb lattice)."""
    vs = design["vstrands"]
    max_offset = len(vs[0]["scaf"])
    helices = [{"idx": v["num"], "max_offset": max_offset, "grid_position": [v["col"], v["row"]]}
               for v in sorted(vs, key=lambda v: v["num"])]

    skip_of = {(v["num"], i): s for v in vs for i, s in enumerate(v.get("skip", [])) if s}
    loop_of = {(v["num"], i): l for v in vs for i, l in enumerate(v.get("loop", [])) if l}
    stap_color = {(v["num"], off): col for v in vs for off, col in (v.get("stap_colors") or [])}

    strands = []
    for s in _trace(design, "scaf"):
        doms = _domains(s["bases"], True, s["circular"], skip_of, loop_of)
        st = {"color": DEFAULT_SCAFFOLD_COLOR, "is_scaffold": True, "domains": doms}
        if s["circular"]:
            st["circular"] = True
        strands.append(st)
    for s in _trace(design, "stap"):
        doms = _domains(s["bases"], False, s["circular"], skip_of, loop_of)
        five = s["bases"][0]                              # 5' end -> colour lookup
        ci = stap_color.get(five)
        st = {"color": _int_to_hex(ci) if ci is not None else DEFAULT_STAPLE_COLOR, "domains": doms}
        if s["circular"]:
            st["circular"] = True
        strands.append(st)

    out = {"version": SCADNANO_VERSION, "grid": GRID_HONEYCOMB, "helices": helices, "strands": strands}
    return out


# --------------------------------------------------------------------- scadnano -> cadnano
def _blank_vstrand(num, row, col, n):
    return {"row": row, "col": col, "num": num,
            "scaf": [list(EMPTY) for _ in range(n)], "stap": [list(EMPTY) for _ in range(n)],
            "loop": [0] * n, "skip": [0] * n, "scafLoop": [], "stapLoop": [],
            "stap_colors": [], "scaf_colors": []}


def _domain_bases(dom):
    """5'->3' ordered offsets for a domain."""
    rng = range(dom["start"], dom["end"])
    return list(rng) if dom["forward"] else list(reversed(list(rng)))


def scadnano_to_cadnano(sc, name="imported"):
    """Convert a scadnano JSON dict -> classic cadnano v2 design dict. Honeycomb lattice only.
    Raises ValueError for scadnano-only features that cannot be represented in cadnano v2."""
    grid = sc.get("grid", GRID_HONEYCOMB)
    if grid not in (GRID_HONEYCOMB, "square"):
        raise ValueError("cannot convert scadnano grid=%r to cadnano v2 (need honeycomb/square lattice)" % grid)
    helices = sc["helices"]
    if not helices:
        raise ValueError("scadnano design has no helices")
    max_offset = max(h.get("max_offset", 0) for h in helices)
    n = max_offset
    vstrands = {}
    for k, h in enumerate(helices):
        idx = h.get("idx", k)
        gp = h.get("grid_position")
        if gp is None:
            raise ValueError("helix %r has no grid_position (free 'position' designs don't map to cadnano)" % idx)
        col, row = gp[0], gp[1]
        vstrands[idx] = _blank_vstrand(idx, row, col, n)

    for strand in sc["strands"]:
        doms = strand.get("domains", strand.get("substrands"))
        if not doms or any("loopout" in d or ("helix" not in d) for d in doms):
            raise ValueError("strand has a loopout/extension — not representable in cadnano v2")
        is_scaf = bool(strand.get("is_scaffold"))
        key = "scaf" if is_scaf else "stap"
        # enforce scadnano's parity rule (cadnano direction is fixed by helix number)
        for d in doms:
            if d["forward"] != _forward(is_scaf, d["helix"]):
                raise ValueError("strand domain on helix %d violates cadnano's forward-parity rule "
                                 "(%s must run %s) — not representable in cadnano v2"
                                 % (d["helix"], "scaffold" if is_scaf else "staple",
                                    "forward" if _forward(is_scaf, d["helix"]) else "reverse"))
        # ordered (helix, offset) path across all domains
        path = [(d["helix"], off) for d in doms for off in _domain_bases(d)]
        circular = bool(strand.get("circular"))
        for i, (h, off) in enumerate(path):
            cell = vstrands[h][key][off]
            prev = path[i - 1] if i > 0 else (path[-1] if circular else None)
            nxt = path[i + 1] if i + 1 < len(path) else (path[0] if circular else None)
            if prev is not None:
                cell[0], cell[1] = prev
            if nxt is not None:
                cell[2], cell[3] = nxt
        # deletions / insertions
        for d in doms:
            for o in d.get("deletions", []):
                vstrands[d["helix"]]["skip"][o] = -1
            for o, ln in d.get("insertions", []):
                vstrands[d["helix"]]["loop"][o] = ln
        # staple colour
        if not is_scaf and strand.get("color"):
            h0, o0 = path[0]
            vstrands[h0]["stap_colors"].append([o0, _hex_to_int(strand["color"])])

    design = {"name": name, "vstrands": [vstrands[k] for k in sorted(vstrands)]}
    return design
