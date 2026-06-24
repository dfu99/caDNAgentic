#!/usr/bin/env python3
"""Clean out reproducible RunPod / routing scratch across the WHOLE archive.

trim_md_pi.py only trims `auto_*` dirs that have a settled disassoc.json. The paused
campaign left ~23 GB of orphaned RunPod MD scratch (trajectories, dup confs, DNAxiS
routing intermediates) in dirs that never settled, plus every named exploration dir
the old trimmer skipped. On WD_BLACK's 1 MB cluster size, each of these ~72k small
files also wastes up to a full cluster, so removing them frees far more than their
logical size.

KEEP forever (the design + the verdict + provenance diagrams):
  chimera.oxdna, chimera.top         (the renderable molecular model)
  md_pi/disassoc.json                (the MD verdict)
  *.png                              (routing / schlegel provenance diagrams)
  *.ply, *.json (non-scratch), *.txt (kept unless clearly a log)

DROP (all reproducible by re-running MD or routing):
  chimera.conf                       (byte-dup of chimera.oxdna)
  md_pi/traj*.dat, traj.dat          (MD trajectories — verdict already extracted)
  md_pi/energy_*.dat, *.log, input_* (MD scratch)
  md_pi/{min_last,relax_last,init,final}.conf, init.top  (intermediate confs)
  hemisphere.{oxdna,conf}, *.pickle, *.cndo, *.cndo.oxdna, *.csv  (DNAxiS/routing intermediates)
  prova_xovers.json, *console*

Only touches dirs whose mtime is >6 h old (settled, not mid-write). Idempotent.
Default DRY-RUN; pass --apply to delete. Pass --exclude-list FILE to protect
specific dir basenames (e.g. structures currently being rendered).
"""
import os, sys, glob, time, json

EXP = os.path.dirname(os.path.abspath(__file__))
ITER = os.path.join(EXP, "iterations")
SETTLE = 6 * 3600
APPLY = "--apply" in sys.argv

KEEP = {"chimera.oxdna", "chimera.top"}
KEEP_MDPI = {"disassoc.json"}
DROP_EXACT = {"chimera.conf", "prova_xovers.json"}
DROP_PREFIX = ("traj", "energy_", "input_", "min.log", "relax.log", "init.",
               "min_last", "relax_last", "final.conf", "hemisphere.")
DROP_SUFFIX = (".pickle", ".cndo", ".cndo.oxdna", ".log", ".csv")

exclude = set()
if "--exclude-list" in sys.argv:
    p = sys.argv[sys.argv.index("--exclude-list") + 1]
    if os.path.exists(p):
        exclude = set(l.strip() for l in open(p) if l.strip())


def droppable(f, in_mdpi):
    if f in (KEEP_MDPI if in_mdpi else KEEP):
        return False
    if f.endswith(".png") or f.endswith(".ply"):
        return False
    if f in DROP_EXACT:
        return True
    if f.startswith(DROP_PREFIX):
        return True
    if f.endswith(DROP_SUFFIX):
        return True
    if "console" in f:
        return True
    # md_pi intermediate confs already covered; anything else stays
    return False


def main():
    now = time.time()
    freed = 0
    nfiles = 0
    ndirs = 0
    for d in sorted(glob.glob(os.path.join(ITER, "*"))):
        if not os.path.isdir(d):
            continue
        if os.path.basename(d) in exclude:
            continue
        if now - os.path.getmtime(d) < SETTLE:
            continue
        touched = False
        for base, in_mdpi in ((d, False), (os.path.join(d, "md_pi"), True)):
            if not os.path.isdir(base):
                continue
            for f in os.listdir(base):
                fp = os.path.join(base, f)
                if not os.path.isfile(fp):
                    continue
                if droppable(f, in_mdpi):
                    try:
                        sz = os.path.getsize(fp)
                    except OSError:
                        continue
                    freed += sz
                    nfiles += 1
                    touched = True
                    if APPLY:
                        try:
                            os.remove(fp)
                        except OSError:
                            pass
        if touched:
            ndirs += 1
    mode = "DELETED" if APPLY else "WOULD DELETE (dry-run)"
    print("[%s] %s %d files / %.2f GB logical across %d dirs%s" % (
        time.strftime("%Y-%m-%d %H:%M:%S"), mode, nfiles, freed / 1e9, ndirs,
        "" if APPLY else "  (pass --apply to delete)"))


if __name__ == "__main__":
    main()
