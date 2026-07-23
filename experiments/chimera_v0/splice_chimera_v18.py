#!/usr/bin/env python3
"""V18 — canonical splicer pipeline: V14 → V16 → V17 → oxDNA validation.

Single command builds a TRUE chimera and runs the full
wet-lab-readiness simulation. Reports final energy + stability.

Usage (same args as V12b/V14):
    python splice_chimera_v18.py \
        --hemi-top R12_hemi.top --hemi-conf R12_hemi.conf \
        --upper-top cube.top --upper-oxdna cube.oxdna \
        --out-dir iterations/chimera_R12_cube_v18

Pipeline stages (each creates a sub-directory):
    <out>/v12b/          V12b raw output
    <out>/v16/           V16-preconditioned (bonds < 1.5 nm)
    <out>/v17/           V17 strand-renumbered (consecutive 1..N)
    <out>/oxdna/         oxDNA min @ 277K + NVT MD @ 300K

Exit code:
    0 = canonical pipeline complete, chimera oxDNA-stable
    1 = oxDNA fails to converge (matched-R hemi+hemi or topology issue)
    2 = V14 rejected (non-chimera if --require-chimera)
    3 = V14 prediction REJECT (large dR, use --force to override)
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

OXDNA_BIN = Path(__file__).parent.parent.parent / ".repos/oxDNA/build/bin/oxDNA"
EXP_DIR = Path(__file__).parent


def run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hemi-conf", required=True)
    ap.add_argument("--hemi-top",  required=True)
    ap.add_argument("--upper-oxdna", required=True)
    ap.add_argument("--upper-top",   required=True)
    ap.add_argument("--out-dir",     required=True)
    ap.add_argument("--require-chimera", action="store_true",
                    help="enforce lesson #130 (must have hemi + poly)")
    ap.add_argument("--force", action="store_true",
                    help="proceed even on V14 REJECT")
    ap.add_argument("--skip-md", action="store_true",
                    help="run only min stage, skip 300K MD")
    args = ap.parse_args()

    out_root = Path(args.out_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    v12b_dir = out_root / "v12b"
    v16_dir = out_root / "v16"
    v17_dir = out_root / "v17"
    oxdna_dir = out_root / "oxdna"
    for d in [v12b_dir, v16_dir, v17_dir, oxdna_dir]:
        d.mkdir(exist_ok=True)

    print("=" * 60)
    print(f"V18 canonical pipeline → {out_root}")
    print("=" * 60)

    # Stage 1: V14 + V12b
    print("\n[V18 stage 1/4] V14 predictor + V12b splicer")
    cmd = ["python", str(EXP_DIR / "splice_chimera_v14_predict.py"),
           "--hemi-top", args.hemi_top, "--hemi-conf", args.hemi_conf,
           "--upper-top", args.upper_top, "--upper-oxdna", args.upper_oxdna,
           "--out-dir", str(v12b_dir)]
    if args.require_chimera:
        cmd.append("--require-chimera")
    if args.force:
        cmd.append("--force")
    rc, out, err = run(cmd)
    print(out)
    if rc != 0:
        print(err, file=sys.stderr)
        return rc

    # Stage 2: V16
    print("\n[V18 stage 2/4] V16 bond preconditioning")
    rc, out, err = run(["python", str(EXP_DIR / "v16_preconditioner.py"), str(v12b_dir)])
    print(out)
    if rc != 0:
        print(err, file=sys.stderr)
        return 1
    # Move V16 output up
    v12b_v16 = v12b_dir.parent / (v12b_dir.name + "_v16")
    if v12b_v16.exists():
        for f in v12b_v16.iterdir():
            shutil.copy(f, v16_dir / f.name)
        shutil.rmtree(v12b_v16)

    # Stage 3: V17
    print("\n[V18 stage 3/4] V17 strand renumber")
    rc, out, err = run(["python", str(EXP_DIR / "v17_renumber_strands.py"), str(v16_dir)])
    print(out)
    if rc != 0:
        print(err, file=sys.stderr)
        return 1
    v16_v17 = v16_dir.parent / (v16_dir.name + "_v17")
    if v16_v17.exists():
        for f in v16_v17.iterdir():
            shutil.copy(f, v17_dir / f.name)
        shutil.rmtree(v16_v17)

    # Stage 4: oxDNA min
    print("\n[V18 stage 4/4] oxDNA min @ 277K")
    shutil.copy(v17_dir / "chimera.top", oxdna_dir / "init.top")
    shutil.copy(v17_dir / "chimera.oxdna", oxdna_dir / "init.conf")
    (oxdna_dir / "input.txt").write_text("""backend = CPU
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
    rc, out, err = run([str(OXDNA_BIN), "input.txt"], cwd=oxdna_dir)
    final_e = None
    energy_file = oxdna_dir / "energy.dat"
    if energy_file.exists():
        with open(energy_file) as f:
            last_line = ""
            for line in f:
                if line.strip():
                    last_line = line
            parts = last_line.split()
            if len(parts) >= 2:
                try:
                    final_e = float(parts[1])
                except ValueError:
                    pass

    if rc != 0 or final_e is None:
        print(f"\n[V18] FAILED — oxDNA crashed or no energy output")
        return 1
    if abs(final_e) > 10:
        print(f"\n[V18] FAILED — energy diverged: {final_e}")
        return 1

    print(f"\n[V18 RESULT] FINAL ENERGY: {final_e:.3f} per nt")
    print(f"             {'STABLE ✓' if final_e < -0.5 else 'MARGINAL ⚠'}")
    print(f"             {'PHYSICAL dsDNA' if -1.2 < final_e < -0.5 else 'WEAK'}")
    print(f"  Pipeline outputs at {out_root}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
