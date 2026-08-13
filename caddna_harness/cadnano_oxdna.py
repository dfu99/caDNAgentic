"""
cadnano_oxdna.py -- self-contained cadnano2-JSON -> oxDNA converter.

This is the geometry bridge for caDNAgentic: it reads a cadnano2 design JSON,
reconstructs every scaffold/staple strand by walking the per-base 5'/3' linked
list, places each nucleotide in 3D on the honeycomb (or square) lattice, and
writes oxDNA topology (``.top``) + configuration (``.oxdna``) files.

Pure Python + numpy. No PyQt, no cadnano2 install, no subprocess to tacoxDNA.

License note
------------
The reference converter (tacoxDNA ``src/cadnano_oxDNA.py`` and ``libs/*``) is
licensed GPLv3 (copyleft). caDNAgentic ships as a permissively-licensed,
pip-installable distribution, so vendoring GPL code is not an option. This
module is therefore a CLEAN-ROOM reimplementation written from the public
geometry of the problem:

  * cadnano stores, per virtual helix, ``scaf`` / ``stap`` arrays whose entries
    are ``[vh5p, idx5p, vh3p, idx3p]`` (a doubly linked list of bases; -1 = no
    neighbour), plus ``row`` / ``col`` / ``num`` and ``skip`` / ``loop`` arrays.
  * B-DNA geometry: ~0.34 nm axial rise per base (0.3897628551303122 oxDNA
    length units) and ~34.29 deg/bp twist (10.5 bp/turn).
  * Honeycomb virtual-helix XY packing: nearest-neighbour spacing 2.55 units,
    with the standard sqrt(3)/2 column stagger and half-step row offset for
    odd-numbered helices. Square lattice: 2.60-unit orthogonal grid.

The strand-reconstruction algorithm here (direct linked-list tracing) is an
independent design and does not reproduce tacoxDNA's effective-strand /
node-joining machinery.

What is fully implemented and verified
--------------------------------------
  * Honeycomb lattice placement, per-nucleotide 3D coordinates, finite a1/a3.
  * Strand tracing for both linear and circular (closed scaffold loop) strands.
  * Complementary base assignment (staple base = 3 - paired scaffold base).
  * oxDNA ``.top`` + ``.oxdna`` output that oxDNA can load.

Approximate / lightly-tested
----------------------------
  * Square lattice ("sq"): placement + twist implemented, but not validated
    against a square-lattice design in this package.
  * ``skip`` (base deletion) is honoured (skipped positions emit no
    nucleotide). ``loop`` (base insertion) emits extra nucleotides stacked at
    the loop position -- geometry there is only approximate. Both the bundled
    test designs contain zero skips/loops.
  * Inter-helix crossover backbone distances use an idealized uniform twist and
    a fixed groove phase; like tacoxDNA output, the configuration is meant to be
    relaxed with a short simulation before production. No relaxation is done.
"""

from __future__ import annotations

import json
import math
import os

import numpy as np

# ---------------------------------------------------------------------------
# Physical / geometric constants (B-DNA in oxDNA reduced units)
# ---------------------------------------------------------------------------
BASE_BASE = 0.3897628551303122   # axial rise per base pair (oxDNA length units)
CM_CENTER_DS = 0.6               # backbone-site offset from helix axis (= POS_BASE + 0.2)
BP_PER_TURN = 10.5               # honeycomb default (720 deg / 21 bases)
BP_PER_TURN_SQ = 10.67           # square-lattice default (~1080 deg / 32 bases)

DIST_HEXAGONAL = 2.55            # nearest-neighbour helix spacing, honeycomb
DIST_SQUARE = 2.60               # helix spacing, square lattice
GROOVE_PHASE = math.radians(160.0)  # initial backbone azimuth (groove convention)
BOX_FACTOR = 2.0

_EMPTY = (-1, -1, -1, -1)

# cadnano/oxDNA base encoding: 0=A 1=G 2=C 3=T ; complement = 3 - b
_CHAR_TO_NUM = {"A": 0, "a": 0, "G": 1, "g": 1, "C": 2, "c": 2,
                "T": 3, "t": 3, "U": 3, "u": 3}
_NUM_TO_CHAR = {0: "A", 1: "G", 2: "C", 3: "T"}


# ---------------------------------------------------------------------------
# Helix placement
# ---------------------------------------------------------------------------
def _helix_center(row, col, num, lattice):
    """XY coordinates (oxDNA units) of a virtual helix axis."""
    if lattice == "sq":
        return np.array([col * DIST_SQUARE, row * DIST_SQUARE], dtype=float)
    # honeycomb
    x = col * math.sqrt(3.0) * DIST_HEXAGONAL / 2.0
    y = row * 3.0 * DIST_HEXAGONAL / 2.0
    if num % 2 == 1:
        y += DIST_HEXAGONAL / 2.0
    return np.array([x, y], dtype=float)


def _base_azimuth(idx, twist):
    """Backbone azimuth (rad) of the *forward* strand at base index ``idx``."""
    return GROOVE_PHASE + idx * twist


# ---------------------------------------------------------------------------
# cadnano parsing
# ---------------------------------------------------------------------------
def _load(json_path_or_dict):
    if isinstance(json_path_or_dict, dict):
        return json_path_or_dict
    with open(json_path_or_dict) as fh:
        return json.load(fh)


def _as_tuple(entry):
    return (int(entry[0]), int(entry[1]), int(entry[2]), int(entry[3]))


class _Design:
    """Parsed cadnano design: geometry + occupancy + neighbour lookups."""

    def __init__(self, data, lattice, twist):
        self.lattice = lattice
        self.twist = twist
        self.vh = {}          # num -> dict(row,col,num,centre,length,skip,loop)
        self.scaf = {}        # (num, idx) -> (vh5,idx5,vh3,idx3)
        self.stap = {}        # (num, idx) -> (vh5,idx5,vh3,idx3)

        for vs in data["vstrands"]:
            num = int(vs["num"])
            scaf = vs["scaf"]
            stap = vs["stap"]
            length = max(len(scaf), len(stap))
            skip = vs.get("skip") or [0] * length
            loop = vs.get("loop") or [0] * length
            self.vh[num] = {
                "row": int(vs["row"]),
                "col": int(vs["col"]),
                "num": num,
                "centre": _helix_center(int(vs["row"]), int(vs["col"]),
                                        num, lattice),
                "length": length,
                "skip": [abs(int(x)) for x in skip],
                "loop": [int(x) for x in loop],
            }
            for idx, e in enumerate(scaf):
                t = _as_tuple(e)
                if t != _EMPTY:
                    self.scaf[(num, idx)] = t
            for idx, e in enumerate(stap):
                t = _as_tuple(e)
                if t != _EMPTY:
                    self.stap[(num, idx)] = t

    # -- occupancy helpers --------------------------------------------------
    def occupied_count(self):
        return len(self.scaf) + len(self.stap)

    def is_skipped(self, num, idx):
        vh = self.vh.get(num)
        if vh is None or idx >= len(vh["skip"]):
            return False
        return vh["skip"][idx] != 0

    def loop_count(self, num, idx):
        vh = self.vh.get(num)
        if vh is None or idx >= len(vh["loop"]):
            return 0
        return max(0, vh["loop"][idx])


# ---------------------------------------------------------------------------
# Strand reconstruction (linked-list tracing)
# ---------------------------------------------------------------------------
def _trace_strands(cells):
    """Reconstruct ordered strands from a base-neighbour map.

    ``cells`` maps (num, idx) -> (vh5, idx5, vh3, idx3).  Returns a list of
    strands; each strand is (ordered_positions, is_circular) with positions in
    5'->3' order.
    """
    strands = []
    visited = set()

    # 1. Linear strands: start at every base that has no 5' neighbour.
    for pos, (vh5, idx5, _vh3, _idx3) in cells.items():
        if (vh5, idx5) != (-1, -1):
            continue  # has a 5' neighbour -> not a strand start
        if pos in visited:
            continue
        chain = []
        cur = pos
        while cur is not None and cur in cells and cur not in visited:
            visited.add(cur)
            chain.append(cur)
            _v5, _i5, vh3, idx3 = cells[cur]
            cur = (vh3, idx3) if (vh3, idx3) != (-1, -1) else None
        strands.append((chain, False))

    # 2. Circular strands: any remaining unvisited base belongs to a loop.
    for pos in cells:
        if pos in visited:
            continue
        chain = []
        cur = pos
        while cur is not None and cur in cells and cur not in visited:
            visited.add(cur)
            chain.append(cur)
            _v5, _i5, vh3, idx3 = cells[cur]
            nxt = (vh3, idx3)
            cur = nxt if nxt != (-1, -1) else None
        strands.append((chain, True))

    return strands


# ---------------------------------------------------------------------------
# Nucleotide geometry
# ---------------------------------------------------------------------------
def _nucleotide_frame(design, num, idx, is_scaf):
    """Return (cm_pos, a1, a3) for the nucleotide of the given strand type.

    Forward strand (5'->3' with increasing idx) has a3 = +z and backbone on the
    +a1_dir side.  Reverse strand is antiparallel: a3 = -z, backbone on -a1_dir.
    On honeycomb, even-num helices carry the scaffold in the forward direction,
    odd-num helices in the reverse direction (staple is the complement).
    """
    vh = design.vh[num]
    centre = vh["centre"]
    theta = _base_azimuth(idx, design.twist)
    a1_dir = np.array([math.cos(theta), math.sin(theta), 0.0])
    axis = np.array([centre[0], centre[1], idx * BASE_BASE])

    forward_is_scaf = (num % 2 == 0)
    is_forward = (is_scaf == forward_is_scaf)

    if is_forward:
        a1 = a1_dir
        a3 = np.array([0.0, 0.0, 1.0])
    else:
        a1 = -a1_dir
        a3 = np.array([0.0, 0.0, -1.0])
    cm = axis - CM_CENTER_DS * a1
    return cm, a1, a3


# ---------------------------------------------------------------------------
# Sequence assignment
# ---------------------------------------------------------------------------
def _scaffold_sequence(n, seq, rng):
    if seq:
        nums = [_CHAR_TO_NUM.get(c, None) for c in seq if c.strip()]
        nums = [x for x in nums if x is not None]
        if len(nums) >= n:
            return nums[:n]
        return nums + list(rng.integers(0, 4, n - len(nums)))
    return list(rng.integers(0, 4, n))


# ---------------------------------------------------------------------------
# Output writers
# ---------------------------------------------------------------------------
def _box_side(design):
    rows = [v["row"] for v in design.vh.values()]
    cols = [v["col"] for v in design.vh.values()]
    lens = [v["length"] for v in design.vh.values()]
    dist = DIST_SQUARE if design.lattice == "sq" else DIST_HEXAGONAL
    dr = dist * (max(rows) - min(rows) + 2)
    dc = dist * (max(cols) - min(cols) + 2)
    dl = BASE_BASE * (max(lens) + 2)
    return 2.0 * max(dr, dc, dl) * BOX_FACTOR


def cadnano_to_oxdna(json_path_or_dict, out_dir, seq=None,
                     lattice="he", seed=0, bp_per_turn=None):
    """Convert a cadnano2 design to oxDNA topology + configuration files.

    Parameters
    ----------
    json_path_or_dict : str | dict
        Path to a cadnano2 JSON file, or an already-parsed dict.
    out_dir : str
        Directory to write ``cadnano.top`` and ``cadnano.oxdna`` into.
    seq : str, optional
        Scaffold sequence (A/C/G/T). Applied 5'->3' along the scaffold; staple
        bases are set complementary at paired positions. Random if omitted.
    lattice : {"he", "sq"}
        Lattice type. "he" (honeycomb) is the validated path.
    seed : int
        RNG seed for random base assignment.

    Returns
    -------
    dict with keys ``top``, ``oxdna`` (file paths), ``n_nt`` (total
    nucleotides written) and ``scaffold_nt`` (scaffold nucleotide count).
    """
    lattice = "sq" if lattice == "sq" else "he"
    # bp_per_turn overrides the lattice default so the lab can probe twist-correction (the canon's
    # 10.67 bp/turn underwinding) as a continuous knob and test whether it relieves as-built strain.
    _bpt = float(bp_per_turn) if bp_per_turn else (BP_PER_TURN_SQ if lattice == "sq" else BP_PER_TURN)
    twist = 2.0 * math.pi / _bpt
    rng = np.random.default_rng(seed)

    data = _load(json_path_or_dict)
    design = _Design(data, lattice, twist)

    scaf_strands = _trace_strands(design.scaf)
    stap_strands = _trace_strands(design.stap)

    # ---- assign scaffold sequence -----------------------------------------
    scaf_positions = [p for chain, _circ in scaf_strands for p in chain]
    scaf_seq = _scaffold_sequence(len(scaf_positions), seq, rng)
    scaf_base = {pos: b for pos, b in zip(scaf_positions, scaf_seq)}

    # ---- build the ordered nucleotide list --------------------------------
    # Each element: dict(strand, base, cm, a1, a3, n3, n5)
    nucleotides = []
    strand_id = 0

    def _emit(chain, is_circular, is_scaf):
        nonlocal strand_id
        # Expand skips (drop) and loops (duplicate) into placement instructions.
        placements = []  # (num, idx, base_override_or_None)
        for (num, idx) in chain:
            if design.is_skipped(num, idx):
                continue
            placements.append((num, idx))
            for _ in range(design.loop_count(num, idx)):
                placements.append((num, idx))  # extra looped nucleotide
        if not placements:
            return
        start = len(nucleotides)
        L = len(placements)
        for p, (num, idx) in enumerate(placements):
            cm, a1, a3 = _nucleotide_frame(design, num, idx, is_scaf)
            if is_scaf:
                base = scaf_base.get((num, idx), int(rng.integers(0, 4)))
            else:
                paired = scaf_base.get((num, idx))
                base = (3 - paired) if paired is not None else int(rng.integers(0, 4))
            g = start + p
            if is_circular:
                n5 = g - 1 if p > 0 else start + L - 1
                n3 = g + 1 if p < L - 1 else start
            else:
                n5 = g - 1 if p > 0 else -1
                n3 = g + 1 if p < L - 1 else -1
            nucleotides.append({
                "strand": strand_id, "base": base,
                "cm": cm, "a1": a1, "a3": a3, "n3": n3, "n5": n5,
            })
        strand_id += 1

    scaffold_nt_start = 0
    for chain, circ in scaf_strands:
        _emit(chain, circ, True)
    scaffold_nt = len(nucleotides) - scaffold_nt_start
    for chain, circ in stap_strands:
        _emit(chain, circ, False)

    n_nt = len(nucleotides)
    n_strands = strand_id

    # ---- write files ------------------------------------------------------
    os.makedirs(out_dir, exist_ok=True)
    top_path = os.path.join(out_dir, "cadnano.top")
    conf_path = os.path.join(out_dir, "cadnano.oxdna")

    side = _box_side(design)

    with open(top_path, "w") as ftop:
        ftop.write("%d %d\n" % (n_nt, n_strands))
        for nt in nucleotides:
            ftop.write("%d %s %d %d\n" % (
                nt["strand"] + 1, _NUM_TO_CHAR[nt["base"]], nt["n3"], nt["n5"]))

    with open(conf_path, "w") as fconf:
        fconf.write("t = 0\n")
        fconf.write("b = %f %f %f\n" % (side, side, side))
        fconf.write("E = 0 0 0\n")
        for nt in nucleotides:
            cm, a1, a3 = nt["cm"], nt["a1"], nt["a3"]
            fconf.write(
                "%f %f %f %f %f %f %f %f %f 0 0 0 0 0 0\n" % (
                    cm[0], cm[1], cm[2],
                    a1[0], a1[1], a1[2],
                    a3[0], a3[1], a3[2]))

    return {
        "top": top_path,
        "oxdna": conf_path,
        "n_nt": n_nt,
        "scaffold_nt": scaffold_nt,
    }


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 3:
        print("usage: cadnano_oxdna.py <cadnano.json> <out_dir> [lattice]")
        raise SystemExit(1)
    latt = sys.argv[3] if len(sys.argv) > 3 else "he"
    res = cadnano_to_oxdna(sys.argv[1], sys.argv[2], lattice=latt)
    print(res)
