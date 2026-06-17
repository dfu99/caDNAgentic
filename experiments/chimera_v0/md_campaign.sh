#!/usr/bin/env bash
# Serial MD campaign on the pod: simulate every queued design, analyze staple
# disassociation, log the verdict, re-index the registry. DON'T STOP — process
# the whole queue, one GPU job at a time (run_md_runpod.sh serializes via flock).
set -u
cd "$(dirname "$0")"
mkdir -p logs
SUMMARY=logs/battery_campaign.jsonl
for d in "$@"; do
  [ -f "$d/chimera.top" ] || continue
  name=$(basename "$d")
  echo "[campaign $(date +%H:%M:%S)] START $name"
  bash run_md_runpod.sh "$d" 3e6 110 1e4 > "logs/campaign_${name}.log" 2>&1
  if [ -s "$d/md_pi/relax_last.conf" ]; then
    python analyze_disassociation.py --dir "$d/md_pi" --json "$d/md_pi/disassoc.json" >> "logs/campaign_${name}.log" 2>&1
    read -r verdict frac < <(python3 -c "
import json
d=json.load(open('$d/md_pi/disassoc.json'))
f=d.get('final',d)
print(d.get('verdict','?'), str(f.get('disassociated','?'))+'/'+str(f.get('of','?')))
" 2>/dev/null)
    echo "{\"name\":\"$name\",\"verdict\":\"$verdict\",\"metric\":\"$frac\"}" >> "$SUMMARY"
    rm -f "$d/md_pi/traj_relax.dat" "$d/md_pi/traj_min.dat"  # free disk; verdict uses relax_last.conf
    echo "[campaign $(date +%H:%M:%S)] DONE  $name -> $verdict ($frac)"
  else
    echo "{\"name\":\"$name\",\"verdict\":\"MD_FAILED\"}" >> "$SUMMARY"
    echo "[campaign $(date +%H:%M:%S)] FAIL  $name (no relax_last.conf)"
  fi
done
python design_registry.py build >/dev/null 2>&1 || true
echo "[campaign $(date +%H:%M:%S)] QUEUE COMPLETE"
