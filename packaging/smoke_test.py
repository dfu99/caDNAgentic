#!/usr/bin/env python3
"""Smoke-test a built cadnagentic binary BEFORE it's blessed as a release — the guard that stops a
frozen build from silently shipping a bug or a missing feature (the prompt_toolkit lesson). It drives
the actual artifact, not the source:

  1. `--version`        — the build is stamped and runnable
  2. `gen "an octahedron"` (native, no LLM, $0) — a design builds AND the fidelity gate fires
  3. `chat` in a pty    — the rich input box renders (prompt_toolkit is actually bundled)

Exits non-zero on any failure, so `make release` refuses to install a broken build.
Usage:  python packaging/smoke_test.py [dist/cadnagentic]
"""
import os
import sys
import json
import time
import select
import tempfile
import subprocess

BIN = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "dist/cadnagentic")
fails = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + detail) if detail else ""))
    if not ok:
        fails.append(name)


print("smoke-testing %s" % BIN)
if not os.path.exists(BIN):
    print("  FAIL binary not found — build it first: bash packaging/build_standalone.sh")
    sys.exit(1)

# 1. --version
try:
    r = subprocess.run([BIN, "--version"], capture_output=True, text=True, timeout=90)
    check("--version", r.returncode == 0 and "cadnagentic" in r.stdout, r.stdout.strip())
except Exception as e:
    check("--version", False, "%s: %s" % (type(e).__name__, e))

# 2. native design + fidelity gate (deterministic, no LLM, no network)
try:
    env = dict(os.environ, CADDNA_REPO=tempfile.mkdtemp(), MPLBACKEND="Agg")
    r = subprocess.run([BIN, "gen", "an octahedron", "--out", tempfile.mkdtemp()],
                       capture_output=True, text=True, timeout=240, env=env)
    out = r.stdout
    obj = json.loads(out[out.index("{"):out.rindex("}") + 1]) if "{" in out else {}
    verdict = (obj.get("fidelity") or {}).get("verdict")
    check("native gen + fidelity gate", bool(obj.get("ok")) and verdict is not None,
          "nt=%s verdict=%s" % (obj.get("n_nt"), verdict))
except Exception as e:
    check("native gen + fidelity gate", False, "%s: %s" % (type(e).__name__, e))

# 3. rich chat input box renders in a real terminal (prompt_toolkit bundled, not falling back)
try:
    import pty
    buf = bytearray()
    pid, fd = pty.fork()
    if pid == 0:
        os.environ["TERM"] = "xterm-256color"
        os.environ["CADDNA_REPO"] = tempfile.mkdtemp()
        os.execv(BIN, [BIN, "chat"])
    else:
        end = time.time() + 5
        while time.time() < end:
            rr, _, _ = select.select([fd], [], [], 0.2)
            if rr:
                try:
                    d = os.read(fd, 65536)
                except OSError:
                    break
                if not d:
                    break
                buf.extend(d)
                if "❯".encode() in buf:
                    break
        try:
            os.write(fd, b"/exit\r"); time.sleep(0.4)
        except OSError:
            pass
        try:
            os.close(fd)
        except OSError:
            pass
    t = buf.decode("utf-8", "replace")
    # accepts the full-screen frame (❯ prompt + "cadnagentic" title) or the inline box (╰❯)
    rendered = ("❯" in t or "╰❯" in t or "cadnagentic" in t) and "Traceback (most recent call last)" not in t
    check("chat input renders (full-screen/inline)", rendered)
except Exception as e:
    check("chat rich input box renders", False, "%s: %s" % (type(e).__name__, e))

print()
if fails:
    print("SMOKE FAILED (%d): %s — NOT safe to release" % (len(fails), ", ".join(fails)))
    sys.exit(1)
print("SMOKE OK — the built binary is verified, safe to install/release")
sys.exit(0)
