# Cron Check-In Prompt — caDNAgentic

This file is the prompt that `bin/mc-cron-checkin.sh` sends to this
project's tmux session every 6 hours (4x/day, at HH:00–HH:30 staggered by
RunPod priority). **You own this file.** When you finish a cron turn,
edit it to steer what the next tick (~6h later) will ask you to do.

## Current focus (edit me each turn)

**Next concrete step (May 15 cron-tick):** Continue AFK15 polish — T7
AFK10-15 progression figure, T8 AFK_COMPLETE marker. Then pivot to V14
splicer concepts: (a) auto-call effective_radius.py to PREDICT splice
quality before running V12b; (b) handle ssDNA loops (the 2-3% unpaired
in pure-poly variants need explicit poly-T spacers for wet-lab oligos).

**Recent state (2026-05-15 cron-tick):**
- Library ~170 variants across 6 eras
- **ABSOLUTE SCAFFOLD LEADER: chimera_J34_J34_barrel_v12b (1.65 nm)** —
  beat R12+R12 sphere (1.69) on May 15
- R12+R12 sphere remains BEST WET-LAB CANDIDATE (1.69 + 0.43 = full clean)
- 16 scaffold-clean variants (<2 nm), 8 WC-sequenced wet-lab-ready
- 22 lessons added (#107-#128) including:
  - #116: lessons #87-#89 RETRACTED via V12b
  - #122: SMALL HEMI universal default for ALL polyhedron upper-caps
  - #126: J34+J34 barrel record
  - #128: effective_radius predictor r=0.93 (pre-build splice estimator)
- NEW shape categories: dual-hemi sphere, asymmetric ovoid, dome-cap,
  saucer, barrel

**Open future questions for PI:**
- WC sequencing on R12+R12 sphere READY — wet-lab handoff?
- oxDNA relaxation on R≥15 spheres to test if 2.06 nm scaffold settles
  closer to 0.34 nm post-relaxation (lesson #111 emitter-inherent)?
- Upstream fix in dnaxis emitter to eliminate R≥15 anomalies?
- Pivot to V14 splicer (predictor-driven + ssDNA-loop annotation)?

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
