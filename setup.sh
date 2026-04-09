#!/usr/bin/env bash
set -euo pipefail

REPO_DIR=".repos"

# External dependencies — pinned repos for DNA origami design
# Format: "url commit_hash"
declare -A REPOS=(
  [cadnano2]="https://github.com/douglaslab/cadnano2.git 239ecc851407b64b44a8a4bdecdd5eb4848868f5"
  [oxDNA]="https://github.com/lorenzo-rovigatti/oxDNA.git 78818e7bc6853c42a9973a65772df3a9de2063c9"
  [tacoxDNA]="https://github.com/lorenzo-rovigatti/tacoxDNA.git 0723526c94fa77dd7f6d4d2a119a7b84cf18ca91"
  [autobreak]="https://github.com/douglaslab/pyOrigamiBreak.git 1924cc0da97d318c97f1818922031f1e66d3d2c4"
  [DAEDALUS]="https://github.com/lcbb/pyDAEDALUS.git 139f47bb27144a5121d8218a8fa4a61e9ae05832"
  [PERDIX]="https://github.com/lcbb/PERDIX.git 8c667cbc0b6ba3fc48b0384ef07de37eaafaca32"
  [dnaxis]="https://github.com/dfu99/dnaxis.git bb4503e74a45f4101345ea0aedf7d32dc751d68d"
  [TALOS]="https://github.com/lcbb/TALOS.git 816af443d1523263ce2e62a04535d55f55b538b0"
)

echo "=== caDNAgentic setup ==="
echo ""

# Pull repos at pinned commits
mkdir -p "$REPO_DIR"
for name in "${!REPOS[@]}"; do
  target="$REPO_DIR/$name"
  read -r url commit <<< "${REPOS[$name]}"
  if [ -d "$target" ]; then
    echo "[skip] $name already cloned"
  else
    echo "[clone] $name @ ${commit:0:7} ..."
    git clone --quiet "$url" "$target"
    git -C "$target" checkout --quiet "$commit"
  fi
done

echo ""

# Check for claude
if command -v claude &> /dev/null; then
  echo "[ok] Claude Code is installed"
else
  echo "[!!] Claude Code not found. Install it:"
  echo "     npm install -g @anthropic-ai/claude-code"
  echo ""
fi

echo ""
echo "Setup complete."
echo ""
echo "To get started:"
echo "  cd $(pwd) && claude"
echo ""
echo "Try a prompt like:"
echo '  "Design a 2x12 honeycomb rectangle with at least 200 bp per helix"'
