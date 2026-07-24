---
name: graphic-proofreader
description: Validate any generated image (aspect ratio, size, blank space) before it is considered done. Local, portable copy of the global skill.
allowed-tools: Read, Bash
---

# Graphic Proofreader  (local copy)

> **Ported for portability.** Repo-local, adapted copy of the global
> `~/.claude/skills/graphic-proofreader` so a clone enforces the same figure QA
> without depending on any machine's `~/.claude/`. Fully portable (Pillow only).

After generating any visualization (PNG/JPG/SVG), validate it before considering
the task done — especially before staging it for Slack or attaching it to an
objective.

## Checks
```python
from PIL import Image
import os

path = "figures/your_image.png"
img = Image.open(path); w, h = img.size
file_size = os.path.getsize(path)

# 1. Aspect ratio — flag if longer:shorter > 4:1
ratio = max(w, h) / max(min(w, h), 1)
if ratio > 4: print(f"BAD ASPECT RATIO: {w}x{h} ({ratio:.1f}:1)")

# 2. Dimensions — flag if any side > 5000px
if w > 5000 or h > 5000: print(f"OVERSIZED: {w}x{h}")

# 3. Blank space — flag if >70% of sampled rows match the top-left bg
px = img.convert("RGB").load(); bg = px[0, 0]
step_y = max(h // 100, 1); step_x = max(w // 20, 1)
blank = sum(1 for y in range(0, h, step_y)
            if all(px[x, y] == bg for x in range(0, w, step_x)))
blank_pct = blank / max(h // step_y, 1) * 100
if blank_pct > 70: print(f"MOSTLY BLANK: {blank_pct:.0f}%")

# 4. File size — PNG > 20MB is suspicious
if file_size > 20_000_000: print(f"HUGE FILE: {file_size/1e6:.1f}MB")
```

## When a check fails
1. **Bad aspect / oversized** — regenerate with a sane `figsize` (e.g. `(12,8)` or `(16,9)`).
2. **Mostly blank** — layout is broken (text overflow, misaligned subplots, excess
   padding). Use `plt.tight_layout()` / `bbox_inches="tight"`.
3. **Huge file** — drop DPI to 150, or JPG for photos.

## When to run
- After every `savefig()` / image write.
- Before staging any image for Slack.
- Before marking an objective's figure complete.

> A project-level PreToolUse eval (`figure_geometry`) also enforces these on
> `figures/*.png` writes. This skill is the manual counterpart.
