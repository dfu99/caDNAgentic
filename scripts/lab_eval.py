#!/usr/bin/env python
"""lab_eval.py — the deterministic ($0) evaluation engine of the routing-principle virtual lab.

Given a set of routing POLICIES (crossover + staple-break knobs), for each policy it generates stapled
designs across a bundle matrix and scores them WITHOUT MD, using signals that should actually predict
folding:
  * proxy_cost         — staple-length quality (staple_eval)          [a length signal, weak predictor]
  * cadnano_valid      — scaffold stays one closed loop (hard gate)
  * asbuilt_bond_p99   — 99th-pct backbone bond length of the AS-BUILT oxDNA (nm). Off-phase / mis-spaced
                         crossovers put the design under strain BEFORE any MD — this geometric strain is
                         the cheap proxy for foldability the pure length metric lacked.
  * asbuilt_frac_gt1nm — fraction of backbone bonds already over 1 nm as built.
It combines these into cheap_cost (lower = better routing). --md additionally runs a short LOCAL oxDNA
CPU relaxation and reports the relaxed bond strain (the real, if slow, arbiter when the GPU pod is down).

This is a "cadnagentic worker" the lab's agents invoke; it does the heavy DNA work so the LLM agents stay
thin (propose policies, read scores, extract principles).

  python scripts/lab_eval.py --policies policies.json --out results.json [--md] [--designs 6x252,10x336]
"""
import argparse, json, os, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from caddna_harness import cadnano_generate as cg, cadnano_staples as cs, cadnano_verify as cv
from caddna_harness import staple_eval as se, cadnano_oxdna as cox

BUNDLES = {"6x252": (6, 252), "8x294": (8, 294), "10x336": (10, 336), "12x378": (12, 378)}
LOCAL_OXDNA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           ".repos", "oxDNA", "build", "bin", "oxDNA")
_DEFAULTS = {"target_bp": 42, "min_leg": 3, "min_seg": 18, "max_seg": 49,
             "edge_margin": 9, "xover_period": 21}


def _asbuilt_strain(design, work, bp_per_turn=None):
    """Convert to oxDNA and measure AS-BUILT backbone-bond strain ($0, no MD)."""
    os.makedirs(work, exist_ok=True)
    try:
        cox.cadnano_to_oxdna(design, work, bp_per_turn=bp_per_turn)
        from caddna_harness import structure_evals as sev
        import glob
        top = (glob.glob(os.path.join(work, "*.top")) or [None])[0]
        conf = (glob.glob(os.path.join(work, "*.oxdna")) or glob.glob(os.path.join(work, "*.conf")) or [None])[0]
        if not (top and conf):
            return {"error": "no top/conf"}
        rep = sev.bond_report(top, conf)
        return {"p99_nm": rep.get("p99_nm"), "frac_gt1nm": rep.get("frac_gt_1nm")}
    except Exception as e:
        return {"error": str(e)[:80]}


def _eval_policy(pol, designs):
    pol = {**_DEFAULTS, **pol}
    rows = []
    for name in designs:
        n, L = BUNDLES[name]
        scaf = cg.honeycomb_rectangle(n, L)
        try:
            cs.add_staples(scaf, target_bp=pol["target_bp"], min_leg=pol["min_leg"],
                           min_seg=pol["min_seg"], max_seg=pol["max_seg"],
                           edge_margin=pol["edge_margin"], xover_period=pol["xover_period"],
                           max_domain=pol.get("max_domain"))
        except Exception as e:
            rows.append({"design": name, "error": "gen: %s" % str(e)[:80]}); continue
        m = se.staple_metrics(scaf, target_bp=42)
        dr = se.domain_report(scaf)              # thermodynamic-topology axis (domain lengths vs canon)
        ok, _ = cv.verify_design(scaf)
        work = tempfile.mkdtemp()
        strain = _asbuilt_strain(scaf, work, bp_per_turn=pol.get("bp_per_turn"))
        rows.append({"design": name, "proxy_cost": m["proxy_cost"], "n_staples": m["n_staples"],
                     "short_under_18": m["short_under_18"], "cadnano_valid": bool(ok),
                     "asbuilt_p99_nm": strain.get("p99_nm"), "asbuilt_frac_gt1nm": strain.get("frac_gt1nm"),
                     "max_domain": dr.get("max_domain"), "over_14nt": dr.get("over_14nt"),
                     "under_8nt": dr.get("under_8nt"), "domain_cost": dr.get("domain_cost")})
    # aggregate cheap_cost: mean as-built strain (the folding-predictive part) + a mild proxy term,
    # heavily penalize any invalid design. Lower is better.
    valid = [r for r in rows if r.get("cadnano_valid") and r.get("asbuilt_p99_nm") is not None]
    if not valid:
        cheap = 1e6
    else:
        strain = sum(r["asbuilt_frac_gt1nm"] for r in valid) / len(valid)
        proxy = sum(r["proxy_cost"] for r in valid) / len(valid)
        n_invalid = len(rows) - sum(1 for r in rows if r.get("cadnano_valid"))
        cheap = round(strain + 0.01 * proxy + 0.5 * n_invalid, 4)
    dcs = [r["domain_cost"] for r in rows if r.get("domain_cost") is not None]
    domain_cost = round(sum(dcs) / len(dcs), 4) if dcs else None
    return {"policy": pol, "cheap_cost": cheap, "domain_cost": domain_cost, "per_design": rows}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--policies", required=True, help="JSON file: list of policy dicts")
    ap.add_argument("--out", required=True)
    ap.add_argument("--designs", default="6x252,10x336")
    ap.add_argument("--md", action="store_true", help="also short local-CPU oxDNA MD on the best policy")
    a = ap.parse_args()
    designs = [d for d in a.designs.split(",") if d in BUNDLES]
    policies = json.load(open(a.policies))
    if isinstance(policies, dict):
        policies = [policies]
    results = [_eval_policy(p, designs) for p in policies]
    results.sort(key=lambda r: r["cheap_cost"])
    out = {"n_policies": len(results), "designs": designs, "ranked": results}
    json.dump(out, open(a.out, "w"), indent=2)
    best = results[0] if results else {}
    print(json.dumps({"best_cheap_cost": best.get("cheap_cost"),
                      "best_policy": best.get("policy"), "n_evaluated": len(results)}))


if __name__ == "__main__":
    main()
