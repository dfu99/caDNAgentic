#!/usr/bin/env bash
# Run pyDAEDALUS on a PLY mesh and convert .cndo -> .oxdna + .top via tacoxDNA.
# Working recipe as of 2026-05-02. Requires: pyd27 conda env (python=2.7,
# networkx=1.11, numpy<1.17, decorator<5).
set -euo pipefail

PLY="${1:?Usage: $0 <ply_file> [out_dir] [min_edge_len]}"
OUT="${2:-/tmp/pyd_run}"
MIN_EDGE="${3:-44}"  # 44 = 4 helical turns Aform (4*11 nt)

REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
mkdir -p "$OUT"

QT_QPA_PLATFORM=offscreen MPLBACKEND=Agg conda run -n pyd27 python -c "
import matplotlib; matplotlib.use('Agg')
import sys
sys.path.insert(0, '$REPO_ROOT/.repos/pyDAEDALUS')
sys.path.insert(0, '$REPO_ROOT/.repos/pyDAEDALUS/pyDAEDALUS')
from Automated_Design.ply_to_input import ply_to_input
from Automated_Design.DX_cage_design import DX_cage_design
result = ply_to_input('$PLY', '$OUT', $MIN_EDGE, True)
coords, edges, faces, edge_lengths, file_name, staple_name, singleXOs = result
out = DX_cage_design(coords, edges, faces, edge_lengths, file_name, staple_name, singleXOs, [], [], True, '$OUT', 1, print_to_console=False)
print('pyDAEDALUS:', out)
"

CNDO=$(ls -t "$OUT"/*.cndo | head -1)
echo "Converting $CNDO -> .oxdna + .top via tacoxDNA..."
python "$REPO_ROOT/.repos/tacoxDNA/src/CanDo_oxDNA.py" "$CNDO"

echo
echo "Outputs in $OUT:"
ls -la "$OUT"/*.oxdna "$OUT"/*.top "$OUT"/staples_*.csv 2>/dev/null
