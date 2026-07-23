#!/usr/bin/env python3
"""analyze_disassociation.py — detect staple strands that have come off.

PI's stability criterion (Slack 2026-05-25): "Structures that don't work will
typically have many strands that disassociate from the structure ... Check if
many strands have come off (far away from where it should be hybridized)."

This is DISTINCT from validate_by_strand.py (which measures backbone-bond
stretching WITHIN a strand). Here we measure, per non-scaffold strand, how far
its body sits from the scaffold:

    For each staple nucleotide, d = distance to the nearest scaffold nucleotide.
    A staple is "disassociated" if its MEDIAN nt-to-scaffold distance exceeds
    --thresh nm (default 2.5 nm — a hybridised staple sits ~1 nm from the
    scaffold backbone; a strand floating in solution is many nm away).

Reports the disassociated count/fraction for initial and final confs, and (if a
trajectory is given) the disassociation curve over MD time — the headline
stability number.

Usage:
  analyze_disassociation.py --dir <md_pi_dir> [--thresh 2.5] [--json out.json]
  analyze_disassociation.py --top t.top --conf0 init.conf --conf relax_last.conf \
                            [--traj traj_relax.dat] [--json out.json]
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

OXDNA_NM = 0.8518


def load_top(p):
    """Return (n_nt, n_strands, strand_id_per_nt as np.array)."""
    with open(p) as f:
        h = f.readline().split()
        n_nt, n_strands = int(h[0]), int(h[1])
        sid = []
        for line in f:
            v = line.split()
            if len(v) >= 4:
                sid.append(int(v[0]))
    return n_nt, n_strands, np.array(sid)


def iter_confs(p):
    """Yield (t, pos[N,3] in nm) for each frame in a conf/trajectory file."""
    pos, t = [], 0
    with open(p) as f:
        for line in f:
            if line.startswith("t ="):
                if pos:
                    yield t, np.array(pos) * OXDNA_NM
                    pos = []
                t = float(line.split("=")[1])
            elif line.startswith(("b =", "E =")):
                continue
            else:
                v = line.split()
                if len(v) >= 3:
                    pos.append([float(v[0]), float(v[1]), float(v[2])])
    if pos:
        yield t, np.array(pos) * OXDNA_NM


def load_last_conf(p):
    last = None
    for t, pos in iter_confs(p):
        last = (t, pos)
    return last


def disassoc(pos, sid, scaffold_id, thresh):
    """Per-staple median nt-to-scaffold distance; count disassociated."""
    scaf_mask = sid == scaffold_id
    tree = cKDTree(pos[scaf_mask])
    staple_ids = sorted(set(sid[~scaf_mask].tolist()))
    per = {}
    n_off = 0
    for s in staple_ids:
        m = sid == s
        d, _ = tree.query(pos[m])  # nearest scaffold nt for each staple nt
        med = float(np.median(d))
        mx = float(d.max())
        off = med > thresh
        n_off += int(off)
        per[s] = {"median_nm": med, "max_nm": mx, "n_nt": int(m.sum()),
                  "disassociated": bool(off)}
    return n_off, len(staple_ids), per


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", help="md_pi dir (auto-finds init/relax confs)")
    ap.add_argument("--top")
    ap.add_argument("--conf0", help="initial conf")
    ap.add_argument("--conf", help="final conf")
    ap.add_argument("--traj", help="trajectory (time series)")
    ap.add_argument("--thresh", type=float, default=2.5)
    ap.add_argument("--json", help="write JSON summary")
    args = ap.parse_args()

    if args.dir:
        d = Path(args.dir)
        args.top = args.top or str(d / "init.top")
        args.conf0 = args.conf0 or str(d / "init.conf")
        for cand in ("relax_last.conf", "min_last.conf"):
            if (d / cand).exists():
                args.conf = args.conf or str(d / cand)
                break
        if (d / "traj_relax.dat").exists():
            args.traj = args.traj or str(d / "traj_relax.dat")

    if not (args.top and args.conf):
        ap.error("need --top and --conf (or --dir)")

    n_nt, n_strands, sid = load_top(args.top)
    counts = np.bincount(sid)
    scaffold_id = int(counts.argmax())
    scaf_len = int(counts[scaffold_id])

    out = {"top": args.top, "n_nt": n_nt, "n_strands": n_strands,
           "scaffold_id": scaffold_id, "scaffold_len": scaf_len,
           "n_staples": n_strands - 1, "thresh_nm": args.thresh}

    print(f"=== disassociation analysis (thresh {args.thresh} nm) ===")
    print(f"{n_nt} nt, {n_strands} strands; scaffold=#{scaffold_id} ({scaf_len} nt), "
          f"{n_strands-1} staples")

    if args.conf0:
        f0 = load_last_conf(args.conf0)
        _, p0 = f0 if f0 else (0, np.empty((0, 3)))
        n0, ns, _ = disassoc(p0, sid, scaffold_id, args.thresh)
        out["initial"] = {"disassociated": n0, "of": ns,
                          "frac": round(n0 / ns, 3) if ns else 0}
        print(f"INITIAL : {n0}/{ns} staples off "
              f"({100*n0/ns:.1f}%)" if ns else "INITIAL: no staples")

    ff_ = load_last_conf(args.conf)
    if not ff_:
        ap.error(f"no frames in {args.conf}")
    tf, pf = ff_
    nf, ns, per = disassoc(pf, sid, scaffold_id, args.thresh)
    out["final"] = {"t": tf, "disassociated": nf, "of": ns,
                    "frac": round(nf / ns, 3) if ns else 0,
                    "per_staple": per}
    print(f"FINAL   : {nf}/{ns} staples off ({100*nf/ns:.1f}%) at t={tf:.0f}")
    worst = sorted(per.items(), key=lambda kv: -kv[1]["median_nm"])[:5]
    print("  worst staples (median nt->scaffold dist):")
    for s, v in worst:
        flag = "OFF" if v["disassociated"] else "ok"
        print(f"    strand {s:3d}: median {v['median_nm']:5.2f} nm, "
              f"max {v['max_nm']:5.2f} nm  [{flag}]")

    if args.traj:
        series = []
        for t, pos in iter_confs(args.traj):
            n, ns2, _ = disassoc(pos, sid, scaffold_id, args.thresh)
            series.append({"t": t, "off": n, "frac": round(n / ns2, 3)})
        out["series"] = series
        if series:
            print(f"TRAJ    : {len(series)} frames, "
                  f"off went {series[0]['off']} -> {series[-1]['off']} / {ns}")

    # Verdict
    ff = out.get("final", {}).get("frac", 0)
    out["verdict"] = ("STABLE" if ff <= 0.10 else
                      "MARGINAL" if ff <= 0.30 else "UNSTABLE")
    print(f"VERDICT : {out['verdict']} ({100*ff:.0f}% of staples disassociated)")

    if args.json:
        json.dump(out, open(args.json, "w"), indent=2)
        print(f"wrote {args.json}")
    return out


if __name__ == "__main__":
    main()
