#!/usr/bin/env python3
"""Where do the models behave VERY differently on the SAME benchmark task?

Reads the completed A/B fidelity re-run (experiments/ab_test_fidelity/{fable,opus,sonnet})
and ranks shapes by cross-model DIVERGENCE along three independent axes:

  1. COST      — metered $ ratio (same prompt, wildly different spend)
  2. STRATEGY  — scaffold-length ratio (different bp = a different construction decision)
  3. FIDELITY  — hull-IoU gap (one model nails the shape, the other satisfices)

Writes figures/ab_divergence_<date>.png and prints a ranked table.
Run: python scripts/ab_divergence.py
"""
import os, sys, json, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design_infographic as di
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = di.ROOT
ROOTF = os.path.join(ROOT, "experiments", "ab_test_fidelity")
TODAY = datetime.date.today().isoformat()
CORPUS = {c["id"]: c for c in json.load(open(os.path.join(di.SCRIPTS, "ab_corpus.json")))}

FA, OP = "#d97706", "#2563eb"     # fable orange, opus blue


def fam(sid):
    for p in ("chimera", "sphere", "rect", "sheet", "cuboid", "box", "block", "bundle",
              "tube", "torus", "ellip", "poly", "sor", "letter", "feat", "organic", "vase"):
        if sid.startswith(p):
            return p
    return "other"


def gather():
    res = di.workflow_results_merged()
    rows = []
    ids = sorted(set(os.listdir(os.path.join(ROOTF, "fable"))) &
                 set(os.listdir(os.path.join(ROOTF, "opus"))))
    for sid in ids:
        meta = CORPUS.get(sid, {})
        rec = {"shape": sid, "cat": meta.get("category", fam(sid))}
        ok = True
        for m in ("fable", "opus"):
            d = os.path.join(ROOTF, m, sid)
            has = os.path.isfile(os.path.join(d, "design.top")) and \
                  os.path.isfile(os.path.join(d, "design.oxdna"))
            scaf = None
            if os.path.isfile(os.path.join(d, "design.top")):
                scaf, _ = di.scaffold_len_from_top(os.path.join(d, "design.top"))
            hi = di._hull_iou(d, sid, meta.get("target", {})) if has else None
            r = res.get((sid, m), {})
            rec[m] = {"design": has, "scaf": scaf, "iou": (hi[0] if hi else None),
                      "cost": r.get("cost_usd"), "tok": r.get("out_tokens")}
            ok = ok and has and scaf
        rec["both"] = ok
        rows.append(rec)
    return rows


def ratio(a, b):
    if not a or not b or a <= 0 or b <= 0:
        return None
    return max(a, b) / min(a, b)


def main():
    rows = gather()

    # ---- compute divergence metrics ----
    for r in rows:
        f, o = r["fable"], r["opus"]
        r["cost_ratio"] = ratio(f["cost"], o["cost"])
        r["scaf_ratio"] = ratio(f["scaf"], o["scaf"])
        r["tok_ratio"] = ratio(f["tok"], o["tok"])
        r["iou_gap"] = (abs(f["iou"] - o["iou"])
                        if (f["iou"] is not None and o["iou"] is not None) else None)
        r["cost_pricier"] = ("fable" if (f["cost"] or 0) > (o["cost"] or 0) else "opus")
        r["scaf_bigger"] = ("fable" if (f["scaf"] or 0) > (o["scaf"] or 0) else "opus")

    def top(key, n=12, need_both=False):
        c = [r for r in rows if r.get(key) is not None and (not need_both or r["both"])]
        return sorted(c, key=lambda r: r[key], reverse=True)[:n]

    cost_top = top("cost_ratio", 12)
    scaf_top = top("scaf_ratio", 12, need_both=True)
    iou_top = [r for r in rows if r["iou_gap"] is not None]
    iou_top = sorted(iou_top, key=lambda r: r["iou_gap"], reverse=True)[:12]

    # ---- console: the headline divergences ----
    print("\n=== BIGGEST COST DIVERGENCE (same prompt, metered $) ===")
    print("%-24s %-10s  Fable$   Opus$    ratio  pricier" % ("shape", "category"))
    for r in cost_top:
        print("%-24s %-10s  %6.2f   %6.2f   %4.1fx  %s" % (
            r["shape"][:24], r["cat"][:10], r["fable"]["cost"] or 0,
            r["opus"]["cost"] or 0, r["cost_ratio"], r["cost_pricier"]))
    print("\n=== BIGGEST STRATEGY DIVERGENCE (scaffold length ratio) ===")
    print("%-24s %-10s  Fable_nt  Opus_nt  ratio  bigger" % ("shape", "category"))
    for r in scaf_top:
        print("%-24s %-10s  %7d   %7d   %4.1fx  %s" % (
            r["shape"][:24], r["cat"][:10], r["fable"]["scaf"] or 0,
            r["opus"]["scaf"] or 0, r["scaf_ratio"], r["scaf_bigger"]))
    print("\n=== BIGGEST FIDELITY DIVERGENCE (hull-IoU gap) ===")
    print("%-24s %-10s  Fable_IoU Opus_IoU  gap" % ("shape", "category"))
    for r in iou_top:
        print("%-24s %-10s  %6.2f    %6.2f    %+.2f" % (
            r["shape"][:24], r["cat"][:10], r["fable"]["iou"], r["opus"]["iou"],
            r["fable"]["iou"] - r["opus"]["iou"]))

    # aggregate cost
    fc = [r["fable"]["cost"] for r in rows if r["fable"]["cost"]]
    oc = [r["opus"]["cost"] for r in rows if r["opus"]["cost"]]
    print("\nTotal metered cost: Fable $%.0f  Opus $%.0f  (mean $%.2f vs $%.2f, %.1fx)" %
          (sum(fc), sum(oc), np.mean(fc), np.mean(oc), np.mean(fc) / np.mean(oc)))

    # ================= FIGURE =================
    fig = plt.figure(figsize=(16, 9.5), facecolor="white")
    fig.suptitle("Where do the models behave VERY differently?  —  same benchmark task, "
                 "Fable-5 vs Opus-4.8  (%d shapes, %s)" % (len(rows), TODAY),
                 fontsize=15, fontweight="bold")

    # (A) cost scatter log-log
    axA = fig.add_subplot(2, 2, 1)
    for r in rows:
        f, o = r["fable"]["cost"], r["opus"]["cost"]
        if f and o:
            axA.scatter(o, f, s=34, c="#6b7280", alpha=0.55, edgecolors="white", linewidths=0.4, zorder=2)
    lim = [0.1, 30]
    axA.plot(lim, lim, "--", c="#9aa0a6", lw=1.2, zorder=1, label="equal cost")
    axA.plot(lim, [2 * x for x in lim], ":", c=FA, lw=1, zorder=1, label="Fable 2x")
    for r in cost_top[:7]:
        f, o = r["fable"]["cost"], r["opus"]["cost"]
        if f and o:
            axA.annotate(r["shape"].replace("__", "·")[:16], (o, f), fontsize=7.2,
                         color="#33373d", xytext=(3, 3), textcoords="offset points")
    axA.set_xscale("log"); axA.set_yscale("log")
    axA.set_xlim(lim); axA.set_ylim(lim)
    axA.set_xlabel("Opus  metered cost  (USD, log)"); axA.set_ylabel("Fable  metered cost  (USD, log)")
    axA.set_title("A. Cost per design — points above the dashed line: Fable pays more", fontsize=10.5, loc="left")
    axA.legend(fontsize=8, loc="lower right"); axA.grid(True, which="both", color="#eef0f2", lw=0.6)
    axA.set_axisbelow(True)

    # (B) cost-ratio bars
    axB = fig.add_subplot(2, 2, 2)
    cb = cost_top[::-1]
    y = np.arange(len(cb))
    axB.barh(y, [r["cost_ratio"] for r in cb],
             color=[FA if r["cost_pricier"] == "fable" else OP for r in cb])
    axB.set_yticks(y); axB.set_yticklabels([r["shape"].replace("__", "·")[:20] for r in cb], fontsize=7.5)
    for yi, r in zip(y, cb):
        axB.text(r["cost_ratio"] + 0.1, yi, "%.1fx" % r["cost_ratio"], va="center", fontsize=7.5)
    axB.set_xlabel("cost ratio (pricier / cheaper)")
    axB.set_title("B. Biggest $ gaps — orange = Fable pricier, blue = Opus pricier", fontsize=10.5, loc="left")
    axB.grid(True, axis="x", color="#eef0f2", lw=0.6); axB.set_axisbelow(True)
    for s in ("top", "right"): axB.spines[s].set_visible(False)

    # (C) scaffold-size divergence
    axC = fig.add_subplot(2, 2, 3)
    sb = scaf_top[::-1]
    y = np.arange(len(sb)); w = 0.4
    axC.barh(y - w / 2, [r["fable"]["scaf"] for r in sb], w, color=FA, label="Fable")
    axC.barh(y + w / 2, [r["opus"]["scaf"] for r in sb], w, color=OP, label="Opus")
    axC.set_yticks(y); axC.set_yticklabels([r["shape"].replace("__", "·")[:20] for r in sb], fontsize=7.5)
    axC.set_xlabel("scaffold length (nt)")
    axC.set_title("C. Strategy divergence — same shape, very different scaffold size", fontsize=10.5, loc="left")
    axC.legend(fontsize=8, loc="lower right"); axC.grid(True, axis="x", color="#eef0f2", lw=0.6)
    axC.set_axisbelow(True)
    for s in ("top", "right"): axC.spines[s].set_visible(False)

    # (D) fidelity gap paired
    axD = fig.add_subplot(2, 2, 4)
    ib = iou_top[::-1]
    y = np.arange(len(ib))
    for yi, r in zip(y, ib):
        f, o = r["fable"]["iou"], r["opus"]["iou"]
        axD.plot([min(f, o), max(f, o)], [yi, yi], c="#c9ccd1", lw=2, zorder=1)
        axD.scatter(f, yi, s=42, c=FA, zorder=3, label="Fable" if yi == 0 else None)
        axD.scatter(o, yi, s=42, c=OP, zorder=3, label="Opus" if yi == 0 else None)
    axD.set_yticks(y); axD.set_yticklabels([r["shape"].replace("__", "·")[:20] for r in ib], fontsize=7.5)
    axD.set_xlim(0.3, 1.0); axD.axvline(0.75, ls="--", c="#1a7f37", lw=1)
    axD.set_xlabel("hull-IoU (shape fidelity)")
    axD.set_title("D. Fidelity divergence — biggest IoU gaps (curved family)", fontsize=10.5, loc="left")
    axD.legend(fontsize=8, loc="lower left"); axD.grid(True, axis="x", color="#eef0f2", lw=0.6)
    axD.set_axisbelow(True)
    for s in ("top", "right"): axD.spines[s].set_visible(False)

    fig.tight_layout(rect=[0, 0, 1, 0.96])
    out = os.path.join(ROOT, "figures", "ab_divergence_%s.png" % TODAY)
    fig.savefig(out, dpi=135, bbox_inches="tight")
    print("\nwrote", out)


if __name__ == "__main__":
    main()
