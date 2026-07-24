# caDNAgentic — Conventions, Style Guides & Ported Settings

Everything the project's *workflow* depends on that used to live only in a dev
machine's `~/.claude/` is now vendored here, adapted to be portable. A fresh
clone reproduces not just the pipeline but the **formatting, style, skills, and
hook behavior** — nothing machine-specific required.

## Portability contract (path resolution)

No shipped code hardcodes an absolute machine path. Everything derives at runtime,
each overridable by an env var for unusual layouts:

| Concern | Resolution | Override |
|---------|-----------|----------|
| Repo root (Python) | `caddna_harness/paths.py` → parent of the package | `$CADDNA_REPO` |
| Repo root (scripts) | `BASH_SOURCE`/`__file__` → repo root | `$CADDNA_REPO` |
| Python interpreter | active `sys.executable` / `python3` on PATH | `$CADDNA_PYTHON` |
| Claude CLI | `shutil.which("claude")` | `$CADDNA_CLAUDE` |
| Browser (report PDF) | `find_browser()` probes chrome/chromium/edge + macOS `.app` | `$CADDNA_CHROME` |
| Hook repo path | `$CLAUDE_PROJECT_DIR` (set by Claude Code) → `$(pwd)` | — |

Audit for regressions: `grep -rn "/home/dan" scripts/ caddna_harness/ setup.sh *.py .claude/`.
Only intentionally box-local items may match (see bottom).

## Ported skills (`.claude/skills/`)

These clone with the repo, so `/skill-name` works for any collaborator.

| Skill | Origin | What it governs |
|-------|--------|-----------------|
| `design-infographic` | project-native | The canonical per-trial report: 7 fixed columns (trial · prompt · token cost · scaffold bp · schematic · design · relaxed), HTML+CSS → headless-browser PDF. *This is the report style guide.* |
| `caddna-benchmark` | project-native | The versioned shape+prompt corpus and the design-strategy catalog (SoR vs mesh vs raster vs chimera). |
| `slack-respond` | adapted from global | The Slack writing-style guide (plain language, no internal codes, `*bold*`, <3000 chars) + staging format. |
| `visualize` | adapted from global | Objective-figure standard: theme, palette, ≥150 DPI / ≥1200 px, filename convention. |
| `graphic-proofreader` | adapted from global | Figure QA gate: aspect ratio < 4:1, ≤ 5000 px, not mostly blank, < 20 MB. |

## Report / figure formatting (the style guide, concretely)

- **Per-trial reports** — always via the `design-infographic` skill /
  `scripts/design_infographic.py`. Never hand-place text in matplotlib for these;
  CSS auto-layout renders collision-free. Column order is FIXED. `bp` = the single
  scaffold strand in nt (staple-hybridized dsDNA is NOT double-counted).
- **PDF rendering** — `find_browser()` finds a Chromium-family browser on Linux or
  macOS; set `$CADDNA_CHROME` to force one. If none is found the HTML is still
  written and the failure is explicit (never a silent empty PDF).
- **Objective figures** — one per completed objective (see workflow). Run the
  `graphic-proofreader` checks before considering any figure done or staging it.

## Ported settings / hooks (`.claude/settings.json`)

The project inherits global hooks but also defines its own, now made portable:

- **`model`** — pinned to `claude-opus-4-8` (see the in-file comment for the Fable history).
- **PostToolUse (Write|Edit, Bash)** — the lesson-#100 internucleotide validator:
  runs `validate_internucleotide.py` whenever a `chimera.{top,conf,oxdna}` is
  written or a chimera-generating Bash command runs. Paths now come from
  `$CLAUDE_PROJECT_DIR` and `python3` (was `/home/dan/...`), so the eval fires on
  any clone.
- **Stop (eval tripwire)** — verifies the global eval hooks are still wired. It is
  external Mission Control tooling, so it's now guarded: it runs if present
  (`$HOME/Documents/code/development/bin/project-eval-tripwire.sh`) and **no-ops
  gracefully** on a machine without Mission Control, instead of erroring. Per PI
  policy it is adapted, not removed.

## Task-driven workflow (adapted from the global rules)

- `tasks/planning.md` — current priorities; completed items move to Recently Completed.
- `tasks/lessons.md` — append-mostly; check before touching a subsystem.
- `tasks/objectives.yaml` — every completed task logs an objective with a `figures:` entry.
- **Visualize before complete** — no objective is done without at least one figure.
- **Slack** — messages prefixed `[SLACK MESSAGE — …]` are real; answer via `slack-respond`.

## Intentionally box-local (NOT ported, by design)

These depend on this dev host's private tooling and are flagged in-code rather than
silently assumed:

- `scripts/afk_watchdog.sh` — calls the external Mission Control `mc` binary.
- `scripts/emit_hemisphere_dnaxis.reference.py` — a frozen reference snapshot.
- `scratchpad_fidelity_tube.py` — a throwaway scratchpad.
- The Stop-hook tripwire target (external; guarded to no-op elsewhere).
