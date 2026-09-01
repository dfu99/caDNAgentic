"""Cross-design composition — move pieces BETWEEN two cadnano designs.

Nothing in the package did this before: cadnano ops (`cadnano_ops`) all mutate ONE design, and the
chimera splicers under experiments/ work on oxDNA topology AFTER export, not on the cadnano lattice.
`graft()` copies helices (whole design or a subset) out of a SOURCE cadnano design and into a TARGET,
renumbering helix `num`s and grid-shifting them so nothing collides, then optionally bridging the two
scaffolds into one closed loop.

The cadnano JSON invariants this has to respect (see cadnano_ops):
  * a helix is a `vstrand` with a unique integer `num`; `(row + col) % 2 == num % 2` (parity).
  * scaf[i]/stap[i] = [vh5p, idx5p, vh3p, idx3p]; EMPTY = [-1,-1,-1,-1]; every non-EMPTY vh must name a
    helix that exists in the SAME design — so when we copy B's helices into A we must remap every
    internal pointer to the new numbers, and sever any pointer to a helix left behind.

Grid shift: the source is moved to fresh columns to the right of the target (an EVEN column offset, and
an EVEN `num` offset, so parity is preserved with row unchanged). Distinct lattice columns also keep the
two objects physically separated when exported to oxDNA (tacoxDNA places by lattice position).
"""
import copy as _copy

EMPTY = [-1, -1, -1, -1]


def helix_nums(design):
    return [v["num"] for v in design["vstrands"]]


def grid_extent(design):
    """(min_row, max_row, min_col, max_col) over the design's helices."""
    rows = [v["row"] for v in design["vstrands"]]
    cols = [v["col"] for v in design["vstrands"]]
    return (min(rows), max(rows), min(cols), max(cols))


def _occupied(cell):
    return cell != EMPTY and cell[:4] != [-1, -1, -1, -1]


def scaffold_cycles(design):
    """Count scaffold topology by walking 3' pointers: returns (n_closed_loops, n_open_strands).

    A single origami has 0 open strands and 1 closed scaffold loop. After grafting B into A without a
    bridge there are 2 closed loops (the two objects coexist); a successful bridge merges them to 1."""
    nxt = {}
    occupied = set()
    for v in design["vstrands"]:
        num, scaf = v["num"], v["scaf"]
        for i, c in enumerate(scaf):
            if _occupied(c):
                occupied.add((num, i))
                if c[2] >= 0:                              # 3' neighbour (vh3p, idx3p)
                    nxt[(num, i)] = (c[2], c[3])
    # open strands start at a base whose 5' pointer is empty (nothing points INTO the strand there)
    has_pred = set(nxt.values())
    starts = [b for b in occupied if b not in has_pred]
    seen = set()
    n_open = 0
    for s in starts:
        n_open += 1
        b = s
        while b in nxt and b not in seen:
            seen.add(b); b = nxt[b]
    n_loops = 0
    for b in occupied:
        if b in seen:
            continue
        # an unvisited base with a predecessor belongs to a cycle — walk it once
        n_loops += 1
        c = b
        while c not in seen:
            seen.add(c)
            c = nxt.get(c)
            if c is None:
                break
    return n_loops, n_open


def _remap_cell(cell, selected, num_offset):
    """Rewrite one [vh5,i5,vh3,i3] pointer cell for a helix that is being copied with `num_offset`.
    A reference to a copied (selected) source helix is shifted; a reference to a helix left behind is
    severed (that end becomes a strand terminus)."""
    if not _occupied(cell):
        return list(cell)
    vh5, i5, vh3, i3 = cell
    if vh5 in selected:
        vh5 += num_offset
    elif vh5 >= 0:
        vh5, i5 = -1, -1                                   # points at a non-grafted helix -> cut
    if vh3 in selected:
        vh3 += num_offset
    elif vh3 >= 0:
        vh3, i3 = -1, -1
    return [vh5, i5, vh3, i3]


def graft(target, source, helices=None, bridge=False, col_gap=4, verify=True):
    """Copy `source`'s helices into `target` as new, renumbered, grid-shifted vstrands. Returns a NEW
    design (does not mutate the inputs).

    helices : iterable of source helix `num`s to copy (default None = all of them).
    bridge  : if True, also add a scaffold double-crossover joining the two so they fold as one closed
              loop (topological join — geometry is not guaranteed; falls back to un-bridged if the merge
              would not yield a single clean loop).
    Raises ValueError if the source has no such helices, or (verify=True) if the result is structurally
    invalid for a reason other than simply containing two independent closed scaffolds."""
    target = _copy.deepcopy(target)
    source = _copy.deepcopy(source)
    src_nums = set(helix_nums(source))
    selected = set(src_nums if helices is None else [int(h) for h in helices])
    missing = selected - src_nums
    if missing:
        raise ValueError("source has no helices %s (has %s)" % (sorted(missing), sorted(src_nums)))
    if not selected:
        raise ValueError("no helices selected to graft")

    t_nums = helix_nums(target)
    _, _, _, t_max_col = grid_extent(target)
    s_min_num = min(selected)
    # EVEN num offset that clears every target num
    num_offset = max(t_nums) - s_min_num + 1
    if num_offset % 2:
        num_offset += 1
    # EVEN col offset placing the source strictly to the right of the target
    s_min_col = min(v["col"] for v in source["vstrands"] if v["num"] in selected)
    col_offset = t_max_col - s_min_col + col_gap
    if col_offset % 2:
        col_offset += 1

    added = []
    for v in source["vstrands"]:
        if v["num"] not in selected:
            continue
        w = _copy.deepcopy(v)
        w["num"] = v["num"] + num_offset
        w["col"] = v["col"] + col_offset                   # row unchanged -> parity preserved (both offsets even)
        w["scaf"] = [_remap_cell(c, selected, num_offset) for c in v["scaf"]]
        w["stap"] = [_remap_cell(c, selected, num_offset) for c in v["stap"]]
        added.append(w)
    target["vstrands"].extend(added)
    target["name"] = "%s+%s" % (target.get("name", "A"), source.get("name", "B"))

    # cadnano requires every vstrand to share one array length. Two independent designs usually differ
    # (e.g. a 2x12 template is 252 long, a 2x22 is longer) — pad the shorter helices up to the longer
    # (never truncate), or the merged file has mixed lengths and index-out-of-bounds on decode.
    lens = {len(v["scaf"]) for v in target["vstrands"]}
    if len(lens) > 1:
        from . import cadnano_ops as ops
        target = ops.resize(target, max(lens))

    bridged = False
    if bridge:
        cand = _bridge_scaffolds(target, [w["num"] for w in added])
        if cand is not None:                               # keep the clean coexisting target if it fails
            target, bridged = cand, True

    if verify:
        _, opens = scaffold_cycles(target)
        if opens > 0:
            # severing crossovers to helices left behind opened the scaffold — a helix SUBSET is only
            # graftable if it is itself scaffold-closed. This is the honest, common subset failure.
            raise ValueError(
                "graft left %d open scaffold end(s): the selected helices don't form a closed scaffold on "
                "their own%s. Graft the whole design (omit `helices=`) or pick a self-contained sub-bundle."
                % (opens, " (their crossovers to the rest of the source were cut)"
                   if helices is not None else ""))
        errs = _structural_errors(target)
        if errs:
            raise ValueError("graft produced an invalid design: %s%s"
                             % ("; ".join(errs[:3]), " (+%d more)" % (len(errs) - 3) if len(errs) > 3 else ""))
    target["_graft_meta"] = {"num_offset": num_offset, "col_offset": col_offset,
                             "grafted_nums": [w["num"] for w in added], "bridged": bridged,
                             "scaffold_loops": scaffold_cycles(target)[0]}
    return target


def _structural_errors(design):
    """ERROR/FATAL issues from every structural check EXCEPT scaffold connectivity. Connectivity is
    excluded on purpose: a workspace holding two coexisting objects is correctly N closed loops (the
    verifier flags that as 'N oligos'), which is benign. An empty list means the design is structurally
    sound apart from possibly having >1 closed loop — every real defect (mixed array lengths, odd/decode-
    unsafe segments, wrong directions, asymmetric or midseam crossovers, bad cavity gaps) is caught here,
    using the verifier's ACTUAL checks rather than scanning its prose."""
    from . import cadnano_verify as cv
    try:
        issues = (cv.verify_array_lengths(design) + cv.verify_segment_counts(design)
                  + cv.verify_scaffold_directions(design) + cv.verify_crossover_symmetry(design)
                  + cv.verify_cavity_gaps(design) + cv.verify_last_pair(design))
    except (KeyError, IndexError) as e:                    # a bad pointer makes a checker throw raw
        return ["verifier raised %s (%s) — likely a dangling/out-of-bounds pointer" % (type(e).__name__, e)]
    return [m for (lvl, m) in issues if lvl in ("ERROR", "FATAL")]


def _bridge_scaffolds(design, grafted_nums, strand="scaf", max_tries=16):
    """Best-effort: return a NEW design in which ONE scaffold double-crossover joins the two closed loops
    into a single object — or None if no valid join is found (the caller then keeps the clean coexisting
    design). A candidate is accepted ONLY if the FULL verifier passes (single oligo AND decode-safe even
    segment counts): a merge that is topologically one loop but leaves odd segments would hang cadnano.

    Each candidate is tried on a DEEPCOPY, so a rejected bridge never corrupts the coexisting result
    (remove_full_crossover does not always cleanly un-merge two joined loops). Topological only — the
    grafted helices sit in separate columns, so a bridge joins connectivity, not geometry. Bounded: only
    antiparallel (opposite-parity) boundary pairs over sampled indices are tried; a physically-adjacent
    bridge would need neighbour placement (not attempted here)."""
    from . import cadnano_ops as ops
    from . import cadnano_verify as cv
    graft_set = set(grafted_nums)
    tgt = sorted((v for v in design["vstrands"] if v["num"] not in graft_set),
                 key=lambda v: -v["col"])                  # target helices nearest the graft first
    grf = sorted((v for v in design["vstrands"] if v["num"] in graft_set), key=lambda v: v["col"])
    before_loops, _ = scaffold_cycles(design)
    for va in tgt[:3]:
        for vb in grf[:3]:
            if va["num"] % 2 == vb["num"] % 2:             # a scaffold crossover joins ANTIPARALLEL strands
                continue
            sa, sb = va[strand], vb[strand]
            both = [i for i in range(len(sa) - 1)
                    if _occupied(sa[i]) and _occupied(sa[i + 1])
                    and _occupied(sb[i]) and _occupied(sb[i + 1])]
            if not both:
                continue
            step = max(1, len(both) // max_tries)
            for idx in both[::step]:
                cand = _copy.deepcopy(design)
                try:
                    ops.full_crossover(cand, va["num"], vb["num"], idx, strand=strand)
                except Exception:
                    continue
                loops, opens = scaffold_cycles(cand)
                ok, _ = cv.verify_design(cand)
                if ok and opens == 0 and loops == before_loops - 1:
                    return cand                            # valid, decode-safe single object
    return None
