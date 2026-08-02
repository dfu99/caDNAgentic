#!/usr/bin/env bash
# Build a SELF-CONTAINED `cadnagentic` executable — bundles Python + numpy/scipy/matplotlib + the
# package (corpus + fonts included) into ONE file. It then runs with NO Python install and NO
# environment to create or activate — like the `claude` native binary. Output: dist/cadnagentic.
#
# Per-platform: run this once on each OS/arch you want to ship (a macOS-arm64 build runs on macOS-arm64
# only, etc.). Requires python3 with venv on the BUILD machine only — not on the user's machine.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/.." && pwd)"
BUILD="${BUILD_DIR:-$REPO/build_standalone}"
rm -rf "$BUILD" "$REPO/dist"; mkdir -p "$BUILD"

echo "[build] isolated build venv"
python3 -m venv "$BUILD/venv"
"$BUILD/venv/bin/python" -m pip install --quiet --upgrade pip
"$BUILD/venv/bin/python" -m pip install --quiet "$REPO" pyinstaller

echo "[build] pyinstaller onefile"
# --collect-submodules caddna_harness is LOAD-BEARING: the package imports its heavy submodules lazily
# (PEP 562 __getattr__), so static analysis misses router/methods/benchmark/glyph2d/fidelity_target/…
# --collect-data pulls the packaged corpus.json/pricing.json and matplotlib's DejaVu font (glyph engine).
# --collect-all prompt_toolkit is LOAD-BEARING too: tui.py imports it LAZILY (so static analysis misses
# it) and prompt_toolkit loads submodules/data dynamically — without this the frozen binary silently
# drops the chat's framed input box + slash-command autocomplete and falls back to plain input().
"$BUILD/venv/bin/pyinstaller" --onefile --name cadnagentic \
  --collect-submodules caddna_harness \
  --collect-data caddna_harness \
  --collect-data matplotlib \
  --collect-all prompt_toolkit \
  --noconfirm --distpath "$REPO/dist" --workpath "$BUILD/work" --specpath "$BUILD" \
  "$HERE/cadnagentic_entry.py"

echo "[build] done -> $REPO/dist/cadnagentic"
"$REPO/dist/cadnagentic" --help >/dev/null && echo "[build] smoke test OK (cadnagentic --help)"
echo "Install it (macOS-safe: rm-first + re-sign):  bash packaging/install.sh   (then run: cadnagentic)"
