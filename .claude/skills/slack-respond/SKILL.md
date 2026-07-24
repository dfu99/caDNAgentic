---
name: slack-respond
description: Prepare a clean Slack-friendly response with attachments. Local, portable copy of the global skill — carries this project's Slack writing style guide.
allowed-tools: Read, Write, Edit, Bash, Glob, Grep
---

# /slack-respond  (local copy)

> **Ported for portability.** This is a repo-local, adapted copy of the global
> `~/.claude/skills/slack-respond` so a fresh clone has the project's Slack
> conventions without depending on any one machine's `~/.claude/`. The only
> machine-specific element is the staging path `/tmp/mc-slack-out/<project>/`,
> which is the Mission Control delivery convention (`<project>` = `caDNAgentic`);
> the Stop hook reads that directory and posts to Slack. If Mission Control is
> not present, this skill's *style guide* still applies — just reply normally.

Prepare a clean Slack-friendly response with attachments.

## When to use

Triggered automatically by the Stop hook when a message originated from Slack
(prefixed `[SLACK MESSAGE — ...]`). You do NOT call it manually. If you are told
your response will go to Slack, follow the format below.

## Staging directory

```
/tmp/mc-slack-out/caDNAgentic/
├── response.md          # Your text response (Slack markdown)
├── attachments/         # Any files to upload (chart.png, results.csv, traj.mp4)
└── metadata.json        # Delivery instructions
```

## Rules

1. **Write `response.md`** — Slack markdown, not GitHub markdown:
   - `*bold*` not `**bold**`
   - `` `code` `` inline; ```` ```lang ```` fenced blocks
   - No `#` headers — use `*Bold Title*`
   - Under 3000 characters. If longer, summarize and attach the full version.
   - Start with a one-line quote of the message being answered (`> Re: ...`).

   **Writing style — REQUIRED for every Slack response** (PI feedback: managing
   many projects, project-internal jargon is too much cognitive load):
   - **No project-internal codes.** No "O94", "lesson #258", "audit §63", commit
     hashes, or ticket IDs — the reader will not have your codes loaded.
     Paraphrase ("the fix from yesterday", "the sibling experiment that broke").
   - **No section/lesson numbers.** Internal bookkeeping, not communication.
   - **Plain-language first.** State what the project IS, what TODAY's work did,
     what the RESULT means, what it UNBLOCKS, and the COST — in that order.
   - **Numbers with units, no raw ratios.** "accuracy 89%→98% under stress", not
     "in_valid +8.8pp at λ=1.0". Define any non-standard metric on first use.
   - **Lead with the decision, not the diagnostics.** What does the PI need to
     redirect you? First. Diagnostics below the fold.
   - **One altitude per message.** Executive summary first; details in an attachment.

   Test before staging: read `response.md` as if you had not been in this
   conversation. If a sentence needs project-specific context, rewrite it.

2. **Stage attachments** to `attachments/` with descriptive filenames
   (`portability-selfcheck.txt`, not `output.txt`): plots→PNG, data→CSV/JSON,
   docs→PDF, video→MP4.

3. **Write `metadata.json`**:
```json
{
  "project": "caDNAgentic",
  "response_file": "response.md",
  "attachments": [
    {"file": "attachments/chart.png", "title": "Result", "comment": "one-line caption"}
  ],
  "thread": false
}
```

## Process
1. Project name = `caDNAgentic` (from the working directory).
2. `mkdir -p /tmp/mc-slack-out/caDNAgentic/attachments`
3. Write `response.md`; copy files into `attachments/`; write `metadata.json`.
4. The Stop hook delivers and then cleans up the staging dir.

## Before staging any image
Run the `graphic-proofreader` checks (aspect ratio < 4:1, no dimension > 5000px,
not mostly blank, < 20 MB). Regenerate if a check fails. Verify every attachment
file actually exists before claiming it.

## Notes
- Staging is world-readable `/tmp` — no secrets.
- No attachments? Write `response.md` + `metadata.json` with an empty list.
