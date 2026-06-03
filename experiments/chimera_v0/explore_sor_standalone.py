#!/usr/bin/env python3
"""explore_sor_standalone.py — keep the RunPod busy on STABLE single-tool shapes.

PI 2026-06-02: "You don't have to only make chimeras. You can try anything, as long
as it's stable" + "explore liberally to keep the runpod active." The chimera-pair
explore loop (explore_runpod_cron.py) has exhausted its R_eff-matched pair space and
the pod sits idle. The first two NON-chimera surface-of-revolution shapes (prolate
ellipsoid, capsule) came back 0%-shed STABLE (lesson #217) — far better than any
chimera. So the high-EV work is to sweep the single-shape SoR family, not more chimeras.

This is the standalone-eval path planning.md NEXT STEP #1 asked for. It reuses every
proven piece — nothing new in the MD/scoring path:
  emit_hemisphere_dnaxis.py --shape  ->  hemisphere.{top,oxdna}
  stage hemisphere.* -> chimera.*     ->  run_md_runpod.sh (3e6 PI protocol on GPU)
  analyze_disassociation.py           ->  verdict (% staples shed)
  render_traj_chimerax.py             ->  PRETTY trajectory video (ChimeraX, PI's ask)
  slack-notify.sh "upload:<mp4>|cap"  ->  deliver the video (lesson #216)
Idempotent: a state file skips shapes already done, so it is safe to re-run / wire into
the cron later. One shape at a time (run_md_runpod.sh holds the GPU lock, so this never
collides with the chimera cron).

Usage: explore_sor_standalone.py [--steps 3e6] [--once]   (--once = one shape then exit)
"""
import argparse
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

EXP = Path(__file__).resolve().parent
REPO = EXP.parent.parent
ITER = EXP / "iterations"
FIG = REPO / "figures"
STATE = EXP / "sor_sweep_state.json"
LOG = EXP / "sor_sweep_log.jsonl"
SLACK_NOTIFY = Path("/home/dan/Documents/code/development/bin/slack-notify.sh")
STEPS = os.environ.get("SOR_MD_STEPS", "3e6")

# The shape grid — the single-tool SoR genotype space. Diverse families × size ×
# axial knob, all near the R~12 scale the 2 proven-STABLE shapes used (so MD stays
# ~5 min/shape). label -> emitter args. Routing can KeyError on some profiles; a
# failed emit just drops that shape and the sweep moves on.
# Proven-routable families FIRST (capsule + prolate ellipsoid aspect>1 + sphere all
# routed cleanly today) so the pod gets work immediately; exploratory profiles last.
# Squashed/oblate (aspect<1) is known to KeyError in routing (radius changes too fast
# between adjacent rings) — left out; a failed emit is local-only and just skips.
GRID = [
    {"label": "capsule_R10", "shape": "capsule", "radius": 10, "aspect": 1.0},
    {"label": "ellipsoid_prolate_R14_a1p6", "shape": "ellipsoid", "radius": 14, "aspect": 1.6},
    {"label": "capsule_R14_a1p3", "shape": "capsule", "radius": 14, "aspect": 1.3},
    {"label": "ellipsoid_prolate_R10_a2", "shape": "ellipsoid", "radius": 10, "aspect": 2.0},
    {"label": "sphere_R12", "shape": "sphere", "radius": 12, "aspect": 1.0},
    {"label": "ellipsoid_prolate_R12_a1p4", "shape": "ellipsoid", "radius": 12, "aspect": 1.4},
    {"label": "capsule_R16_a1p5", "shape": "capsule", "radius": 16, "aspect": 1.5},
    {"label": "cone_R12_a1p5", "shape": "cone", "radius": 12, "aspect": 1.5},
    {"label": "paraboloid_R12_a1p5", "shape": "paraboloid", "radius": 12, "aspect": 1.5},
    {"label": "superquadric_R12_n4", "shape": "superquadric", "radius": 12, "aspect": 1.2, "exponent": 4.0},
    # --- boundary probe (the R~12 base family all saturated at 0% shed, so the
    #     staple-retention metric can't rank them; push to where single shapes START
    #     to fail — bigger radii sag more, extreme aspects strain the routing — to
    #     find the stability limit AND keep the pod productive) ---
    {"label": "sphere_R18", "shape": "sphere", "radius": 18, "aspect": 1.0},
    {"label": "sphere_R22", "shape": "sphere", "radius": 22, "aspect": 1.0},
    {"label": "capsule_R20_a1p5", "shape": "capsule", "radius": 20, "aspect": 1.5},
    {"label": "ellipsoid_prolate_R12_a3", "shape": "ellipsoid", "radius": 12, "aspect": 3.0},
    {"label": "ellipsoid_prolate_R20_a1p5", "shape": "ellipsoid", "radius": 20, "aspect": 1.5},
    {"label": "cone_R16_a2", "shape": "cone", "radius": 16, "aspect": 2.0},
    {"label": "paraboloid_R18_a1p5", "shape": "paraboloid", "radius": 18, "aspect": 1.5},
    {"label": "superquadric_R12_n8", "shape": "superquadric", "radius": 12, "aspect": 1.2, "exponent": 8.0},
]


def load_state():
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {"done": {}}


def save_state(st):
    STATE.write_text(json.dumps(st, indent=2))


def log_line(obj):
    obj.setdefault("t", datetime.now(timezone.utc).isoformat(timespec="seconds"))
    with open(LOG, "a") as f:
        f.write(json.dumps(obj) + "\n")


def notify(msg, fig=None):
    """Heartbeat to Slack; upload the pretty video with msg as caption if given."""
    try:
        if not SLACK_NOTIFY.exists():
            return
        payload = f"upload:{fig}|{msg}" if (fig and Path(fig).exists()) else msg
        subprocess.run(["bash", str(SLACK_NOTIFY), "caDNAgentic", payload],
                       capture_output=True, text=True, timeout=180)
    except Exception:
        pass


def run(cmd, timeout=None, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, **kw)


def pull_md_pi(label, md_dir):
    """Salvage path: rsync md_pi/ for sor_<label> back from the pod (the MD already
    ran there; only the original pull failed — e.g. a fresh post-restart container
    lacking rsync). Reads the pod from the same registry run_md_runpod.sh uses."""
    reg = "/home/dan/Documents/code/development/status/runpod-active.json"
    try:
        r = json.loads(Path(reg).read_text())
        host, port, key = r["host"].split("@")[-1], str(r["port"]), r["key"]
    except Exception:
        return False
    md_dir.mkdir(parents=True, exist_ok=True)
    ssh_e = f"ssh -o ConnectTimeout=15 -o StrictHostKeyChecking=no -p {port} -i {key}"
    run(["rsync", "-az", "-e", ssh_e,
         f"root@{host}:/workspace/runs/sor_{label}/md_pi/", f"{md_dir}/"], timeout=900)
    return (md_dir / "traj_relax.dat").exists() or (md_dir / "relax_last.conf").exists()


def do_shape(spec, st, salvage=False):
    label = spec["label"]
    out_dir = ITER / f"sor_{label}"
    out_dir.mkdir(parents=True, exist_ok=True)
    date = datetime.now().strftime("%Y-%m-%d")
    fig_prefix = FIG / f"sor_{label}_{date}"

    md_dir = out_dir / "md_pi"
    if salvage:
        # MD already ran on the pod; just pull the results back.
        if not pull_md_pi(label, md_dir):
            log_line({"event": "salvage_fail", "label": label})
            st["done"][label] = {"status": "salvage_fail"}
            save_state(st)
            return
    else:
        # --- emit ---
        cmd = ["python", str(EXP / "emit_hemisphere_dnaxis.py"),
               "--shape", spec["shape"], "--radius", str(spec["radius"]),
               "--aspect", str(spec.get("aspect", 1.0)), "--out", str(out_dir)]
        if "exponent" in spec:
            cmd += ["--exponent", str(spec["exponent"])]
        r = run(cmd, timeout=600)
        htop, hconf = out_dir / "hemisphere.top", out_dir / "hemisphere.oxdna"
        if not hconf.exists():
            hconf = out_dir / "hemisphere.conf"
        if r.returncode != 0 or not htop.exists() or not hconf.exists():
            log_line({"event": "emit_fail", "label": label, "err": r.stderr[-400:]})
            st["done"][label] = {"status": "emit_fail"}
            save_state(st)
            return

        # --- stage hemisphere.* -> chimera.* (what run_md_runpod.sh expects) ---
        (out_dir / "chimera.top").write_bytes(htop.read_bytes())
        (out_dir / "chimera.oxdna").write_bytes(hconf.read_bytes())

        # --- MD on the pod (holds the GPU lock; ~5 min for 3e6) ---
        md = run(["bash", str(EXP / "run_md_runpod.sh"), str(out_dir), STEPS], timeout=3600)
        if not (md_dir / "traj_relax.dat").exists() and not (md_dir / "relax_last.conf").exists():
            log_line({"event": "md_fail", "label": label, "rc": md.returncode,
                      "err": (md.stderr or md.stdout)[-400:]})
            st["done"][label] = {"status": "md_fail"}
            save_state(st)
            return

    # --- analyze ---
    dj = md_dir / "disassoc.json"
    run(["python", str(EXP / "analyze_disassociation.py"), "--dir", str(md_dir),
         "--json", str(dj)], timeout=600)
    verdict, frac = "UNKNOWN", None
    if dj.exists():
        try:
            d = json.loads(dj.read_text())
            verdict = d.get("verdict", "UNKNOWN")
            frac = (d.get("final") or {}).get("frac") or (d.get("series") or [{}])[-1].get("frac")
        except Exception:
            pass

    # --- PRETTY render (ChimeraX); matplotlib fallback so a render hiccup never
    #     blocks delivery (PI: prettier videos via established software) ---
    title = f"{label} (single DNAxiS SoR) -> {verdict}"
    traj = md_dir / "traj_relax.dat"
    rendered = False
    if traj.exists():
        cx = run(["python", str(EXP / "render_traj_chimerax.py"),
                  "--top", str(md_dir / "init.top"), "--traj", str(traj),
                  "--out", str(fig_prefix), "--max-frames", "30"], timeout=2400)
        rendered = (Path(str(fig_prefix) + ".mp4")).exists()
        if not rendered:
            log_line({"event": "chimerax_fail", "label": label, "err": (cx.stderr or "")[-300:]})
            run(["python", str(EXP / "render_md_trajectory.py"), "--dir", str(md_dir),
                 "--out", str(fig_prefix), "--title", title], timeout=900)
            rendered = (Path(str(fig_prefix) + ".mp4")).exists()

    fpct = f"{100*frac:.0f}% shed" if isinstance(frac, (int, float)) else "?"
    emoji = {"STABLE": "✅", "MARGINAL": "🟡", "UNSTABLE": "❌"}.get(verdict, "•")
    st["done"][label] = {"status": "done", "verdict": verdict, "frac": frac}
    save_state(st)
    log_line({"event": "validated", "label": label, "verdict": verdict, "frac": frac,
              "figure": str(fig_prefix) + ".mp4"})
    notify(f"{emoji} SoR-explore: *{label}* (single-tool, no chimera) -> {verdict} ({fpct})",
           fig=str(fig_prefix) + ".mp4" if rendered else None)

    # --- commit (figs gitignored; commit the verdict record + state) ---
    try:
        run(["git", "-C", str(REPO), "add", str(STATE), str(LOG), str(dj)])
        run(["git", "-C", str(REPO), "commit", "-q", "-m",
             f"sor-explore: {label} -> {verdict} ({fpct})\n\n"
             "Standalone surface-of-revolution shape, MD-validated on RunPod.\n\n"
             "Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"])
    except Exception:
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true", help="do one shape then exit")
    ap.add_argument("--salvage", action="store_true",
                    help="pull existing pod md_pi instead of re-running MD (post-restart recovery)")
    args = ap.parse_args()
    st = load_state()
    todo = [s for s in GRID if st["done"].get(s["label"], {}).get("status") != "done"]
    if not todo:
        log_line({"event": "exhausted", "note": "all SoR grid shapes done — widen GRID"})
        notify("SoR-explore grid *drained* — all shapes validated. Widen the GRID to keep exploring.")
        return
    log_line({"event": "start", "n_todo": len(todo), "labels": [s["label"] for s in todo]})
    for spec in todo:
        do_shape(spec, st, salvage=args.salvage)
        if args.once:
            break


if __name__ == "__main__":
    main()
