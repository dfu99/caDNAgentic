#!/usr/bin/env python3
"""render_still_chimerax.py — one high-quality molecular still via ChimeraX.

A still-image companion to render_traj_chimerax.py. Converts a single oxDNA
configuration to PDB (oat oxDNA_PDB) and renders it with ChimeraX's real
nucleotide cartoon style — soft lighting, per-strand colour, silhouettes,
white background. Fully headless (--offscreen --nogui).

This is the "actual molecular model" view: every base is a ladder rung, the
backbone is an oval tube, scaffold and each staple get their own colour.

Usage:
  render_still_chimerax.py --top init.top --conf relax_last.conf --out hero.png
Options: --size (px), --ss (supersample; 2 prettier, OOMs on big structures
under software GL), --turn "<chimerax turn cmds>" for the camera angle.
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CXC = """\
set bgColor white
open {pdb}
hide atoms
cartoon
cartoon style nucleic xsection oval width 14 thickness 14
{ladder}
color bychain
lighting soft
lighting shadows {shadows}
{silhouettes}
view orient
{turn}
save {png} width {w} height {h} supersample {ss}
exit
"""


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--top", required=True)
    ap.add_argument("--conf", required=True)
    ap.add_argument("--out", required=True, help="output PNG path")
    ap.add_argument("--size", type=int, default=1000)
    ap.add_argument("--ss", type=int, default=2,
                    help="supersample (2 prettier; offscreen GL OOMs on big structures)")
    ap.add_argument("--shadows", action="store_true")
    ap.add_argument("--turn", default="turn x -70\nturn y 18",
                    help="ChimeraX camera turn commands after `view orient`")
    ap.add_argument("--style", choices=["ladder", "tube"], default="tube",
                    help="ladder = per-base rungs (heavy, OOMs big structures under "
                         "software GL); tube = smooth coloured duplex tubes (light, default)")
    args = ap.parse_args()

    for exe in ("oat", "chimerax"):
        if not shutil.which(exe):
            sys.exit(f"need `{exe}` on PATH")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out = out.resolve()  # ChimeraX `save` resolves relative paths from ITS cwd, not ours
    work = Path(tempfile.mkdtemp(prefix="still_"))
    try:
        pdb = work / "model.pdb"
        r = subprocess.run(["oat", "oxDNA_PDB", args.top, args.conf, "35",
                            "-o", str(pdb), "-q"], capture_output=True, text=True)
        if r.returncode != 0 or not pdb.exists():
            sys.exit(f"oat oxDNA_PDB failed: {r.stderr[-400:]}")
        ladder = "nucleotides ladder radius 1.2" if args.style == "ladder" else ""
        silh = ("graphics silhouettes true width 1.2"
                if args.style == "ladder" else "graphics silhouettes true width 1.6")
        cxc = work / "still.cxc"
        cxc.write_text(CXC.format(
            pdb=pdb, png=out, w=args.size, h=args.size, ss=args.ss,
            shadows="true" if args.shadows else "false", turn=args.turn,
            ladder=ladder, silhouettes=silh))
        r = subprocess.run(["chimerax", "--offscreen", "--nogui", str(cxc)],
                           capture_output=True, text=True, timeout=2400)
        if not out.exists():
            sys.exit(f"ChimeraX saved no image.\n{r.stdout[-1200:]}\n{r.stderr[-400:]}")
        print(f"wrote {out}")
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
