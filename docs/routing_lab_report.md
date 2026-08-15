# DNA-Origami Routing Virtual Lab — Campaign Report

**Question (PI):** Can we build a "DNA-origami design virtual lab" that autonomously rediscovers
established scaffold-routing / crossover-placement principles (the Aksel–Douglas / caDNAno / autobreak
canon), and/or shows an agentic loop can improve on those designs — running unattended?

**Verdict: Yes for rediscovery, No for "beats autobreak" — and the physical arbiter is what told them
apart.** From a $0 geometric+topological signal alone the lab rediscovered the honeycomb routing canon,
and replicated GPU MD (3 seeds) **confirms** the central rigidity principle (dense period-21 folds
significantly better than sparse period-63). But on the same replicated MD, native routing is
**statistically tied with autobreak** (not the "24–9" the noisy self-play suggested) — the $0
topological wins do **not** translate into a folding advantage. That correction is the whole point: a
virtual lab needs both a cheap surrogate (breadth) *and* a physical arbiter (MD, truth), and here the
arbiter overturned a surrogate-level claim.

---

## Method — the autonomous lab

Each round is a background workflow of ~10 agents, chained so each builds on the last:

- **canon agent** — web-searches the literature (Rothemund 2006; Douglas 2009 caDNAno; Ke 2009/2012;
  Aksel–Douglas 2024 PNAS; `douglaslab/pyOrigamiBreak` source) → the quantitative canon to check against.
- **8 explorer agents** — each proposes routing policies over a region of the knob space
  (`xover_period`, `edge_margin`, `target_bp`, `min/max_seg`, `min_leg`, `max_domain`, `bp_per_turn`),
  runs the deterministic $0 evaluator (`scripts/lab_eval.py`), returns scored policies.
- **PI synthesis agent** — extracts the principles the *data* supports, compares to the canon, proposes
  the next focus.

The $0 substrate: generate honeycomb bundles → score by **as-built backbone-bond strain** (geometric
routing register), **staple-domain topology** (`staple_eval.domain_report`), and **dG:50 folding**
(`thermo.py`, autobreak's objective type). The physical arbiter: oxDNA MD (GPU pod / local CPU).

State + full ledger: `~/.cadnagentic/lab/`.

---

## Result 1 — it rediscovered the canon (from $0 selection, no priors)

| principle | established canon | lab rediscovered (from strain/topology selection) |
|---|---|---|
| honeycomb crossover period | 21 bp (2 turns, 10.5 bp/turn) | sharp strain resonance at 21; ±1 bp → ~10× strain |
| commensurability | multiples of 21 | 42, 63 also hold the register |
| min leg from crossover | 3 nt | 3 beats 2 |
| target staple length | 32–49 nt | 42 (fewest nicks) |
| max binding domain | 14 nt | domain-cost global min at 14; 12 worse |
| twist register | 10.5 bp/turn | sharp minimum, narrow well |

It also *quantified* an edge-margin plateau (10–14) the canon does not specify (strain-neutral;
partitions staples only).

## Result 2 — on the physical arbiter, native ties autobreak ($0 wins don't fold better)

The $0 substrate produces several native-over-autobreak differences. Replicated GPU MD (below) shows
they are **real as topology but do not confer a folding advantage** — native and autobreak fold equally
well. Honest scorecard:

1. **Replicated MD (GPU, 3 seeds × 400k steps) — PARITY.** native(p21,cap14) `md_cost`
   **0.1092 ± 0.0045** vs autobreak **0.1076 ± 0.0022**; diff 0.0016 ≪ 2×pooled_std (0.0066). **No
   significant difference.** The earlier single-shot "24–9 self-play" was within thermal noise and is
   **retracted** — one long, seed-replicated comparison beats many short unreplicated ones.
2. **Domain structure ($0, true but not decisive):** native `domain_cost` 1.85 vs autobreak 3.86 (2×) —
   a real topological difference that MD shows does **not** translate to better folding at this scale.
3. **Pareto ($0):** native-uncapped dominates autobreak on domain-cost *and* short-staple count.
4. **dG:50 — autobreak's own objective ($0):** native `thermo_cost` **0.000 vs 0.616** (mean-field
   proxy). autobreak's default output leaves **55%** of staples with over-14-nt kinetic-trap domains
   from crossover placement; the native engine's **joint nick+crossover** control eliminates them. This
   is a genuine *kinetic-trap* (folding-pathway) claim — MD's `md_cost` measures folded-state integrity,
   not folding kinetics, so this axis remains **$0-only, not MD-confirmed**.

## Result 3 — the essential lesson: the lab caught its own surrogate's degeneracies

The cheap objectives have degenerate optima the static model cannot see, and the lab *flagged them as
artifacts, not improvements*:

- as-built strain **rewards over-long domains** the canon forbids (thermodynamically over-stabilized);
- both strain-tail and domain-cost **reward crossover-thinning** (density 292→40 across period 21→126) —
  which makes structures floppy. The canon's fixed 21-bp density is a **rigidity** constraint the $0
  model is structurally blind to (like twist-underwinding and folding thermodynamics).

**This is the central finding about building a virtual lab: a cheap surrogate gives breadth, but only a
physical arbiter (MD) gives truth — and a well-built lab must know which is which.**

## Result 4 — the physical arbiter, run (replicated GPU MD) — confirms the degeneracy, refutes the win

The pod-gated validation is now **run**, not staged: 3 seeds × 400k steps × dt 0.003 on the RunPod GPU,
per-condition mean ± population std, "significant" = |diff| > 2×pooled_std.

| comparison | A (`md_cost`) | B (`md_cost`) | diff | 2×pooled_std | verdict |
|---|---|---|---|---|---|
| native(p21,cap14) **vs** autobreak | 0.1092 ± 0.0045 | 0.1076 ± 0.0022 | 0.0016 | 0.0066 | **PARITY** (no sig. diff) |
| dense p21 **vs** sparse p63 | 0.1092 ± 0.0045 | 0.1180 ± 0.0035 | 0.0088 | 0.0080 | **dense significantly better** |

Two clean results: (1) native **ties** autobreak on folding — the surrogate wins don't translate;
(2) the **crossover-density degeneracy is confirmed** — the sparse period-63 routing the $0 strain/domain
objectives *preferred* folds significantly worse than dense period-21. **MD caught exactly the blind spot
the lab flagged**, and the rediscovered period-21 rigidity principle is now physically validated. (Weak
first-battery signals — uncapped vs cap14, twist 10.5 vs 10.67 — stayed within noise; not called.)

---

## Honest limits

- The $0 model is structurally blind to **rigidity, folding thermodynamics, and twist-relaxation** — all
  need long GPU MD. Rigidity is now MD-confirmed (Result 4); twist-relaxation stayed within noise.
- **Replicated GPU MD is run** (Result 4). Local CPU MD remains **non-discriminating** at feasible
  lengths (its rg-growth reflects strain-release, not folding) — the GPU replicates are the load-bearing
  physical evidence, and they cover the two decisive comparisons, not all five staged.
- The `thermo.py` scorer is a **mean-field** proxy for autobreak's real NN+sequence dG:50 (the *trap*
  finding is topological and robust; the folding fraction is approximate).
- Over-long domains being a **weave-pattern artifact** (the geometry already has the 3-neighbor 7-bp
  stagger at phases 6/13/20) was identified; the canonical zig-zag weave was **not built** (high-risk
  rewrite). `max_domain=14` already achieves compliance.

## Reproduce

```bash
# $0 policy evaluation (strain + domain + dG:50)
python scripts/lab_eval.py --policies policies.json --out res.json --designs 6x252,10x336
# one lab round (needs claude CLI): workflow at tmp/lab_round.workflow.js
# MD validation (GPU pod up):  caddna_harness.staple_md ;  (local CPU):  scripts/lab_md_local.py
```

## Next frontiers

1. ~~**Long GPU MD validation** (pod-gated)~~ — **DONE** (Result 4): degeneracy/rigidity confirmed,
   "beats autobreak" corrected to parity. Remaining pod-gated: kinetic-trap (dG:50) axis needs a
   folding-pathway metric, not folded-state `md_cost`.
2. **The 7-bp-stagger weave** — implement the canonical honeycomb staple routing → natural 7-nt domains
   with no over-stabilization and no capping-induced short staples.
3. **Generality** — a square-lattice generator, to test whether the lab rediscovers the *different*
   square canon (8 bp / 32 bp, 10.67 bp/turn).
