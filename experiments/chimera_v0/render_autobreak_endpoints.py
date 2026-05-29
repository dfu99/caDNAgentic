#!/usr/bin/env python3
"""AFK64-AB: 3-way comparison — R9_nested_cube baseline vs autobreak ml=0/ml=5.

Three full 1e7 CUDA DNA2 MD runs on RunPod:
  (a) R9_nested_cube — no autobreak                          baseline
  (b) + autobreak ml=0 t=42 (breaks at xover allowed)         PI hp endpoint A
  (c) + autobreak ml=5 t=42 (must stay 5 bases from xover)    PI hp endpoint B

Two metrics per panel:
  % staples disassociated  (the usual verdict — but topology-dependent)
  % staple-NT mass shed    (invariant under autobreak's denominator change)
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt

REPO = Path(__file__).resolve().parent.parent.parent
FIG = REPO / "figures"
ITER = REPO / "experiments" / "chimera_v0" / "iterations"


SPECS = [
    {
        "json": ITER / "chimera_R9_nested_cube_v19" / "md_pi" / "disassoc_1e7.json",
        "panel": "nested_cube_R9_md_1e7_2026-05-28_initial_vs_final.png",
        "label": "(a) baseline (no autobreak)",
        "color": "tab:gray",
    },
    {
        "json": ITER / "chimera_R9_nested_cube_v19_ab_sweep" / "ml0_t42" / "md_pi" / "disassoc_1e7.json",
        "panel": "R9_nested_ab_ml0_t42_md_1e7_2026-05-29_initial_vs_final.png",
        "label": "(b) autobreak ml=0 t=42\n(breaks at xover ALLOWED)",
        "color": "tab:green",
    },
    {
        "json": ITER / "chimera_R9_nested_cube_v19_ab_sweep" / "ml5_t42" / "md_pi" / "disassoc_1e7.json",
        "panel": "R9_nested_ab_ml5_t42_md_1e7_2026-05-29_initial_vs_final.png",
        "label": "(c) autobreak ml=5 t=42\n(5 bases from xover REQUIRED)",
        "color": "tab:red",
    },
]


def metrics_from(json_path):
    d = json.loads(Path(json_path).read_text())
    per = d["final"]["per_staple"]
    total_nt = sum(v["n_nt"] for v in per.values())
    shed_nt = sum(v["n_nt"] for v in per.values() if v["disassociated"])
    n_off = sum(1 for v in per.values() if v["disassociated"])
    n_st = len(per)
    return {
        "n_off": n_off, "n_st": n_st,
        "frac_staples": n_off / n_st if n_st else 0,
        "shed_nt": shed_nt, "total_nt": total_nt,
        "frac_nt": shed_nt / total_nt if total_nt else 0,
        "avg_len": total_nt / n_st if n_st else 0,
    }


def main():
    # 1 row of trajectory panels + 1 row of bars
    fig = plt.figure(figsize=(15, 9))
    gs = fig.add_gridspec(2, 3, height_ratios=[2.4, 1])

    for i, spec in enumerate(SPECS):
        ax = fig.add_subplot(gs[0, i])
        p = FIG / spec["panel"]
        if p.exists():
            ax.imshow(mpimg.imread(p))
        else:
            ax.text(0.5, 0.5, f"missing\n{spec['panel']}",
                    ha="center", va="center")
        ax.set_title(spec["label"], fontsize=11, color=spec["color"], fontweight="bold")
        ax.axis("off")

    # Bar chart row
    labels = [s["label"].split("\n")[0] for s in SPECS]
    colors = [s["color"] for s in SPECS]
    metrics = [metrics_from(s["json"]) for s in SPECS]

    ax_s = fig.add_subplot(gs[1, 0])
    ax_n = fig.add_subplot(gs[1, 1])
    ax_t = fig.add_subplot(gs[1, 2])

    x = list(range(len(SPECS)))
    bars_s = ax_s.bar(x, [m["frac_staples"] * 100 for m in metrics], color=colors)
    ax_s.set_xticks(x); ax_s.set_xticklabels(["base", "ml=0", "ml=5"], fontsize=9)
    ax_s.set_ylabel("% staples disassociated")
    ax_s.set_title("(d) % staples — topology-dependent (denominator inflates with autobreak)", fontsize=10)
    ax_s.axhline(10, ls="--", color="#888", lw=1)
    for xi, m in zip(x, metrics):
        ax_s.text(xi, m["frac_staples"]*100 + 0.5,
                  f'{m["n_off"]}/{m["n_st"]}', ha="center", fontsize=9)
    ax_s.set_ylim(0, 17)
    ax_s.text(1.95, 10.4, "STABLE ≤10%", fontsize=8, color="#666", ha="right")

    bars_n = ax_n.bar(x, [m["frac_nt"] * 100 for m in metrics], color=colors)
    ax_n.set_xticks(x); ax_n.set_xticklabels(["base", "ml=0", "ml=5"], fontsize=9)
    ax_n.set_ylabel("% staple-NT mass shed")
    ax_n.set_title("(e) % shed-NT mass — INVARIANT under autobreak (the real metric)",
                   fontsize=10, fontweight="bold")
    ax_n.axhline(10, ls="--", color="#888", lw=1)
    for xi, m in zip(x, metrics):
        ax_n.text(xi, m["frac_nt"]*100 + 0.4,
                  f'{m["shed_nt"]}/{m["total_nt"]}', ha="center", fontsize=9)
    ax_n.set_ylim(0, 17)

    # Avg staple length
    ax_t.bar(x, [m["avg_len"] for m in metrics], color=colors)
    ax_t.set_xticks(x); ax_t.set_xticklabels(["base", "ml=0", "ml=5"], fontsize=9)
    ax_t.set_ylabel("avg staple length (nt)")
    ax_t.set_title("(f) avg staple length", fontsize=10)
    for xi, m in zip(x, metrics):
        ax_t.text(xi, m["avg_len"] + 1, f'{m["avg_len"]:.1f}', ha="center", fontsize=9)
    ax_t.set_ylim(0, max(m["avg_len"] for m in metrics) * 1.2)

    fig.suptitle(
        "AFK64-AB — autobreak hp sweep on R9_nested_cube (1e7 CUDA DNA2, RunPod RTX 2000 Ada)\n"
        "% staples drops to STABLE under autobreak (denominator inflates 67→116) — but shed-NT mass shows ml=5 is WORSE than baseline\n"
        "(ml=0: same 10.7%; ml=5: 12.1%) — forcing legs around xovers ADDS shedding. autobreak hp does not rescue the geometric mismatch.",
        fontsize=12, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    out = FIG / "afk64_autobreak_endpoints_2026-05-29.png"
    fig.savefig(out, dpi=130)
    print(f"figure -> {out}")


if __name__ == "__main__":
    main()
