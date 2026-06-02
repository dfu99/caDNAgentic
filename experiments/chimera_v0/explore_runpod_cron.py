#!/usr/bin/env python3
"""explore_runpod_cron.py — autonomous hourly chimera exploration + MD validation.

Each run does ONE step of a systematic sweep of the chimera design space:
  1. Discover available components (DNAxiS hemispheres at many R; J34 cap).
  2. Enumerate (lower, upper) splice pairs; keep only pairs whose effective radii
     MATCH (|dR_eff| < DR_THRESH nm) — our routability constraint.
  3. Pick the best-matched pair NOT yet explored (state file), build it with the
     v19 splicer (which also enforces a 5 nm pair-distance pre-flight).
  4. If it builds, MD-validate on the RunPod GPU (PI's CPU-min -> CUDA-MD/DNA2
     protocol via run_md_runpod.sh) and score staple disassociation
     (STABLE/MARGINAL/UNSTABLE), render the trajectory, and commit.

Designed for cron: it NEVER raises (logs + exits 0), does at most one build+MD
per invocation, and skips cleanly if the RunPod node is unreachable.

State : cron_explore_state.json   (pairs already tried, with outcome)
Log   : cron_explore_log.jsonl    (one line per invocation)
Human : cron_explore_RESULTS.md   (committed summary table)

Env overrides: EXPLORE_MD_STEPS (default 3e6 screening; PI full run is 1e7),
EXPLORE_DR_THRESH (default 2.0 nm).
"""
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path

EXP = Path(__file__).resolve().parent
ITER = EXP / "iterations"
REPO = EXP.parent.parent
STATE = EXP / "cron_explore_state.json"
LOG = EXP / "cron_explore_log.jsonl"
RESULTS_MD = EXP / "cron_explore_RESULTS.md"
FIG_DIR = REPO / "figures"
REGISTRY = Path(os.environ.get(
    "RUNPOD_REGISTRY", "/home/dan/Documents/code/development/status/runpod-active.json"))
# Direct Slack post (no agent turn / no recursion) so the PI can SEE the loop
# iterate in real time. Before this the cron was 100% silent to Slack — the #1
# reason the PI saw "no updates in 3 hours" while git was committing every ~11 min.
SLACK_NOTIFY = Path("/home/dan/Documents/code/development/bin/slack-notify.sh")

DR_THRESH = float(os.environ.get("EXPLORE_DR_THRESH", "2.0"))   # nm
MD_STEPS = os.environ.get("EXPLORE_MD_STEPS", "3e6")            # screening length

sys.path.insert(0, str(EXP))
try:
    from effective_radius import effective_radius
except Exception as e:  # pragma: no cover
    effective_radius = None
    _import_err = e


def log_line(rec):
    rec["t"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with open(LOG, "a") as f:
        f.write(json.dumps(rec) + "\n")
    print(f"[explore] {rec}")


def load_state():
    if STATE.exists():
        try:
            return json.loads(STATE.read_text())
        except Exception:
            pass
    return {"tried": {}}  # pair_key -> {outcome, ...}


def save_state(st):
    STATE.write_text(json.dumps(st, indent=2))


def pod_alive():
    """True if the registered RunPod node answers ssh quickly."""
    if not REGISTRY.exists():
        return False, "no registry"
    try:
        d = json.loads(REGISTRY.read_text())
        host, port, key = d["host"], str(d["port"]), d["key"]
    except Exception as e:
        return False, f"bad registry: {e}"
    r = subprocess.run(
        ["ssh", "-o", "ConnectTimeout=12", "-o", "BatchMode=yes",
         "-o", "StrictHostKeyChecking=accept-new", "-p", port, "-i", key,
         host, "echo ok"],
        capture_output=True, text=True, timeout=25)
    return (r.returncode == 0 and "ok" in r.stdout), (host if r.returncode == 0 else r.stderr.strip()[:80])


def discover_components():
    """name -> (top_path, conf_path) for every usable component.

    Hemispheres are bases (spliced as --hemi/lower); domes + J34 are caps
    (spliced as --upper). is_base() encodes that so the pair builder always
    puts the curved hemisphere on the bottom and the polyhedral cap on top
    (the hemi+DOME goal), instead of letting the alphabetical sort decide.
    """
    comps = {}
    for d in sorted(ITER.glob("dnaxis_hemi*")):
        top, conf = d / "hemisphere.top", d / "hemisphere.oxdna"
        # DNAxiS writes hemisphere.conf; the .oxdna is a byte-identical copy.
        # Fall back to .conf so every built hemisphere is discoverable without a
        # manual copy step (this is what densified the ladder 5 -> 13 components).
        if not conf.exists():
            conf = d / "hemisphere.conf"
        if top.exists() and conf.exists():
            comps[d.name] = (top, conf)
    # DOME caps (cube/octa/dodeca, all sharing the v14_freq2_R20 equator ring,
    # R_eff ~10.04 nm). These were NEVER swept before — discover_components only
    # knew hemis + J34, so the hemi+DOME splice (the AFK goal) never ran in cron.
    for d in sorted(ITER.glob("chimera_*_dome")):
        top, conf = d / "chimera.top", d / "chimera.oxdna"
        if top.exists() and conf.exists():
            comps[d.name] = (top, conf)
    # J34 pentagonal orthobirotunda cap
    for top in sorted(ITER.glob("j34_singleXO/*.cndo.top")):
        conf = top.with_suffix(".oxdna")
        if conf.exists():
            comps["j34_orthobirotunda"] = (top, conf)
            break
    return comps


def is_base(name):
    """True for hemispheres (curved bases); False for dome/J34 caps (uppers)."""
    return name.startswith("dnaxis_hemi")


def order_pair(a, b):
    """Return (lower, upper) so a hemisphere base is the lower (--hemi) and a
    cap (dome/J34) is the upper. Hemi+hemi and cap+cap keep alphabetical order."""
    if is_base(a) and not is_base(b):
        return a, b
    if is_base(b) and not is_base(a):
        return b, a
    return a, b


def reff(top, conf):
    if effective_radius is None:
        return None
    try:
        info = effective_radius(str(top), str(conf))
        return float(info["inner_ring_nm"]) if info else None
    except Exception:
        return None


def find_built_chimera(out_dir):
    """Locate chimera.{top,oxdna} produced by a successful splice (prefer v17/)."""
    for sub in ("v17", "v17_fallback", ""):
        d = out_dir / sub if sub else out_dir
        top, conf = d / "chimera.top", d / "chimera.oxdna"
        if top.exists() and conf.exists():
            return top, conf
    for conf in out_dir.rglob("chimera.oxdna"):
        top = conf.with_name("chimera.top")
        if top.exists():
            return top, conf
    return None


def main():
    if effective_radius is None:
        log_line({"event": "abort", "reason": f"effective_radius import failed: {_import_err}"})
        return 4  # hard error -> stop the wrapper loop

    st = load_state()
    comps = discover_components()
    if len(comps) < 2:
        log_line({"event": "abort", "reason": f"only {len(comps)} components found"})
        return 3  # no work possible -> stop the wrapper loop

    # R_eff per component (cache in state)
    radii = {}
    for name, (top, conf) in comps.items():
        radii[name] = reff(top, conf)

    # Build candidate pairs that satisfy the R_eff-match constraint, sorted by
    # best match (smallest |dR|) first, skipping already-tried pairs.
    candidates = []
    for a, b in combinations(sorted(comps), 2):
        ra, rb = radii.get(a), radii.get(b)
        if ra is None or rb is None:
            continue
        dr = abs(ra - rb)
        key = f"{a}__{b}"          # alphabetical -> stable dedup key
        if key in st["tried"]:
            continue
        if dr <= DR_THRESH:
            # base on the bottom (--hemi), cap on top (--upper)
            lower, upper = order_pair(a, b)
            r_lo, r_up = radii[lower], radii[upper]
            candidates.append((dr, lower, upper, r_lo, r_up, key))
    candidates.sort()

    if not candidates:
        n_match = sum(1 for a, b in combinations(sorted(comps), 2)
                      if radii.get(a) is not None and radii.get(b) is not None
                      and abs(radii[a] - radii[b]) <= DR_THRESH)
        log_line({"event": "exhausted", "n_components": len(comps),
                  "n_matched_pairs_total": n_match,
                  "n_tried": len(st["tried"]),
                  "note": "no untried R_eff-matched pair left; widen EXPLORE_DR_THRESH or add components"})
        notify_slack(
            f"⚠️ chimera-explore queue *drained*: {len(comps)} components, all "
            f"{n_match} R_eff-matched pairs tried. Pod will idle until new components "
            f"are generated (filling the hemisphere radius grid).")
        return 3  # candidate queue drained -> stop the wrapper loop until next cron fire

    dr, lower, upper, r_lo, r_up, key = candidates[0]
    log_line({"event": "select", "lower": lower, "upper": upper,
              "R_eff_lower_nm": round(r_lo, 2), "R_eff_upper_nm": round(r_up, 2),
              "dR_eff_nm": round(dr, 2), "remaining_candidates": len(candidates)})

    out_dir = ITER / f"cron_{lower}__{upper}"
    lt, lc = comps[lower]
    ut, uc = comps[upper]

    # --- Stage 1: build ---
    build = subprocess.run(
        ["python", str(EXP / "splice_chimera_v19.py"),
         "--hemi-conf", str(lc), "--hemi-top", str(lt),
         "--upper-oxdna", str(uc), "--upper-top", str(ut),
         "--out-dir", str(out_dir), "--require-chimera"],
        capture_output=True, text=True)
    built = find_built_chimera(out_dir)
    rc = build.returncode
    if not built:
        outcome = "rejected" if (rc == 2 or "REJECT" in build.stdout) else "build_failed"
        st["tried"][key] = {"outcome": outcome, "dR_eff_nm": round(dr, 2),
                            "rc": rc, "t": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        save_state(st)
        log_line({"event": outcome, "pair": key, "rc": rc,
                  "tail": build.stdout.strip().splitlines()[-1] if build.stdout.strip() else ""})
        return 0
    log_line({"event": "built", "pair": key, "top": str(built[0]), "conf": str(built[1])})

    # stage chimera.{top,oxdna} at out_dir top level for run_md_runpod.sh
    import shutil
    shutil.copy(built[0], out_dir / "chimera.top")
    shutil.copy(built[1], out_dir / "chimera.oxdna")

    # --- Stage 2: MD-validate on RunPod ---
    alive, info = pod_alive()
    if not alive:
        st["tried"][key] = {"outcome": "built_pod_down", "dR_eff_nm": round(dr, 2),
                            "t": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        save_state(st)
        log_line({"event": "pod_down", "pair": key, "info": info,
                  "note": "built OK; deferring MD until pod is reachable (mc runpod register)"})
        notify_slack(
            f"🔌 chimera-explore: RunPod *unreachable* ({info}). Built {key} but MD "
            f"is paused — re-register the pod (`mc runpod register ...`) to resume.")
        return 4  # pod unreachable -> stop the wrapper loop (no point trying more pairs)

    md = subprocess.run(["bash", str(EXP / "run_md_runpod.sh"), str(out_dir), MD_STEPS],
                        capture_output=True, text=True, timeout=3000)
    md_dir = out_dir / "md_pi"
    disj = md_dir / "disassoc.json"
    # Always persist the full launcher output so a failure is diagnosable later
    # (the one-line tail hid an oxDNA max_io abort for two whole days).
    full_log = (md.stdout or "") + (md.stderr or "")
    (out_dir / "md_runpod.log").write_text(full_log)
    if md.returncode != 0 or not (md_dir / "relax_last.conf").exists():
        st["tried"][key] = {"outcome": "md_failed", "dR_eff_nm": round(dr, 2),
                            "t": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        save_state(st)
        log_line({"event": "md_failed", "pair": key,
                  "rc": md.returncode, "log": str(out_dir / "md_runpod.log"),
                  "tail": full_log.strip().splitlines()[-20:]})
        return 0

    # --- Stage 3: analyze + render ---
    subprocess.run(["python", str(EXP / "analyze_disassociation.py"),
                    "--dir", str(md_dir), "--json", str(disj)],
                   capture_output=True, text=True)
    verdict, frac = "UNKNOWN", None
    if disj.exists():
        try:
            dd = json.loads(disj.read_text())
            verdict = dd.get("verdict", "UNKNOWN")
            frac = dd.get("final", {}).get("frac")
        except Exception:
            pass
    date = datetime.now().strftime("%Y-%m-%d")
    fig_prefix = FIG_DIR / f"cron_{lower}__{upper}_{date}"
    title = f"{lower} + {upper} (dR_eff {dr:.1f}nm) -> {verdict}"
    # Render policy: PRETTY ChimeraX render for EVERY verdict — chimeras and
    # non-chimeras, UNSTABLE included (PI 2026-06-02: "render prettier trajectory
    # videos using established software like vmd, oxdna-viewer, or chimerax"). The
    # old GPU-duty-cycle worry (the ~3-5 min local ChimeraX render stalls the next
    # pod MD) is moot now that the standalone-SoR sweep keeps the pod fed in
    # parallel. Fall back to the fast matplotlib point-cloud only if ChimeraX fails
    # (offscreen software GL can OOM on the largest structures).
    # 30 frames is the reliable sweet spot: 60 models loaded at once thrashes
    # offscreen software GL to ~8 GB and stalls; 30 renders cleanly in a few min.
    subprocess.run(["python", str(EXP / "render_traj_chimerax.py"),
                    "--top", str(md_dir / "init.top"),
                    "--traj", str(md_dir / "traj_relax.dat"),
                    "--out", str(fig_prefix), "--max-frames", "30"],
                   capture_output=True, text=True)
    pretty = (Path(str(fig_prefix) + ".mp4")).exists()
    if not pretty:
        subprocess.run(["python", str(EXP / "render_md_trajectory.py"),
                        "--dir", str(md_dir), "--out", str(fig_prefix),
                        "--title", title],
                       capture_output=True, text=True)

    st["tried"][key] = {"outcome": "validated", "verdict": verdict, "frac": frac,
                        "dR_eff_nm": round(dr, 2), "md_steps": MD_STEPS,
                        "t": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    save_state(st)
    log_line({"event": "validated", "pair": key, "verdict": verdict, "frac": frac,
              "dR_eff_nm": round(dr, 2), "figure": str(fig_prefix) + ".mp4"})

    # Slack heartbeat — one compact line per pair so the loop's pulse is visible.
    tally = [v for v in st["tried"].values() if v.get("outcome") == "validated"]
    n_stable = sum(1 for v in tally if v.get("verdict") == "STABLE")
    n_marg = sum(1 for v in tally if v.get("verdict") == "MARGINAL")
    emoji = {"STABLE": "✅", "MARGINAL": "🟡", "UNSTABLE": "❌"}.get(verdict, "•")
    fpct = f"{100*frac:.0f}% off" if isinstance(frac, (int, float)) else "?"
    notify_slack(
        f"{emoji} chimera-explore: *{lower} + {upper}* → {verdict} ({fpct}, dR {dr:.1f}nm) · "
        f"{len(tally)} validated total ({n_stable} stable / {n_marg} marginal) · "
        f"~{max(len(candidates) - 1, 0)} queued",
        fig=str(fig_prefix) + ".mp4")

    # disk hygiene: the verdict + last conf + video are the artifacts; the raw
    # trajectories are large (~170 MB) and reproducible — drop them.
    for big in ("traj_relax.dat", "traj_min.dat"):
        try:
            (md_dir / big).unlink(missing_ok=True)
        except Exception:
            pass

    update_results_md(st)
    git_commit(lower, upper, verdict, frac)
    return 0


def update_results_md(st):
    rows = []
    for key, v in sorted(st["tried"].items()):
        rows.append(f"| {key} | {v.get('dR_eff_nm','?')} | {v.get('outcome')} | "
                    f"{v.get('verdict','-')} | {v.get('frac','-')} |")
    RESULTS_MD.write_text(
        "# Cron exploration results (chimera splice space)\n\n"
        "Autonomous hourly sweep: R_eff-matched (hemi x cap) splices, MD-validated on RunPod.\n\n"
        "| pair | dR_eff (nm) | build | verdict | staples off (frac) |\n"
        "|------|-------------|-------|---------|--------------------|\n"
        + "\n".join(rows) + "\n")


def notify_slack(msg, fig=None):
    """Post a heartbeat to Slack directly (no agent turn). If a rendered trajectory
    video `fig` is given, UPLOAD it with `msg` as the caption so every tried pair
    arrives with its video attached — PI 2026-06-02: "When you try something, you
    need to send me the rendered trajectory video too." Best-effort: never raises,
    so a Slack hiccup (or a missing render) can't stall the explore loop."""
    try:
        if not SLACK_NOTIFY.exists():
            return
        payload = f"upload:{fig}|{msg}" if (fig and Path(fig).exists()) else msg
        # video upload (~5 MB) needs more headroom than a text post
        subprocess.run(["bash", str(SLACK_NOTIFY), "caDNAgentic", payload],
                       capture_output=True, text=True, timeout=120)
    except Exception:
        pass


def git_commit(lower, upper, verdict, frac):
    try:
        subprocess.run(["git", "-C", str(REPO), "add",
                        str(STATE), str(LOG), str(RESULTS_MD)],
                       capture_output=True, text=True)
        msg = (f"cron-explore: {lower}+{upper} -> {verdict}"
               f"{f' ({100*frac:.0f}% staples off)' if isinstance(frac, (int, float)) else ''}\n\n"
               "Autonomous hourly chimera exploration + RunPod MD validation.\n\n"
               "Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>")
        subprocess.run(["git", "-C", str(REPO), "commit", "-q", "-m", msg],
                       capture_output=True, text=True)
    except Exception:
        pass


if __name__ == "__main__":
    # --pick-only: report the next candidate + R_eff table, no build/MD (for testing)
    if "--pick-only" in sys.argv:
        comps = discover_components()
        print(f"components ({len(comps)}):")
        for n, (t, c) in sorted(comps.items()):
            print(f"  {n:24s} R_eff_inner = {reff(t, c)}")
        sys.exit(0)
    try:
        sys.exit(main())
    except Exception as e:
        log_line({"event": "exception", "error": repr(e)})
        sys.exit(4)  # stop the wrapper loop rather than infinitely re-pick a throwing pair
