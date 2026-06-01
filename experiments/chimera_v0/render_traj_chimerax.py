#!/usr/bin/env python3
"""render_traj_chimerax.py — pretty headless oxDNA renders via ChimeraX.

Replaces the matplotlib point-cloud renderer (render_md_trajectory.py) with a
real molecular render: ChimeraX cartoon/nucleotide style, soft lighting, white
background, per-strand colour. Runs fully headless (--offscreen --nogui) — no
display needed — so it works on the cron box and on RunPod.

Pipeline (all temp files discarded; nothing big is kept):
  oxDNA conf/traj  --oat oxDNA_PDB-->  per-frame PDB  -->  multi-MODEL PDB
                   --ChimeraX (offscreen)-->  .mp4

Two modes, auto-detected from the input frame count:
  * trajectory (N>1): coordset playback with a slow turn — staples that
    disassociate visibly fly off the scaffold.
  * single conf (N==1): a turntable rotation of the relaxed structure.

Usage:
  render_traj_chimerax.py --top init.top --traj traj_relax.dat --out hero
  render_traj_chimerax.py --top init.top --conf relax_last.conf --out final
Options: --max-frames (default 80), --frames N for turntable, --size 800.

Requires: `oat` (oxDNA_analysis_tools) and `chimerax` on PATH.
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def split_confs(traj: Path, max_frames: int, workdir: Path):
    """Subsample <=max_frames configurations into single-conf .dat files."""
    blocks, cur = [], []
    with open(traj) as f:
        for line in f:
            if line.startswith("t =") and cur:
                blocks.append(cur); cur = [line]
            else:
                cur.append(line)
    if cur:
        blocks.append(cur)
    n = len(blocks)
    if n == 0:
        sys.exit(f"no configurations in {traj}")
    if n > max_frames:
        step = (n - 1) / (max_frames - 1) if max_frames > 1 else 1
        idx = sorted({int(round(i * step)) for i in range(max_frames)})
    else:
        idx = range(n)
    paths = []
    for k, i in enumerate(idx):
        p = workdir / f"f{k:04d}.dat"
        p.write_text("".join(blocks[i]))
        paths.append(p)
    return paths, n


def conf_to_pdb(top: Path, conf: Path, out_pdb: Path):
    r = subprocess.run(["oat", "oxDNA_PDB", str(top), str(conf), "35",
                        "-o", str(out_pdb), "-q"],
                       capture_output=True, text=True)
    if r.returncode != 0 or not out_pdb.exists():
        raise RuntimeError(f"oat failed on {conf.name}: {r.stderr[-300:]}")
    return out_pdb


def build_multimodel(pdbs, out: Path):
    """Concatenate single-model PDBs into one multi-MODEL trajectory PDB."""
    with open(out, "w") as o:
        for m, pdb in enumerate(pdbs, 1):
            o.write(f"MODEL     {m:>4}\n")
            for line in open(pdb):
                if line.startswith(("ATOM", "HETATM", "TER")):
                    o.write(line)
            o.write("ENDMDL\n")
    return out


CXC_HEADER = """\
set bgColor white
open {pdb}
hide atoms
cartoon
cartoon style nucleic xsection oval width 12 thickness 12
nucleotides ladder radius 1.2
color bychain
lighting soft
lighting shadows {shadows}
graphics silhouettes true width 1.2
view orient
"""


def build_cxc(pdb: Path, framedir: Path, n_render: int, n_models: int,
              size: int, supersample: int, shadows: bool):
    """Unrolled per-frame `save` — bypasses ChimeraX's ffmpeg (no libx264).

    Trajectory (n_models>1): step coordsets while slowly turning, half a turn
    over the run. Single conf: a full 360° turntable. Offscreen ChimeraX uses
    software GL, so shadows + high supersample are memory-hungry on large
    structures — both are dialled down by default (see --supersample/--shadows).
    """
    lines = [CXC_HEADER.format(pdb=pdb, shadows="true" if shadows else "false")]
    save = f"save {{d}}/fr-{{i:05d}}.png width {{s}} height {{s}} supersample {supersample}"
    if n_models > 1:
        dps = round(180 / n_render, 3)
        for i in range(1, n_render + 1):
            lines.append(f"coordset #1 {i}")
            if i > 1:
                lines.append(f"turn y {dps}")
            lines.append(save.format(d=framedir, i=i, s=size))
    else:
        dps = round(360 / n_render, 3)
        for i in range(1, n_render + 1):
            if i > 1:
                lines.append(f"turn y {dps}")
            lines.append(save.format(d=framedir, i=i, s=size))
    lines.append("exit")
    return "\n".join(lines) + "\n"


def encode(framedir: Path, out: Path, fps: int):
    """PNG frames -> mp4 (mpeg4, reliable) + palette gif (Slack autoplay)."""
    pat = str(framedir / "fr-%05d.png")
    subprocess.run(["ffmpeg", "-y", "-framerate", str(fps), "-i", pat,
                    "-c:v", "mpeg4", "-q:v", "3", "-pix_fmt", "yuv420p",
                    f"{out}.mp4"], check=True, capture_output=True, text=True)
    pal = str(framedir / "palette.png")
    vf = "fps=12,scale=640:-1:flags=lanczos"
    subprocess.run(["ffmpeg", "-y", "-i", pat, "-vf", f"{vf},palettegen",
                    pal], check=True, capture_output=True, text=True)
    subprocess.run(["ffmpeg", "-y", "-framerate", str(fps), "-i", pat, "-i", pal,
                    "-lavfi", f"{vf}[x];[x][1:v]paletteuse",
                    f"{out}.gif"], check=True, capture_output=True, text=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--top", required=True)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--traj", help="trajectory file (multi-frame playback)")
    g.add_argument("--conf", help="single configuration (turntable)")
    ap.add_argument("--out", required=True, help="output prefix (writes <out>.mp4 + .gif)")
    ap.add_argument("--max-frames", type=int, default=80,
                    help="trajectory frames to sample (also # render frames)")
    ap.add_argument("--turntable-frames", type=int, default=120,
                    help="render frames for a single-conf 360 turntable")
    ap.add_argument("--size", type=int, default=720)
    ap.add_argument("--fps", type=int, default=15)
    ap.add_argument("--supersample", type=int, default=1,
                    help="anti-alias factor (2-3 prettier but ~N^2 memory; offscreen GL OOMs easily)")
    ap.add_argument("--shadows", action="store_true",
                    help="enable shadows (memory-hungry under software GL)")
    args = ap.parse_args()

    if not shutil.which("oat") or not shutil.which("chimerax") or not shutil.which("ffmpeg"):
        sys.exit("need `oat`, `chimerax`, and `ffmpeg` on PATH")
    top = Path(args.top)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    work = Path(tempfile.mkdtemp(prefix="cxrender_"))
    frames = work / "frames"; frames.mkdir()
    try:
        src = Path(args.traj or args.conf)
        confs, total = split_confs(src, args.max_frames, work)
        n_models = len(confs)
        n_render = n_models if n_models > 1 else args.turntable_frames
        print(f"{src.name}: {total} frames -> {n_models} model(s), {n_render} render frames")

        pdbs = [work / f"{c.stem}.pdb" for c in confs]
        with ThreadPoolExecutor(max_workers=8) as ex:
            list(ex.map(lambda cp: conf_to_pdb(top, *cp), zip(confs, pdbs)))
        multi = build_multimodel(pdbs, work / "traj.pdb")

        cxc = work / "render.cxc"
        cxc.write_text(build_cxc(multi, frames, n_render, n_models, args.size,
                                 args.supersample, args.shadows))
        r = subprocess.run(["chimerax", "--offscreen", "--nogui", str(cxc)],
                           capture_output=True, text=True, timeout=2400)
        n_png = len(list(frames.glob("fr-*.png")))
        if n_png == 0:
            sys.exit(f"ChimeraX saved no frames.\n{r.stdout[-1000:]}\n{r.stderr[-400:]}")
        if n_png < n_render:
            print(f"  warning: {n_png}/{n_render} frames rendered")
        encode(frames, out, args.fps)
        print(f"wrote {out}.mp4 and {out}.gif ({n_png} frames)")
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
