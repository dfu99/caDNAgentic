# Per-shape A/B infographic — preservation & reproduction

Preserved 2026-07-06 (PI: "don't lose that or the pipeline").

## Artifacts (committed under figures/)
- `ab_per_shape_infographic_2026-07-06.pdf` — the 15-page infographic (label · prompt · target · per-model scaffold-nt + produced + relaxed)
- `ab_per_shape_dumbbell_2026-07-06.png`, `ab_per_shape_table_2026-07-06.png` — comparison graphic + table
- `ab_infographic_cache/` — the rendered panels (target/produced/relaxed per shape×model)

## Pipeline (committed under scripts/)
- `ab_infographic.py` — renders panels (collage_bunny.backbone + edge/face-aware target renderer) and assembles the PDF
- `ab_per_shape_compare.py` — dumbbell + color-coded table + CSV
- `collage_bunny.py`, `render_blueprint.py` — oxDNA structure trace + target-mesh renderers
- `ab_corpus.json` — the 89 prompts + target specs
- `data/ab_test/ab_scores.json` — scored A/B results (scaffold_len + per-model scores); committed snapshot of
  `experiments/ab_test/ab_scores.json`, which otherwise lives only on the WD_BLACK symlink. The scripts prefer
  the experiments/ path and fall back to this snapshot when WD_BLACK is offline.

## Regenerate
- PDF from the committed render cache (no raw data needed):  `python scripts/ab_infographic.py --assemble-only`
- Full re-render from raw oxDNA files (needs experiments/ab_test/{fable,opus}/*/ on WD_BLACK, ~7.8G):
  `python scripts/ab_infographic.py --workers 8`
- Comparison graphic + table + CSV:  `python scripts/ab_per_shape_compare.py`

Raw ab_test oxDNA design/relaxed files (7.8G) live on WD_BLACK + the dated backup snapshot under
`/media/dan/WD_BLACK/caDNAgentic_backups/`.
