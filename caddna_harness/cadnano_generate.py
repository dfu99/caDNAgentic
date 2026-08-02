"""Native cadnano2 honeycomb DESIGN GENERATOR — prompt/params -> valid cadnano2 JSON.

Self-contained, pure-Python (json only). Produces cadnano2-compatible designs whose scaffold
is a single closed oligo, decode-safe (even segment counts), with parity-correct directions and
symmetric crossovers — i.e. designs that RE-OPEN in cadnano2 and pass caddna_harness.cadnano_verify.

Public API
----------
    honeycomb_rectangle(n_helices, length, name="design") -> design dict
    rectangle_with_cavity(n_helices, length, cavity_helices, cavity_start, cavity_len,
                           name="design") -> design dict
    save(design, path)

Routing model (honeycomb, 2 grid rows of n_helices/2)
-----------------------------------------------------
Helices are numbered 0..N-1 and laid out exactly like the project's verified 2x12/2x22
templates: the top grid row holds 0..N/2-1 (columns decreasing) and the bottom row holds
N/2..N-1 (columns increasing), so (row+col)%2 == num%2 for every helix and every pair of
consecutive numbers are honeycomb neighbours.

The scaffold is built as follows and is provably a single cycle:
  * Each adjacent pair (2k, 2k+1) is stitched into a closed 2-cycle by EDGE crossovers at the
    left inset `a` and the right end `b` (this is the template's edge pattern, e.g. pair (0,1)
    with crossovers at 5 and 246).
  * Consecutive pairs are then MERGED into one cycle by a single interior double-crossover
    between H(2k+1) and H(2k+2). N/2 two-cycles + (N/2 - 1) merges == exactly one oligo.
  * The last numeric pair (N-2, N-1) therefore carries only its two EDGE crossovers — no
    midseam — so the last-pair check passes.

Even helices (num%2==0) run 5'->3' left-to-right ([num,i-1,num,i+1]); odd helices run
right-to-left ([num,i+1,num,i-1]); crossover cells carry the partner helix reference. All of
this matches caddna_harness/cadnano_verify.py exactly.
"""
import json

EMPTY = [-1, -1, -1, -1]
_STEP = 21  # honeycomb step; keep array length a multiple of it for cadnano plausibility


# --------------------------------------------------------------------------- geometry helpers
def _layout(n_helices):
    """Return list of (num, row, col) matching the verified templates' honeycomb layout.

    Top grid row: nums 0..h-1 at columns C0, C0-1, ...   (h = n_helices//2)
    Bottom grid row: nums h..N-1 at columns C0-(h-1), ... , C0
    Guarantees (row+col)%2 == num%2 for every helix.
    """
    if n_helices % 2 != 0 or n_helices < 2:
        raise ValueError("n_helices must be an even integer >= 2")
    h = n_helices // 2
    row_top, row_bot = 12, 13
    c0 = 20
    layout = []
    for j in range(h):                       # top row, columns decreasing
        num = j
        col = c0 - j
        layout.append((num, row_top, col))
    for j in range(h):                       # bottom row, columns increasing
        num = h + j
        col = c0 - (h - 1) + j
        layout.append((num, row_bot, col))
    # sanity: parity consistency (row+col)%2 == num%2
    for num, row, col in layout:
        assert (row + col) % 2 == num % 2, "parity layout broken at H%d" % num
    return layout


def _array_len(length, inset):
    total = length + 2 * inset
    n = ((total + _STEP - 1) // _STEP) * _STEP     # round up to multiple of step
    return n


def _blank_vstrand(num, row, col, larr):
    return {
        'row': row, 'col': col, 'num': num,
        'scaf': [EMPTY[:] for _ in range(larr)],
        'stap': [EMPTY[:] for _ in range(larr)],
        'loop': [0] * larr,
        'skip': [0] * larr,
        'scafLoop': [],
        'stapLoop': [],
        'stap_colors': [],
        'scaf_colors': [],
    }


# --------------------------------------------------------------------------- scaffold writer
class _Builder:
    """Writes scaffold pointer cells (5'/3') into per-helix scaf arrays.

    A scaffold "cell" is [vh5p, idx5p, vh3p, idx3p]: where the strand came FROM (5') and goes
    TO (3'). We build the design as a set of directed runs plus explicit crossover links, then
    emit cells. Every helix runs in its parity-mandated direction so verify_scaffold_directions
    passes; crossovers are always written symmetrically so verify_crossover_symmetry passes.
    """

    def __init__(self, vstrands_by_num):
        self.vs = vstrands_by_num
        # prev/next maps: (num, idx) -> (num, idx) along 5'->3'
        self.nxt = {}   # 3' neighbour
        self.prv = {}   # 5' neighbour

    def run(self, num, i0, i1):
        """Lay a contiguous scaffold run occupying indices i0..i1 inclusive, oriented so that
        the strand advances from i0 (5') toward i1 (3'). Interior cells get same-helix pointers;
        this direction MUST agree with helix parity (even: i0<i1, odd: i0>i1)."""
        step = 1 if i1 >= i0 else -1
        idxs = list(range(i0, i1 + step, step))
        for a, b in zip(idxs, idxs[1:]):
            self.nxt[(num, a)] = (num, b)
            self.prv[(num, b)] = (num, a)

    def link(self, a, b):
        """Connect position a (its 3') to position b (its 5'): strand flows a -> b."""
        self.nxt[a] = b
        self.prv[b] = a

    def emit(self):
        for (num, idx), (n3, i3) in self.nxt.items():
            self.vs[num]['scaf'][idx][2] = n3
            self.vs[num]['scaf'][idx][3] = i3
        for (num, idx), (n5, i5) in self.prv.items():
            self.vs[num]['scaf'][idx][0] = n5
            self.vs[num]['scaf'][idx][1] = i5


# --------------------------------------------------------------------------- public builders
def honeycomb_rectangle(n_helices, length, name="design", inset=8):
    """Generate a plain honeycomb rectangle (no cavity).

    n_helices : even int, total number of virtual helices (2 grid rows of n_helices/2).
    length    : scaffold bases per helix (helix width). Array length is rounded to a step multiple.
    """
    return _build(n_helices, length, name, inset, cavity=None)


def rectangle_with_cavity(n_helices, length, cavity_helices, cavity_start, cavity_len,
                          name="design", inset=8):
    """Generate a honeycomb rectangle with a central rectangular cavity (scaffold gap).

    cavity_helices : iterable of helix nums that carry the gap (needs >= 4 grid rows worth,
                     and each named pair (2k,2k+1) should be fully inside or outside the cavity).
    cavity_start   : first gap index (absolute scaffold index).
    cavity_len     : number of consecutive indices removed.
    Each cavity helix ends up with exactly one scaffold gap (verify_cavity_gaps).
    """
    cav = (set(cavity_helices), cavity_start, cavity_len)
    return _build(n_helices, length, name, inset, cavity=cav)


def _build(n_helices, length, name, inset, cavity):
    layout = _layout(n_helices)
    larr = _array_len(length, inset)
    a = (larr - length) // 2          # left inset (centre the scaffold)
    b = a + length - 1                # right end
    vs = {}
    design = {'name': name, 'vstrands': []}
    for num, row, col in layout:
        v = _blank_vstrand(num, row, col, larr)
        vs[num] = v
        design['vstrands'].append(v)

    bld = _Builder(vs)

    # cavity gap window [cs, ce) (absolute indices), applied to cavity helices only
    if cavity is not None:
        cav_set, cs, cav_len = cavity
        ce = cs + cav_len
        if not (a < cs and ce <= b):
            raise ValueError("cavity window must lie strictly inside the scaffold span")
        # each named pair must be wholly inside or outside the cavity (so caps line up)
        for k in range(n_helices // 2):
            if (2 * k in cav_set) != (2 * k + 1 in cav_set):
                raise ValueError("cavity_helices must come in full pairs (2k, 2k+1); "
                                 "H%d/H%d split" % (2 * k, 2 * k + 1))
    else:
        cav_set, cs, ce = set(), None, None

    N = n_helices

    def present(num, i):
        """Is scaffold index i occupied on helix num? (False inside that helix's cavity gap)."""
        if not (a <= i <= b):
            return False
        if num in cav_set and cs is not None and cs <= i < ce:
            return False
        return True

    # ---- 1. per-pair 2-cycles (or capped pairs) with EDGE crossovers at a and b -------------
    for k in range(N // 2):
        he, ho = 2 * k, 2 * k + 1          # even / odd helix of the pair
        if he not in cav_set:
            # simple full-width 2-cycle: he a->b, cross at b to ho, ho b->a, cross at a to he
            bld.run(he, a, b)               # even: left-to-right
            bld.run(ho, b, a)               # odd: right-to-left
            bld.link((he, b), (ho, b))      # right edge crossover  he 3' -> ho 5'
            bld.link((ho, a), (he, a))      # left  edge crossover  ho 3' -> he 5'
        else:
            # both helices of the pair carry the gap -> a LEFT cap and a RIGHT cap, each a
            # little 2-cycle capped by crossovers at the gap boundary (cs-1 and ce).
            bld.run(he, a, cs - 1)                  # LEFT cap over [a, cs-1]
            bld.run(ho, cs - 1, a)
            bld.link((he, cs - 1), (ho, cs - 1))    # inner (gap-side) crossover
            bld.link((ho, a), (he, a))              # left edge crossover
            bld.run(he, ce, b)                      # RIGHT cap over [ce, b]
            bld.run(ho, b, ce)
            bld.link((he, b), (ho, b))              # right edge crossover
            bld.link((ho, ce), (he, ce))            # inner (gap-side) crossover

    # ---- 2. merge all sub-cycles into ONE oligo with a spanning tree of double crossovers ----
    # Boundary k connects H(2k+1) [odd] and H(2k+2) [even]. Plain pairs are one sub-cycle each;
    # cavity pairs are two (left cap + right cap). We add a merge only when it joins two
    # currently-separate DNA components (union-find), so no merge ever splits the loop. Left- and
    # right-region candidates let us stitch left caps to left caps and right caps to right caps,
    # meeting through the non-cavity pairs that flank the cavity.
    comp = _components(bld, vs)                     # cell -> component id
    uf = _UF()

    def try_merge(ho, he2, c):
        if c is None or not (present(ho, c) and present(ho, c + 1)
                             and present(he2, c) and present(he2, c + 1)):
            return
        ra, rb = uf.find(comp[(ho, c)]), uf.find(comp[(he2, c)])
        if ra == rb:
            return                                   # same loop already -> would split; skip
        _double_crossover(bld, ho, he2, c)
        uf.union(ra, rb)

    for k in range(N // 2 - 1):
        ho = 2 * k + 1          # odd, right partner of pair k
        he2 = 2 * k + 2         # even, left partner of pair k+1
        left_hi = (cs - 2) if (ho in cav_set or he2 in cav_set) else (b - 1)
        left_c = _find_valid(present, ho, he2, (a + 1 + left_hi) // 2, a + 1, left_hi)
        try_merge(ho, he2, left_c)
        if cs is not None:
            right_lo = ce
            right_c = _find_valid(present, ho, he2, (right_lo + b - 1) // 2, right_lo, b - 1)
            try_merge(ho, he2, right_c)

    bld.emit()
    return design


def _find_valid(present, h1, h2, target, lo, hi):
    """Nearest c to `target` in [lo, hi] with c and c+1 present on both helices, else None."""
    if lo > hi:
        return None
    target = max(lo, min(hi, target))
    for d in range(hi - lo + 1):
        for c in (target + d, target - d):
            if lo <= c <= hi and all(present(h, ci) for h in (h1, h2) for ci in (c, c + 1)):
                return c
    return None


class _UF:
    """Tiny union-find over hashable ids."""
    def __init__(self):
        self.p = {}

    def find(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        self.p[self.find(a)] = self.find(b)


def _components(bld, vs):
    """Label every occupied scaffold cell with a DNA connected-component id (walk nxt/prv)."""
    adj = {}
    for src, dst in bld.nxt.items():
        adj.setdefault(src, set()).add(dst)
        adj.setdefault(dst, set()).add(src)
    comp = {}
    cid = 0
    for start in adj:
        if start in comp:
            continue
        stack = [start]
        comp[start] = cid
        while stack:
            cur = stack.pop()
            for nb in adj.get(cur, ()):
                if nb not in comp:
                    comp[nb] = cid
                    stack.append(nb)
        cid += 1
    return comp


def _double_crossover(bld, ho, he, c):
    """Insert a merging double crossover between odd helix `ho` and even helix `he` at c,c+1.

    Rewrites the interior pointers so the two previously-separate cycles fuse into one:
      odd[c].5'  = (he, c)      even[c].3'  = (ho, c)      (linked pair at index c)
      odd[c+1].3'= (he, c+1)    even[c+1].5'= (ho, c+1)    (linked pair at index c+1)
    The odd helix keeps its outward same-helix pointers (3'->c-1 at c, 5'->c+2 at c+1); the even
    helix keeps its (5'->c-1 at c, 3'->c+2 at c+1). All crossover cells are mixed-helix so they
    are exempt from the direction check, and every link is symmetric.
    """
    # index c : even 3' -> odd 5'
    bld.nxt[(he, c)] = (ho, c)
    bld.prv[(ho, c)] = (he, c)
    # index c+1 : odd 3' -> even 5'
    bld.nxt[(ho, c + 1)] = (he, c + 1)
    bld.prv[(he, c + 1)] = (ho, c + 1)


# --------------------------------------------------------------------------- io
def save(design, path):
    """Write a design dict to `path` as cadnano2-compatible JSON."""
    with open(path, 'w') as f:
        json.dump(design, f)
    return path
