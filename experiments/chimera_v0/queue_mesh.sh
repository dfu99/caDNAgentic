#!/usr/bin/env bash
# queue_mesh.sh — reproduce a wireframe mesh structure end-to-end (PI 2026-06-06).
#
# PLY -> emit_mesh_pydaedalus (pyDAEDALUS+tacoxDNA) -> oxDNA MD on pod -> verdict+fidelity ->
# ChimeraX trajectory video -> archive_structure (archives video+input+sequences, PRUNES raw traj).
# This is the wireframe family (DAEDALUS/PERDIX/TALOS/vHelix) routed through our pipeline.
#
# Usage: queue_mesh.sh <ply> <label> [turns=4] [steps=3e6] [inspiration]
set -uo pipefail
EXP="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; REPO="$(cd "$EXP/../.." && pwd)"
PLY="$1"; LABEL="$2"; TURNS="${3:-4}"; STEPS="${4:-3e6}"
INSP="${5:-DAEDALUS/PERDIX/TALOS DX-wireframe (pyDAEDALUS route)}"
SRC="$EXP/iterations/$LABEL"; FIG="$REPO/figures"
source ~/miniconda3/etc/profile.d/conda.sh 2>/dev/null || true
conda activate cn24-agentic 2>/dev/null || true

echo "=== [$(date +%H:%M:%S)] emit $LABEL from $(basename "$PLY") (turns=$TURNS) ==="
python "$EXP/emit_mesh_pydaedalus.py" --ply "$PLY" --out "$SRC" --turns "$TURNS" || { echo "EMIT_FAIL $LABEL"; exit 1; }

echo "=== [$(date +%H:%M:%S)] MD relax ==="
bash "$EXP/run_md_runpod.sh" "$SRC" "$STEPS" || { echo "MD_FAIL $LABEL"; exit 1; }

echo "=== [$(date +%H:%M:%S)] verdict + fidelity (BEFORE pruning) ==="
python "$EXP/analyze_disassociation.py" --dir "$SRC/md_pi" --json "$SRC/md_pi/disassoc.json" 2>&1 | grep -E "VERDICT|nt," || true
python "$EXP/shape_fidelity.py" --root "$EXP/iterations" --glob "$LABEL" \
  --json /tmp/mesh_fid.json --plot /tmp/mesh_fid.png 2>&1 | tail -1 || true

echo "=== [$(date +%H:%M:%S)] render trajectory video ==="
python "$EXP/render_traj_chimerax.py" --top "$SRC/md_pi/init.top" --traj "$SRC/md_pi/traj_relax.dat" \
  --out "$FIG/$LABEL" --max-frames 30 \
  || python "$EXP/render_md_trajectory.py" --dir "$SRC/md_pi" --out "$FIG/$LABEL" --title "$LABEL" || true

echo "=== [$(date +%H:%M:%S)] archive + prune ==="
python "$EXP/archive_structure.py" --name "$LABEL" --src "$SRC" --video "$FIG/$LABEL.mp4" --inspiration "$INSP"
echo "DONE $LABEL -> archive/$LABEL/"
