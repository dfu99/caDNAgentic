#!/usr/bin/env python3
"""Diagnose the R15+R15 sphere's 2.06 nm scaffold bond.

Question: is the anomaly AT THE SPLICE PLANE (splicer-fixable) or
elsewhere in the hemi scaffold (inherent dnaxis-emitter anomaly)?

Method:
  1. Find all scaffold bonds > 1.5 nm and report their positions (xyz)
     and proximity to splice plane (z=0)
  2. Compare to the source hemi (dnaxis_hemi_R15) scaffold — if the
     same nucleotide-pair anomaly exists pre-splice, it's emitter-inherent
"""

from pathlib import Path
from collections import Counter

import numpy as np

OXDNA_NM = 0.8518


def load_top(p):
    rows = []
    with open(p) as f:
        h = f.readline().strip().split()
        n_nt, n_strands = int(h[0]), int(h[1])
        for line in f:
            v = line.strip().split()
            if len(v) >= 4:
                rows.append([int(v[0]), v[1], int(v[2]), int(v[3])])
    return n_nt, n_strands, rows


def load_conf_pos(p):
    pos = []
    with open(p) as f:
        for i, line in enumerate(f):
            if i < 3:
                continue
            v = line.strip().split()
            if len(v) >= 3:
                pos.append([float(v[0]), float(v[1]), float(v[2])])
    return np.array(pos) * OXDNA_NM


def find_scaffold_anomalies(top_p, conf_p, threshold=1.5, label=""):
    n_nt, n_strands, rows = load_top(top_p)
    pos = load_conf_pos(conf_p)
    if len(pos) != n_nt:
        print(f"{label}: nt count mismatch")
        return []
    counts = Counter(r[0] for r in rows)
    scaf = max(counts.items(), key=lambda kv: kv[1])[0]
    print(f"\n{label}: n_nt={n_nt}, scaffold strand sid={scaf}, scaf_len={counts[scaf]}")
    anomalies = []
    for i, r in enumerate(rows):
        nxt = r[3]
        if r[0] != scaf or nxt == -1 or nxt >= len(pos):
            continue
        d = float(np.linalg.norm(pos[i] - pos[nxt]))
        if d > threshold:
            anomalies.append((i, nxt, d, pos[i].copy(), pos[nxt].copy()))
    anomalies.sort(key=lambda a: -a[2])
    print(f"  found {len(anomalies)} scaffold bonds > {threshold} nm")
    for i, j, d, pi, pj in anomalies[:10]:
        z_mid = (pi[2] + pj[2]) / 2
        proximity_to_splice = abs(z_mid)
        print(f"    nt {i}->{j}: {d:.2f} nm, "
              f"midpoint z={z_mid:+.2f} nm (|z|={proximity_to_splice:.2f} from splice plane)")
    return anomalies


def main():
    root = Path(__file__).parent / "iterations"

    print("=" * 70)
    print("DIAGNOSING: chimera_R15_R15_sphere_v12b 2.06 nm scaffold anomaly")
    print("=" * 70)

    sphere_anom = find_scaffold_anomalies(
        root / "chimera_R15_R15_sphere_v12b" / "chimera.top",
        root / "chimera_R15_R15_sphere_v12b" / "chimera.conf",
        threshold=1.5,
        label="SPHERE R15+R15",
    )

    print("\n" + "=" * 70)
    print("BASELINE: dnaxis_hemi_R15 (single hemi, no splice)")
    print("=" * 70)

    hemi_anom = find_scaffold_anomalies(
        root / "dnaxis_hemi_R15" / "hemisphere.top",
        root / "dnaxis_hemi_R15" / "hemisphere.conf",
        threshold=1.5,
        label="HEMI R15 alone",
    )

    print("\n" + "=" * 70)
    print("CONCLUSION:")
    print("=" * 70)
    sphere_max = sphere_anom[0][2] if sphere_anom else 0
    hemi_max = hemi_anom[0][2] if hemi_anom else 0
    print(f"  Sphere scaffold max:  {sphere_max:.2f} nm")
    print(f"  Single-hemi scaffold max: {hemi_max:.2f} nm")
    print(f"  Splicer-attributable: {max(0, sphere_max - hemi_max):.2f} nm")
    if hemi_max >= sphere_max - 0.05:
        print("  -> ANOMALY IS EMITTER-INHERENT (exists pre-splice)")
        print("     Lesson #110's R>=15 saturation is per-hemi, not splicer-caused")
    else:
        print("  -> ANOMALY HAS A SPLICER-ATTRIBUTABLE COMPONENT")
        print("     V13 finer search could push sphere scaffold below 2 nm")


if __name__ == "__main__":
    main()
