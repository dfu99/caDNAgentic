#!/usr/bin/env python3
"""Disk-trimmer for the forever-growing archive (PI: keep every structure; but the
campaign must not die of a full disk). For each SETTLED design (has a verdict, >6h
old), keep only the essentials and drop bulky reproducible MD/routing scratch:
  KEEP : chimera.top, chimera.oxdna  (the design — renderable for the collage)
         md_pi/disassoc.json         (the MD verdict)
  DROP : md_pi/{relax_last,min_last}.conf, traj/energy/log/input, init.*,
         chimera.conf (dup of oxdna), DNAxiS intermediates (hemisphere.*, *.csv,
         pathway/modules/funcseq/connections, prova_xovers.json, *console*, log.txt)
The structure + verdict are preserved forever; only re-runnable scratch is removed.
collage_all.py falls back to chimera.top/oxdna when relax_last.conf is gone.
Idempotent. Cron every 6h:
  0 */6 * * * /usr/bin/python3 .../trim_md_pi.py >> .../logs/trim.log 2>&1
"""
import os, glob, time
EXP = os.path.dirname(os.path.abspath(__file__))
ITER = os.path.join(EXP, "iterations")
KEEP = {"chimera.top", "chimera.oxdna"}
# keep relax_last.conf + init.top too: tiny (~180 KB) and needed to render the
# post-MD (relaxed-state) collages (PI 2026-06-25). disassoc.json is the verdict.
KEEP_MDPI = {"disassoc.json", "relax_last.conf", "init.top"}
SETTLE = 6 * 3600

def trim_dir(d):
    dj = os.path.join(d, "md_pi", "disassoc.json")
    if not os.path.exists(dj):
        return 0
    if time.time() - os.path.getmtime(dj) < SETTLE:
        return 0
    freed = 0
    for f in os.listdir(d):
        fp = os.path.join(d, f)
        if os.path.isfile(fp) and f not in KEEP:
            try: freed += os.path.getsize(fp); os.remove(fp)
            except OSError: pass
    mp = os.path.join(d, "md_pi")
    if os.path.isdir(mp):
        for f in os.listdir(mp):
            fp = os.path.join(mp, f)
            if os.path.isfile(fp) and f not in KEEP_MDPI:
                try: freed += os.path.getsize(fp); os.remove(fp)
                except OSError: pass
    return freed

def main():
    total = 0; n = 0
    for d in glob.glob(os.path.join(ITER, "auto_*")):
        f = trim_dir(d)
        if f: total += f; n += 1
    print("[%s] trimmed %d designs, freed %.1f GB" % (time.strftime("%Y-%m-%d %H:%M:%S"), n, total/1e9))

if __name__ == "__main__":
    main()
