---
name: design-infographic
description: Build the canonical per-trial DNA-origami infographic report (schematic → design → relaxed, with prompt / token cost / scaffold bp). Use whenever the PI asks to (re)generate, compare, or report on a batch of designs — the A/B test, the shape-fidelity pass, prompt-permutation trials, or any new experiment. Guarantees every report comes out in the SAME collision-free format.
---

# design-infographic

The **one** report format for caDNAgentic design batches. Codified here so it is reproducible
instead of re-derived from memory each time (PI, 2026-07-13: *"write a skill so you remember the
format"*). Every report — A/B, fidelity, permutation, or a future experiment — uses the same
**7 fixed columns**, one row per trial.

## The row schema (FIXED — do not reorder or drop columns)

| # | Column | Meaning |
|---|--------|---------|
| 1 | **Trial · notes** | `experiment · shape · trial` + a one-line note (verdict / model choice). E.g. `shape-fidelity · sphere · trial 1`. |
| 2 | **Prompt** | The **verbatim** natural-language request that produced the design. |
| 3 | **Token cost** | LLM output tokens · Opus-equivalent \$ to generate this design. Honest `n/a` where not metered — never invent numbers. |
| 4 | **bp (scaffold only)** | **The single longest strand, in nt.** ⚠️ Staples hybridize to the scaffold to form dsDNA but are the SAME base pairs — **never double-count**. Show the doubled `ds ~N nt total` only as a grey sub-note. |
| 5 | **Schematic (goal)** | The target shape: ideal surface-of-revolution (curved) or target mesh (`schematic.ply`). What was *asked for*. |
| 6 | **DNA-origami design** | The **as-designed** structure rendered from its oxDNA coordinates (`collage_bunny.backbone`). |
| 7 | **Relaxed (oxDNA MD)** | The same structure after MD relaxation (`relaxed.conf`), or an explicit **"MD not run"**. |

## Output format — collision-free HTML → Chrome PDF (NOT matplotlib)

Assemble a `<table>` and let **CSS auto-layout** place everything, then print with headless
Chrome. Never hand-place text/objects in matplotlib for these reports (that is where earlier
versions collided). Images are embedded as base64 data URIs so each PDF is self-contained.

```bash
google-chrome --headless --disable-gpu --no-sandbox --no-pdf-header-footer \
  --print-to-pdf=OUT.pdf "file://ABS/PATH.html"     # dbus errors are benign
```

## Run it

```bash
conda run -n cn24-agentic python scripts/design_infographic.py --experiment ab        # Fable vs Opus (88×2)
conda run -n cn24-agentic python scripts/design_infographic.py --experiment fidelity  # shape-fidelity refs (5)
conda run -n cn24-agentic python scripts/design_infographic.py --experiment permute   # prompt-permutation 5× (10×5)
conda run -n cn24-agentic python scripts/design_infographic.py --experiment all
```
Writes `figures/report_<experiment>_<date>.{html,pdf}`. Verify with
`pdftoppm -png -f 1 -l 1 -r 90 figures/report_X.pdf /tmp/pg1` and Read the PNG — **always eyeball
page 1** before shipping.

## Data sources (where each column comes from)

| Experiment | Prompt | bp (scaffold) | Token cost | Schematic | Design render | Relaxed render |
|-----------|--------|--------------|-----------|-----------|--------------|---------------|
| **ab** | `scripts/ab_corpus.json` | `ab_scores.json` `scaffold_len` | *not metered — predates harness; show `n/a`* | `figures/ab_infographic_cache/<shape>__target.png` | `..__<model>_prod.png` | `..__<model>_relax.png` (~94%) |
| **fidelity** | canonical per shape (in adapter) | parsed from `chimera.top` longest strand | *n/a — deterministic emitter regen* | ideal SoR (`render_ideal`) | `/tmp/fidelity_ref/<shape>/chimera.*` | none → "MD not run" |
| **permute** | `caddna_harness.permute(base, 5)` | `data/ab_test/study_results.csv` `scaffold_nt` | `study_results.csv` `output_tokens` + `cost_usd` ✓ | ideal SoR | `figures/study_render_cache/<shape>_permute_<t>.png` | none → "MD not run" |

**Token cost ground truth** (when you *do* need to meter): per-agent transcripts at
`~/.claude/projects/<proj>/<uuid>/subagents/workflows/wf_*/agent-<agentId>.jsonl` (`usage` block,
**summed across all lines**), joined to identity via `journal.jsonl` `result.agentId`. Price with
`caddna_harness` `CostMeter` + `pricing.json`. `scripts/study_report.py` already does this. Do **not**
use `budget.spent()` — it is a shared, contaminated pool (lesson #160).

**Relaxed model convention**: `experiments/ab_test/{model}/<shape>/relaxed.conf` (+ `.top`); fall
back `min_last.conf` → `min.conf`. The chimera backlog stores only a verdict
(`iterations/<name>/md_pi/disassoc.json`), not a retained conf.

## Add a new experiment

Write an `adapter_<name>()` in `scripts/design_infographic.py` that returns
`(manifest, (title, subtitle, caveats, out_stem))`, where `manifest` is a list of dicts with keys
`ROW_KEYS = (group, trial, notes, prompt, token_cost, scaffold_nt, n_nt, schematic, design, relaxed)`.
Register it in `ADAPTERS`. `build_report()` handles all layout/PDF. Reuse `render_structure()`
(oxDNA → png), `render_ideal()` (goal SoR), and `scaffold_len_from_top()` (the bp rule).

## Invariants (must hold for every report)

- bp column is **scaffold-only**; dsDNA total is a sub-note, never the headline number.
- Token cost is **measured or honestly `n/a`** — no reconstructed/guessed numbers in the cell.
- Column order and count are identical across all three reports (consistency is the deliverable).
- Page 1 visually verified (no overflow/collision) before delivery.
