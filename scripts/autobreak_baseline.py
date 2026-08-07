#!/usr/bin/env python
"""Path-robust autobreak baseline runner: load a cadnano design, autoStaple, run the PNAS autobreak
Dijkstra staple-breaker, emit the stapled JSON + length-distribution metrics. Finds the autobreak plugin
from the INSTALLED cadnano2 (works regardless of repo layout)."""
import os, sys, io, json, importlib.util
os.environ['QT_QPA_PLATFORM'] = 'offscreen'

def main():
    input_json, name, min_leg, target, out_dir = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    os.makedirs(out_dir, exist_ok=True)
    import cadnano2
    sys.modules['cadnano'] = cadnano2
    import cadnano2.cadnano as cadnano
    app = cadnano.initAppWithGui()
    cn2_dir = os.path.dirname(cadnano2.__file__)                 # contains the include/ pkg
    sys.path.insert(0, cn2_dir)
    import networkx as _nx                                       # the vendored include.networkx was
    sys.modules['include.networkx'] = _nx                        # never fetched -> shim to real networkx
    ab_pkg = os.path.join(cn2_dir, 'plugins', 'autobreak')       # from INSTALL
    sys.path.insert(0, ab_pkg)
    def _load(mod, fname):
        spec = importlib.util.spec_from_file_location(mod, os.path.join(ab_pkg, fname), submodule_search_locations=[])
        m = importlib.util.module_from_spec(spec); sys.modules[mod] = m; spec.loader.exec_module(m); return m
    sg = _load('cadnano2.plugins.autobreak.staplegraph', 'staplegraph.py')
    sys.modules['staplegraph'] = sg
    ab_mod = _load('cadnano2.plugins.autobreak.autobreak', 'autobreak.py')

    from cadnano2.model.io.decoder import decode
    from cadnano2.model.io.encoder import encode
    from cadnano2.model.parts.part import Part
    dc = list(app.documentControllers)[0]; doc = dc.document()
    with io.open(input_json, 'r', encoding='utf-8') as fd:
        decode(doc, fd.read())
    part = doc.selectedPart()
    Part.autoStaple(part)
    stap_before = sum(1 for o in part.oligos() if o.isStaple())
    settings = {'minStapleLen': 18, 'maxStapleLen': 50, 'tgtStapleLen': target, 'minStapleLegLen': min_leg}
    unsolvable = 0
    for oligo in list(part.oligos()):
        if oligo.isStaple() and oligo.length() >= settings['minStapleLen']:
            try:
                ab_mod.nxBreakStaple(oligo, settings)
            except Exception:
                unsolvable += 1
    lengths = sorted([o.length() for o in part.oligos() if o.isStaple()])
    result = {'name': name, 'algo': 'autobreak', 'tgtStapleLen': target, 'minStapleLegLen': min_leg,
              'staples_before': stap_before, 'staples_after': len(lengths),
              'min_len': min(lengths) if lengths else 0, 'max_len': max(lengths) if lengths else 0,
              'avg_len': round(sum(lengths) / len(lengths), 1) if lengths else 0,
              'short_under_18': sum(1 for l in lengths if l < 18), 'long_over_50': sum(1 for l in lengths if l > 50),
              'off_target_abs_mean': round(sum(abs(l - target) for l in lengths) / len(lengths), 2) if lengths else 0,
              'unsolvable': unsolvable}
    print(json.dumps(result), flush=True)
    hol = dc.win.pathroot.getSelectedPartOrderedVHList()
    if hol:
        with open(os.path.join(out_dir, 'stapled_%s.json' % name), 'w') as f:
            encode(doc, hol, f)

if __name__ == '__main__':
    main()
