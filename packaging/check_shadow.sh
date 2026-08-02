#!/usr/bin/env bash
# Warn if `cadnagentic` on PATH resolves to the FROZEN binary instead of the editable install — dev
# edits would silently hit the stale snapshot (the exact trap that made "my changes didn't land").
set -u
PYBIN="${1:-python3}"          # the interpreter `make dev` installed the editable package into
resolved="$(command -v cadnagentic 2>/dev/null || true)"
py_bin="$("$PYBIN" -c 'import os,sys; print(os.path.dirname(sys.executable))' 2>/dev/null || true)"
editable="$py_bin/cadnagentic"
if [ -n "$resolved" ] && [ -n "$py_bin" ] && [ "$resolved" != "$editable" ]; then
  echo ""
  echo "  ⚠  PATH shadowing: 'cadnagentic' -> $resolved"
  echo "     That is a FROZEN binary; your editable edits will NOT show there."
  echo "     For live-code dev, run:   $editable chat"
  echo "     or shelve the binary:     mv \"$resolved\" \"$resolved.release\""
  echo ""
else
  echo "  dev 'cadnagentic' -> ${editable:-<none>} (live code)"
fi
