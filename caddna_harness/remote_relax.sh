#!/usr/bin/env bash
# remote_relax.sh — oxDNA CPU-min -> CUDA-MD relax protocol, runs ON a RunPod GPU pod.
#
# Self-contained package data for caddna_harness.oxdna.relax_remote(): the local launcher
# pushes this to the pod and runs it, so the harness's remote-GPU relax has no dependency on
# the (deleted) experiments/chimera_v0/ scripts. Mirrors the PI validation protocol:
#   (1) CPU energy-min to remove overlaps; (2) CUDA MD relax on DNA2.
# The structure is re-centered in an enlarged cubic box so disassociating strands drift away
# instead of wrapping through the periodic image. oxDNA runs on the pod (default the CUDA build
# at /workspace/oxDNA/build/bin/oxDNA); override with $OXDNA.
#
# Usage: remote_relax.sh <dir> [relax_steps] [box] [min_steps]   (dir holds chimera.top/.oxdna)
set -euo pipefail
DIR="${1:?usage: remote_relax.sh <dir> [relax_steps] [box] [min_steps]}"
RELAX_STEPS="${2:-1e7}"
BOX="${3:-80}"
MIN_STEPS="${4:-1e4}"
OXDNA="${OXDNA:-/workspace/oxDNA/build/bin/oxDNA}"
DIR="$(cd "$DIR" && pwd)"
TOP="$DIR/chimera.top"
CONF="$DIR/chimera.oxdna"; [ -f "$CONF" ] || CONF="$DIR/chimera.conf"
[ -f "$TOP" ] && [ -f "$CONF" ] || { echo "ERROR: missing chimera.top/oxdna in $DIR"; exit 2; }
MD="$DIR/md_pi"; mkdir -p "$MD"; cp "$TOP" "$MD/init.top"
python3 - "$CONF" "$MD/init.conf" "$BOX" <<'PY'
import sys, numpy as np
src, dst, box = sys.argv[1], sys.argv[2], float(sys.argv[3])
lines = open(src).read().splitlines()
pos = [[float(x) for x in ln.split()[:3]] for ln in lines[3:] if len(ln.split()) >= 3]
com = np.array(pos).mean(axis=0); shift = np.array([box/2]*3) - com
out = ["t = 0", f"b = {box} {box} {box}", "E = 0 0 0"]
for ln in lines[3:]:
    p = ln.split()
    if len(p) < 15: out.append(ln); continue
    xyz = [f"{float(p[i])+shift[i]:.6f}" for i in range(3)]
    out.append(" ".join(xyz + p[3:]))
open(dst, "w").write("\n".join(out) + "\n")
print(f"recentered {len(pos)} nt into box {box} (shift {shift.round(2)})")
PY
cat > "$MD/input_min" <<EOF
backend = CPU
steps = ${MIN_STEPS}
sim_type = min
dt = 0.005
verlet_skin = 0.15
T = 300K
interaction_type = DNA2
max_backbone_force = 5.
salt_concentration = 1.0
topology = init.top
conf_file = init.conf
lastconf_file = min_last.conf
trajectory_file = traj_min.dat
print_conf_interval = ${MIN_STEPS}
energy_file = energy_min.dat
print_energy_every = 100
no_stdout_energy = false
time_scale = linear
restart_step_counter = 1
refresh_vel = 1
max_io = 100.
EOF
PCI=$(python3 -c "print(int(float('${RELAX_STEPS}')/200))")
cat > "$MD/input_relax" <<EOF
backend = CUDA
backend_precision = mixed
interaction_type = DNA2
sim_type = MD
CUDA_list = verlet
CUDA_sort_every = 0
use_edge = 1
edge_n_forces = 1
seed = 19382
salt_concentration = 0.5
verlet_skin = 0.05
max_backbone_force = 5
max_backbone_force_far = 1
T = 300K
dt = 0.001
thermostat = john
diff_coeff = 0.5
newtonian_steps = 103
max_density_multiplier = 10
cells_auto_optimisation = true
steps = ${RELAX_STEPS}
refresh_vel = 1
print_conf_interval = ${PCI}
conf_file = min_last.conf
topology = init.top
lastconf_file = relax_last.conf
trajectory_file = traj_relax.dat
energy_file = energy_relax.dat
restart_step_counter = 1
print_energy_every = ${PCI}
time_scale = linear
max_io = 100.
EOF
cd "$MD"
echo "=== [$(date +%H:%M:%S)] Stage 1: CPU min (${MIN_STEPS}) ==="
"$OXDNA" input_min > min.log 2>&1 || { echo MIN_FAIL; tail -20 min.log; exit 1; }
echo "min done -> min_last.conf"
echo "=== [$(date +%H:%M:%S)] Stage 2: CUDA MD relax (${RELAX_STEPS}, DNA2) ==="
"$OXDNA" input_relax > relax.log 2>&1 || { echo RELAX_FAIL; tail -30 relax.log; exit 1; }
echo "=== [$(date +%H:%M:%S)] DONE -> relax_last.conf, traj_relax.dat ==="
