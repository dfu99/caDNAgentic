"""Post-generation CAVITY edits on a cadnano2 JSON design — "move the hole", "resize the hole".

A cavity is a per-helix scaffold GAP: a contiguous run of EMPTY cells on a set of honeycomb pairs,
flanked by boundary crossovers at lattice-valid columns. Moving or resizing it means re-wiring those
boundary crossovers (parity-aware) and re-filling / re-clearing the scaffold between them so the
scaffold stays a single closed loop.

This module LIFTS the proven routing surgery from tools/gen_cavity_sweep.py (which only ever CENTERED
the cavity) into a package primitive and GENERALIZES it: the cavity centre is now a parameter, the
cavity pairs and their per-row valid-column offset sets are auto-detected, and every result is gated
by caddna_harness.cadnano_verify (scaffold must stay one closed loop — scaffold_starts == 0). It is the
substrate for the post-generation "precise edit" benchmark (edit_bench.py).

The offset sets encode the honeycomb-lattice rule that different rows admit crossovers at different
columns (the p0/p1/p2 neighbour directions from the lattice reference); they are read back from the
design's own existing boundaries when a row isn't in the known table, so this stays template-agnostic.
"""
import copy as _copy

from . import cadnano_verify as _cv

EMPTY = [-1, -1, -1, -1]
STEP = 21
NM_PER_BP = 0.34

# Per-honeycomb-row valid boundary-column offsets (mod STEP), from the verified 2x12/2x22 templates.
_ROW_OFFSETS = {12: [4, 5, 15, 16], 13: [1, 2, 11, 12]}
_DEFAULT_OFFSETS = [1, 2, 4, 5, 11, 12, 15, 16]  # union fallback for an unknown row


def _helix(design, num):
    for v in design["vstrands"]:
        if v["num"] == num:
            return v
    raise KeyError("no helix num=%s" % num)


def nearest_valid(target, offsets, helix_len):
    """The lattice-valid column (k*STEP + offset) closest to `target`."""
    best = None
    for k in range(helix_len // STEP + 1):
        for off in offsets:
            pos = k * STEP + off
            if 0 <= pos < helix_len and (best is None or abs(pos - target) < abs(best - target)):
                best = pos
    return best


def _inner_gap(scaf):
    """The single inner EMPTY run flanked by data on both sides -> (gap_lo, gap_hi) inclusive, or None.
    Boundary DATA columns are gap_lo-1 (left) and gap_hi+1 (right)."""
    n = len(scaf)
    runs, i = [], 0
    while i < n:
        if scaf[i] == EMPTY:
            j = i
            while j + 1 < n and scaf[j + 1] == EMPTY:
                j += 1
            runs.append((i, j))
            i = j + 1
        else:
            i += 1
    for lo, hi in runs:
        if lo > 0 and hi < n - 1 and scaf[lo - 1] != EMPTY and scaf[hi + 1] != EMPTY:
            return (lo, hi)
    return None


def cavity_helices(design):
    """Nums of helices carrying an inner scaffold gap."""
    return {v["num"] for v in design["vstrands"] if _inner_gap(v["scaf"]) is not None}


def cavity_pairs(design):
    """Auto-detected honeycomb cavity pairs [(ha, hb, row), ...] — adjacent (even, even+1) nums that
    both carry a gap, tagged with their row (which selects the valid-column offset set)."""
    cav = cavity_helices(design)
    by_num = {v["num"]: v for v in design["vstrands"]}
    pairs = []
    for num in sorted(cav):
        if num % 2 == 0 and (num + 1) in cav:
            pairs.append((num, num + 1, by_num[num]["row"]))
    return pairs


def _offsets_for(row):
    return _ROW_OFFSETS.get(row, _DEFAULT_OFFSETS)


def cavity_info(design):
    """Geometric read-back of the cavity — THE asserter for 'did the edit land where I asked'.

    Returns {n_cavity_helices, pairs:[{ha,hb,row,gap,left_col,right_col,center_col,width_bp}],
    center_col, width_bp, aligned}. center_col/width_bp are the mean across pairs; `aligned` is True
    when every pair shares the same width to within 2 bp (a sanity flag)."""
    pairs = []
    for ha, hb, row in cavity_pairs(design):
        g = _inner_gap(_helix(design, ha)["scaf"])
        if g is None:
            continue
        lo, hi = g
        left, right = lo - 1, hi + 1          # boundary DATA columns
        width = right - left                  # gap width in bp (span between boundaries)
        pairs.append({"ha": ha, "hb": hb, "row": row, "gap": [lo, hi],
                      "left_col": left, "right_col": right,
                      "center_col": (left + right) // 2, "width_bp": width})
    if not pairs:
        return {"n_cavity_helices": 0, "pairs": [], "center_col": None, "width_bp": 0, "aligned": True}
    centers = [p["center_col"] for p in pairs]
    widths = [p["width_bp"] for p in pairs]
    return {
        "n_cavity_helices": len(cavity_helices(design)),
        "pairs": pairs,
        "center_col": round(sum(centers) / len(centers)),
        "width_bp": round(sum(widths) / len(widths)),
        "width_nm": round(sum(widths) / len(widths) * NM_PER_BP, 1),
        "aligned": max(widths) - min(widths) <= 2,
    }


def _move_pair_bounds(result, vs, ha, hb, new_left, new_right):
    """Re-wire one cavity pair so its gap runs (new_left, new_right) exclusive. Verbatim routing surgery
    from tools/gen_cavity_sweep.move_cavity_width.move_pair_bounds — proven to keep the scaffold closed;
    only the boundary columns are parameters here."""
    sa, sb = vs[ha]["scaf"], vs[hb]["scaf"]
    xo_pos = _intra_pair_xovers(result, ha, hb)
    if len(xo_pos) < 2:
        return
    edges = [xo_pos[0], xo_pos[-1]]
    interior = [p for p in xo_pos if p not in edges]
    if len(interior) < 2:
        return

    # Remove old interior (boundary) crossovers -> restore self-connections
    for pos in interior:
        for s, h, partner in [(sa, ha, hb), (sb, hb, ha)]:
            if s[pos] == EMPTY:
                continue
            direction = 1 if ((vs[h]["row"] + vs[h]["col"]) % 2 == 0) else -1
            if s[pos][0] == partner:
                s[pos][0] = h; s[pos][1] = pos - 1 if direction == 1 else pos + 1
            if s[pos][2] == partner:
                s[pos][2] = h; s[pos][3] = pos + 1 if direction == 1 else pos - 1

    # Fill scaffold from the outer edges up to the new boundaries
    for s, h in [(sa, ha), (sb, hb)]:
        direction = 1 if ((vs[h]["row"] + vs[h]["col"]) % 2 == 0) else -1
        for i in range(edges[0], new_left + 1):
            if s[i] == EMPTY:
                s[i] = [h, i - 1, h, i + 1] if direction == 1 else [h, i + 1, h, i - 1]
        for i in range(new_right, edges[-1] + 1):
            if s[i] == EMPTY:
                s[i] = [h, i - 1, h, i + 1] if direction == 1 else [h, i + 1, h, i - 1]

    # Clear the gap between the new boundaries
    for s, h in [(sa, ha), (sb, hb)]:
        for i in range(new_left + 1, new_right):
            s[i] = EMPTY

    # Ensure the boundary cells exist as self-connections before wiring the crossover
    for s, h in [(sa, ha), (sb, hb)]:
        direction = 1 if ((vs[h]["row"] + vs[h]["col"]) % 2 == 0) else -1
        for b in (new_left, new_right):
            if s[b] == EMPTY:
                s[b] = [h, b - 1, h, b + 1] if direction == 1 else [h, b + 1, h, b - 1]

    # Wire the two boundary crossovers (even helix ha -> odd helix hb)
    sa[new_left][2] = hb; sa[new_left][3] = new_left
    sb[new_left][0] = ha; sb[new_left][1] = new_left
    sa[new_right][0] = hb; sa[new_right][1] = new_right
    sb[new_right][2] = ha; sb[new_right][3] = new_right

    # Fix the inward self-connection at each boundary
    for s, h in [(sa, ha), (sb, hb)]:
        direction = 1 if ((vs[h]["row"] + vs[h]["col"]) % 2 == 0) else -1
        if direction == 1:
            if s[new_left][0] == h:
                s[new_left][1] = new_left - 1
            if s[new_right][2] == h:
                s[new_right][3] = new_right + 1
        else:
            if s[new_left][2] == h:
                s[new_left][3] = new_left - 1
            if s[new_right][0] == h:
                s[new_right][1] = new_right + 1


def _intra_pair_xovers(design, ha_num, hb_num):
    vs = {v["num"]: v for v in design["vstrands"]}
    sa = vs[ha_num]["scaf"]
    out = []
    for i, t in enumerate(sa):
        if t == EMPTY:
            continue
        if t[0] == hb_num or t[2] == hb_num:
            out.append(i)
    return sorted(out)


def _repair_dangling(result, vs):
    """Restore any inter-helix pointer that now targets an EMPTY cell to a self-connection (the same
    dangling-ref cleanup tools/gen_cavity_sweep does after a width change)."""
    fixed = 0
    for v in result["vstrands"]:
        scaf, h = v["scaf"], v["num"]
        direction = 1 if ((v["row"] + v["col"]) % 2 == 0) else -1
        for i, t in enumerate(scaf):
            if t == EMPTY:
                continue
            if t[0] >= 0 and t[0] != h and vs[t[0]]["scaf"][t[1]] == EMPTY:
                scaf[i][0] = h; scaf[i][1] = i - 1 if direction == 1 else i + 1; fixed += 1
            if t[2] >= 0 and t[2] != h and vs[t[2]]["scaf"][t[3]] == EMPTY:
                scaf[i][2] = h; scaf[i][3] = i + 1 if direction == 1 else i - 1; fixed += 1
    return fixed


def cavity_center_bounds(design, target_gap_bp=None):
    """Routable range of cavity centre columns as a (lo, hi) NECESSARY bound, or None if no cavity.

    A pair's boundaries can only move *between* that pair's two outermost scaffold crossovers (set_cavity
    holds those fixed and re-wires the interior). With half = target_gap_bp // 2 the centre must clear
    each outer crossover by `half`, giving lo = max(left outer xover) + half, hi = min(right outer xover)
    - half across all pairs. This is necessary, NOT sufficient: lattice-column snapping and interior
    crossover structure can tighten the achievable band further — the post-edit scaffold check in
    set_cavity is the exact arbiter. Use this for an up-front sanity range, not a guarantee."""
    pairs = cavity_pairs(design)
    if not pairs:
        return None
    if target_gap_bp is None:
        target_gap_bp = cavity_info(design)["width_bp"]
    half = target_gap_bp // 2
    los, his = [], []
    for ha, hb, row in pairs:
        xo = _intra_pair_xovers(design, ha, hb)
        if len(xo) >= 2:
            los.append(xo[0]); his.append(xo[-1])
    if not los:
        return None
    return (max(los) + half, min(his) - half)


def set_cavity(design, target_center_col, target_gap_bp, verify=True):
    """Move + resize the cavity so it is centred at `target_center_col` with width `target_gap_bp`
    (each pair snaps to its own row's valid columns). Returns a NEW design; does not mutate the input.

    Raises ValueError if the design has no cavity, if `target_center_col` is outside the routable span
    (see cavity_center_bounds), or (when verify=True) if the edit would still break the scaffold into more
    than one oligo. Cadnano columns are in the raw lattice frame (a 2x12 template's cavity lives around
    col 118, not near 0) — cavity_info reports the current centre."""
    pairs = cavity_pairs(design)
    if not pairs:
        raise ValueError("design has no detectable cavity to edit")
    bounds = cavity_center_bounds(design, target_gap_bp)
    if bounds is not None and not (bounds[0] <= target_center_col <= bounds[1]):
        cur = cavity_info(design).get("center_col")
        raise ValueError(
            "target_center_col=%d is outside the cavity's routable span [%d, %d] "
            "(cavity currently centred at col %s, width %d bp) — pick a centre inside this span"
            % (target_center_col, bounds[0], bounds[1], cur, target_gap_bp))
    result = _copy.deepcopy(design)
    vs = {v["num"]: v for v in result["vstrands"]}
    helix_len = len(result["vstrands"][0]["scaf"])
    half = target_gap_bp // 2
    for ha, hb, row in pairs:
        offs = _offsets_for(row)
        new_left = nearest_valid(target_center_col - half, offs, helix_len)
        new_right = nearest_valid(target_center_col + half, offs, helix_len)
        if new_right <= new_left:
            new_right = nearest_valid(new_left + target_gap_bp, offs, helix_len)
        _move_pair_bounds(result, vs, ha, hb, new_left, new_right)
    _repair_dangling(result, vs)
    if verify:
        starts = _cv.verify_scaffold_connectivity(result)
        if starts != 1:
            cur = cavity_info(design).get("center_col")
            raise ValueError(
                "edit broke the scaffold: %d oligos (want 1 closed loop). target_center_col=%d passed the "
                "routable-span check but did not route cleanly (lattice snapping / interior crossovers) — "
                "move the cavity in smaller steps toward the target (it currently sits at col %s)"
                % (starts, target_center_col, cur))
    return result


def move_cavity(design, target_center_col, verify=True):
    """Translate the hole so its centre sits at `target_center_col`, keeping the current width."""
    info = cavity_info(design)
    return set_cavity(design, target_center_col, info["width_bp"], verify=verify)


def resize_cavity(design, target_gap_bp=None, target_width_nm=None, verify=True):
    """Widen/narrow the hole to `target_gap_bp` (or `target_width_nm`), keeping the current centre."""
    if target_gap_bp is None:
        if target_width_nm is None:
            raise ValueError("give target_gap_bp or target_width_nm")
        target_gap_bp = round(target_width_nm / NM_PER_BP)
    info = cavity_info(design)
    return set_cavity(design, info["center_col"], target_gap_bp, verify=verify)
