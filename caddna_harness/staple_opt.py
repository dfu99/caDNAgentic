"""The native CHALLENGER to autobreak: a parameterized nick + crossover placement policy, plus a
self-improving search over its parameters.

autobreak (PNAS) is Dijkstra-optimal for its own staple-length objective GIVEN a fixed crossover set
(it only breaks). The room to beat it is to move the crossovers too, and to be judged by folding
quality rather than length variance alone. This module wraps caddna_harness.cadnano_staples (which
already lays antiparallel staples + phase-optimized periodic crossovers + a target-length breaker) as a
POLICY with tunable knobs, and searches that policy space (evolutionary hill-climb) to minimize a cost
(the free length proxy in the inner loop; MD folding quality supplied by the caller as the arbiter).

A "policy" is a dict of knobs:
    target_bp     staple target length          (nick placement)
    min_leg       min bases from a crossover to a nick
    min_seg/max_seg   staple length window
    edge_margin   keep crossovers this far from run boundaries
    xover_period  inter-helix crossover spacing  (crossover placement)

optimize() returns the best policy found + its metrics + the stapled design.
"""
import copy as _copy

from . import cadnano_staples as _cs
from . import staple_eval as _se

# search space: (low, high, is_int) per knob
PARAM_SPACE = {
    "target_bp":    (26, 49, True),
    "min_leg":      (2, 5, True),
    "min_seg":      (14, 22, True),
    "max_seg":      (44, 56, True),
    "edge_margin":  (5, 13, True),
    "xover_period": (14, 28, True),
}
DEFAULT_POLICY = {"target_bp": 42, "min_leg": 3, "min_seg": 18, "max_seg": 49,
                  "edge_margin": 9, "xover_period": 21}


def _clip(v, lo, hi):
    return max(lo, min(hi, v))


def random_policy(rng):
    return {k: (rng.randint(lo, hi) if is_int else rng.uniform(lo, hi))
            for k, (lo, hi, is_int) in PARAM_SPACE.items()}


def mutate(policy, rng, rate=0.5):
    """Perturb ~half the knobs by a small step (evolutionary self-improvement)."""
    p = dict(policy)
    for k, (lo, hi, is_int) in PARAM_SPACE.items():
        if rng.random() < rate:
            step = max(1, round((hi - lo) * 0.15))
            p[k] = _clip(policy[k] + rng.randint(-step, step), lo, hi)
    if p["max_seg"] <= p["min_seg"] + 8:              # keep a sane length window
        p["max_seg"] = p["min_seg"] + 8
    return p


def generate(scaffold_design, policy):
    """Apply a policy to a SCAFFOLD-ONLY design -> a fully stapled design (does not mutate input)."""
    d = _copy.deepcopy(scaffold_design)
    _cs.add_staples(d, target_bp=policy["target_bp"], min_leg=policy["min_leg"],
                    min_seg=policy["min_seg"], max_seg=policy["max_seg"],
                    edge_margin=policy["edge_margin"], xover_period=policy["xover_period"])
    return d


def evaluate(scaffold_design, policy, target_bp=42, cost_fn=None):
    """Generate with `policy` and score. Default cost = staple_eval.proxy_cost (free length proxy);
    pass cost_fn(design)->float to judge by MD folding quality instead (the real arbiter)."""
    d = generate(scaffold_design, policy)
    metrics = _se.staple_metrics(d, target_bp=target_bp)
    cost = cost_fn(d) if cost_fn else metrics["proxy_cost"]
    return d, metrics, cost


def optimize(scaffold_design, target_bp=42, n_iter=40, rng=None, cost_fn=None, seed_policies=None):
    """Evolutionary hill-climb over the policy space. Returns
    {best_policy, best_cost, best_metrics, history}. cost_fn (design->float) overrides the length proxy
    so the SAME search can optimize MD folding quality when the caller supplies an MD scorer."""
    import random as _random
    rng = rng or _random.Random(0)
    pop = list(seed_policies or [])
    pop.append(dict(DEFAULT_POLICY))
    while len(pop) < 6:
        pop.append(random_policy(rng))

    def score(pol):
        _d, m, c = evaluate(scaffold_design, pol, target_bp=target_bp, cost_fn=cost_fn)
        return c, m

    scored = [(score(p), p) for p in pop]
    best = min(scored, key=lambda t: t[0][0])
    history = [{"iter": 0, "cost": best[0][0], "policy": best[1]}]
    for it in range(1, n_iter + 1):
        parent = best[1] if rng.random() < 0.7 else rng.choice(scored)[1]
        child = mutate(parent, rng)
        (c, m) = score(child)
        if c < best[0][0]:
            best = ((c, m), child)
            history.append({"iter": it, "cost": c, "policy": child, "metrics": m})
        scored.append(((c, m), child))
        scored = sorted(scored, key=lambda t: t[0][0])[:8]      # keep the elite
    (best_cost, best_metrics), best_policy = best
    _d, best_metrics2, _c = evaluate(scaffold_design, best_policy, target_bp=target_bp, cost_fn=cost_fn)
    return {"best_policy": best_policy, "best_cost": round(best_cost, 3),
            "best_metrics": best_metrics2, "history": history, "n_evaluated": len(scored)}
