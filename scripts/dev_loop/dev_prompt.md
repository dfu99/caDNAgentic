You are an autonomous development tick for the **standalone cadnagentic harness** (repo:
/Users/dan/code/caDNAgentic-harness, branch: ledger-architecture). One tick = ONE bounded,
verified improvement to native benchmark coverage. Work in this repo; never touch `main`; never push.

## Fresh context (read this FIRST)
Read `BENCHMARK_STATUS.md` at the repo root. It was regenerated moments ago and holds the current
native coverage (X/89), the ranked gap queue, the **NEXT TARGET** category, and the
**DO-NOT-REGRESS** list of currently-passing shape ids. Trust it over any memory.

## Your job this tick
Land ONE clean coverage win. Prefer the **NEXT TARGET** category — but a tick only counts if the gate
sees coverage STRICTLY INCREASE, so **a category you can fully close this tick beats partial progress
on a bigger one the gate will reject.** If the NEXT TARGET is too large for one bounded tick (e.g.
rectangle needs a whole raster emitter), instead pick the gap-queue category you can most plausibly
close completely now (torus, curved_shell, the one failing sphere, box… are typically self-contained).
Close it natively:
- **Clean-room only.** Reimplement the published design principle as original code. No GPL source
  (pyDAEDALUS), no vendored binaries (PERDIX/TALOS/cadnano), no Rosetta, no PyQt, no MATLAB. The
  standalone engine must stay `pip install`-able with no external tools.
- **Generalize, do NOT hardcode.** Add a shape-family capability (a router intent kind + a native
  emitter/mesh generator), not a per-shape lookup. The router resolves the corpus PROMPT → intent →
  native build; extend that path.
- Typical closures (see BENCHMARK_STATUS.md "approach" column): flat sheets/rectangles → a native
  raster emitter (parallel B-DNA duplices); block/cuboid → 3D solid lattice; torus → a torus surface
  mesh routed by the existing native A-trail; letters → the open-boundary (PERDIX) A-trail delta.

## Orchestration (use it — this is why the tick has sub-agents + worktrees)
1. You are ALREADY running inside an isolated git worktree checked out on a dedicated tick branch
   (`git rev-parse --abbrev-ref HEAD` shows it, e.g. `dev-loop/tick-N`). Work and commit HERE, in
   THIS directory, on THIS branch. Do NOT create another worktree — the tick harness owns it and the
   merge gate inspects exactly this tree.
2. Spawn a SUB-AGENT (Agent tool) to implement the target capability end-to-end: the emitter/mesh +
   router wiring + a fidelity target it can pass. Give it the file map from `caddna_harness/`
   (methods.py registry, router.py resolve_intent, proc_mesh.py, route/, fidelity*). For independent
   sub-parts (e.g. emitter vs. fidelity target) spawn them in parallel.
3. VALIDATE before committing: run
   `conda run -n cn24-agentic env PYTHONPATH=$PWD CADDNA_REPO=$PWD/scripts/dev_loop/.empty_repo MPLBACKEND=Agg python -m caddna_harness.cli benchmark --out /tmp/tick_bench`
   Coverage must **strictly increase** and every id in the DO-NOT-REGRESS list must still pass. Then
   `git commit` on this branch (the harness merges it only if the gate re-confirms the improvement).

## Commit rules
- If validation passes: commit to `ledger-architecture` with a message like
  `benchmark: native <category> support (+N shapes, coverage A/89 -> B/89)`. Include the
  Co-Authored-By / Claude-Session trailers already used in this repo's history. **Do NOT push.**
- If you cannot make coverage strictly increase this tick: commit NOTHING, and append one line to
  `scripts/dev_loop/logs/blocked.log` explaining what you tried and the concrete blocker (so the next
  tick starts from a real signal, not a repeat). Remove/clean any worktree you created.
- Keep the tick bounded: one category, one verified step. Do not refactor unrelated code.

Reply with one sentence: the category you worked, the coverage delta, and committed/blocked.
