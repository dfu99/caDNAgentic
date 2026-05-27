#!/usr/bin/env python3
"""V19 — V18 + automatic V16b symmetry-break fallback.

V18 fails on perfectly-symmetric matched-R hemi+hemi spheres. V19
detects this failure and automatically retries with V16b applied
(0.1 nm RMS offset) between V16 and V17, then re-runs oxDNA.

Pipeline:
  V14 → V12b → V16 → V17 → oxDNA min
  if oxDNA fails or diverges:
      → V16b (add 0.1 nm RMS offset) → V17 → oxDNA min

Single command for ANY chimera input. Universal stability resolver.
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

EXP_DIR = Path(__file__).parent
OXDNA_BIN = EXP_DIR.parent.parent / ".repos/oxDNA/build/bin/oxDNA"


def write_input(path):
    path.write_text("""backend = CPU
seed = 42
sim_type = min
T = 277K
salt_concentration = 1.0
interaction_type = DNA2
steps = 2000
restart_step_counter = 1
time_scale = linear
refresh_vel = true
print_conf_interval = 500
print_energy_every = 200
dt = 0.001
verlet_skin = 0.5
thermostat = john
diff_coeff = 2.5
newtonian_steps = 103
max_backbone_force = 5.0
max_backbone_force_far = 0.01
topology = init.top
conf_file = init.conf
lastconf_file = final.conf
trajectory_file = traj.dat
energy_file = energy.dat
""")


def run_oxdna(oxdna_dir):
    """Run oxDNA. Return (rc, final_energy_or_none)."""
    write_input(oxdna_dir / "input.txt")
    r = subprocess.run([str(OXDNA_BIN), "input.txt"], cwd=oxdna_dir,
                        capture_output=True, text=True, timeout=120)
    energy_file = oxdna_dir / "energy.dat"
    if not energy_file.exists():
        return r.returncode, None
    last = ""
    with open(energy_file) as f:
        for line in f:
            if line.strip():
                last = line
    parts = last.split()
    if len(parts) < 2:
        return r.returncode, None
    try:
        e = float(parts[1])
    except ValueError:
        return r.returncode, None
    if abs(e) > 10:
        return 1, e
    return r.returncode, e


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hemi-conf", required=True)
    ap.add_argument("--hemi-top",  required=True)
    ap.add_argument("--upper-oxdna", required=True)
    ap.add_argument("--upper-top",   required=True)
    ap.add_argument("--out-dir",     required=True)
    ap.add_argument("--require-chimera", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--sym-offset-nm", type=float, default=0.1)
    args = ap.parse_args()

    out_root = Path(args.out_dir)
    out_root.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print(f"V19 splicer (auto-fallback) → {out_root}")
    print("=" * 60)

    # Stages 1-4: V14 + V12b + V16 + V17 + oxDNA (delegate to V18)
    v18_cmd = ["python", str(EXP_DIR / "splice_chimera_v18.py"),
                "--hemi-top", args.hemi_top, "--hemi-conf", args.hemi_conf,
                "--upper-top", args.upper_top, "--upper-oxdna", args.upper_oxdna,
                "--out-dir", str(out_root)]
    if args.require_chimera:
        v18_cmd.append("--require-chimera")
    if args.force:
        v18_cmd.append("--force")
    r = subprocess.run(v18_cmd, capture_output=True, text=True)
    print(r.stdout)
    if "STABLE" in r.stdout and "FINAL ENERGY" in r.stdout:
        print("[V19] V18 succeeded — no fallback needed.")
        return 0

    # V18 rejected at V14 pre-flight (geometric mismatch)? The V16b fallback only
    # adds a ~0.1 nm RMS symmetry-break offset — it CANNOT rescue a radius/size
    # mismatch, so attempting it is pointless (and used to crash below). Report
    # the reject cleanly. (lesson #197/#199 territory; bug fixed 2026-05-27.)
    if "REJECT" in r.stdout or "ABORTING" in r.stdout:
        print("[V19] V18 REJECTED at V14 pre-flight (geometric mismatch). "
              "V16b symmetry-break cannot fix a size mismatch — no chimera built. "
              "Re-run with --force only if you intend to override the pre-flight.")
        return 2

    # V18 built a structure but it diverged — try V16b fallback
    print("\n[V19] V18 failed. Applying V16b symmetry-break fallback...")
    v16_dir = out_root / "v16"
    if not v16_dir.exists() or not any(v16_dir.iterdir()):
        print("[V19] No usable v16/ structure — V18 failed before producing one. "
              "Cannot run the symmetry-break fallback.")
        return r.returncode or 1

    v16b_dir = out_root / "v16b"
    r2 = subprocess.run(["python", str(EXP_DIR / "v16b_symmetry_break.py"),
                          str(v16_dir), "--offset-nm", str(args.sym_offset_nm)],
                         capture_output=True, text=True)
    print(r2.stdout)
    # V16b creates v16_sym_broken/, move to v16b/
    sym_dir = v16_dir.parent / (v16_dir.name + "_sym_broken")
    if sym_dir.exists():
        if v16b_dir.exists():
            shutil.rmtree(v16b_dir)
        shutil.move(str(sym_dir), str(v16b_dir))

    # V17 again
    r3 = subprocess.run(["python", str(EXP_DIR / "v17_renumber_strands.py"),
                          str(v16b_dir)], capture_output=True, text=True)
    print(r3.stdout)
    v17b = v16b_dir.parent / (v16b_dir.name + "_v17")
    v17_final = out_root / "v17_fallback"
    if v17b.exists():
        if v17_final.exists():
            shutil.rmtree(v17_final)
        shutil.move(str(v17b), str(v17_final))

    # oxDNA on fallback path — guard against a diverged fallback that never
    # produced a structure (was an unhandled FileNotFoundError; fixed 2026-05-27).
    fb_top, fb_conf = v17_final / "chimera.top", v17_final / "chimera.oxdna"
    if not (fb_top.exists() and fb_conf.exists()):
        print(f"[V19] FALLBACK produced no structure ({fb_top} missing) — the "
              "symmetry-break + V17 stage diverged. No chimera built.")
        return 1
    oxdna_fb = out_root / "oxdna_fallback"
    oxdna_fb.mkdir(exist_ok=True)
    shutil.copy(fb_top, oxdna_fb / "init.top")
    shutil.copy(fb_conf, oxdna_fb / "init.conf")
    _, e = run_oxdna(oxdna_fb)
    if e is None or abs(e) > 10:
        print(f"[V19] FALLBACK FAILED too. Last energy: {e}")
        return 1

    print(f"\n[V19 FALLBACK RESULT] FINAL ENERGY: {e:.3f} per nt")
    print(f"  {'STABLE ✓ via V16b symmetry-break' if e < -0.5 else 'MARGINAL ⚠'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
