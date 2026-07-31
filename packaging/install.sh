#!/usr/bin/env bash
# Install the built dist/cadnagentic onto your PATH — the macOS-safe way.
# Overwriting a signed binary IN PLACE invalidates its cached code signature and macOS kills it
# ("Killed: 9" / exit 137). So: remove first (fresh inode), copy, then re-sign ad-hoc + de-quarantine.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; REPO="$(cd "$HERE/.." && pwd)"
SRC="$REPO/dist/cadnagentic"
DEST="${1:-$HOME/.local/bin}/cadnagentic"
[ -f "$SRC" ] || { echo "no dist/cadnagentic — build it first:  bash packaging/build_standalone.sh"; exit 1; }
mkdir -p "$(dirname "$DEST")"
rm -f "$DEST"                                   # fresh inode — avoids the macOS signature-cache SIGKILL
cp "$SRC" "$DEST"
command -v codesign >/dev/null 2>&1 && codesign --force -s - "$DEST" 2>/dev/null || true
xattr -c "$DEST" 2>/dev/null || true            # clear any quarantine flag
chmod +x "$DEST"
echo "installed -> $DEST"
case ":$PATH:" in *":$(dirname "$DEST"):"*) echo "run:  cadnagentic";;
  *) echo "add to PATH:  export PATH=\"$(dirname "$DEST"):\$PATH\"";; esac
