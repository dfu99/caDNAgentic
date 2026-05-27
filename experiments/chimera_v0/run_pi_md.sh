#!/usr/bin/env bash
# run_pi_md.sh — Run the PI's oxDNA validation protocol on a chimera.
#
# PI feedback (2026-05-25, Slack): "oxdna min is not enough... you have to run
# all the way through MD on CUDA on the DNA2 model. Structures that don't work
# will have many strands that disassociate. Just take last_conf.dat after
# input_relax and see how it looks."
#
# Protocol (adapted from inbox/oxdna/{input_min,input_relax}):
#   1. CPU energy-minimization (sim_type=min) to remove overlaps  -> min_last.conf
#   2. CUDA MD relaxation     (sim_type=MD,  DNA2)                 -> relax_last.conf + traj_relax.dat
# The structure is re-centered in an enlarged cubic box so that any strand that
# disassociates can drift away without periodic-image self-interaction (which
# would mask a failure).
#
# Usage: run_pi_md.sh <chimera_dir> [relax_steps] [box_units] [min_steps] [backend]
#   chimera_dir : dir containing chimera.{oxdna,top}
#   relax_steps : MD steps (default 1e7, the PI's input_relax value)
#   box_units   : cubic box edge in oxDNA units (default 80 ~= 68 nm)
#   min_steps   : CPU min steps (default 1e4, the PI's input_min value)
#   backend     : cuda | cpu (default cuda; CPU is the fallback when the GPU
#                 driver/runtime is unavailable -- same DNA2 physics, slower)
set -euo pipefail

DIR="${1:?usage: run_pi_md.sh <chimera_dir> [relax_steps] [box] [min_steps] [backend]}"
RELAX_STEPS="${2:-1e7}"
BOX="${3:-80}"
MIN_STEPS="${4:-1e4}"
BACKEND="${5:-cuda}"

OXDNA="/home/dan/Documents/code/caDNAgentic/.repos/oxDNA/build/bin/oxDNA"
DIR="$(cd "$DIR" && pwd)"
TOP="$DIR/chimera.top"
CONF="$DIR/chimera.oxdna"
[ -f "$CONF" ] || CONF="$DIR/chimera.conf"
[ -f "$TOP" ] && [ -f "$CONF" ] || { echo "ERROR: missing chimera.top/oxdna in $DIR"; exit 2; }

MD="$DIR/md_pi"
mkdir -p "$MD"
cp "$TOP" "$MD/init.top"

# --- Prepare init.conf: re-center structure in an enlarged box -------------
python3 - "$CONF" "$MD/init.conf" "$BOX" <<'PY'
import sys
src, dst, box = sys.argv[1], sys.argv[2], float(sys.argv[3])
lines = open(src).read().splitlines()
import numpy as np
pos = []
for ln in lines[3:]:
    p = ln.split()
    if len(p) >= 3:
        pos.append([float(x) for x in p[:3]])
pos = np.array(pos)
com = pos.mean(axis=0)
shift = np.array([box/2, box/2, box/2]) - com
out = ["t = 0", f"b = {box} {box} {box}", "E = 0 0 0"]
for ln in lines[3:]:
    p = ln.split()
    if len(p) < 15:
        out.append(ln); continue
    x, y, z = (float(p[0])+shift[0], float(p[1])+shift[1], float(p[2])+shift[2])
    out.append(" ".join([f"{x:.6f}", f"{y:.6f}", f"{z:.6f}"] + p[3:]))
open(dst, "w").write("\n".join(out) + "\n")
print(f"prepared init.conf: {len(pos)} nt, box {box}, recentered (shift {shift.round(2)})")
PY

# --- Stage 1: CPU energy minimization -------------------------------------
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
EOF

# --- Stage 2: MD relaxation (DNA2) ----------------------------------------
# print ~200 trajectory frames for a smooth video
PCI=$(python3 -c "print(int(float('${RELAX_STEPS}')/200))")
if [ "$BACKEND" = "cpu" ]; then
cat > "$MD/input_relax" <<EOF
backend = CPU
interaction_type = DNA2
sim_type = MD
T = 300K
salt_concentration = 0.5
max_backbone_force = 5
max_backbone_force_far = 1
dt = 0.003
verlet_skin = 0.5
thermostat = john
diff_coeff = 0.5
newtonian_steps = 103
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
EOF
else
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
EOF
fi

cd "$MD"
echo "=== [$(date +%H:%M:%S)] Stage 1: CPU min (${MIN_STEPS} steps) ==="
"$OXDNA" input_min > min.log 2>&1 || { echo "MIN FAILED"; tail -20 min.log; exit 1; }
echo "min done -> min_last.conf"
echo "=== [$(date +%H:%M:%S)] Stage 2: CUDA MD relax (${RELAX_STEPS} steps, DNA2) ==="
"$OXDNA" input_relax > relax.log 2>&1 || { echo "RELAX FAILED"; tail -30 relax.log; exit 1; }
echo "=== [$(date +%H:%M:%S)] relax done -> relax_last.conf, traj_relax.dat ==="
