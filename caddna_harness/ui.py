"""Terminal styling — the "DNAgent" concept-art look in an actual terminal.

Dark, with a teal<->pink DNA-strand gradient wordmark, a gold version pill, a green prompt, and blue
command keywords; a double-helix header drawn in the two strand colours. Truecolor (24-bit) ANSI, and
it degrades to plain text when stdout is not a TTY or NO_COLOR / CADNAGENTIC_NO_COLOR is set — so piping
JSON stays clean. Palette lifted from the concept art (artifact 3b2ded77).
"""
import os
import re
import sys
import math

# ---- palette (RGB) --------------------------------------------------------------------------------
TEXT = (195, 204, 214)      # #c3ccd6
DIM = (95, 112, 128)        # #5f7080
DIMMER = (63, 77, 90)       # #3f4d5a
TEAL = (47, 224, 184)       # #2fe0b8  strand A / primary accent
PINK = (255, 123, 156)      # #ff7b9c  strand B / secondary accent
GOLD = (255, 207, 107)      # #ffcf6b  badge / highlight
GREEN = (127, 224, 129)     # #7fe081  prompt / ready
BLUE = (111, 178, 255)      # #6fb2ff  command keywords
RED = (255, 95, 87)         # #ff5f57
LINE = (28, 39, 51)         # #1c2733  borders

_ESC = re.compile(r"\033\[[0-9;]*m")
RESET = "\033[0m"
BOLD = "\033[1m"


def enabled():
    if os.environ.get("NO_COLOR") or os.environ.get("CADNAGENTIC_NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR") or os.environ.get("CLICOLOR_FORCE"):
        return True
    return sys.stdout.isatty() and os.environ.get("TERM") != "dumb"


def _fg(rgb):
    return "\033[38;2;%d;%d;%dm" % rgb


def paint(s, rgb, bold=False):
    if not enabled():
        return s
    return (BOLD if bold else "") + _fg(rgb) + s + RESET


def dim(s):
    return paint(s, DIM)


def vis_len(s):
    return len(_ESC.sub("", s))


def _lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def gradient(s, c1=TEAL, c2=PINK, bold=True):
    """Per-character colour gradient — the wordmark effect."""
    if not enabled():
        return s
    n = max(len(s) - 1, 1)
    return "".join((BOLD if bold else "") + _fg(_lerp(c1, c2, i / n)) + ch for i, ch in enumerate(s)) + RESET


def prompt(s, rgb=GREEN):
    """A readline-safe input() prompt: ANSI wrapped in \\001..\\002 so line-editing width stays right."""
    if not enabled():
        return s
    return "\001" + _fg(rgb) + "\002" + s + "\001" + RESET + "\002"


def rule(w=60):
    return dim("─" * w)


# ---- double-helix header ---------------------------------------------------------------------------
def helix(width=56, rows=5):
    if not enabled():
        return ""
    grid = [[" "] * width for _ in range(rows)]
    col = [[None] * width for _ in range(rows)]
    k = 2 * math.pi / 16.0
    for x in range(width):
        pa = x * k; pb = pa + math.pi
        ra = int(round((math.sin(pa) + 1) / 2 * (rows - 1)))
        rb = int(round((math.sin(pb) + 1) / 2 * (rows - 1)))
        if x % 3 == 0 and ra != rb:                      # base-pair rungs between the strands
            lo, hi = sorted((ra, rb))
            for r in range(lo + 1, hi):
                if grid[r][x] == " ":
                    grid[r][x] = "·"; col[r][x] = DIMMER
        fa = math.cos(pa) > 0                            # depth: front node bright, back node small/dim
        grid[ra][x] = "●" if fa else "•"; col[ra][x] = TEAL if fa else _lerp(TEAL, DIMMER, 0.55)
        fb = math.cos(pb) > 0
        grid[rb][x] = "●" if fb else "•"; col[rb][x] = PINK if fb else _lerp(PINK, DIMMER, 0.55)
    out = []
    for r in range(rows):
        s = "".join(paint(grid[r][x], col[r][x]) if col[r][x] else " " for x in range(width))
        out.append("  " + s)
    return "\n".join(out)


# big block wordmark — the 8 unique letters of CADNAGENTIC (C A D N G E T I), 5 rows tall
_WM_FONT = {
    "C": ["█████", "█    ", "█    ", "█    ", "█████"],
    "A": [" ███ ", "█   █", "█████", "█   █", "█   █"],
    "D": ["████ ", "█   █", "█   █", "█   █", "████ "],
    "N": ["█   █", "██  █", "█ █ █", "█  ██", "█   █"],
    "G": ["█████", "█    ", "█  ██", "█   █", "█████"],
    "E": ["█████", "█    ", "████ ", "█    ", "█████"],
    "T": ["█████", "  █  ", "  █  ", "  █  ", "  █  "],
    "I": ["█████", "  █  ", "  █  ", "  █  ", "█████"],
}


def wordmark(text="CADNAGENTIC"):
    """The large block wordmark, gradient-painted across columns when color is on (plain ASCII otherwise)."""
    glyphs = [_WM_FONT[c] for c in text.upper() if c in _WM_FONT]
    if not glyphs:
        return "  " + text
    rows = []
    for r in range(5):
        line = " ".join(g[r] for g in glyphs)
        if enabled():
            n = max(1, len(line) - 1)
            line = "".join(paint(ch, _lerp(TEAL, PINK, i / n), bold=True) if ch != " " else " "
                           for i, ch in enumerate(line))
        rows.append("  " + line)
    return "\n".join(rows)


def banner(version="v0.3.0", tagline="Agentic DNA-origami design — native engine, no strings attached."):
    parts = []
    h = helix()
    if h:
        parts.append(h + "\n")
    parts.append(wordmark())
    parts.append("")
    parts.append("  %s %s   %s" % (paint("✦", TEAL), gradient("cadnagentic", bold=True),
                                   paint("· " + version, GOLD)))
    parts.append("  " + dim(tagline))
    return "\n".join(parts)


# ---- left-border panel + status rows ---------------------------------------------------------------
def panel(lines, accent=LINE):
    bar = paint("│", accent)
    return "\n".join(bar + "  " + ln for ln in lines)


def kv(label, value, mark="▸", markc=PINK, labelw=10):
    return "%s %s %s" % (paint(mark, markc), paint(label.ljust(labelw), DIM), value)


def key(s):
    return paint(s, BLUE)


def verdict(v):
    v = (v or "").upper()
    if v == "OK":
        return paint("✓ OK", GREEN, bold=True)
    if v in ("WRONG", "NO_DESIGN", "ERR"):
        return paint("✗ " + v, RED, bold=True)
    return paint("· " + (v or "?"), GOLD)


def ready(s="✓ ready"):
    return paint(s, GREEN)


def design_line(r):
    """A one-line result card for a build (dict from the router/chat tool)."""
    if r.get("ok"):
        val = "%s  %s nt · scaffold %s   %s" % (
            paint(r.get("method", "?"), TEAL), paint(str(r.get("n_nt")), TEXT),
            r.get("scaffold_nt"), verdict(r.get("fidelity")))
        return kv("built", val, mark="▸", markc=GREEN)
    return kv("no build", paint((r.get("reason", "") or "")[:64], DIM), mark="▸", markc=RED)


def cadnagentic_says(text):
    return "\n" + paint("cadnagentic", TEAL, bold=True) + dim(" ›") + " " + text + "\n"
