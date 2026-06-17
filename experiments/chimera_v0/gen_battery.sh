#!/usr/bin/env bash
# Generate a DIVERSE battery of bundle shapes from one straight DNAxiS tube —
# the point is breadth: same proven crossover routing, many space-curve geometries.
# All single-scaffold (5,586 nt). Cheap: pure post-hoc bend, no re-routing.
set -u
cd "$(dirname "$0")"
TOP=/tmp/straight_tube/hemisphere.top
CONF=/tmp/straight_tube/hemisphere.oxdna
[ -f "$TOP" ] || { echo "need straight tube at $TOP"; exit 1; }

gen() {  # short-name mode args...
  local d="iterations/battery_$1"; local mode="$2"; shift 2
  mkdir -p "$d"
  python bend_oxdna.py --top "$TOP" --conf "$CONF" --mode "$mode" "$@" \
    --out-top "$d/chimera.top" --out-conf "$d/chimera.oxdna" && cp "$d/chimera.oxdna" "$d/chimera.conf"
}

# --- incremental arc sweep (find the bend/shedding limit) ---
gen arc30   arc --bend-deg 30
gen arc90   arc --bend-deg 90
gen arc120  arc --bend-deg 120
gen arc150  arc --bend-deg 150
# --- S-curves (curvature flips) ---
gen scurve90  scurve --bend-deg 90
gen scurve160 scurve --bend-deg 160
# --- serpentine waves ---
gen wave2  wave --bend-deg 90  --n-wave 2
gen wave3  wave --bend-deg 150 --n-wave 3
# --- 3D coils (curvature + torsion = mixed bend+twist axis) ---
gen helix180 helix --bend-deg 180 --twist-deg 360
gen coil360  coil  --bend-deg 360 --twist-deg 540
# --- closed ring (wacky: 360 deg arc) ---
gen ring360  arc --bend-deg 360

echo "battery generated:"; ls -d iterations/battery_* 2>/dev/null
