"""
Cap-family leaderboard for the polyhedral-cap nested-chimera MD screen.
Reads batch_screen_results.jsonl (3e6 oxDNA DNA2 disassociation screen) and renders
a ranked horizontal bar chart, colored by verdict, distinguishing known cube/octa
nested caps from the novel polyhedron zoo. Output -> figures/.
"""
import json, os
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
rows = [json.loads(l) for l in open(os.path.join(HERE, "batch_screen_results.jsonl"))]

done = [r for r in rows if r["frac"] is not None]
failed = [r for r in rows if r["frac"] is None]
done.sort(key=lambda r: r["frac"])  # most stable first

def clean(n):
    return n.replace("chimera_", "").replace("_v19_v16_v17", "")
def is_known(n):  # cube/octa nested caps already validated at 1e7 (lesson #207)
    return ("nested_cube" in n) or ("nested_octa" in n)

names = [clean(r["name"]) for r in done]
fracs = [100 * r["frac"] for r in done]

def vcolor(f):
    return "#2ca02c" if f <= 10 else ("#e8a33d" if f <= 30 else "#d1495b")
colors = [vcolor(f) for f in fracs]

fig, ax = plt.subplots(figsize=(11.5, 13.5))
y = range(len(done))
bars = ax.barh(list(y), fracs, color=colors, edgecolor="black", linewidth=0.5)
# mark known cube/octa nested designs with a hatch so novel caps stand out
for b, r in zip(bars, done):
    if is_known(r["name"]):
        b.set_hatch("////"); b.set_alpha(0.55)

ax.set_yticks(list(y))
ax.set_yticklabels(names, fontsize=8)
ax.invert_yaxis()  # most stable on top
ax.set_xlabel("staples disassociated at 3e6 steps  (%)  —  lower = more stable", fontsize=11)
ax.set_xlim(0, 52)

# verdict bands
ax.axvline(10, color="#2ca02c", lw=1.2, ls="--")
ax.axvline(30, color="#d1495b", lw=1.2, ls="--")
ax.axvspan(0, 10, color="#2ca02c", alpha=0.06)
ax.axvspan(10, 30, color="#e8a33d", alpha=0.06)
ax.axvspan(30, 52, color="#d1495b", alpha=0.06)
ax.text(10, -1.1, "STABLE", color="#2ca02c", fontsize=8.5, ha="center", fontweight="bold")
ax.text(20, -1.1, "MARGINAL", color="#b9791f", fontsize=8.5, ha="center", fontweight="bold")
ax.text(41, -1.1, "UNSTABLE", color="#d1495b", fontsize=8.5, ha="center", fontweight="bold")
# known cube/octa nested sweet-spot reference (lesson #207: ~11.7-12%)
ax.axvline(12, color="0.35", lw=0.9, ls=":")
ax.text(12.3, len(done) - 1.5, "cube/octa\nnested bar\n(~12%, #207)", fontsize=7.2, color="0.3", va="bottom")

# annotate frac on each bar
for yi, f in zip(y, fracs):
    ax.text(f + 0.5, yi, f"{f:.1f}", va="center", fontsize=7, color="0.25")

n_stable = sum(f <= 10 for f in fracs)
n_marg = sum(10 < f <= 30 for f in fracs)
n_unst = sum(f > 30 for f in fracs)
ax.set_title("Polyhedral-cap nested-chimera stability screen  —  oxDNA DNA2, 3e6 steps, RunPod\n"
             f"{len(done)} caps screened (cube/octa hatched = known, #207);  "
             f"{n_stable} STABLE · {n_marg} MARGINAL · {n_unst} UNSTABLE;  "
             f"{len(failed)} >13.4k nt GPU-mem-limited",
             fontsize=11)

legend = [Patch(fc="#2ca02c", ec="k", label="STABLE (≤10%)"),
          Patch(fc="#e8a33d", ec="k", label="MARGINAL (10–30%)"),
          Patch(fc="#d1495b", ec="k", label="UNSTABLE (>30%)"),
          Patch(fc="0.7", ec="k", hatch="////", label="known cube/octa nested (#207)")]
ax.legend(handles=legend, loc="lower right", fontsize=9, framealpha=0.96)

note = ("Validation: this 3e6 screen reproduces the lesson #207 1e7 values for all 13 known\n"
        "nested cube/octa designs to within 1–4 pp → reliable triage. Best NOVEL caps "
        "(tetrakis\nhexahedron 11.8%, J43 12.8%, J34 orthobirotunda 13.7%) rival the cube/octa bar.")
ax.text(0.985, 0.30, note, transform=ax.transAxes, va="top", ha="right", fontsize=8,
        bbox=dict(boxstyle="round,pad=0.4", fc="#eef5ff", ec="#3b6fb0", lw=0.9))

fig.tight_layout()
out = os.path.join(ROOT, "figures", "polyhedron_zoo_screen_2026-06-01.png")
fig.savefig(out, dpi=150)
print("WROTE", out)
print(f"STABLE={n_stable} MARGINAL={n_marg} UNSTABLE={n_unst} FAILED={len(failed)}")
print("FAILED (GPU-mem >13.4k nt):", ", ".join(clean(r["name"]) for r in failed))
