# Token-cost generation harness + repeatability/robustness study — plan

PI ask (2026-07-07): a harness to measure the **token cost of creating each structure**,
shipped as **installable software** (prompt → structure, with **oxDNA / cadnano export**);
then, for **10–20 structures**, test **repeatability** (same prompt × 5 trials) and
**prompt robustness** (diction permutations, same semantic intent).

## Built this session — `caddna_harness/` (installable package, committed)

| Piece | File | Status |
|-------|------|--------|
| Cost meter (token → USD, from `response.usage` + committed pricing) | `core.py`, `pricing.json` | ✅ runnable, tested |
| Generation: Anthropic tool-use loop (metered) + no-LLM local backend | `generate.py` | ✅ local tested end-to-end; SDK path coded (needs key) |
| Export: oxDNA (native), PDB (tacoxDNA), cadnano (documented n/a for curved) | `exporters.py` | ✅ oxDNA + PDB tested |
| Diction-permutation generator (intent-preserving) | `permute.py` | ✅ tested |
| Repeatability + robustness study runner | `study.py` | ✅ plumbing tested (local) |
| CLI (`caddna-gen gen/repeat/study/cost`) | `cli.py` | ✅ |

Demonstrated without an API key: cost meter (Opus $0.026 / 2k tok; Fable 2×), permutations,
local sphere generation (scaffold 777 nt in 4.5 s), oxDNA + PDB export.

## UPDATE 2026-07-07 — metering ON THE SUBSCRIPTION works (no API key)

PI pushback: "you can't meter on subscription?" — correct, I over-stated the key requirement.
Claude Code IS a metered env; a workflow reads `budget.spent()` (output-token) deltas per agent.
Live proof (`meter-on-subscription` workflow, wf_1fa1d4bc-ddf, 3 structures, 42 s, subscription):
- sphere 36 nm → 14,299 output tok, scaffold 777 nt ✓
- capsule ~40 nm → 377 output tok, scaffold 3,171 nt ✓
- ellipsoid 40×20×20 → 481 output tok, FAILED (local ellipsoid path needs the dual-dome route)
- total 15,157 output tok; 63,697 total incl. ~16k/agent fixed Claude-Code overhead (input).
Headline = variance: sphere burned ~30× the capsule for the same task class. `budget.spent()` exposes
OUTPUT tokens (the dominant cost, $25/1M vs $5/1M input on Opus); exact input/cache is what a key adds.
=> the full study runs on the subscription, no key. Next: add a `backend="workflow"` metered route + run it.

## UPDATE 2026-07-07 (b) — FULL STUDY RUN on the subscription (100 gens) — DONE

`dna-repeatability-robustness-study` workflow (wf_418fb6f3-f2e), 100 agents, 0 errors, 2.5 min,
2.15M subagent tokens. Post-processed by `scripts/study_report.py` (joins journal identity +
per-agent transcript tokens; prices via CostMeter). Figure `figures/study_table_2026-07-07.png`;
raw `data/ab_test/study_results.csv`. **Findings (10 curved shapes × [5 trials + 5 permutations]):**
- **Token cost:** generation output ≈552 tok/structure (uniform); ~$0.26/structure Opus-eq ($25.58/100),
  DOMINATED by the fixed ~36k Claude-Code sub-agent context (system prompt+tools), NOT the shape. Lean API ≈2k.
- **Repeatability:** unambiguous shapes perfectly repeatable (sphere_30/45 CV=0 — model always maps nm/3→radius);
  ambiguous shapes vary run-to-run (capsule_40 scaffold CV=0.44, cone_40 0.36 — "40 nm long" underdetermines radius).
- **Robustness:** mostly stable to rewording (CV<0.03); exception capsule_60 (CV=0.59, 2/5 phrasings valid).
- **Reproducible failures (capability floor):** sphere_24, cone_25 fail 5/5 (too small — nick_scaffold can't place a
  nick); ellipsoids fail the direct path (need dual-dome). 63/100 valid.
- **Lesson:** budget.spent() is a SHARED pool (contaminated my first proof's per-agent numbers); per-agent
  transcripts are ground truth. Metering CC sub-agents measures CC overhead, not intrinsic gen cost (output tok is clean).

## Blocker (SDK path only) for exact input/cache accounting

**No `anthropic` SDK + no `ANTHROPIC_API_KEY` in this environment.** The SDK backend (the
one that measures real token cost) can't run here. Generation in the A/B ran through the
Claude Code harness, which doesn't expose per-structure `usage` to a script. To run the
study we need either (a) an API key on this box, or (b) run it as a Claude Code workflow
that reads `budget.spent()` deltas per structure. Both are a real token spend → PI go.

## Two generation regimes (they differ ~50×)

- **Parameter-picking agent** (what `caddna_harness` ships): the model reads the prompt and
  calls one emitter with parameters. ~1.5k in + ~0.4k out ≈ **~2k tokens ≈ $0.02/structure**
  (Opus). Cheap, deterministic emitters, great for the parameterizable families.
- **Code-writing agent** (how the A/B actually generated): the model writes + runs + debugs
  emitter code. From the A/B finish run, ~**80k tokens/structure ≈ $0.6–1.2** (Opus/Fable).
  More general (handles novel shapes) but ~50× the cost.

## Study cost estimate (10–20 shapes × [5 repeat + 5 permute] = ~150 generations)

| Regime | tokens | Opus 4.8 | Fable 5 |
|--------|-------:|---------:|--------:|
| Parameter-picking harness | ~0.3M | **~$3** | ~$6 |
| Full code-writing agent | ~12M | ~$120 | ~$240 |

(uncached; prompt caching on the frozen system+tools cuts repeat-trial input ~10×.)

Prompt caching (system+tools frozen) cuts repeat-trial input cost ~10×. The **$ is small**;
the real cost is agent wall-time. MD relaxation (GPU) is out of scope for the token harness.

## Recommendation

Run the study with the **parameter-picking harness** first (~$3, fast, already built) to get
repeatability + robustness numbers cheaply; escalate to the full code-writing regime for a
subset if we want the "real" generation cost. Needs: a key on this box (or the workflow
route) + PI go on the (small) spend.

## Metrics the study reports (per shape)

- repeatability: success rate over 5 trials; mean/std of scaffold-nt, total-nt, tokens, $.
- robustness: success rate over 5 phrasings; **coefficient of variation of scaffold length
  across phrasings** (does rewording change the structure?).
