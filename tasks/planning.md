# Planning — caDNAgentic

## Current Priorities

1. **Migrate tools from cadnano2** — Copy and decouple the agent-callable tools from `cadnano2/tools/` into this project. Ensure they work standalone (import cadnano as a dependency, not as a parent project).
2. **Decouple pipeline orchestration** — Extract the end-to-end pipeline (cadnano → autoStaple → autoBreak → tacoxDNA → oxDNA) into a clean CLI interface.
3. **Package structure** — Set up as an installable Python package with proper imports.
4. **Port lessons learned** — Review `cadnano2/tasks/lessons.md` and carry forward anything relevant to the tools layer.

## Context

This project was spun off from `cadnano2-agentic` to separate the agentic workflow/tools layer from the cadnano2 GUI and paper work. The tools were developed in cadnano2 but are general-purpose DNA origami design utilities that should be independently usable.

## Recently Completed

(none yet — project just created)
