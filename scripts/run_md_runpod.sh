#!/usr/bin/env bash
# run_md_runpod.sh — the CADDNA_GPU=remote run target: offload oxDNA MD relaxation to a
# remote RunPod GPU. Thin launcher over caddna_harness.oxdna.relax_remote(), which pushes the
# design + the packaged CPU-min -> CUDA-relax protocol (caddna_harness/remote_relax.sh) to the
# pod, runs it on the pod's oxDNA (default /workspace/oxDNA/build/bin/oxDNA), and pulls
# relaxed.conf/.top back. One implementation; this is just the shell entrypoint the README
# and setup.sh (GPU mode "remote") advertise.
#
# The design dir must contain design.top + design.oxdna. Pod connection comes from env:
#   RUNPOD_HOST   pod IP/host           (required)
#   RUNPOD_PORT   ssh port              (required)
#   RUNPOD_KEY    ssh key               (default ~/.ssh/runpod_key)
#
# Usage: scripts/run_md_runpod.sh <design_dir> [relax_steps]
#   e.g. RUNPOD_HOST=1.2.3.4 RUNPOD_PORT=12345 scripts/run_md_runpod.sh out/sphere_30nm 1e6
set -euo pipefail
DIR="${1:?usage: run_md_runpod.sh <design_dir> [relax_steps]  (needs RUNPOD_HOST/RUNPOD_PORT env)}"
STEPS="${2:-1e6}"
PY="${CADDNA_PYTHON:-python3}"
exec "$PY" - "$DIR" "$STEPS" <<'PY'
import json, sys
from caddna_harness import oxdna
r = oxdna.relax_remote(sys.argv[1], steps=sys.argv[2])
print(json.dumps(r, indent=2, default=str))
sys.exit(0 if r.get("ok") else 1)
PY
