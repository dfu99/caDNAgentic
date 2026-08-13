"""Self-play staple-optimization loop — the engine the hourly launch agent runs to keep trying to beat
autobreak at joint nick + crossover placement.

Each ROUND, for every design in the matrix (honeycomb / square lattice bundles of several sizes):
  1. BASELINE — run the real autobreak (PNAS Dijkstra) on the scaffold (subprocess into the cadnano2
     env), score its staple set.
  2. CHALLENGER — evolve the native nick+crossover policy (staple_opt) against the proxy, seeded from
     the best policy found so far for that design class (self-improvement across rounds).
  3. HEAD-TO-HEAD — compare on the free proxy every round; on the champion, run GPU MD on RunPod (the
     real arbiter) so wins are physically grounded, not just length-variance.
  4. LEDGER — append every result to results.jsonl and update leaderboard.json (best policy per class +
     a running win/loss tally vs autobreak). State persists across runs so the launch agent resumes and
     keeps improving instead of restarting from scratch.

The whole thing is $0 except the MD calls (a bounded number of GPU runs per round). Run:
    python -m caddna_harness.staple_selfplay --work ~/.cadnagentic/selfplay [--md] [--rounds N]
"""
import json
import os
import subprocess
import time
import random

from . import cadnano_generate as _cg
from . import cadnano_staples as _cs
from . import cadnano_oxdna as _cox
from . import staple_eval as _se
from . import staple_opt as _so
from . import cadnano_ops as _ops

# design matrix: (class, id, n_helices, length). Square added once the generator lands (task).
DESIGNS = [
    ("honeycomb", "hc_6x252", 6, 252),
    ("honeycomb", "hc_8x294", 8, 294),
    ("honeycomb", "hc_10x336", 10, 336),
    ("honeycomb", "hc_12x378", 12, 378),
]
TARGET_BP = 42
AUTOBREAK_PY = os.environ.get("CADDNA_AUTOBREAK_PY", "/Users/dan/.conda/envs/cn24/bin/python")
AUTOBREAK_SCRIPT = os.environ.get("CADDNA_AUTOBREAK_SCRIPT")


def _scaffold(spec):
    _cls, sid, n, L = spec
    return _cg.honeycomb_rectangle(n, L)


def _autobreak_baseline(scaffold, sid, work):
    """Run the real autobreak on `scaffold` via the cadnano2 env; return (design|None, metrics|None).
    Sweeps min_leg=3 at target 32 and 42 and keeps autobreak's BEST (fair baseline)."""
    from .paths import REPO
    script = AUTOBREAK_SCRIPT or os.path.join(REPO, "scripts", "autobreak_baseline.py")
    if not (os.path.exists(AUTOBREAK_PY) and os.path.exists(script)):
        return None, None
    sdir = os.path.join(work, "ab", sid)
    os.makedirs(sdir, exist_ok=True)
    sj = os.path.join(sdir, "scaffold.json")
    _cg.save(scaffold, sj)
    best = None
    for tgt in (32, 42):
        try:
            subprocess.run([AUTOBREAK_PY, script, sj, "ab_t%d" % tgt, "3", str(tgt), sdir],
                           capture_output=True, text=True, timeout=600)
        except Exception:
            continue
        out = os.path.join(sdir, "stapled_ab_t%d.json" % tgt)
        if not os.path.exists(out):
            continue
        d = _ops.load(out)
        m = _se.staple_metrics(d, target_bp=TARGET_BP)     # score every candidate at the SAME target
        if best is None or m["proxy_cost"] < best[1]["proxy_cost"]:
            best = (d, m)
    return best if best else (None, None)


def _md_cost_fn(work, sid, tag, pod, steps):
    """Return a cost_fn(design)->md_cost that runs GPU MD, or None if MD is disabled/unavailable."""
    from . import staple_md as _smd

    def cost(design):
        d = os.path.join(work, "md", "%s_%s" % (sid, tag))
        os.makedirs(d, exist_ok=True)
        _cox.cadnano_to_oxdna(design, d)
        r = _smd.score_md(d, steps=steps, pod=pod)
        return r.get("md_cost", 1e6) if r.get("ok") else 1e6
    return cost


def run_round(work, use_md=False, pod=None, md_steps=333333, md_dt=0.003, iters=30, log=print):
    os.makedirs(work, exist_ok=True)
    lb_path = os.path.join(work, "leaderboard.json")
    leaderboard = json.load(open(lb_path)) if os.path.exists(lb_path) else {}
    ledger = os.path.join(work, "results.jsonl")
    rng = random.Random(len(open(ledger).readlines()) if os.path.exists(ledger) else 0)
    round_id = leaderboard.get("_rounds", 0) + 1
    # MD is slow (~minutes/design); the proxy runs on EVERY design each round, but the GPU-MD arbiter
    # runs on only ONE design per round, rotating through the matrix, so a round stays well under an hour.
    md_target_idx = (round_id - 1) % len(DESIGNS)
    results = []
    for idx, spec in enumerate(DESIGNS):
        cls, sid, n, L = spec
        md_this = use_md and pod and (idx == md_target_idx)
        scaffold = _scaffold(spec)
        # 1) autobreak baseline (fair best)
        ab_design, ab_metrics = _autobreak_baseline(scaffold, sid, work)
        # 2) challenger: evolve from the best-known policy for this class
        seed = leaderboard.get(sid, {}).get("policy")
        seeds = [seed] if seed else None
        opt = _so.optimize(scaffold, target_bp=TARGET_BP, n_iter=iters, rng=rng, seed_policies=seeds)
        ch_metrics = opt["best_metrics"]
        ch_design = _so.generate(scaffold, opt["best_policy"])
        # 3) proxy head-to-head
        proxy_winner = ("native" if (ab_metrics is None or ch_metrics["proxy_cost"] < ab_metrics["proxy_cost"])
                        else "autobreak")
        rec = {"round": round_id, "design": sid, "class": cls,
               "autobreak_proxy": (ab_metrics or {}).get("proxy_cost"),
               "native_proxy": ch_metrics["proxy_cost"], "proxy_winner": proxy_winner,
               "policy": opt["best_policy"],
               "ab_short": (ab_metrics or {}).get("short_under_18"),
               "native_short": ch_metrics["short_under_18"], "t": round(time.time())}
        entry = leaderboard.get(sid, {"best_proxy": 1e9, "md_wins": 0, "md_losses": 0,
                                      "md_best_cost": None, "md_best_policy": None})
        # keep the proxy-best policy as a LOGGED signal only — MD (below) showed the proxy does NOT
        # predict folding, so it never counts as "beating autobreak".
        if ch_metrics["proxy_cost"] < entry["best_proxy"]:
            entry["best_proxy"] = ch_metrics["proxy_cost"]
            entry["proxy_policy"] = opt["best_policy"]
        # 4) MD ARBITER on the rotating design: EXPLORE policy space (mutate the MD-best, not the proxy-
        # best) and judge on GPU MD vs autobreak. This is the real search — MD is the expensive oracle.
        if md_this:
            from . import staple_md as _smd
            base_pol = entry.get("md_best_policy") or _so.DEFAULT_POLICY
            cand_pol = _so.mutate(base_pol, rng) if entry.get("md_best_policy") else dict(base_pol)
            cand_design = _so.generate(scaffold, cand_pol)
            md_dir_n = os.path.join(work, "md", "%s_native" % sid)
            md_dir_a = os.path.join(work, "md", "%s_ab" % sid)
            os.makedirs(md_dir_n, exist_ok=True); os.makedirs(md_dir_a, exist_ok=True)
            _cox.cadnano_to_oxdna(cand_design, md_dir_n)
            mn = _smd.score_md(md_dir_n, steps=md_steps, dt=md_dt, pod=pod, log=log)
            rec["native_md"] = mn; rec["md_policy"] = cand_pol
            # autobreak's design is deterministic per scaffold -> MD it ONCE and cache (halves GPU/round)
            ma = entry.get("autobreak_md")
            if ma is None and ab_design is not None:
                _cox.cadnano_to_oxdna(ab_design, md_dir_a)
                ma = _smd.score_md(md_dir_a, steps=md_steps, dt=md_dt, pod=pod, log=log)
                if ma.get("ok"):
                    entry["autobreak_md"] = ma
            if ma is not None:
                rec["autobreak_md"] = ma
                if mn.get("ok") and ma.get("ok"):
                    rec["md_winner"] = "native" if mn["md_cost"] < ma["md_cost"] else "autobreak"
                    if rec["md_winner"] == "native":
                        entry["md_wins"] += 1
                    else:
                        entry["md_losses"] += 1
            # keep the best MD policy found (drives next round's exploration)
            if mn.get("ok") and (entry.get("md_best_cost") is None or mn["md_cost"] < entry["md_best_cost"]):
                entry["md_best_cost"] = mn["md_cost"]; entry["md_best_policy"] = cand_pol
        # 5) persist
        leaderboard[sid] = entry
        results.append(rec)
        with open(ledger, "a") as f:
            f.write(json.dumps(rec) + "\n")
        log("[round %d] %-10s proxy(signal): ab=%s native=%.2f%s" % (
            round_id, sid, rec["autobreak_proxy"], rec["native_proxy"],
            ("   MD-ARBITER: %s (ab=%.4f native=%.4f)" % (
                rec["md_winner"], rec["autobreak_md"]["md_cost"], rec["native_md"]["md_cost"])
             if rec.get("md_winner") else "")))
    leaderboard["_rounds"] = round_id
    json.dump(leaderboard, open(lb_path, "w"), indent=2)
    return {"round": round_id, "results": results, "leaderboard": lb_path}


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(prog="staple-selfplay", description="Self-play loop to beat autobreak at nick+crossover placement")
    ap.add_argument("--work", default=os.path.expanduser("~/.cadnagentic/selfplay"))
    ap.add_argument("--rounds", type=int, default=1)
    ap.add_argument("--iters", type=int, default=30, help="policy-search iterations per design")
    ap.add_argument("--md", action="store_true", help="run GPU MD arbiter on the champions (needs RUNPOD_HOST/PORT/KEY)")
    ap.add_argument("--md-steps", type=int, default=333333)
    ap.add_argument("--md-dt", type=float, default=0.003, help="oxDNA timestep (0.003 is 3x faster than 0.001, same relaxation)")
    a = ap.parse_args(argv)
    pod = None
    if a.md:
        from . import staple_md as _smd
        host, port, key = _smd._pod()          # env RUNPOD_* first, then ~/.cadnagentic/runpod.json
        if host:
            pod = {"host": host, "port": port, "key": key}
        else:
            print("[selfplay] --md requested but no pod (set RUNPOD_HOST or ~/.cadnagentic/runpod.json); running proxy-only")
    for _ in range(a.rounds):
        out = run_round(a.work, use_md=a.md, pod=pod, md_steps=a.md_steps, md_dt=a.md_dt, iters=a.iters)
        print(json.dumps({"round": out["round"], "work": a.work}, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
