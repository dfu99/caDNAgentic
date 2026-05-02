#!/usr/bin/env bash
# Patch pyDAEDALUS (Python 2.7 + numpy<1.20 + networkx==1.11) for Python 3 + modern numpy.
# Run from caDNAgentic repo root. Re-runnable.
set -euo pipefail

REPO=".repos/pyDAEDALUS"
test -d "$REPO" || { echo "Clone pyDAEDALUS first: git clone --depth 1 https://github.com/lcbb/pyDAEDALUS.git $REPO"; exit 1; }

# 1. np.float / np.int / np.bool deprecated in numpy >=1.20
find "$REPO" -name "*.py" -not -path "*xx_*" -not -path "*ABform*" -print0 \
  | xargs -0 sed -i 's/np\.float\b/float/g; s/np\.int\b/int/g; s/np\.bool\b/bool/g'

# 2. Python 2 map() returns iterator in Python 3 -- coerce to list at known sites
sed -i 's/coords_on_this_line = map(float, line_as_list)/coords_on_this_line = list(map(float, line_as_list))/' \
  "$REPO/pyDAEDALUS/Automated_Design/ply_to_input.py"
sed -i 's/line_as_list_of_ints = map(int, line\.strip()\.split())/line_as_list_of_ints = list(map(int, line.strip().split()))/' \
  "$REPO/pyDAEDALUS/Automated_Design/ply_to_input.py"

# 3. networkx 1.x → 2.x API: prim_mst / kruskal_mst moved to nx.minimum_spanning_tree(g, algorithm=...)
# This is a multi-site change still TODO -- ply_to_input passes Stage 1; DX_cage_design fails here.

echo "pyDAEDALUS Python 3 patches applied: np.float, list(map(...)). networkx still TODO."
