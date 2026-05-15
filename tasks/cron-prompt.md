# Cron Check-In Prompt — caDNAgentic

This file is the prompt that `bin/mc-cron-checkin.sh` sends to this
project's tmux session every 6 hours (4x/day, at HH:00–HH:30 staggered by
RunPod priority). **You own this file.** When you finish a cron turn,
edit it to steer what the next tick (~6h later) will ask you to do.

## Current focus (edit me each turn)

**Next concrete step:** AFK13-T8 — final summary arc figure showing the
autochain 1-9 progression (from chimera_spliced 7.67 nm baseline through
the new pure-poly V12b era leaders at 1.69 nm). Save as
`figures/autochain_progression_arc_2026-05-15.png`. Then mark AFK13 done
and re-read `tasks/queue.yaml` for the next AFK plan.

**Recent state (2026-05-15):**
- Library ~155 variants across 5 eras
- ABSOLUTE LEADER: chimera_R12_R12_sphere_v12b (1.69 nm scaffold + 0.43 staple)
- Lessons #88, #89, #87 RETRACTED via lesson #116 (V12b NN-pair beats v1)
- 6 scaffold-clean pure-poly chimeras (tetra, dodeca, icosa hubs)
- LIBRARY_MANIFEST refreshed with 5-era hierarchy (just done)

**Open future questions for PI:**
- WC sequencing on R12_R12_sphere for wet-lab synthesis?
- oxDNA relaxation on R≥15 spheres to test if 2.06 nm scaffold settles
  closer to 0.34 nm post-relaxation (lesson #111 emitter-inherent)?
- Upstream fix in dnaxis emitter to eliminate R≥15 anomalies?

Resume work on your highest-priority item from `tasks/planning.md`.
Check `tasks/queue.yaml` for queued objectives. If you completed
something since the last cron tick, log it in `tasks/objectives.yaml`
with a figure attached, then update this file with the next concrete
step.

## Standing rules

- Re-read `CLAUDE.md` and `tasks/planning.md` if you need to ground.
- Per the autonomy rule (`~/.claude/CLAUDE.md` § Autonomy), do not ask
  the PI for direction on reversible in-repo work — pick the higher-EV
  option and execute, defend after.
- Per the evals rule (`~/.claude/CLAUDE.md` § Evals), do not unwire the
  tripwire hook in `.claude/settings.json`.
- If you need RunPod GPU and it is occupied, subscribe via
  `mc runpod subscribe caDNAgentic "<note>"` and continue on a CPU-friendly
  sub-task in the meantime. (RunPod priority: halulujah > FIND-SNP > others.)
- Visualize results before claiming done (rule 6 in global CLAUDE.md).
