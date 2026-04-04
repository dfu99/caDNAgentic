# Lessons — caDNAgentic

## From cadnano2-agentic

- **Agent must NOT edit JSON directly** — always go through the methods layer. Direct JSON edits cause scaffold breaks, stray references, and crossover misalignment.
- **Verifier before and after every operation** — run `cadnano_verifier.py` before and after each tool invocation. It catches 8 failure modes that are invisible in the GUI.
- **Edge crossover destruction** — when modifying helix endpoints, edge crossovers silently break. Always check crossover integrity after resizing operations.
- **Shapes come from strand trimming, not lattice placement** — PI correction: DNA origami shapes are made by moving edge crossovers on a flat rectangle, NOT by placing helices in a shape on the lattice.
- **1 scaffold oligo is the invariant** — if a tool produces >1 scaffold oligo, something broke. Check immediately.
