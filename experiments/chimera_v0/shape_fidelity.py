#!/usr/bin/env python3
"""shape_fidelity.py — a DISCRIMINATING fitness for SoR shapes.

planning.md NEXT STEP #3 / lesson #220: the staple-retention metric is SATURATED
(16/16 routable SoR shapes shed 0% — see disassoc.json), so it gives a flat fitness
landscape: a search has nothing to climb. This computes a shape-FIDELITY metric that
DOES vary across the same 16 shapes, so it can drive a real quality-diversity search.

Per md_pi dir we read the as-designed conf (init.conf) + the relax trajectory and
compute, over all nucleotides:
  * Rg          radius of gyration (nm) — overall size
  * kappa2      relative shape anisotropy of the gyration tensor (0=sphere .. 1=rod)
  * RMSD        Kabsch-aligned deviation from the as-designed coords (nm)
Headline drifts (design -> end of MD), normalised by design Rg so shapes of
different size are comparable:
  * rg_drift_frac     (Rg_final - Rg0)/Rg0          sag / swell
  * rmsd_final_frac   RMSD_final / Rg0              how far it moved from design
  * dkappa2           kappa2_final - kappa2_0       did it round off / elongate

Reuses analyze_disassociation.iter_confs/load_top so the trajectory reader is the
exact one the stability metric uses. Pure-local, pod-free.

Usage:
  shape_fidelity.py [--root iterations] [--glob 'sor_*'] [--json out.json] [--plot fig.png]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

EXP = Path(__file__).resolve().parent
sys.path.insert(0, str(EXP))
from analyze_disassociation import load_top, iter_confs, load_last_conf  # type: ignore  # noqa: E402


def shape_descriptors(X):
    """Rg (nm), relative shape anisotropy kappa2, gyration eigenvalues (desc)."""
    Xc = X - X.mean(0)
    S = (Xc.T @ Xc) / len(Xc)
    w = np.sort(np.linalg.eigvalsh(S))[::-1]  # l1>=l2>=l3
    tr = w.sum()
    rg = float(np.sqrt(tr))
    # relative shape anisotropy: 0 for a sphere, 1 for a line
    k2 = float(1.0 - 3.0 * (w[0] * w[1] + w[1] * w[2] + w[2] * w[0]) / (tr * tr)) if tr > 0 else 0.0
    return rg, k2, w


def kabsch_rmsd(P, Q):
    """RMSD of P aligned onto Q (both (n,3)); removes rigid-body motion."""
    Pc, Qc = P - P.mean(0), Q - Q.mean(0)
    H = Pc.T @ Qc
    U, _, Vt = np.linalg.svd(H)
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    R = Vt.T @ np.diag([1.0, 1.0, d]) @ U.T
    Pr = (R @ Pc.T).T
    return float(np.sqrt(np.mean(np.sum((Pr - Qc) ** 2, axis=1))))


def design_ref(md_dir):
    """As-designed coords (nm): prefer init.conf, then min_last.conf, then traj frame0."""
    for cand in ("init.conf", "min_last.conf"):
        p = md_dir / cand
        if p.exists():
            f = load_last_conf(p)
            if f:
                return f[1]
    # fallback: first trajectory frame
    for _t, pos in iter_confs(md_dir / "traj_relax.dat"):
        return pos
    return None


def analyze_dir(md_dir, stride=1):
    top = md_dir / "init.top"
    traj = md_dir / "traj_relax.dat"
    if not (top.exists() and traj.exists()):
        return None
    n_nt, n_strands, _sid = load_top(top)
    ref = design_ref(md_dir)
    if ref is None or len(ref) != n_nt:
        return None
    rg0, k20, _ = shape_descriptors(ref)

    series = []
    i = 0
    for t, pos in iter_confs(traj):
        if i % stride == 0 and len(pos) == n_nt:
            rg, k2, _ = shape_descriptors(pos)
            series.append({"t": t, "rg": rg, "kappa2": k2,
                           "rmsd": kabsch_rmsd(pos, ref)})
        i += 1
    if not series:
        return None
    rgs = np.array([s["rg"] for s in series])
    rmsds = np.array([s["rmsd"] for s in series])
    last = series[-1]

    # staple-shed (the saturated metric) for side-by-side comparison
    shed = None
    dj = md_dir / "disassoc.json"
    if dj.exists():
        try:
            d = json.loads(dj.read_text())
            shed = (d.get("final") or {}).get("frac")
            if shed is None and d.get("series"):
                shed = d["series"][-1].get("frac")
        except Exception:
            pass

    result = {
        "n_nt": n_nt, "n_strands": n_strands, "n_frames": len(series),
        "rg0": rg0, "rg_final": last["rg"],
        "rg_drift_frac": (last["rg"] - rg0) / rg0 if rg0 else 0.0,
        "rg_max_excursion_frac": float(np.max(np.abs(rgs - rg0)) / rg0) if rg0 else 0.0,
        "kappa2_0": k20, "kappa2_final": last["kappa2"], "dkappa2": last["kappa2"] - k20,
        "rmsd_final_nm": last["rmsd"], "rmsd_final_frac": last["rmsd"] / rg0 if rg0 else 0.0,
        "rmsd_max_frac": float(np.max(rmsds) / rg0) if rg0 else 0.0,
        "staple_shed_frac": shed,
    }
    # cache per-dir so the result survives raw-trajectory PRUNING (PI: don't keep >100MB trajs).
    # After archive_structure.py deletes traj_relax.dat, re-ingest reads this cache instead.
    try:
        (md_dir / "fidelity.json").write_text(json.dumps(result, indent=2))
    except Exception:
        pass
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(EXP / "iterations"))
    ap.add_argument("--glob", default="sor_*")
    ap.add_argument("--stride", type=int, default=1, help="frame stride (1=all frames)")
    ap.add_argument("--json", default=str(EXP / "sor_fidelity.json"))
    ap.add_argument("--plot", default=str(EXP.parent.parent / "figures" / "sor_fidelity_landscape.png"))
    args = ap.parse_args()

    root = Path(args.root)
    dirs = sorted(d for d in root.glob(args.glob) if (d / "md_pi").is_dir())
    results = {}
    for d in dirs:
        label = d.name.replace("sor_", "")
        md = d / "md_pi"
        if (md / "traj_relax.dat").exists():
            r = analyze_dir(md, stride=args.stride)
        elif (md / "fidelity.json").exists():   # trajectory pruned/archived -> use cached fidelity
            try:
                r = json.loads((md / "fidelity.json").read_text())
            except Exception:
                r = None
        else:
            r = None
        if r:
            results[label] = r
            print(f"{label:32s} Rg0={r['rg0']:5.1f}nm  ΔRg={100*r['rg_drift_frac']:+5.1f}%  "
                  f"RMSD={r['rmsd_final_nm']:4.1f}nm ({100*r['rmsd_final_frac']:4.1f}%Rg)  "
                  f"Δκ²={r['dkappa2']:+.3f}  shed={r['staple_shed_frac']}")
        else:
            print(f"{label:32s} (skipped — no usable traj/ref)")

    Path(args.json).write_text(json.dumps(results, indent=2))
    print(f"\nwrote {args.json}  ({len(results)} shapes)")

    if args.plot and results:
        make_plot(results, args.plot)
        print(f"wrote {args.plot}")


def make_plot(results, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    labels = sorted(results, key=lambda k: results[k]["rmsd_final_frac"])
    rmsd = [100 * results[k]["rmsd_final_frac"] for k in labels]
    rgd = [100 * results[k]["rg_drift_frac"] for k in labels]
    shed = [100 * (results[k]["staple_shed_frac"] or 0.0) for k in labels]
    y = np.arange(len(labels))

    fig, ax = plt.subplots(1, 3, figsize=(15, 7), sharey=True)
    fig.suptitle("Shape-fidelity is a DISCRIMINATING fitness where staple-retention is FLAT\n"
                 "16 routable DNAxiS surface-of-revolution shapes, oxDNA MD (RunPod)",
                 fontsize=13, fontweight="bold")

    ax[0].barh(y, shed, color="#bbbbbb")
    ax[0].set_title("Staple shed  (current metric)\nSATURATED → no gradient", fontsize=11)
    ax[0].set_xlabel("% staples disassociated")
    ax[0].set_xlim(0, max(5, max(shed) * 1.2 if shed else 5))
    ax[0].set_yticks(y); ax[0].set_yticklabels(labels, fontsize=8)
    ax[0].axvline(0, color="k", lw=0.5)

    rr = np.array(rmsd)
    norm = (rr - rr.min()) / (np.ptp(rr) + 1e-9)
    cmap = plt.get_cmap("RdYlGn_r")
    colors = cmap(0.15 + 0.7 * norm)  # green=most faithful .. red=most deformed
    ax[1].barh(y, rmsd, color=colors)
    ax[1].set_title("Shape RMSD from design  (NEW)\nspans the range → real gradient", fontsize=11)
    ax[1].set_xlabel("RMSD / Rg₀  (%)")

    ax[2].barh(y, rgd, color=["#d7191c" if v < 0 else "#1a9641" for v in rgd])
    ax[2].set_title("Rg drift  (NEW)\nsag (–) vs swell (+)", fontsize=11)
    ax[2].set_xlabel("ΔRg / Rg₀  (%)")
    ax[2].axvline(0, color="k", lw=0.5)

    for a in ax:
        a.grid(axis="x", alpha=0.3)
    plt.tight_layout(rect=(0, 0, 1, 0.94))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out, dpi=130)
    plt.close()


if __name__ == "__main__":
    main()
