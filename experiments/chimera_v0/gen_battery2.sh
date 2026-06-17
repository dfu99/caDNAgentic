#!/usr/bin/env bash
# Batch 2: bend the LONGER (toward-double-scaffold) and WIDER base tubes into
# their own space-curve variants — size x geometry diversity. Run after the
# tube_long / tube_wide DNAxiS routes finish.
set -u
cd "$(dirname "$0")"

bend() {  # outname  tubedir  mode  args...
  local d="iterations/battery_$1"; local tube="$2"; local mode="$3"; shift 3
  [ -f "/tmp/$tube/hemisphere.top" ] || { echo "skip $1 (no $tube)"; return; }
  mkdir -p "$d"
  python bend_oxdna.py --top "/tmp/$tube/hemisphere.top" --conf "/tmp/$tube/hemisphere.oxdna" \
    --mode "$mode" "$@" --out-top "$d/chimera.top" --out-conf "$d/chimera.oxdna" \
    && cp "$d/chimera.oxdna" "$d/chimera.conf"
}

# longer tube (more rings) — gentler strain per bend angle, plus big coils
bend long_arc90    tube_long arc   --bend-deg 90
bend long_arc180   tube_long arc   --bend-deg 180
bend long_coil     tube_long coil  --bend-deg 540 --twist-deg 720
bend long_wave4    tube_long wave  --bend-deg 160 --n-wave 4
# wider tube (fatter cross-section) — different aspect, same bends
bend wide_arc90    tube_wide arc   --bend-deg 90
bend wide_helix    tube_wide helix --bend-deg 180 --twist-deg 360

echo "batch-2 generated:"; ls -d iterations/battery_long_* iterations/battery_wide_* 2>/dev/null
