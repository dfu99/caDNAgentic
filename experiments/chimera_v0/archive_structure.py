#!/usr/bin/env python3
"""archive_structure.py — per-structure archive entry + raw-trajectory pruning.

PI 2026-06-06: "For each structure, create an archive folder entry containing the trajectory
video, input oxDNA files, and the sequence list, but only send me the trajectory video. Do NOT
save the raw, large trajectory data files (>100MB / >1GB)."

This codifies that contract. Given a finished structure dir (md_pi/ with a rendered video), it:
  1. creates archive/<name>/ with  trajectory.mp4 + <name>.top + <name>.oxdna (the INPUT conf,
     not the trajectory) + sequences.csv (staple list, if available) + metadata.json
  2. PRUNES the raw trajectory files (traj_relax.dat, traj_min.dat — the >100MB ones) so the
     repo never accumulates them.
It NEVER deletes the input .top/.oxdna or the relaxed last conf (those are small + reproducible).

The archive lives at experiments/chimera_v0/archive/ (gitignored for the big mp4s; the .top/.oxdna
+ sequences + metadata are small and committable).

Usage:
  archive_structure.py --name wireframe_icosahedron --src <dir_with_md_pi> --video <mp4> \
      [--seq staples.csv] [--verdict STABLE --frac 0.0] [--inspiration "DAEDALUS/TALOS wireframe"]
"""
import argparse
import json
import shutil
from pathlib import Path

EXP = Path(__file__).resolve().parent
ARCHIVE_ROOT = EXP / "archive"
RAW_TRAJ = ("traj_relax.dat", "traj_min.dat", "trajectory.dat")  # the big ones to prune


def _first_existing(*paths):
    for p in paths:
        if p and Path(p).exists():
            return Path(p)
    return None


def archive(name, src, video=None, seq=None, verdict=None, frac=None,
            inspiration=None, prune=True, archive_root=ARCHIVE_ROOT):
    src = Path(src)
    md = src / "md_pi" if (src / "md_pi").exists() else src
    dst = Path(archive_root) / name
    dst.mkdir(parents=True, exist_ok=True)

    saved = {}
    # --- trajectory video (the only thing sent to the PI) ---
    vid = _first_existing(video)
    if vid is None:  # fall back to a figures/<name>*.mp4
        cands = sorted((EXP.parent.parent / "figures").glob(f"*{name}*.mp4"))
        vid = cands[-1] if cands else None
    if vid:
        shutil.copy(vid, dst / "trajectory.mp4")
        saved["trajectory.mp4"] = vid.stat().st_size

    # --- INPUT oxDNA files (as-designed conf + topology; NOT the trajectory) ---
    top = _first_existing(md / "init.top", src / "chimera.top", src / "hemisphere.top")
    conf = _first_existing(src / "chimera.oxdna", md / "init.conf", src / "hemisphere.oxdna")
    if top:
        shutil.copy(top, dst / f"{name}.top"); saved[f"{name}.top"] = top.stat().st_size
    if conf:
        shutil.copy(conf, dst / f"{name}.oxdna"); saved[f"{name}.oxdna"] = conf.stat().st_size

    # --- sequence list (staples) if present ---
    sq = _first_existing(seq) or _first_existing(*(src.glob("*staples*.csv")), *(src.glob("*.seq")))
    if sq:
        shutil.copy(sq, dst / "sequences.csv"); saved["sequences.csv"] = sq.stat().st_size

    # --- metadata ---
    meta = {"name": name, "verdict": verdict, "frac": frac, "inspiration": inspiration,
            "source_dir": str(src), "files": list(saved)}
    # fold in fidelity / disassoc if cached
    for extra in (md / "fidelity.json", md / "disassoc.json"):
        if extra.exists():
            try:
                meta[extra.stem] = json.loads(extra.read_text())
            except Exception:
                pass
    (dst / "metadata.json").write_text(json.dumps(meta, indent=2))

    # --- PRUNE the raw, large trajectory files (PI: do not save >100MB traj data) ---
    pruned = []
    if prune:
        for fn in RAW_TRAJ:
            p = md / fn
            if p.exists():
                mb = p.stat().st_size / 1e6
                p.unlink()
                pruned.append(f"{fn} ({mb:.0f}MB)")
    return {"archive_dir": str(dst), "saved": list(saved), "pruned": pruned,
            "video": str(dst / "trajectory.mp4") if vid else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--src", required=True, help="structure dir (containing md_pi/)")
    ap.add_argument("--video")
    ap.add_argument("--seq")
    ap.add_argument("--verdict")
    ap.add_argument("--frac", type=float)
    ap.add_argument("--inspiration")
    ap.add_argument("--no-prune", action="store_true")
    ap.add_argument("--archive-root", default=str(ARCHIVE_ROOT))
    a = ap.parse_args()
    r = archive(a.name, a.src, a.video, a.seq, a.verdict, a.frac, a.inspiration,
                prune=not a.no_prune, archive_root=a.archive_root)
    print(json.dumps(r, indent=2))
    if r["video"]:
        print(f"\nVIDEO (the only deliverable to send): {r['video']}")
    if r["pruned"]:
        print(f"pruned raw trajectories: {', '.join(r['pruned'])}")


if __name__ == "__main__":
    main()
