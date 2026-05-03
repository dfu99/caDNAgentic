#!/usr/bin/env bash
# Patch tacoxDNA's CanDo_oxDNA.py to skip None topology rows produced by
# pyDAEDALUS doubleXOs designs. Re-runnable.
set -euo pipefail

REPO=".repos/tacoxDNA"
test -d "$REPO" || { echo "Clone tacoxDNA first"; exit 1; }

# Skip topology rows where vals[1] or vals[2] are 'None' string placeholders.
PYFILE="$REPO/src/CanDo_oxDNA.py"
if grep -q "vals\[1\] == 'None'" "$PYFILE"; then
    echo "tacoxDNA already patched"
    exit 0
fi

python3 - <<'PY'
from pathlib import Path
p = Path('.repos/tacoxDNA/src/CanDo_oxDNA.py')
text = p.read_text()
old = "    bases = {}\n    three_primes = []\n    for topline in lines[top_start:top_end]:\n        vals = topline.strip().split(',')\n        base_id = int(vals[1])\n"
new = "    bases = {}\n    three_primes = []\n    for topline in lines[top_start:top_end]:\n        vals = topline.strip().split(',')\n        if vals[1] == 'None' or vals[2] == 'None':\n            continue\n        base_id = int(vals[1])\n"
assert old in text, 'patch site not found'
p.write_text(text.replace(old, new))
print('patched CanDo_oxDNA.py')
PY
