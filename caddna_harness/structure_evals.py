"""Physical-integrity evals for a built oxDNA design — the checks that shape-fidelity does NOT do.

Shape fidelity (hull-IoU / EGI facet gate) asks "does the point cloud have the right OUTLINE?". It can
pass a design that is geometrically the right shape but PHYSICALLY unsound — over-stretched backbone
bonds, frayed helices, or a structure that flies apart under the gentlest MD. These evals close that gap:

  1. bond_report   — backbone bond lengths. A healthy oxDNA backbone bond is ~0.6-0.7 nm; an intra-helix
                     step is the ~0.34 nm axial rise; a crossover should be <=~1 nm. A SYSTEMATIC tail of
                     >1 nm bonds (p99, frac>1nm) means over-stretched connections that will snap.
  2. helix_report  — strand stability: within a strand the backbone should be locally smooth/helical.
                     A frayed or exploded strand shows erratic bond lengths (high CV) and kinks (large
                     turn angles between consecutive backbone segments).
  3. md_stability  — the decisive one: run the design through light MD and check it did NOT come apart.
                     Radius of gyration should be roughly preserved; a big expansion = falling apart.

Units: oxDNA length unit = 0.8518 nm. Backbone site = com + (-0.4)*a1 (oxDNA POS_BACK).
Thresholds are heuristics calibrated on the native corpus (a healthy solid: bond p99 ~1.1 nm, MD Rg
growth <5%); they are reported alongside the raw numbers so a caller can re-judge.
"""
import os
import math
import numpy as np

NM = 0.8518
POS_BACK = -0.4

# calibrated thresholds (documented, not magic): a healthy design clears all of these.
BOND_P99_NM = 1.30          # 99th-percentile backbone bond; a systematic tail past this = over-stretched
BOND_FRAC1NM = 0.06         # fraction of bonds > 1 nm; healthy solids sit ~0.01-0.03
KINK_FRAC = 0.06            # fraction of backbone turns > 90 deg (frayed/kinked)
RG_GROWTH = 0.08            # fractional radius-of-gyration growth under light MD before "coming apart"


def _read_conf(path):
    """oxDNA .conf -> (com Nx3, a1 Nx3). Skips the 3 header lines."""
    com, a1 = [], []
    for l in open(path).read().splitlines()[3:]:
        p = l.split()
        if len(p) >= 9:
            try:
                com.append([float(p[0]), float(p[1]), float(p[2])])
                a1.append([float(p[3]), float(p[4]), float(p[5])])
            except ValueError:
                pass
    return np.asarray(com), np.asarray(a1)


def _read_neighbors(top):
    """oxDNA .top -> (n3, strand): 3'-neighbor index per nt (-1 = end) and its strand id."""
    n3, strand = [], []
    for l in open(top).read().splitlines()[1:]:
        p = l.split()
        if len(p) >= 4:
            strand.append(int(p[0])); n3.append(int(p[2]))
    return np.asarray(n3), np.asarray(strand)


def _backbone_sites(com, a1):
    return com + POS_BACK * a1 if len(a1) == len(com) else com


def backbone_bonds_nm(top, conf):
    """Length (nm) of every backbone bond, using the 3'-neighbor connectivity from the topology."""
    com, a1 = _read_conf(conf)
    n3, _ = _read_neighbors(top)
    b = _backbone_sites(com, a1)
    m = min(len(b), len(n3))
    out = []
    for i in range(m):
        j = n3[i]
        if 0 <= j < len(b):
            out.append(np.linalg.norm(b[i] - b[j]) * NM)
    return np.asarray(out)


def gyration_nm(conf):
    com, _ = _read_conf(conf)
    if len(com) == 0:
        return 0.0
    return float(np.sqrt(((com - com.mean(0)) ** 2).sum(1).mean()) * NM)


def bond_report(top, conf):
    d = backbone_bonds_nm(top, conf)
    if len(d) == 0:
        return {"ok": False, "note": "no bonds"}
    return {
        "n_bonds": int(len(d)),
        "mean_nm": round(float(d.mean()), 3),
        "max_nm": round(float(d.max()), 3),
        "p99_nm": round(float(np.percentile(d, 99)), 3),
        "frac_gt_1nm": round(float(np.mean(d > 1.0)), 4),
        "frac_gt_1_5nm": round(float(np.mean(d > 1.5)), 4),
        "ok": bool(np.percentile(d, 99) <= BOND_P99_NM and np.mean(d > 1.0) <= BOND_FRAC1NM),
    }


def helix_report(top, conf):
    """Strand stability: bond-length coefficient of variation + fraction of sharp kinks (turn > 90 deg)
    between consecutive backbone segments along each strand. Smooth helix -> low CV, few kinks."""
    com, a1 = _read_conf(conf)
    n3, _ = _read_neighbors(top)
    b = _backbone_sites(com, a1)
    m = min(len(b), len(n3))
    seglens, kinks, nseg = [], 0, 0
    for i in range(m):
        j = n3[i]
        if not (0 <= j < len(b)):
            continue
        v1 = b[j] - b[i]; L1 = np.linalg.norm(v1)
        seglens.append(L1)
        k = n3[j]
        if 0 <= k < len(b):
            v2 = b[k] - b[j]; L2 = np.linalg.norm(v2)
            if L1 > 1e-6 and L2 > 1e-6:
                nseg += 1
                if float(v1 @ v2) / (L1 * L2) < 0.0:       # turn > 90 deg
                    kinks += 1
    seglens = np.asarray(seglens)
    cv = float(seglens.std() / seglens.mean()) if len(seglens) and seglens.mean() > 0 else 0.0
    kf = (kinks / nseg) if nseg else 0.0
    return {"bond_cv": round(cv, 3), "kink_frac": round(kf, 4),
            "ok": bool(cv <= 0.45 and kf <= KINK_FRAC)}


def md_stability(top, design_conf, relaxed_conf):
    """Did the structure survive light MD? Compares radius of gyration and over-stretched-bond fraction
    before vs after relaxation. A large Rg expansion = the design is coming apart."""
    if not (relaxed_conf and os.path.exists(relaxed_conf)):
        return {"ran": False, "note": "no relaxed conf"}
    rg0 = gyration_nm(design_conf); rg1 = gyration_nm(relaxed_conf)
    growth = (rg1 - rg0) / rg0 if rg0 > 0 else 0.0
    b0 = backbone_bonds_nm(top, design_conf); b1 = backbone_bonds_nm(top, relaxed_conf)
    return {
        "ran": True,
        "rg_design_nm": round(rg0, 2), "rg_relaxed_nm": round(rg1, 2),
        "rg_growth": round(float(growth), 3),
        "frac_gt_1nm_before": round(float(np.mean(b0 > 1.0)), 4) if len(b0) else None,
        "frac_gt_1nm_after": round(float(np.mean(b1 > 1.0)), 4) if len(b1) else None,
        "ok": bool(abs(growth) <= RG_GROWTH),
    }


def integrity(design_dir, relaxed_conf=None):
    """Full physical-integrity verdict for a design dir. PASS requires healthy backbone bonds, a stable
    helix, AND (if a relaxed conf exists) surviving light MD without coming apart. Returns metrics +
    a boolean `passed` + human `reasons` for any failure."""
    top = os.path.join(design_dir, "design.top")
    conf = os.path.join(design_dir, "design.oxdna")
    if not (os.path.exists(top) and os.path.exists(conf)):
        return {"passed": False, "reasons": ["no design.top/.oxdna"]}
    if relaxed_conf is None:
        for c in ("relaxed.conf", "min_last.conf"):
            if os.path.exists(os.path.join(design_dir, c)):
                relaxed_conf = os.path.join(design_dir, c); break
    # staple presence: a FINISHED origami is a scaffold PLUS staple strands (n_strands >> 1). A design
    # with a single strand is a bare scaffold route — not manufacturable and it collapses under MD.
    try:
        n_strands = int(open(top).readline().split()[1])
    except Exception:
        n_strands = 0
    staples_ok = n_strands > 1
    bond = bond_report(top, conf)
    hel = helix_report(top, conf)
    md = md_stability(top, conf, relaxed_conf)
    reasons = []
    if not staples_ok:
        reasons.append("scaffold-only: no staple strands (n_strands=%d) — not a finished origami" % n_strands)
    if not bond.get("ok"):
        reasons.append("over-stretched backbone bonds (p99=%snm, %.0f%% >1nm)"
                       % (bond.get("p99_nm"), 100 * (bond.get("frac_gt_1nm") or 0)))
    if not hel.get("ok"):
        reasons.append("frayed/kinked strands (CV=%s, kinks=%.0f%%)"
                       % (hel.get("bond_cv"), 100 * (hel.get("kink_frac") or 0)))
    if md.get("ran") and not md.get("ok"):
        reasons.append("comes apart under MD (Rg %+.0f%%)" % (100 * md.get("rg_growth")))
    passed = staples_ok and bond.get("ok") and hel.get("ok") and (md.get("ok") if md.get("ran") else True)
    return {"passed": bool(passed), "reasons": reasons, "n_strands": n_strands,
            "staples_ok": staples_ok, "bond": bond, "helix": hel, "md": md}
