"""Native cadnano2-format editing — load a cadnano2 JSON, edit it, and save it STILL cadnano2-compatible
(re-openable in cadnano2), with no cadnano2/PyQt install. This is the marquee "point caDNAgentic at a
cadnano JSON and change it" capability.

The cadnano2 legacy file format (what these .json files are):
  {"name": str, "vstrands": [ {row, col, num, scaf, stap, loop, skip,
                               scafLoop, stapLoop, stap_colors, scaf_colors}, ... ]}
  scaf[i] / stap[i] = [vh5p, idx5p, vh3p, idx3p]  — the base at index i on this helix: its 5' neighbor
    is (vh5p, idx5p) and its 3' neighbor is (vh3p, idx3p); EMPTY = [-1,-1,-1,-1] means no base there.
  loop[i] / skip[i] = per-position insertion (+n) / deletion (-1).
  Direction/parity: even num goes low->high index, odd num goes high->low (the crossover-parity rule
  `(row+col)%2` / num%2 from lessons.md; nick-healing below uses it).

Every edit here is FORMAT-PRESERVING (only the scaf/stap pointer arrays are touched) and is checked with
caddna_harness.cadnano_verify, so a round-trip load->edit->save stays loadable in cadnano2. Low-level
crossover surgery is deliberately explicit (set/remove one connection at a time, with a verify), because
auto-inserting crossovers is exactly where cadnano's own createXover silently splits strands.
"""
import json
import copy as _copy

from . import cadnano_verify as _cv

EMPTY = [-1, -1, -1, -1]


# ---------------------------------------------------------------- load / save (lossless)
def load(path):
    with open(path) as f:
        return json.load(f)


def save(design, path):
    """Write cadnano2-compatible JSON. Only the pointer arrays are ever mutated by the ops here, and
    every other key is preserved verbatim, so the file re-opens in cadnano2 unchanged except the edit."""
    with open(path, "w") as f:
        json.dump(design, f)
    return path


def copy(design):
    return _copy.deepcopy(design)


def _helix(design, num):
    for v in design["vstrands"]:
        if v["num"] == num:
            return v
    raise KeyError("no helix num=%s" % num)


def _base(design, num, idx, strand):
    return _helix(design, num)[strand][idx]


# ---------------------------------------------------------------- describe
def describe(design):
    """A structural summary + the verifier verdict — 'what is this design'."""
    passed, report = _cv.verify_design(design)
    vs = design["vstrands"]
    scaf_bp = sum(1 for v in vs for e in v["scaf"] if e != EMPTY)
    stap_bp = sum(1 for v in vs for e in v["stap"] if e != EMPTY)
    return {
        "name": design.get("name"),
        "n_helices": len(vs),
        "helix_nums": sorted(v["num"] for v in vs),
        "length": len(vs[0]["scaf"]) if vs else 0,
        "scaffold_bp": scaf_bp, "staple_bp": stap_bp,
        "scaffold_oligos": _cv.verify_scaffold_connectivity(design),
        "cadnano_valid": passed,
        "verifier": report,
    }


# ---------------------------------------------------------------- nicks (break / heal a strand)
def place_nick(design, num, idx, strand="scaf"):
    """Break `strand` between base (num, idx) and its 3' neighbor — i.e. introduce a nick. Severs both
    the 3' pointer here and the matching 5' back-pointer on the neighbor, so the strand splits cleanly
    (scaffold oligo count +1). Mutates `design` in place; returns it."""
    v = _helix(design, num)
    e = v[strand][idx]
    if e == EMPTY:
        raise ValueError("H%s[%s] %s is empty — nothing to nick" % (num, idx, strand))
    nvh, nidx = e[2], e[3]
    e[2] = -1; e[3] = -1                                  # this base loses its 3'
    if nvh >= 0 and nidx >= 0:
        nb = _helix(design, nvh)[strand][nidx]
        if nb[0] == num and nb[1] == idx:                # neighbor's 5' pointed back here -> clear it
            nb[0] = -1; nb[1] = -1
    return design


def heal_nick(design, num, idx, strand="scaf"):
    """Reconnect base (num, idx) to its ADJACENT lattice neighbor in the 3' direction (parity-aware),
    undoing a nick when the neighbor is the lattice-adjacent base. even num -> 3' neighbor is idx+1;
    odd num -> idx-1."""
    v = _helix(design, num)
    e = v[strand][idx]
    if e == EMPTY:
        raise ValueError("H%s[%s] %s is empty" % (num, idx, strand))
    nidx = idx + 1 if (num % 2 == 0) else idx - 1
    if not (0 <= nidx < len(v[strand])) or v[strand][nidx] == EMPTY:
        raise ValueError("no lattice-adjacent base to heal to at H%s[%s]" % (num, nidx))
    e[2] = num; e[3] = nidx
    nb = v[strand][nidx]
    nb[0] = num; nb[1] = idx
    return design


# ---------------------------------------------------------------- crossovers (explicit, verified)
def set_crossover(design, a_num, a_idx, b_num, b_idx, strand="scaf"):
    """Route the 3' end of base (a_num, a_idx) into base (b_num, b_idx) (a crossover), and set the
    reciprocal 5' back-pointer on b. Any base previously 5'-connected to b is nicked first so no dangling
    reference survives. LOW-LEVEL and explicit by design — verify() after composing a full crossover."""
    a = _base(design, a_num, a_idx, strand)
    b = _base(design, b_num, b_idx, strand)
    if a == EMPTY or b == EMPTY:
        raise ValueError("crossover endpoint is empty")
    # detach whoever currently feeds into b's 5' (avoid an orphaned pointer)
    if b[0] >= 0 and b[1] >= 0:
        old = _base(design, b[0], b[1], strand)
        if old is not EMPTY and old[2] == b_num and old[3] == b_idx:
            old[2] = -1; old[3] = -1
    a[2] = b_num; a[3] = b_idx
    b[0] = a_num; b[1] = a_idx
    return design


def remove_crossover(design, num, idx, strand="scaf"):
    """Sever the crossover leaving the 3' end of (num, idx) when it points to a DIFFERENT helix, and
    clear the matching 5' back-pointer. (Use place_nick for a same-helix break.)"""
    e = _base(design, num, idx, strand)
    if e == EMPTY or e[2] < 0 or e[2] == num:
        raise ValueError("H%s[%s] %s has no inter-helix crossover on its 3' end" % (num, idx, strand))
    nb = _base(design, e[2], e[3], strand)
    if nb is not EMPTY and nb[0] == num and nb[1] == idx:
        nb[0] = -1; nb[1] = -1
    e[2] = -1; e[3] = -1
    return design


def move_crossover(design, num, from_idx, to_idx, strand="scaf"):
    """Move ONE half-crossover from (num, from_idx) to (num, to_idx), keeping the same partner helix.
    LOW-LEVEL — to move a whole crossover use move_full_crossover(). Verify() after."""
    e = _base(design, num, from_idx, strand)
    if e == EMPTY or e[2] < 0 or e[2] == num:
        raise ValueError("no inter-helix crossover at H%s[%s]" % (num, from_idx))
    partner_num, partner_idx = e[2], e[3]
    remove_crossover(design, num, from_idx, strand)
    return set_crossover(design, num, to_idx, partner_num, partner_idx, strand)


# ---------------------------------------------------------------- THE definition: a crossover is FULL
# A "crossover" between two helices is a FULL (DOUBLE) crossover: TWO reciprocal half-crossovers at
# adjacent indices idx and idx+1 (a LEFT half + a RIGHT half). A single half is NOT a crossover — it is a
# serpentine turn / dangling end. This is codified here (not in prose memory) precisely because that
# definition drifted: rendering a lone half-crossover as "the crossover" is the classic mistake. To ADD /
# MOVE / REMOVE a crossover, use these, not the low-level half-ops above. Mirrors cadnano's createXover
# pair (createXover(a,i,b,i); createXover(b,i+1,a,i+1)).
def full_crossover(design, a_num, b_num, idx, strand="scaf"):
    """Add a FULL (double) crossover between helices a_num and b_num at idx: LEFT half carries a's 3'->b's
    5' at idx; RIGHT half carries b's 3'->a's 5' at idx+1. Use THIS to 'add a crossover'. verify() after."""
    set_crossover(design, a_num, idx, b_num, idx, strand)              # left half
    set_crossover(design, b_num, idx + 1, a_num, idx + 1, strand)      # right half (reciprocal)
    return design


def is_full_crossover(design, a_num, b_num, idx, strand="scaf"):
    """True iff a full (double) crossover joins a_num<->b_num at idx (both reciprocal halves present).
    Use to VERIFY a crossover is full, not a lone half — the check the drift needed."""
    a = _base(design, a_num, idx, strand); br = _base(design, b_num, idx + 1, strand)
    left = a is not EMPTY and a[2] == b_num and a[3] == idx
    right = br is not EMPTY and br[2] == a_num and br[3] == idx + 1
    return bool(left and right)


def remove_full_crossover(design, a_num, b_num, idx, strand="scaf"):
    """Remove BOTH reciprocal halves of the full crossover at idx (the inverse of full_crossover)."""
    remove_crossover(design, a_num, idx, strand)
    remove_crossover(design, b_num, idx + 1, strand)
    return design


def move_full_crossover(design, a_num, b_num, from_idx, to_idx, strand="scaf"):
    """Move a whole (double) crossover a_num<->b_num from from_idx to to_idx — both halves together."""
    remove_full_crossover(design, a_num, b_num, from_idx, strand)
    return full_crossover(design, a_num, b_num, to_idx, strand)


# ---------------------------------------------------------------- resize
def resize(design, new_length):
    """Extend or truncate every helix to `new_length` bases, keeping all arrays consistent (scaf/stap
    padded with EMPTY, loop/skip with 0). Extending is always safe (adds empty columns); truncating
    clears any pointer that would dangle past the new end, so the result stays decode-valid."""
    for v in design["vstrands"]:
        cur = len(v["scaf"])
        if new_length > cur:
            for arr, fill in (("scaf", EMPTY), ("stap", EMPTY), ("loop", 0), ("skip", 0)):
                if arr in v:
                    v[arr] = v[arr] + [list(fill) if isinstance(fill, list) else fill
                                      for _ in range(new_length - cur)]
        elif new_length < cur:
            for arr in ("scaf", "stap", "loop", "skip"):
                if arr in v:
                    v[arr] = v[arr][:new_length]
            for arr in ("scaf", "stap"):
                for e in v[arr]:                          # clear pointers into the truncated region
                    if e != EMPTY:
                        if e[1] >= new_length:
                            e[0] = -1; e[1] = -1
                        if e[3] >= new_length:
                            e[2] = -1; e[3] = -1
    return design


def verify(design):
    """(passed, report) from the shipped cadnano verifier — run after edits."""
    return _cv.verify_design(design)
