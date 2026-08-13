"""Thermodynamic staple scoring (dG:50) — autobreak's ACTUAL objective, as a $0 scorer.

The as-built strain and the blunt domain-count metrics are surrogates; autobreak (Aksel-Douglas 2024)
scores each staple by its folding FREE ENERGY at 50 C (dG:50) and keeps the staple set with the best
total score. This implements a mean-field, sequence-independent version so the ROUTING (domain-length
topology) can be compared to autobreak on autobreak's own kind of objective, without confounding it with
the random sequence the lab assigns.

Per staple, over its binding domains (contiguous single-helix duplexes, from staple_eval.trace_staples):
  dG_hyb(50) ~= sum_domains ( DG_INIT + DG_BP * L )     # mean nearest-neighbor duplex energy at 50 C
  dG_loop    ~= LOOP * (n_domains - 1)                  # scaffold loop-closure entropy for multi-domain
A staple FOLDS at 50 C when dG_total < 0 (Tf > 50 C). A domain > 14 nt is an over-stabilization / kinetic
TRAP (autobreak optim_maxseq_length); a staple whose only domains are < ~4 nt is too weak to nucleate.
This correctly values a canonical 7-nt honeycomb domain (dG ~ -2.9 kcal/mol -> binds) — which the blunt
"under 8 nt" penalty wrongly punished.

thermo_cost = frac(staples that do NOT fold at 50 C) + frac(staples with a kinetic trap). Lower = better.
"""
from .staple_eval import trace_staples

# mean-field duplex thermodynamics at 50 C (323 K), Mg-adjusted averages (kcal/mol)
DG_BP = -0.9        # per base pair (dH~-8, dS~-22 cal/mol/K -> dG(323) ~ -0.9/bp)
DG_INIT = 3.4       # duplex initiation penalty per domain
LOOP = 2.5          # scaffold loop-closure entropy per additional domain
TRAP_LEN = 14       # domains longer than this are over-stabilized (kinetic trap)


def staple_dg50(domains):
    if not domains:
        return 0.0
    dg = sum(DG_INIT + DG_BP * max(0, L) for L in domains)
    dg += LOOP * max(0, len(domains) - 1)
    return dg


def thermo_report(design):
    oligos = trace_staples(design)
    if not oligos:
        return {"n_staples": 0, "thermo_cost": 1e9}
    n = len(oligos)
    n_fold = n_trap = 0
    dgs = []
    for o in oligos:
        dg = staple_dg50(o["domains"])
        dgs.append(dg)
        if dg < 0:
            n_fold += 1
        if any(d > TRAP_LEN for d in o["domains"]):
            n_trap += 1
    frac_nofold = (n - n_fold) / n
    frac_trap = n_trap / n
    return {
        "n_staples": n,
        "frac_fold_50C": round(n_fold / n, 3),
        "frac_trap": round(frac_trap, 3),
        "mean_dg50": round(sum(dgs) / n, 2),
        "thermo_cost": round(frac_nofold + frac_trap, 4),
    }
