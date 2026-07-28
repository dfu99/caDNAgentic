#!/usr/bin/env python
"""Headless cadnano2 dense-lattice block builder.

Builds a small dense honeycomb-lattice block (N helices, each a full-length
duplex: scaffold + staple), adds inter-helix scaffold crossovers where the
helices are honeycomb neighbors, and writes a cadnano-legacy JSON.

Run headless:
  QT_QPA_PLATFORM=offscreen python build_block.py <out.json> <helix_len> \
      "r0,c0 r1,c1 ..."
"""
import os, sys, json
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
# repo-relative: this file is <repo>/experiments/chimera_v0/, cadnano2 at <repo>/.repos/cadnano2
_REPO = os.environ.get('CADDNA_REPO') or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(_REPO, '.repos', 'cadnano2'))

from math import ceil

def main():
    out_json = sys.argv[1]
    helix_len = int(sys.argv[2])            # bp per helix (multiple of stepSize ideal)
    coords = []
    for tok in sys.argv[3].split():
        r, c = tok.split(',')
        coords.append((int(r), int(c)))

    import cadnano2.cadnano as cadnano
    app = cadnano.initAppWithGui()
    from cadnano2.model.parts.honeycombpart import Crossovers
    dc = list(app.documentControllers)[0]
    dc.actionAddHoneycombPartSlot()
    doc = dc.document()
    part = doc.selectedPart()

    step = part.stepSize()
    if helix_len - 1 > part.maxBaseIdx():
        delta = int(ceil((helix_len - 1 - part.maxBaseIdx()) / step)) * step
        part.resizeVirtualHelices(0, delta, useUndoStack=True)

    # Create helices
    for (r, c) in coords:
        part.createVirtualHelix(r, c, useUndoStack=True)
    vhs = [part.virtualHelixAtCoord((r, c)) for (r, c) in coords]

    lo, hi = 0, helix_len - 1
    # Full-length scaffold + staple on each helix (a solid duplex slab)
    for vh in vhs:
        vh.scaffoldStrandSet().createStrand(lo, hi, useUndoStack=True)
        vh.stapleStrandSet().createStrand(lo, hi, useUndoStack=True)

    # Scaffold crossovers between honeycomb-neighbor helices at valid offsets
    xovers = 0
    for i in range(len(vhs)):
        for j in range(i + 1, len(vhs)):
            va, vb = vhs[i], vhs[j]
            nbrs = part.getVirtualHelixNeighbors(va)
            if vb not in nbrs:
                continue
            direction = nbrs.index(vb)
            low_offs = Crossovers.honeycombScafLow[direction]
            # pick a valid crossover offset near the middle
            placed = False
            for base in range(step, helix_len, step):
                for off in low_offs:
                    idx = base + off
                    if lo < idx < hi:
                        sa = va.scaffoldStrandSet().getStrand(idx)
                        sb = vb.scaffoldStrandSet().getStrand(idx)
                        if sa and sb:
                            try:
                                part.createXover(sa, idx, sb, idx, useUndoStack=True)
                                xovers += 1; placed = True
                            except Exception:
                                pass
                    if placed: break
                if placed: break

    dc.writeDocumentToFile(out_json)

    with open(out_json) as f:
        data = json.load(f)
    occ = 0
    for vs in data['vstrands']:
        for arr in (vs['scaf'], vs['stap']):
            for e in arr:
                if e != [-1, -1, -1, -1]:
                    occ += 1
    print("HELICES=%d XOVERS=%d OCCUPIED_BASES=%d" % (len(vhs), xovers, occ))
    print("WROTE", out_json)

if __name__ == '__main__':
    main()
