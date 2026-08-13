"""Native STAPLE generation for cadnano2 honeycomb designs — the layer that turns a
scaffold-only route (``caddna_harness.cadnano_generate``) into a FINISHED, manufacturable
origami.

``cadnano_generate`` lays a single closed scaffold loop but leaves every ``stap`` array
EMPTY, so the design is one giant ssDNA strand that tangles under MD and flunks the
physical-integrity gate (``caddna_harness.structure_evals``: ``staples_ok`` fails,
``n_strands == 1``). This module adds the staple strands:

    add_staples(design, target_bp=32, min_leg=3) -> design   # mutates + returns

What it produces (matched to the verified template ``templates/2x12_rectangle_cavity.json``):

  * FULL complementary coverage — every scaffold base gets a paired staple base.
  * Staples ANTIPARALLEL to the scaffold (even helix scaffold runs low->high, so its
    staples run high->low; odd helix the reverse).
  * Periodic inter-helix double crossovers on the honeycomb PERIOD (21 bases), placed
    between GEOMETRIC neighbours (not merely consecutive helix numbers) so a crossover
    never spans a non-adjacent, over-stretched gap. Each seam's crossover PHASE is chosen
    to minimise the backbone bond length the oxDNA converter gives it (the index where the
    two antiparallel staple backbones sit closest) — off-phase crossovers are what add long
    bonds, so this is what makes staples REDUCE over-stretch instead of adding it. The three
    honeycomb directions yield three distinct phases; a collision guard skips any crossover
    whose cells a neighbouring seam already claimed.
  * A target-length staple breaker (clean-room, NOT the Dijkstra optimiser): the woven
    continuous staple paths are nicked into pieces near ``target_bp``, respecting a
    minimum-leg rule (no nick within ``min_leg`` bases of a crossover) — the AutoBreak
    ``all3`` / length constraints, without importing autobreak or cadnano2.

Clean-room: pure Python + the package's own honeycomb geometry (``_helix_center`` from
``cadnano_oxdna``). No cadnano2, no autobreak, no PyQt at runtime — ships in the pure wheel.

cadnano cell format (unchanged from the rest of the package):
    stap[base] = [prev_vh, prev_idx, next_vh, next_idx]   (5' neighbour, 3' neighbour)
    a crossover cell has prev_vh or next_vh != this helix num; a strand terminus uses -1;
    an unoccupied cell is [-1,-1,-1,-1].
"""
import math

from .cadnano_generate import EMPTY, _STEP
from .cadnano_oxdna import _helix_center, GROOVE_PHASE, BASE_BASE, BP_PER_TURN

_TWIST = 2.0 * math.pi / BP_PER_TURN     # rad/base, honeycomb (matches the oxDNA converter)

# staple-length window (nt). Centred on target_bp; the template's finished staples sit
# ~18-49 nt, and AutoBreak's defaults aim for a mean in this band.
_MIN_SEG = 18
_MAX_SEG = 49
# keep the outermost crossover of each seam this far from the occupancy edge, so the
# edge "U-turn" staple it forms is >= ~_MIN_SEG nt rather than a short stub.
_EDGE_MARGIN = 9

# a small palette of cadnano colour ints for staple 5' starts (purely cosmetic)
_PALETTE = [13369344, 8947848, 5749504, 243362, 1507550, 11184640, 16225054,
            3355443, 29184, 12060012, 16204552, 7536862, 1440607, 12060012]


# --------------------------------------------------------------------------- geometry
def _occupied(v):
    """Sorted list of scaffold-occupied base indices on a vstrand (staples cover exactly these)."""
    return [i for i, e in enumerate(v['scaf']) if e != EMPTY]


def _runs(occ):
    """Split a sorted occupancy list into maximal contiguous runs [(lo, hi), ...]."""
    runs = []
    if not occ:
        return runs
    lo = prev = occ[0]
    for i in occ[1:]:
        if i == prev + 1:
            prev = i
        else:
            runs.append((lo, prev))
            lo = prev = i
    runs.append((lo, prev))
    return runs


def _stap_backbone(cen, c, forward):
    """oxDNA backbone-site (com + POS_BACK*a1 == axis - a1) of a STAPLE nucleotide, matching
    cadnano_oxdna placement + structure_evals' bond geometry. ``forward`` True for odd-helix
    staples (a1 = +a1_dir), False for even-helix staples (a1 = -a1_dir -> site = axis + a1_dir)."""
    th = GROOVE_PHASE + c * _TWIST
    ux, uy = math.cos(th), math.sin(th)
    z = c * BASE_BASE
    if forward:                                       # site = axis - a1_dir
        return (cen[0] - ux, cen[1] - uy, z)
    return (cen[0] + ux, cen[1] + uy, z)              # site = axis + a1_dir


def _seam_offset(cenE, cenO):
    """Best phase c0 (mod 21) for a double crossover between even helix E and odd helix O:
    the index at which the two antiparallel staple backbones sit closest (minimising the worse
    of the two half-crossover bond lengths). A crossover placed off-phase is over-stretched, so
    this is what keeps staple crossovers physical rather than adding long bonds."""
    def d(a, b):
        return math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(3)))
    best_c, best_score = 0, 1e18
    for c0 in range(_STEP):
        d0 = d(_stap_backbone(cenE, c0, False), _stap_backbone(cenO, c0, True))
        d1 = d(_stap_backbone(cenE, c0 + 1, False), _stap_backbone(cenO, c0 + 1, True))
        score = max(d0, d1)
        if score < best_score:
            best_score, best_c = score, c0
    return best_c


def _neighbor_edges(vs):
    """Geometric honeycomb neighbours (spacing 2.55) as edges (a, b, offset), where ``offset``
    is the physically-optimal crossover phase (mod 21) for that seam (see ``_seam_offset``).
    Crossing only between true neighbours avoids spanning a non-adjacent, over-stretched gap."""
    cen = {n: _helix_center(v['row'], v['col'], n, 'he') for n, v in vs.items()}
    edges = []
    nums = sorted(vs)
    for ai, a in enumerate(nums):
        for b in nums[ai + 1:]:
            if abs(math.hypot(cen[b][0] - cen[a][0], cen[b][1] - cen[a][1]) - 2.55) < 0.06:
                E, O = (a, b) if a % 2 == 0 else (b, a)
                edges.append((a, b, _seam_offset(cen[E], cen[O])))
    return edges


# --------------------------------------------------------------------------- linked-list weave
class _Weave:
    """Builds the staple base-linked-list (nxt / prv) then breaks and emits it."""

    def __init__(self, vs):
        self.vs = vs
        self.nxt = {}   # (num, idx) -> (num, idx)  along 5'->3'
        self.prv = {}   # (num, idx) -> (num, idx)
        self.xo_cells = set()   # cells already used by a crossover (collision guard)

    def _link(self, a, b):
        self.nxt[a] = b
        self.prv[b] = a

    def antiparallel_fill(self, occ_by_num):
        """Lay each helix's staple as the antiparallel complement of its scaffold.

        Even helix: scaffold runs low->high, so the staple (antiparallel) runs high->low,
        i.e. 5' at the high index. Odd helix: staple runs low->high.
        """
        for num, occ in occ_by_num.items():
            even = (num % 2 == 0)
            for lo, hi in _runs(occ):
                order = range(hi, lo - 1, -1) if even else range(lo, hi + 1)
                seq = list(order)                     # 5'->3' order within the run
                for a, b in zip(seq, seq[1:]):
                    self._link((num, a), (num, b))

    def add_crossovers(self, edges, occ_by_num, edge_margin=_EDGE_MARGIN, period=_STEP):
        """Insert antiparallel double crossovers between neighbour helices at ``period`` spacing.

        Crossovers are placed only on each helix's "core" bases — >= ``edge_margin`` from ANY run
        boundary (outer edges AND internal cavity-gap boundaries) — so the edge/gap "U-turn"
        staple a crossover forms is never a short stub. ``period`` (default the honeycomb 21) is the
        inter-helix crossover spacing the optimizer can vary."""
        core = {}
        for n, occ in occ_by_num.items():
            cs = set()
            for lo, hi in _runs(occ):
                cs.update(range(lo + edge_margin, hi - edge_margin + 1))
            core[n] = cs
        for a, b, off in edges:
            E, O = (a, b) if a % 2 == 0 else (b, a)   # E even, O odd
            ce, co = core.get(E, set()), core.get(O, set())
            if not ce or not co:
                continue
            lo, hi = max(min(ce), min(co)), min(max(ce), max(co))
            c = lo + ((off - lo) % period)
            while c <= hi:
                win = range(c - 1, c + 3)             # need c-1..c+2 in core on both helices
                cells = {(E, c), (E, c + 1), (O, c), (O, c + 1)}
                if all(i in ce and i in co for i in win) and not (cells & self.xo_cells):
                    self._double_xo(E, O, c)
                    self.xo_cells |= cells
                c += period

    def _double_xo(self, E, O, c):
        """Antiparallel double crossover between even helix E and odd helix O at cells c, c+1.

        Matches the verified template encoding exactly (E runs high->low, O low->high):
            E[c].5'=(O,c)     E[c+1].3'=(O,c+1)     O[c].3'=(E,c)     O[c+1].5'=(E,c+1)
        i.e. four symmetric pointer rewrites; the outward same-helix pointers are untouched.
        """
        self._link((O, c), (E, c))         # O[c].3' -> E[c].5'
        self._link((E, c + 1), (O, c + 1))  # E[c+1].3' -> O[c+1].5'

    # -- strand tracing --------------------------------------------------------
    def strands(self):
        """Return staple strands as (ordered_positions, is_circular), 5'->3'."""
        cells = set(self.nxt) | set(self.prv)
        out, seen = [], set()
        # linear strands: start where there is no 5' neighbour
        for p in cells:
            if p in self.prv or p in seen:
                continue
            chain, cur = [], p
            while cur is not None and cur not in seen:
                seen.add(cur)
                chain.append(cur)
                cur = self.nxt.get(cur)
            out.append((chain, False))
        # circular remainder
        for p in cells:
            if p in seen:
                continue
            chain, cur = [], p
            while cur is not None and cur not in seen:
                seen.add(cur)
                chain.append(cur)
                cur = self.nxt.get(cur)
            out.append((chain, True))
        return out

    # -- emit ------------------------------------------------------------------
    def emit(self):
        """Write nxt/prv into every vstrand's stap array (EMPTY elsewhere) and reset colours."""
        for v in self.vs.values():
            v['stap'] = [EMPTY[:] for _ in range(len(v['scaf']))]
            v['stap_colors'] = []
        for (num, idx), (n3, i3) in self.nxt.items():
            cell = self.vs[num]['stap'][idx]
            cell[2], cell[3] = n3, i3
        for (num, idx), (n5, i5) in self.prv.items():
            cell = self.vs[num]['stap'][idx]
            cell[0], cell[1] = n5, i5


# --------------------------------------------------------------------------- breaker
def _break_points(chain, circular, target, min_leg, min_seg=_MIN_SEG, max_seg=_MAX_SEG):
    """Greedy target-length breaker. Returns a set of (a, b) base pairs to NICK (cut the
    3'->5' link from a to b). No nick lands within ``min_leg`` bases of a crossover edge.

    A crossover edge is an edge j whose two bases sit on different helices; ``min_leg``
    enforces the AutoBreak "no break within 3 of a crossover" rule (min single-domain leg).
    ``min_seg``/``max_seg`` bound the emitted staple length (tunable by the optimizer)."""
    _MIN_SEG_L, _MAX_SEG_L = min_seg, max_seg
    L = len(chain)
    if not circular and L <= _MAX_SEG_L:
        return set()                                  # already a fine staple
    edge_js = list(range(L if circular else L - 1))
    xo = {j for j in edge_js if chain[j][0] != chain[(j + 1) % L][0]}

    def allowed(j):
        return all(abs(j - x) >= min_leg for x in xo)

    def nick(j):
        return (chain[j], chain[(j + 1) % L])

    allow = [j for j in edge_js if allowed(j)]
    if not allow:
        # degenerate (crossovers everywhere): nick at the edge farthest from any crossover
        j = max(edge_js, key=lambda j: min((abs(j - x) for x in xo), default=L))
        return {nick(j)}

    nicks = set()
    if circular:
        anchor = allow[0]                             # linearise here (one guaranteed nick)
        nicks.add(nick(anchor))
        walk = [(anchor + 1 + k) % L for k in range(L - 1)]  # edges after the anchor, in order
        run = 1
        for pos, j in enumerate(walk):
            run += 1
            remaining = (L - 1) - (pos + 1)
            if run >= target and allowed(j) and remaining >= _MIN_SEG_L:
                nicks.add(nick(j))
                run = 1
        return nicks

    # linear greedy: cut near pos+target inside the [MIN_SEG, MAX_SEG] window
    pos = 0
    while L - pos > _MAX_SEG_L:
        rem = L - pos
        # keep the trailing piece >= MIN_SEG; when near the end, split the remainder in half
        # so both halves clear the minimum (avoids a short <MIN_SEG tail fragment)
        want = pos + (rem // 2 if rem <= _MAX_SEG_L + _MIN_SEG_L else target)
        lo, hi = pos + _MIN_SEG_L, min(pos + _MAX_SEG_L, L - 1 - _MIN_SEG_L)
        best = None
        for j in range(lo, hi + 1):
            if allowed(j) and (best is None or abs(j - want) < abs(best - want)):
                best = j
        if best is None:                              # window blocked: take first allowed edge
            for j in range(pos + min_leg, min(pos + _MAX_SEG_L, L - 1) + 1):
                if allowed(j):
                    best = j
                    break
        if best is None:
            break
        nicks.add(nick(best))
        pos = best + 1
    return nicks


# --------------------------------------------------------------------------- domain cap
def _cap_domains(w, max_domain):
    """Nick any continuous single-helix binding domain longer than max_domain into ~equal sub-pieces
    (autobreak optim_maxseq_length=14). Domains are computed from the current staples; mid-domain nicks
    sit far from crossovers so the min-leg rule is automatically satisfied for max_domain >= ~8."""
    for chain, _circular in w.strands():
        n = len(chain)
        # split the chain into domain runs (maximal same-helix stretches)
        runs, s = [], 0
        for k in range(1, n + 1):
            if k == n or chain[k][0] != chain[k - 1][0]:
                runs.append((s, k - 1)); s = k
        for lo, hi in runs:
            L = hi - lo + 1
            if L > max_domain:
                pieces = -(-L // max_domain)            # ceil division
                for p in range(1, pieces):
                    cut = lo + int(round(p * L / pieces)) - 1
                    if lo <= cut < hi:
                        a, b = chain[cut], chain[cut + 1]
                        w.nxt.pop(a, None); w.prv.pop(b, None)


# --------------------------------------------------------------------------- public API
def add_staples(design, target_bp=32, min_leg=3, min_seg=None, max_seg=None,
                edge_margin=None, xover_period=None, max_domain=None):
    """Populate ``stap`` + ``stap_colors`` for a scaffold-only honeycomb ``design``.

    Works on any ``cadnano_generate`` output (``honeycomb_rectangle`` and
    ``rectangle_with_cavity``): staples cover exactly the scaffold-occupied bases,
    antiparallel, woven with periodic inter-helix crossovers, then broken to ``target_bp``.
    Mutates and returns the same design dict.

    The nick + crossover POLICY is tunable so a search (staple_opt) can explore beyond the
    defaults: ``min_seg``/``max_seg`` bound staple length, ``edge_margin`` keeps crossovers off
    run boundaries, ``xover_period`` sets the inter-helix crossover spacing (default the honeycomb
    period 21). Defaults reproduce the shipped behaviour exactly.
    """
    min_seg = _MIN_SEG if min_seg is None else min_seg
    max_seg = _MAX_SEG if max_seg is None else max_seg
    edge_margin = _EDGE_MARGIN if edge_margin is None else edge_margin
    xover_period = _STEP if xover_period is None else xover_period
    vs = {v['num']: v for v in design['vstrands']}
    occ_by_num = {num: _occupied(v) for num, v in vs.items()}

    w = _Weave(vs)
    w.antiparallel_fill(occ_by_num)
    w.add_crossovers(_neighbor_edges(vs), occ_by_num, edge_margin=edge_margin, period=xover_period)

    # break the woven paths to target length, recording nicks
    for chain, circular in w.strands():
        for a, b in _break_points(chain, circular, target_bp, min_leg, min_seg=min_seg, max_seg=max_seg):
            w.nxt.pop(a, None)                         # a keeps its 5', loses its 3' (terminus)
            w.prv.pop(b, None)                         # b keeps its 3', loses its 5' (terminus)

    # domain cap (autobreak optim_maxseq_length): additionally nick any continuous single-helix binding
    # domain longer than max_domain into ~equal pieces, so no duplex domain is over-stabilized.
    if max_domain:
        _cap_domains(w, int(max_domain))

    w.emit()

    # assign a colour to each final staple's 5' start (stap_colors entry on its helix)
    for ci, (chain, circular) in enumerate(w.strands()):
        if not chain:
            continue
        num, idx = chain[0]                            # 5' start after breaking
        color = _PALETTE[ci % len(_PALETTE)]
        vs[num]['stap_colors'].append([idx, color])

    return design
