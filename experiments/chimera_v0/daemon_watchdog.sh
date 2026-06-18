#!/usr/bin/env bash
# Session-INDEPENDENT watchdog for the campaign daemon (PI 2026-06-17: the campaign
# must never stop). Cron runs this every 30 min; if the daemon's heartbeat is stale
# (dead/crashed/host rebooted), it relaunches exactly one daemon. Survives the agent
# session ending — the agent's own watchers do not.
#   crontab:  */30 * * * * /home/dan/Documents/code/caDNAgentic/experiments/chimera_v0/daemon_watchdog.sh >> /home/dan/Documents/code/caDNAgentic/experiments/chimera_v0/logs/watchdog.log 2>&1
set -u
DIR="/home/dan/Documents/code/caDNAgentic/experiments/chimera_v0"
HB="$DIR/logs/daemon_heartbeat.txt"
cd "$DIR" || exit 1
now=$(date +%s)
hb=$(stat -c %Y "$HB" 2>/dev/null || echo 0)
age=$(( now - hb ))
stamp=$(date '+%Y-%m-%d %H:%M:%S')
if [ "$age" -lt 1800 ]; then
  echo "[$stamp] daemon healthy (heartbeat ${age}s ago)"; exit 0
fi
echo "[$stamp] daemon STALE (${age}s) — relaunching"
# kill any lingering daemon procs (idempotent; [c] trick avoids matching this script)
for pid in $(ps -eo pid,args | grep "[c]ampaign_daemon.py" | awk '{print $1}'); do
  kill -9 "$pid" 2>/dev/null
done
sleep 2
setsid nohup python3 "$DIR/campaign_daemon.py" >> "$DIR/logs/daemon.log" 2>&1 &
echo "[$stamp] relaunched daemon"
