# dev_loop — autonomous, self-verifying development of the standalone harness

Keeps improving the **native** cadnagentic engine against the 89-point corpus benchmark, on a
schedule, with no downtime — and without any tick ever being able to land a regression.

## The metric it drives

`cadnagentic benchmark` runs all 89 corpus prompts through the **native method ledger only** (no
Claude agent, no GPL, no binaries) — the exact number a stranger's `pip install` reproduces. That
coverage (e.g. `35/89`) is the north star. Closing a gap category (rectangle, torus, letters, …)
raises it.

## Pieces

| file | what it does | LLM? |
|---|---|---|
| `refresh_status.sh` | runs the native benchmark, regenerates `BENCHMARK_STATUS.md` | no — safe/offline |
| `render_status.py` | turns the benchmark summary + git state into the fresh-context scorecard | no |
| `dev_prompt.md` | the tick prompt: read the fresh status, close the NEXT TARGET in a worktree via a sub-agent, validate, commit | — |
| `gate.py` | re-runs the benchmark on the tick's worktree; prints `MERGE` iff coverage **strictly increased** and nothing regressed | no |
| `dev_loop_tick.sh` | one guarded tick (cron entrypoint): refresh → (if armed) headless `claude -p` in a worktree → **shell-arbitrated** merge | yes |

## Why it can't break things

- **The shell, not the model, decides the merge.** `gate.py` benchmarks the worktree; a tick is
  merged into `ledger-architecture` only on a strict coverage increase with **zero regressions**.
- **Isolated git worktree per tick** — a bad attempt is discarded, never corrupts the main checkout.
- **Feature branch only, never `main`, never `git push`.** Every landed tick is a local, reviewable commit.
- Single-instance lock · `STOP` kill switch · iteration cap (`CADDNA_MAX_TICKS`, default 60) ·
  per-tick `timeout` · `stdin</dev/null` (load-bearing: `claude -p` appends inherited stdin).

## Run it

```bash
# safe, anytime — just refresh the benchmark context (no LLM, no cost):
bash scripts/dev_loop/refresh_status.sh

# arm autonomous coding, then install the schedule (every 30 min):
touch scripts/dev_loop/ARMED
( crontab -l 2>/dev/null; echo "*/30 * * * * /Users/dan/code/caDNAgentic-harness/scripts/dev_loop/dev_loop_tick.sh" ) | crontab -

# one tick by hand (foreground):
bash scripts/dev_loop/dev_loop_tick.sh
```

## Stop it

```bash
touch scripts/dev_loop/STOP     # halts at the next tick (leave the cron line in place)
crontab -e                      # remove the dev_loop_tick.sh line to unschedule entirely
rm scripts/dev_loop/ARMED       # downgrade to benchmark/context-refresh only (no coding)
rm scripts/dev_loop/tick_count  # reset the iteration cap
```

macOS note: cron needs **Full Disk Access** (System Settings → Privacy & Security → Full Disk
Access → add `/usr/sbin/cron`) to run unattended in your home directory. Tunables: `CADDNA_MAX_TICKS`,
`CADDNA_TICK_TIMEOUT`, `CADDNA_DEV_MODEL`, `CADDNA_CONDA_ENV`.

Runtime artifacts (`BENCHMARK_STATUS.md`, `benchmark_out/`, `logs/`, `worktrees/`, `ARMED`, `STOP`,
`tick_count`) are gitignored.
