"""cadnano-JSON verifier — in-package port of tools/cadnano_verifier.py (our own MIT code, Daniel Fu /
Ke Lab). Ships with caDNAgentic so a user can point it at ANY cadnano2 JSON and check structural
integrity — scaffold routing, crossover symmetry, cavity gaps, decode-safety — BEFORE synthesis or
simulation, with no repo, no cadnano2 install, no PyQt.

This is also the package's first cadnano2-format reader: it parses the vstrands/scaf/stap arrays and
the [vh5p, idx5p, vh3p, idx3p] crossover encoding that IS the cadnano2 file format, so edit/write
operations (caddna_harness.cadnano_ops, forthcoming) build on the same understanding.

Failure modes caught (each discovered during the project):
  1. Odd segment counts -> cadnano legacydecoder hangs on load
  2. Scaffold direction errors -> wrong 5'/3' connectivity (helix parity (row/num)%2)
  3/4/5. Stray/missing/destroyed crossovers -> scaffold fragmentation
  6. Spurious midseam on the last pair -> scaffold splits into 2 oligos
  7. Scaffold connectivity != 1 oligo

API:
  verify(path_or_design, cavity_helices=None, last_pair=None, verbose=False) -> (passed: bool, report: str)
  load_design(path) -> dict
"""
import json
from collections import defaultdict  # noqa: F401  (kept for parity with the reference)

EMPTY = [-1, -1, -1, -1]


def load_design(path):
    with open(path) as f:
        return json.load(f)


def verify_array_lengths(design):
    """All vstrands must share one array length; a mismatch -> index-out-of-bounds on decode/edit."""
    issues = []
    if not design.get('vstrands'):
        return [('FATAL', 'No vstrands found')]
    expected = len(design['vstrands'][0]['scaf'])
    for v in design['vstrands']:
        for arr in ('scaf', 'stap', 'loop', 'skip'):
            if arr in v and len(v[arr]) != expected:
                issues.append(('ERROR', 'H%s %s len=%d != %d' % (v['num'], arr, len(v[arr]), expected)))
    return issues


def verify_segment_counts(design):
    """Even scaffold segment count per helix — an ODD count hangs cadnano's decoder (its
    `assert len(segs)%2==0` has a masked-typo so the error is never raised)."""
    issues = []
    for v in design['vstrands']:
        num = v['num']; scaf = v['scaf']
        segs = []
        for i in range(len(scaf)):
            e = scaf[i]
            if e == EMPTY:
                continue
            if _is_segment_boundary(num, i, e):
                segs.append(i)
            if e[0] != num and e[2] != num and e[0] >= 0 and e[2] >= 0:   # double crossover
                segs.append(i)
        if len(segs) % 2 != 0:
            issues.append(('ERROR', 'H%s: ODD segment count (%d). First boundaries at %s. cadnano will '
                           'HANG on load. Check scaffold direction and gap-clearing.'
                           % (num, len(segs), segs[:4])))
    return issues


def verify_scaffold_directions(design):
    """Scaffold entries must match helix parity: even num -> [num,i-1,num,i+1] (rightward); odd num ->
    [num,i+1,num,i-1] (leftward). Wrong direction yields odd segment counts -> decode hang."""
    issues = []
    for v in design['vstrands']:
        num = v['num']; scaf = v['scaf']
        for i, e in enumerate(scaf):
            if e == EMPTY or (e[0] != num or e[2] != num):
                continue
            if num % 2 == 0:
                if e[1] != i - 1 or e[3] != i + 1:
                    issues.append(('WARN', 'H%s[%d] direction wrong: %s, expected [num,%d,num,%d]'
                                   % (num, i, e, i - 1, i + 1)))
            else:
                if e[1] != i + 1 or e[3] != i - 1:
                    issues.append(('WARN', 'H%s[%d] direction wrong: %s, expected [num,%d,num,%d]'
                                   % (num, i, e, i + 1, i - 1)))
            if len(issues) > 20:
                issues.append(('INFO', '...truncated (>20 direction errors)'))
                return issues
    return issues


def verify_crossover_symmetry(design):
    """Every crossover must have a matching back-reference on the partner helix, or strands break."""
    issues = []
    vs = {v['num']: v for v in design['vstrands']}
    for v in design['vstrands']:
        num = v['num']; scaf = v['scaf']
        for i, e in enumerate(scaf):
            if e == EMPTY:
                continue
            for side, vh_ref, idx_ref in (('5p', e[0], e[1]), ('3p', e[2], e[3])):
                if vh_ref < 0 or vh_ref == num:
                    continue
                partner = vs.get(vh_ref)
                if partner is None:
                    issues.append(('ERROR', 'H%s[%d] %s refs non-existent H%s' % (num, i, side, vh_ref)))
                    continue
                if idx_ref < 0 or idx_ref >= len(partner['scaf']):
                    issues.append(('ERROR', 'H%s[%d] %s refs H%s[%s] out of bounds'
                                   % (num, i, side, vh_ref, idx_ref)))
                    continue
                pe = partner['scaf'][idx_ref]
                if pe == EMPTY:
                    issues.append(('ERROR', 'H%s[%d] %s refs H%s[%s] which is EMPTY'
                                   % (num, i, side, vh_ref, idx_ref)))
                elif pe[0] != num and pe[2] != num:
                    issues.append(('WARN', 'H%s[%d] %s->H%s[%s] has no back-reference'
                                   % (num, i, side, vh_ref, idx_ref)))
    return issues


def verify_cavity_gaps(design, cavity_helices=None):
    """Cavity helices should have exactly 1 scaffold gap each; extra gaps = extra cavity sections,
    zero gaps = cavity was accidentally filled."""
    if cavity_helices is None:
        cavity_helices = set(v['num'] for v in design['vstrands'] if _count_gaps(v['scaf']) > 0)
    issues = []
    for v in design['vstrands']:
        num = v['num']; n = _count_gaps(v['scaf'])
        if num in cavity_helices:
            if n != 1:
                issues.append(('ERROR', 'H%s (cavity): expected 1 gap, found %d. %s'
                               % (num, n, 'Extra cavity section!' if n > 1 else 'Cavity filled!')))
        elif n > 0:
            issues.append(('ERROR', 'H%s (non-cavity): unexpected %d gap(s)' % (num, n)))
    return issues


def verify_last_pair(design, last_pair=None):
    """The last helix pair must connect via EDGE crossovers only (<=2); a midseam splits the scaffold."""
    if last_pair is None:
        nums = sorted(v['num'] for v in design['vstrands'])
        if len(nums) < 2:
            return []
        last_pair = (nums[-2], nums[-1])
    ha, hb = last_pair
    vs = {v['num']: v for v in design['vstrands']}
    if ha not in vs or hb not in vs:
        return [('ERROR', 'Last pair H%s-H%s not found' % (ha, hb))]
    xo = [i for i, e in enumerate(vs[ha]['scaf']) if e != EMPTY and (e[0] == hb or e[2] == hb)]
    if len(xo) > 2:
        return [('ERROR', 'Last pair H%s-H%s has %d crossovers at %s. Should have only 2 (edges). A '
                 'midseam will split the scaffold into 2 oligos.' % (ha, hb, len(xo), xo))]
    return []


def verify_scaffold_connectivity(design):
    """Number of scaffold oligos (connected components). A valid origami has exactly 1."""
    vs = {v['num']: v for v in design['vstrands']}
    visited = set(); components = 0
    for v in design['vstrands']:
        num = v['num']
        for i, e in enumerate(v['scaf']):
            if e == EMPTY or (num, i) in visited:
                continue
            components += 1
            queue = [(num, i)]
            while queue:
                cvh, cidx = queue.pop(0)
                if (cvh, cidx) in visited:
                    continue
                visited.add((cvh, cidx))
                entry = vs[cvh]['scaf'][cidx]
                if entry == EMPTY:
                    continue
                if entry[0] >= 0 and entry[1] >= 0:
                    queue.append((entry[0], entry[1]))
                if entry[2] >= 0 and entry[3] >= 0:
                    queue.append((entry[2], entry[3]))
    return components


def _is_segment_boundary(num, idx, entry):
    """Replicates cadnano's isSegmentStartOrEnd."""
    vh5p, idx5p, vh3p, idx3p = entry
    offset = 1
    if vh5p == num and vh3p != num:
        return True
    if vh5p != num and vh3p == num:
        return True
    if num % 2 == 0:
        if vh5p == num and idx5p != idx - offset:
            return True
        if vh3p == num and idx3p != idx + offset:
            return True
    else:
        if vh5p == num and idx5p != idx + offset:
            return True
        if vh3p == num and idx3p != idx - offset:
            return True
    if vh5p == -1 and vh3p != -1:
        return True
    if vh5p != -1 and vh3p == -1:
        return True
    return False


def _count_gaps(scaf):
    in_data = False; gaps = 0; gap_open = False
    for e in scaf:
        if e != EMPTY:
            if gap_open:
                gaps += 1; gap_open = False
            in_data = True
        elif in_data:
            gap_open = True
    return gaps


def verify_design(design, cavity_helices=None, last_pair=None, verbose=False):
    """Run all checks. Returns (passed: bool, report: str)."""
    checks = [
        ('Array lengths', verify_array_lengths(design)),
        ('Segment counts (decode-safe)', verify_segment_counts(design)),
        ('Scaffold directions', verify_scaffold_directions(design)),
        ('Crossover symmetry', verify_crossover_symmetry(design)),
        ('Cavity gaps', verify_cavity_gaps(design, cavity_helices)),
        ('Last pair (no midseam)', verify_last_pair(design, last_pair)),
    ]
    n_components = verify_scaffold_connectivity(design)
    lines = ['=' * 60, 'CADNANO DESIGN VERIFICATION REPORT', '=' * 60, '']
    total_errors = total_warnings = 0
    for name, issues in checks:
        errors = [i for i in issues if i[0] in ('ERROR', 'FATAL')]
        warns = [i for i in issues if i[0] == 'WARN']
        total_errors += len(errors); total_warnings += len(warns)
        if not issues:
            lines.append('  ✓ %s: PASS' % name)
        else:
            lines.append('  ✗ %s: %s (%d errors, %d warnings)'
                         % (name, 'FAIL' if errors else 'WARN', len(errors), len(warns)))
            if verbose or errors:
                for level, msg in issues[:5]:
                    lines.append('    [%s] %s' % (level, msg))
                if len(issues) > 5:
                    lines.append('    ... and %d more' % (len(issues) - 5))
    lines.append('')
    if n_components == 1:
        lines.append('  ✓ Scaffold connectivity: 1 oligo (CORRECT)')
    else:
        lines.append('  ✗ Scaffold connectivity: %d oligos (target: 1)' % n_components)
        total_errors += 1
    n_helices = len(design['vstrands'])
    scaf_bp = sum(1 for v in design['vstrands'] for e in v['scaf'] if e != EMPTY)
    lines += ['', '  Design: %d helices, %d scaffold bp' % (n_helices, scaf_bp), '']
    passed = total_errors == 0
    lines.append('  RESULT: ALL CHECKS PASSED ✓' if passed
                 else '  RESULT: FAILED (%d errors, %d warnings)' % (total_errors, total_warnings))
    lines.append('=' * 60)
    return passed, '\n'.join(lines)


def verify(path_or_design, cavity_helices=None, last_pair=None, verbose=False):
    """Convenience: accept a JSON path OR an already-loaded design dict."""
    design = load_design(path_or_design) if isinstance(path_or_design, str) else path_or_design
    return verify_design(design, cavity_helices=cavity_helices, last_pair=last_pair, verbose=verbose)
