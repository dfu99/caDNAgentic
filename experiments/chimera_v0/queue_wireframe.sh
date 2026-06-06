#!/usr/bin/env bash
# queue_wireframe.sh — reproduce a pre-routed pyDAEDALUS wireframe structure through our pipeline.
#
# PI 2026-06-06: reproduce structures inspired by PERDIX/TALOS/DAEDALUS/vHelix; output = trajectory
# video; archive {video, input oxDNA, sequences}; prune raw traj. This stages a committed pyDAEDALUS
# round-trip (DX-wireframe polyhedron) → oxDNA MD on the pod → ChimeraX trajectory video →
# archive_structure (prunes the >100MB traj). Serializes on the GPU flock, so it coexists with the
# SoR daemon.
#
# Usage: queue_wireframe.sh <ply_prefix> <label> [steps] [inspiration]
#   e.g. queue_wireframe.sh 01_tetrahedron wireframe_tetrahedron_daedalus 3e6
set -uo pipefail
EXP="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$EXP/../.." && pwd)"
PREFIX="$1"; LABEL="$2"; STEPS="${3:-3e6}"
INSP="${4:-DAEDALUS/PERDIX/TALOS DX-wireframe polyhedron (pyDAEDALUS route)}"
SRC="$EXP/iterations/$LABEL"
PR="$EXP/iterations/pydaedalus_first_runs"
FIG="$REPO/figures"

mkdir -p "$SRC"
cp "$(ls "$PR/${PREFIX}"_*.cndo.top | head -1)" "$SRC/chimera.top"
cp "$(ls "$PR/${PREFIX}"_*.cndo.oxdna | head -1)" "$SRC/chimera.oxdna"
SEQ="$(ls "$PR"/staples_"${PREFIX}"_*.csv 2>/dev/null | head -1 || true)"
[ -n "${SEQ:-}" ] && cp "$SEQ" "$SRC/sequences.csv"

source ~/miniconda3/etc/profile.d/conda.sh 2>/dev/null || true
conda activate cn24-agentic 2>/dev/null || true

echo "=== [$(date +%H:%M:%S)] MD relax: $LABEL ($PREFIX) ==="
bash "$EXP/run_md_runpod.sh" "$SRC" "$STEPS" || { echo "MD_FAIL $LABEL"; exit 1; }

echo "=== [$(date +%H:%M:%S)] stability verdict + shape fidelity (BEFORE pruning the traj) ==="
python "$EXP/analyze_disassociation.py" --dir "$SRC/md_pi" --json "$SRC/md_pi/disassoc.json" 2>&1 | tail -2 || true
python "$EXP/shape_fidelity.py" --root "$EXP/iterations" --glob "$LABEL" \
  --json /tmp/wf_fidelity.json --plot /tmp/wf_fidelity.png 2>&1 | tail -1 || true

echo "=== [$(date +%H:%M:%S)] render trajectory video ==="
python "$EXP/render_traj_chimerax.py" --top "$SRC/md_pi/init.top" \
  --traj "$SRC/md_pi/traj_relax.dat" --out "$FIG/$LABEL" --max-frames 30 \
  || python "$EXP/render_md_trajectory.py" --dir "$SRC/md_pi" --out "$FIG/$LABEL" --title "$LABEL" || true

echo "=== [$(date +%H:%M:%S)] archive + prune raw trajectory ==="
python "$EXP/archive_structure.py" --name "$LABEL" --src "$SRC" \
  --video "$FIG/$LABEL.mp4" ${SEQ:+--seq "$SRC/sequences.csv"} --inspiration "$INSP"

echo "DONE $LABEL -> archive/$LABEL/ (video: figures/$LABEL.mp4)"
