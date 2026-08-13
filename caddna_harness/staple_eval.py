"""Score a STAPLED cadnano design's staple set — the common, algorithm-agnostic metric both the
autobreak baseline and any native challenger are judged by.

The staple set is what a break/crossover algorithm actually decides: where the nicks fall (staple
lengths) and where the crossovers sit (how many, how the staple weaves between helices). This module
traces the `stap` linked-list into oligos and reports:

  * length distribution — n_staples, avg_len, off_target_abs_mean (mean |len - target|), and the
    counts that matter for foldability: short_under_18 (weak/aborted binding) and long_over_50
    (folds poorly), plus min/max.
  * crossover count — inter-helix links in the staple layer (the "and crossovers" half).
  * proxy_cost — a single scalar (LOWER is better) that stands in for foldability between MD runs:
    the mean length error plus heavy penalties for short staples and lighter ones for long staples,
    per staple so designs of different size compare fairly.

proxy_cost is only a PROXY; the loop's real arbiter is MD (staple_md), but this is the free,
deterministic signal every head-to-head can use every iteration.
"""
EMPTY = [-1, -1, -1, -1]

# per-staple penalty weights for the proxy scalar (short staples hurt far more than long ones —
# a <18 nt staple barely binds, an over-long one just folds sloppily). Tunable, but fixed here so the
# proxy is a STABLE yardstick the challenger can't game by moving the goalposts.
_W_SHORT = 6.0
_W_LONG = 2.0


def trace_staples(design):
    """Trace the `stap` arrays into oligos. Returns list of dicts: {length, n_crossovers, circular}.
    An oligo is a maximal 5'->3' chain; linear oligos start at a base with no 5' neighbour."""
    seg = {}
    starts = []
    for v in design["vstrands"]:
        num = v["num"]
        for i, e in enumerate(v["stap"]):
            if e == EMPTY:
                continue
            seg[(num, i)] = e
            if e[0] < 0 or e[1] < 0:                 # no 5' neighbour -> linear-oligo start
                starts.append((num, i))
    oligos, seen = [], set()

    def _walk(start):
        chain, cur = [], start
        while cur in seg and cur not in seen:
            seen.add(cur)
            chain.append(cur)
            e = seg[cur]
            cur = (e[2], e[3]) if (e[2] >= 0 and e[3] >= 0) else None
        return chain

    for s in starts:
        ch = _walk(s)
        if ch:
            oligos.append((ch, False))
    for k in seg:                                    # circular remainder
        if k not in seen:
            ch = _walk(k)
            if ch:
                oligos.append((ch, True))

    out = []
    for chain, circular in oligos:
        xo = sum(1 for a in range(len(chain))
                 if (a + 1 < len(chain) or circular) and chain[a][0] != chain[(a + 1) % len(chain)][0])
        # binding domains: maximal runs of the chain on ONE helix (num), split at crossovers. Domain
        # length is what sets a staple's local duplex stability (autobreak: max 14 nt, floor ~8 nt).
        domains, run, prev = [], 0, None
        for (num, _idx) in chain:
            if num == prev:
                run += 1
            else:
                if run:
                    domains.append(run)
                run = 1; prev = num
        if run:
            domains.append(run)
        out.append({"length": len(chain), "n_crossovers": xo, "circular": circular, "domains": domains})
    return out


def domain_report(design):
    """Staple-DOMAIN topology signal (the thermodynamic-canon axis the as-built strain model can't see).
    A domain is a contiguous staple:scaffold duplex on one helix; its length sets local stability.

    Reports the domain-length distribution + violations of the established rules: max continuous domain
    14 nt (over-stabilized), shortest-domain floor ~8 nt (too weak to nucleate), and the 14-7-14 defect
    motif (two ~14 nt domains flanking a ~7 nt bridge). domain_cost aggregates the violations per staple
    (lower = healthier domain structure), so the lab can select against them without MD."""
    oligos = trace_staples(design)
    all_domains = [d for o in oligos for d in o["domains"]]
    n = len(all_domains)
    if not n:
        return {"n_domains": 0, "domain_cost": 1e9}
    over14 = sum(1 for d in all_domains if d > 14)
    under8 = sum(1 for d in all_domains if d < 8)
    motif = 0
    for o in oligos:
        ds = o["domains"]
        for k in range(1, len(ds) - 1):
            if ds[k - 1] >= 12 and 6 <= ds[k] <= 8 and ds[k + 1] >= 12:
                motif += 1
    n_stap = max(1, len(oligos))
    cost = round((over14 + under8 + 2.0 * motif) / n_stap, 4)
    return {
        "n_domains": n, "n_staples": len(oligos),
        "max_domain": max(all_domains), "min_domain": min(all_domains),
        "mean_domain": round(sum(all_domains) / n, 1),
        "over_14nt": over14, "under_8nt": under8, "motif_14_7_14": motif,
        "domain_cost": cost,
    }


def staple_metrics(design, target_bp=42, min_len=18, max_len=50):
    """Full metric dict for a stapled design + a scalar proxy_cost (lower better)."""
    oligos = trace_staples(design)
    lens = sorted(o["length"] for o in oligos)
    n = len(lens)
    if not n:
        return {"n_staples": 0, "avg_len": 0, "off_target_abs_mean": 0, "short_under_18": 0,
                "long_over_50": 0, "min_len": 0, "max_len": 0, "n_crossovers": 0,
                "circular": 0, "proxy_cost": 1e9, "target_bp": target_bp}
    short = sum(1 for l in lens if l < min_len)
    long_ = sum(1 for l in lens if l > max_len)
    off = sum(abs(l - target_bp) for l in lens) / n
    proxy = off + _W_SHORT * (short / n) * target_bp + _W_LONG * (long_ / n) * target_bp
    return {
        "n_staples": n,
        "avg_len": round(sum(lens) / n, 1),
        "off_target_abs_mean": round(off, 2),
        "short_under_18": short,
        "long_over_50": long_,
        "min_len": lens[0], "max_len": lens[-1],
        "n_crossovers": sum(o["n_crossovers"] for o in oligos),
        "circular": sum(1 for o in oligos if o["circular"]),
        "proxy_cost": round(proxy, 3),
        "target_bp": target_bp,
    }


def compare(metrics_a, metrics_b, label_a="A", label_b="B"):
    """Head-to-head verdict on proxy_cost. Returns {winner, margin, ...}."""
    ca, cb = metrics_a["proxy_cost"], metrics_b["proxy_cost"]
    winner = label_a if ca < cb else (label_b if cb < ca else "tie")
    return {"winner": winner, "cost_%s" % label_a: ca, "cost_%s" % label_b: cb,
            "margin": round(abs(ca - cb), 3)}
