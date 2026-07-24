---
name: visualize
description: Check current objective for visualization, generate one if missing. Local, portable copy of the global skill — the project's figure theme/DPI standard.
allowed-tools: Read, Write, Edit, Bash, Glob, Grep
---

# /visualize — Objective Visualization Generator  (local copy)

> **Ported for portability.** Repo-local, adapted copy of the global
> `~/.claude/skills/visualize` so a clone reproduces this project's figure
> conventions without depending on any machine's `~/.claude/`. Fully portable
> (matplotlib only). Save figures under `figures/` in this repo (the project
> convention; the global default `results/` also works).

Ensure every completed objective has an appropriate chart, plot, graph, or diagram.

## Process
1. **Read `tasks/objectives.yaml`** — find the most recent objective without a figure.
2. **Identify what to visualize** from its statement/metrics:
   - metrics (accuracy, counts, timings) → bar/line
   - before/after → grouped bar
   - over time → time series
   - relationships → scatter / network graph
   - composition → stacked bar / donut
   - architecture/flow → networkx or annotated diagram
3. **Check for an existing figure** in the objective's `figures` field or under `figures/`.
4. **If none, generate one** with matplotlib (PNG). Save to `figures/`.
5. **Update `tasks/objectives.yaml`** — add the figure path to `figures`.
6. **Commit** the visualization.

## Visualization standards
- Prefer a clean light or the dark morning-report theme (`#0f172a` bg, light text).
  Report figures in this repo are often light-background — match the surrounding batch.
- Palette: green `#10b981`, purple `#8b5cf6`, cyan `#06b6d4`, amber `#f59e0b`, red `#ef4444`.
- Clear title stating the objective; all axes labeled; a subtitle with the key finding.
- PNG ≥ 150 DPI, width ≥ 1200 px; `bbox_inches="tight"`.
- Filename: `figures/<obj-or-topic>-<short-description>_<date>.png`.

## Matplotlib template
```python
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(10, 6))
# ... plot ...
ax.set_title("what this objective showed")
plt.tight_layout()
plt.savefig('figures/obj-XX-description_2026-07-24.png', dpi=150, bbox_inches='tight')
plt.close()
```

## No metrics? Still visualize
Structural diagram (file tree, before/after, dependency/module graph, checklist
of stages passed). There is ALWAYS something to visualize.

## After generating
Run the `graphic-proofreader` checks, then print: objective, figure path, type,
one-sentence key finding.
