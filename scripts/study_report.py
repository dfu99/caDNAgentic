#!/usr/bin/env python3
"""Build the token-cost + repeatability + robustness table from a completed
dna-repeatability-robustness-study workflow run.

Joins the workflow journal (agentId -> agent result: shape/trial/mode/params/scaffold/ok)
with the per-agent transcripts (agentId -> token usage, ground truth), prices each
generation with the harness CostMeter (Opus API-equivalent — the run itself is on the
flat-fee subscription), and reports per-shape repeatability (5 identical trials) +
robustness (5 diction-permutations).

Usage: python scripts/study_report.py <workflow_transcript_dir>
"""
import os, sys, json, glob, statistics
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from caddna_harness import CostMeter, Usage

MODEL = "claude-opus-4-8"

def load(wdir):
    tok = {}
    for jl in glob.glob(os.path.join(wdir, "agent-*.jsonl")):
        aid = os.path.basename(jl).replace("agent-", "").replace(".jsonl", "")
        m = CostMeter(MODEL); out = ctx = 0
        for line in open(jl):
            try: r = json.loads(line)
            except Exception: continue
            u = r.get("usage") or (r.get("message", {}) or {}).get("usage")
            if u:
                m.add(Usage(input_tokens=u.get("input_tokens", 0) or 0,
                            output_tokens=u.get("output_tokens", 0) or 0,
                            cache_creation_input_tokens=u.get("cache_creation_input_tokens", 0) or 0,
                            cache_read_input_tokens=u.get("cache_read_input_tokens", 0) or 0))
                out += u.get("output_tokens", 0) or 0
                ctx += (u.get("input_tokens", 0) or 0) + (u.get("cache_creation_input_tokens", 0) or 0)  # distinct (no re-read)
        tok[aid] = {"output_tokens": out, "distinct_in": ctx, "cost_usd": m.cost_usd, "turns": m.calls}
    rows = []
    for line in open(os.path.join(wdir, "journal.jsonl")):
        try: r = json.loads(line)
        except Exception: continue
        if r.get("type") != "result": continue
        res = r.get("result") or {}
        if not isinstance(res, dict) or "shape_id" not in res: continue
        res = dict(res); res.update(tok.get(r.get("agentId"), {"output_tokens": 0, "cost_usd": 0, "distinct_in": 0}))
        rows.append(res)
    return rows

def stats(xs):
    xs = [x for x in xs if x is not None]
    if not xs: return {"n": 0, "mean": None, "std": None, "cv": None}
    mean = statistics.mean(xs); std = statistics.pstdev(xs) if len(xs) > 1 else 0.0
    return {"n": len(xs), "mean": round(mean, 2), "std": round(std, 2), "cv": round(std / mean, 3) if mean else 0.0}

def summarize(rows):
    out = []
    for sid in sorted(set(r["shape_id"] for r in rows)):
        rep = [r for r in rows if r["shape_id"] == sid and r["mode"] == "repeat"]
        per = [r for r in rows if r["shape_id"] == sid and r["mode"] == "permute"]
        rep_ok = [r for r in rep if r.get("ok")]; per_ok = [r for r in per if r.get("ok")]
        out.append({"shape": sid,
            "repeat_success": "%d/%d" % (len(rep_ok), len(rep)),
            "repeat_scaffold": stats([r.get("scaffold_nt") for r in rep_ok]),
            "repeat_radius": stats([r.get("chosen_radius") for r in rep if r.get("chosen_radius") is not None]),
            "robust_success": "%d/%d" % (len(per_ok), len(per)),
            "robust_scaffold": stats([r.get("scaffold_nt") for r in per_ok]),
            "out_tokens": stats([r.get("output_tokens") for r in rep + per if r.get("output_tokens")]),
            "cost_usd": stats([r.get("cost_usd") for r in rep + per])})
    return out

def render(summary, rows, out_png):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    n = len(summary)
    fig, ax = plt.subplots(figsize=(14.5, 1.2 + n * 0.5)); ax.axis("off")
    cols = ["shape", "repeat\nok", "repeat scaffold nt\n(mean±std, CV)", "radius\nchosen", "robust\nok",
            "robust scaffold nt\n(mean±std, CV)", "output\ntok", "$/gen\n(Opus-eq)"]
    def cell(s):
        return "—" if s.get("mean") is None else "%d±%d  cv=%s" % (int(s["mean"]), int(s["std"]), s["cv"])
    data = []
    for r in summary:
        data.append([r["shape"], r["repeat_success"], cell(r["repeat_scaffold"]),
                     ("%.1f±%.1f" % (r["repeat_radius"]["mean"], r["repeat_radius"]["std"])) if r["repeat_radius"]["mean"] is not None else "—",
                     r["robust_success"], cell(r["robust_scaffold"]),
                     str(int(r["out_tokens"]["mean"])) if r["out_tokens"]["mean"] else "—",
                     "$%.2f" % r["cost_usd"]["mean"] if r["cost_usd"]["mean"] else "—"])
    t = ax.table(cellText=data, colLabels=cols, cellLoc="center", bbox=[0, 0, 1, 1])
    t.auto_set_font_size(False); t.set_fontsize(8)
    for (ri, ci), c in t._cells.items():
        c.set_edgecolor("#ddd"); c.set_linewidth(0.5)
        if ri == 0:
            c.set_facecolor("#34495e"); c.get_text().set_color("white"); c.get_text().set_weight("bold"); c.set_height(0.11)
        else:
            r = summary[ri - 1]; cv = r["repeat_scaffold"].get("cv"); okr = r["repeat_success"]
            fail = okr.split("/")[0] != okr.split("/")[1]
            c.set_facecolor("#fdecea" if fail else ("#eafaf1" if (cv is not None and cv < 0.05) else "#fef9e7"))
            if ci == 0: c.get_text().set_ha("left"); c.get_text().set_weight("bold")
    ok = sum(1 for r in rows if r.get("ok")); tot = len(rows)
    otk = statistics.mean([r.get("output_tokens") for r in rows if r.get("output_tokens")]) if rows else 0
    din = statistics.mean([r.get("distinct_in") for r in rows if r.get("distinct_in")]) if rows else 0
    ax.set_title("caddna_harness study — repeatability (5 identical trials) + robustness (5 diction-permutations) · 10 curved shapes · %d/%d generations valid\n"
                 "metered on the subscription (transcript-accurate): generation output ≈%d tok/structure · the ~%dk input is the fixed Claude-Code sub-agent context "
                 "(system prompt+tools), not shape-dependent · green=repeatable  amber=variable  red=fails"
                 % (ok, tot, round(otk), round(din / 1000)), fontsize=9.5, weight="bold", pad=14)
    fig.savefig(out_png, dpi=150, bbox_inches="tight"); plt.close(fig)

if __name__ == "__main__":
    wdir = sys.argv[1]
    rows = load(wdir); summary = summarize(rows)
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    import csv
    os.makedirs(os.path.join(ROOT, "data", "ab_test"), exist_ok=True)
    with open(os.path.join(ROOT, "data", "ab_test", "study_results.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["shape_id","trial","mode","chosen_shape","chosen_radius","chosen_aspect","scaffold_nt","n_nt","ok","output_tokens","distinct_in","cost_usd"])
        for r in sorted(rows, key=lambda r:(r["shape_id"], r["mode"], r.get("trial",0))):
            w.writerow([r.get(k) for k in ("shape_id","trial","mode","chosen_shape","chosen_radius","chosen_aspect","scaffold_nt","n_nt","ok","output_tokens","distinct_in","cost_usd")])
    png = os.path.join(ROOT, "figures", "study_table_2026-07-07.png")
    render(summary, rows, png)
    json.dump(summary, open(os.path.join(ROOT, "data", "ab_test", "study_summary.json"), "w"), indent=1, default=str)
    tot_cost = sum(r.get("cost_usd", 0) for r in rows)
    print("rows:", len(rows), "valid:", sum(1 for r in rows if r.get("ok")), "| total Opus-eq cost $%.2f | mean output %d tok" % (
        tot_cost, statistics.mean([r["output_tokens"] for r in rows if r.get("output_tokens")])))
    for r in summary:
        print("%-14s rep %s cv=%s | rob %s cv=%s | out %s tok | $%.2f/gen" % (
            r["shape"], r["repeat_success"], r["repeat_scaffold"].get("cv"), r["robust_success"], r["robust_scaffold"].get("cv"),
            int(r["out_tokens"]["mean"]) if r["out_tokens"]["mean"] else "?", r["cost_usd"]["mean"] or 0))
