#!/usr/bin/env bash
# Port pyDAEDALUS (Python 2.7 + networkx 1.11) to run in the py3 cn24-agentic env.
# Idempotent + re-runnable. Applies the FULL port as a committed unified diff so a fresh clone
# (setup.sh) reproduces a working py3 pyDAEDALUS on any OS (incl. Apple Silicon, where py2.7 is
# unavailable). Verified: octahedron.ply -> chimera.oxdna 2232 nt.
#
# The port (captured in patches/pydaedalus_py3_full.patch): np.float/int/bool -> builtins;
# map() -> list(map()); networkx 1.x -> 3.x (prim_mst -> minimum_spanning_tree(algorithm='prim');
# G.edge[u][v] -> G[u][v]; .nodes()/.edges()/.neighbors() views -> list(); remove_edges_from live
# view -> list(); add_edge(..., attr_dict=props) -> add_edge(..., **props)); py2 int-division //.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$HERE/../../.." && pwd)"
PYD="$REPO_ROOT/.repos/pyDAEDALUS"
PATCH="$HERE/pydaedalus_py3_full.patch"
PY="${CADDNA_PYTHON:-python3}"

test -d "$PYD" || { echo "[!!] clone pyDAEDALUS first (setup.sh): $PYD missing"; exit 1; }
test -f "$PATCH" || { echo "[!!] missing $PATCH"; exit 1; }

echo "[1/2] py3 deps (networkx, mpmath) into the harness env"
"$PY" -m pip install -q networkx mpmath 2>&1 | tail -1 || true

echo "[2/2] apply the py3 port patch (idempotent)"
if git -C "$PYD" apply --reverse --check "$PATCH" 2>/dev/null; then
  echo "  [skip] py3 port already applied"
elif git -C "$PYD" apply --check "$PATCH" 2>/dev/null; then
  git -C "$PYD" apply "$PATCH" && echo "  [ok] py3 port applied"
else
  echo "  [!!] patch neither applies nor is present — pyDAEDALUS source may have drifted from the pinned commit"
  exit 1
fi
echo "pyDAEDALUS py3 port done. (emit_mesh_pydaedalus.py runs it under \$CADDNA_PYD_PYTHON or sys.executable.)"
