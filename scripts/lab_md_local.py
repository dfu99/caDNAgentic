#!/usr/bin/env python
"""lab_md_local.py — LOCAL CPU oxDNA MD validation for the virtual lab (when the GPU pod is down).

The as-built strain surrogate has a DEGENERATE direction: removing crossovers lowers strain but makes
the structure floppy — invisible to any static geometric model. This runs a short local oxDNA MD and
measures what the surrogate can't: Rg GROWTH (a floppy/under-braced design swells under MD) and relaxed
backbone-bond strain. It is the physical arbiter that distinguishes a real routing improvement from a
surrogate artifact.

  python scripts/lab_md_local.py --policies policies.json --design 6x252 --steps 150000 --out md.json
"""
import argparse, json, math, os, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from caddna_harness import cadnano_generate as cg, cadnano_staples as cs, cadnano_oxdna as cox
from caddna_harness.staple_md import _conf_positions, _rg, _bond_frac_gt1nm

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OXDNA = os.path.join(REPO, ".repos", "oxDNA", "build", "bin", "oxDNA")
BUNDLES = {"6x252": (6, 252), "8x294": (8, 294), "10x336": (10, 336)}
_DEF = {"target_bp": 42, "min_leg": 3, "min_seg": 18, "max_seg": 49, "edge_margin": 11, "xover_period": 21}

_INPUT = """backend = CPU
interaction_type = DNA2
sim_type = MD
salt_concentration = 0.5
verlet_skin = 0.05
max_backbone_force = 5
max_backbone_force_far = 1
T = 300K
dt = 0.003
thermostat = john
diff_coeff = 0.5
newtonian_steps = 103
steps = {steps}
conf_file = design.oxdna
topology = design.top
lastconf_file = relax_last.conf
trajectory_file = traj.dat
energy_file = energy.dat
restart_step_counter = 1
refresh_vel = 1
time_scale = linear
print_conf_interval = {pci}
print_energy_every = {pci}
max_io = 100.
"""


def _local_md(design, work, steps):
    os.makedirs(work, exist_ok=True)
    cox.cadnano_to_oxdna(design, work, bp_per_turn=None)
    top = os.path.join(work, "cadnano.top"); conf = os.path.join(work, "cadnano.oxdna")
    os.rename(top, os.path.join(work, "design.top")); os.rename(conf, os.path.join(work, "design.oxdna"))
    top = os.path.join(work, "design.top"); conf = os.path.join(work, "design.oxdna")
    with open(os.path.join(work, "input"), "w") as f:
        f.write(_INPUT.format(steps=int(steps), pci=max(1, steps // 4)))
    try:
        subprocess.run([OXDNA, "input"], cwd=work, capture_output=True, timeout=5400)
    except subprocess.TimeoutExpired:
        pass
    relaxed = os.path.join(work, "relax_last.conf")
    if not os.path.exists(relaxed) or os.path.getsize(relaxed) < 100:
        return {"ok": False, "note": "no relaxed conf"}
    rg0 = _rg(_conf_positions(conf)); rg1 = _rg(_conf_positions(relaxed))
    return {"ok": True, "rg_initial": round(rg0, 2), "rg_final": round(rg1, 2),
            "rg_growth": round((rg1 / rg0 - 1.0) if rg0 else 0, 4),
            "relaxed_frac_gt1nm": round(_bond_frac_gt1nm(top, relaxed), 4)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--policies", required=True); ap.add_argument("--design", default="6x252")
    ap.add_argument("--steps", type=int, default=150000); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    n, L = BUNDLES[a.design]
    pols = json.load(open(a.policies))
    out = []
    for p in pols:
        pol = {**_DEF, **{k: v for k, v in p.items() if k != "label"}}
        scaf = cg.honeycomb_rectangle(n, L)
        cs.add_staples(scaf, target_bp=pol["target_bp"], min_leg=pol["min_leg"], min_seg=pol["min_seg"],
                       max_seg=pol["max_seg"], edge_margin=pol["edge_margin"],
                       xover_period=pol["xover_period"], max_domain=pol.get("max_domain"))
        md = _local_md(scaf, tempfile.mkdtemp(), a.steps)
        out.append({"label": p.get("label", ""), "policy": pol, "md": md})
        print(json.dumps({"label": p.get("label"), "md": md}), flush=True)
    out.sort(key=lambda r: r["md"].get("rg_growth", 9) if r["md"].get("ok") else 9)
    json.dump({"design": a.design, "steps": a.steps, "ranked_by_rg_growth": out}, open(a.out, "w"), indent=2)
    if all(r["md"].get("ok") for r in out) and len(out) >= 2:
        best, worst = out[0], out[-1]
        print("MD VERDICT: best fold (lowest rg_growth) = %s (rg_growth %.4f) vs %s (%.4f)" % (
            best["label"], best["md"]["rg_growth"], worst["label"], worst["md"]["rg_growth"]))


if __name__ == "__main__":
    main()
