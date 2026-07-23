#!/usr/bin/env python3
"""emit_mesh_pydaedalus.py — emit ANY mesh as oxDNA via pyDAEDALUS + tacoxDNA.

PI 2026-06-06: reproduce wireframe structures inspired by PERDIX/TALOS/DAEDALUS/vHelix. This is
our handle on the whole wireframe family: a PLY mesh -> DX-wireframe DNA origami -> oxDNA files,
ready for run_md_runpod.sh. Two stages (two interpreters, because pyDAEDALUS is py2 and tacoxDNA
is py3):
  1. _pydaedalus_route.py under env `pydaed27` (py2.7):  PLY -> .cndo + staples CSV
  2. tacoxDNA CanDo_oxDNA.py under cn24-agentic (py3):    .cndo -> .oxdna + .top
Stages the result as chimera.{top,oxdna} + sequences.csv in --out (the format run_md_runpod expects).

Edge length: pyDAEDALUS sets min edge from helical turns. Aform => min_edge = turns*11 bp; the
53-mesh library default is 4 turns (44 bp). Larger meshes need more turns to keep faces closed.

Usage:
  emit_mesh_pydaedalus.py --ply .repos/pyDAEDALUS/PLY_Files/03_octahedron.ply --out iterations/mesh_octahedron
  emit_mesh_pydaedalus.py --ply <custom.ply> --out <dir> --turns 4
"""
import argparse
import os
import shutil
import subprocess
from pathlib import Path

EXP = Path(__file__).resolve().parent
REPO = EXP.parent.parent
if not (REPO / ".repos/tacoxDNA").exists():
    # experiments/ symlinks to WD_BLACK where .repos is absent (lessons 155/159):
    # .resolve() follows the symlink to the drive. Use the real /home repo for .repos.
    REPO = Path("/home/dan/Documents/code/caDNAgentic")
PYD_ENV = "/home/dan/anaconda3/envs/pydaed27/bin/python"   # py2.7 + networkx1.11 (native pyDAEDALUS)
ROUTE = EXP / "_pydaedalus_route.py"
TACO = REPO / ".repos/tacoxDNA/src/CanDo_oxDNA.py"


def emit(ply, out_dir, turns=4, aform=True):
    ply = Path(ply).resolve()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    work = out_dir / "_route"
    work.mkdir(exist_ok=True)
    min_edge = turns * (11 if aform else 10)

    # --- stage 1: pyDAEDALUS route (py2.7) ---
    env = {**os.environ, "MPLBACKEND": "Agg"}
    r = subprocess.run([PYD_ENV, str(ROUTE), str(ply), str(work), str(min_edge), "1" if aform else "0"],
                       capture_output=True, text=True, env=env, timeout=900)
    cndo = None
    for line in r.stdout.splitlines():
        if line.startswith("CNDO:"):
            cndo = line[len("CNDO:"):].strip()
    if not cndo or cndo == "NONE" or not Path(cndo).exists():
        raise RuntimeError("pyDAEDALUS route failed:\n" + (r.stderr[-600:] or r.stdout[-600:]))

    # --- stage 2: tacoxDNA .cndo -> .oxdna/.top (py3) ---
    c = subprocess.run(["python", str(TACO), cndo], capture_output=True, text=True, timeout=600)
    oxdna, top = Path(cndo + ".oxdna"), Path(cndo + ".top")
    if not (oxdna.exists() and top.exists()):
        raise RuntimeError("tacoxDNA conversion failed:\n" + (c.stderr[-600:] or c.stdout[-600:]))

    # --- stage 3: stage as chimera.{top,oxdna} + sequences.csv (run_md_runpod format) ---
    shutil.copy(top, out_dir / "chimera.top")
    shutil.copy(oxdna, out_dir / "chimera.oxdna")
    staples = sorted(Path(cndo).parent.glob("staples_*.csv"))
    if staples:
        shutil.copy(staples[0], out_dir / "sequences.csv")
    return out_dir / "chimera.top", out_dir / "chimera.oxdna"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ply", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--turns", type=int, default=4, help="helical turns -> min edge length (Aform: turns*11 bp)")
    ap.add_argument("--bform", action="store_true", help="use B-form (default A-form)")
    a = ap.parse_args()
    top, conf = emit(a.ply, a.out, turns=a.turns, aform=not a.bform)
    n_nt = int(open(top).readline().split()[0])
    print(f"EMIT_OK {a.ply} -> {conf}  ({n_nt} nt)")


if __name__ == "__main__":
    main()
