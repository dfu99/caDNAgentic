#!/usr/bin/env python3
"""Aggregate the shape-fidelity Fable-vs-Opus A/B into the scientific verdict: per-shape objective
hull-IoU, metered token cost, and scaffold size for each model, plus a paired comparison figure.

Reuses design_infographic's join (path-based model attribution, metered cost) and _hull_iou (the
PI's convex-hull fidelity). Prints a table and writes figures/ab_fidelity_summary_<date>.png.
Run: python scripts/ab_fidelity_summary.py
"""
import os, sys, json, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design_infographic as di
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = di.ROOT
TODAY = datetime.date.today().isoformat()
ROOTF = os.path.join(ROOT, "experiments", "ab_test_fidelity")


def gather():
    corpus = {c["id"]: c for c in json.load(open(os.path.join(di.SCRIPTS, "ab_corpus.json")))}
    wf = di._find_fidelity_wf()
    results = di.workflow_results(wf) if wf else {}
    ids = set(k[0] for k in results)
    for m in ("fable", "opus"):
        p = os.path.join(ROOTF, m)
        if os.path.isdir(p):
            ids |= set(os.listdir(p))
    rows = []
    for sid in sorted(ids):
        meta = corpus.get(sid, {})
        rec = {"shape": sid, "difficulty": meta.get("difficulty", ""), "category": meta.get("category", "")}
        for m in ("fable", "opus"):
            d = os.path.join(ROOTF, m, sid)
            res = results.get((sid, m), {})
            has_design = os.path.isfile(os.path.join(d, "design.top")) and os.path.isfile(os.path.join(d, "design.oxdna"))
            hi = di._hull_iou(d, sid, meta.get("target", {})) if has_design else None
            scaf = None
            if os.path.isfile(os.path.join(d, "design.top")):
                scaf, _ = di.scaffold_len_from_top(os.path.join(d, "design.top"))
            rec[m] = {
                "design": has_design,
                "iou": (hi[0] if hi else None),
                "sym": (hi[1] if hi else None),
                "cost": res.get("cost_usd"),
                "out_tok": res.get("out_tokens"),
                "scaf": scaf,
                "level": res.get("success_level"),
                "full": res.get("used_full_flag"),
            }
        rows.append(rec)
    return rows


def main():
    rows = gather()
    # ---- console table ----
    print("\n%-20s %-8s | %-26s | %-26s" % ("shape", "diff", "FABLE (IoU/$/nt)", "OPUS (IoU/$/nt)"))
    print("-" * 92)

    def cell(x):
        iou = ("%.2f" % x["iou"]) if x["iou"] is not None else ("--" if not x["design"] else "n/a")
        cost = ("$%.2f" % x["cost"]) if x["cost"] is not None else "?"
        scaf = ("%dnt" % x["scaf"]) if x["scaf"] else "--"
        return "%-6s %-7s %-8s" % (iou, cost, scaf)

    fi, oi, fc, oc = [], [], [], []
    for r in rows:
        print("%-20s %-8s | %-26s | %-26s" % (r["shape"][:20], r["difficulty"][:8], cell(r["fable"]), cell(r["opus"])))
        if r["fable"]["iou"] is not None: fi.append(r["fable"]["iou"])
        if r["opus"]["iou"] is not None: oi.append(r["opus"]["iou"])
        if r["fable"]["cost"] is not None: fc.append(r["fable"]["cost"])
        if r["opus"]["cost"] is not None: oc.append(r["opus"]["cost"])
    print("-" * 92)
    fd = sum(1 for r in rows if r["fable"]["design"]); od = sum(1 for r in rows if r["opus"]["design"])
    print("designs built:  Fable %d/%d   Opus %d/%d" % (fd, len(rows), od, len(rows)))
    if fi and oi:
        print("mean hull-IoU:  Fable %.3f (n=%d)   Opus %.3f (n=%d)" % (np.mean(fi), len(fi), np.mean(oi), len(oi)))
    if fc and oc:
        print("total cost:     Fable $%.2f   Opus $%.2f   (mean $%.2f vs $%.2f)" %
              (sum(fc), sum(oc), np.mean(fc), np.mean(oc)))

    # ---- figure: paired IoU + paired cost + IoU-vs-cost scatter ----
    both = [r for r in rows if r["fable"]["iou"] is not None and r["opus"]["iou"] is not None]
    fig = plt.figure(figsize=(15, 8)); fig.suptitle(
        "Fable-5 vs Opus-4.8 — shape-fidelity A/B (curved shapes, --full fix)  ·  caDNAgentic %s" % TODAY,
        fontsize=14, fontweight="bold")

    # (1) paired IoU bars
    ax = fig.add_subplot(2, 2, 1)
    if both:
        labs = [r["shape"] for r in both]; x = np.arange(len(both)); w = 0.4
        ax.bar(x - w / 2, [r["fable"]["iou"] for r in both], w, label="Fable-5", color="#d97706")
        ax.bar(x + w / 2, [r["opus"]["iou"] for r in both], w, label="Opus-4.8", color="#2563eb")
        ax.axhline(0.75, ls="--", c="#1a7f37", lw=1, label="pass 0.75")
        ax.set_xticks(x); ax.set_xticklabels(labs, rotation=60, ha="right", fontsize=7)
        ax.set_ylabel("hull-IoU (shape fidelity)"); ax.set_title("Objective shape fidelity (shapes both built)")
        ax.legend(fontsize=8); ax.set_ylim(0, 1)

    # (2) cost per shape
    ax = fig.add_subplot(2, 2, 2)
    wc = [r for r in rows if r["fable"]["cost"] is not None and r["opus"]["cost"] is not None]
    if wc:
        labs = [r["shape"] for r in wc]; x = np.arange(len(wc)); w = 0.4
        ax.bar(x - w / 2, [r["fable"]["cost"] for r in wc], w, label="Fable-5", color="#d97706")
        ax.bar(x + w / 2, [r["opus"]["cost"] for r in wc], w, label="Opus-4.8", color="#2563eb")
        ax.set_xticks(x); ax.set_xticklabels(labs, rotation=60, ha="right", fontsize=7)
        ax.set_ylabel("metered cost (USD)"); ax.set_title("Token cost per design (Fable = 2x/token tier)")
        ax.legend(fontsize=8)

    # (3) IoU vs cost scatter
    ax = fig.add_subplot(2, 2, 3)
    for m, col in (("fable", "#d97706"), ("opus", "#2563eb")):
        xs = [r[m]["cost"] for r in rows if r[m]["iou"] is not None and r[m]["cost"] is not None]
        ys = [r[m]["iou"] for r in rows if r[m]["iou"] is not None and r[m]["cost"] is not None]
        ax.scatter(xs, ys, c=col, label={"fable": "Fable-5", "opus": "Opus-4.8"}[m], s=45, alpha=0.8, edgecolors="k", linewidths=0.4)
    ax.set_xlabel("metered cost (USD)"); ax.set_ylabel("hull-IoU"); ax.set_title("Fidelity vs cost (upper-left = best value)")
    ax.axhline(0.75, ls="--", c="#1a7f37", lw=1); ax.legend(fontsize=8); ax.set_ylim(0, 1)

    # (4) summary text
    ax = fig.add_subplot(2, 2, 4); ax.axis("off")
    lines = ["SUMMARY (shapes where the metric applies)", ""]
    lines.append("Designs built:   Fable %d/%d    Opus %d/%d" % (fd, len(rows), od, len(rows)))
    if fi and oi:
        lines.append("Mean hull-IoU:   Fable %.3f      Opus %.3f" % (np.mean(fi), np.mean(oi)))
    if both:
        fw = sum(1 for r in both if r["fable"]["iou"] > r["opus"]["iou"] + 0.02)
        ow = sum(1 for r in both if r["opus"]["iou"] > r["fable"]["iou"] + 0.02)
        tie = len(both) - fw - ow
        lines.append("Fidelity head-to-head (n=%d): Fable %d / Opus %d / tie %d" % (len(both), fw, ow, tie))
    if fc and oc:
        lines.append(r"Total metered cost: Fable \$%.0f   Opus \$%.0f" % (sum(fc), sum(oc)))
        if fi and oi and np.mean(fc) and np.mean(oc):
            lines.append(r"Cost per IoU-point: Fable \$%.2f   Opus \$%.2f" %
                         (np.mean(fc) / max(np.mean(fi), 1e-6), np.mean(oc) / max(np.mean(oi), 1e-6)))
    lines += ["", "hull-IoU = PI convex-hull method (scripts/hull_fidelity.py):", "  full ball ~0.83, half-dome ~0.43, clean tube ~0.99.",
              "Un-routable shapes (big spheres, ellipsoids, vase) = no design", "  (DNAxiS routing limit, honest)."]
    ax.text(0.0, 1.0, "\n".join(lines), va="top", ha="left", fontsize=10, family="monospace")

    fig.tight_layout(rect=[0, 0, 1, 0.96])
    out = os.path.join(ROOT, "figures", "ab_fidelity_summary_%s.png" % TODAY)
    fig.savefig(out, dpi=130, bbox_inches="tight"); print("\nwrote", out)


if __name__ == "__main__":
    main()
