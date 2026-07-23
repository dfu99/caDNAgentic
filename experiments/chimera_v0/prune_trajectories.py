#!/usr/bin/env python3
"""prune_trajectories.py — drop bulky oxDNA trajectories, keep verdict + repro.

PI policy (2026-06-01): "You don't have to save every trajectory file - those
get really big. Just keep videos and verdicts. If we see a trajectory we like
and are curious about, we'll reproduce it."

Every MD run here is *deterministically reproducible* — the seed is fixed in
the input file (e.g. `seed = 19382`) — so the raw trajectory carries no
information that init.conf + init.top + input can't regenerate exactly. The
artifacts worth keeping are small: the verdict (disassoc*.json), the final
conf, the energy log, the rendered video, and the inputs needed to re-run.

This drops the large `traj*.dat` files ONLY when the run is both
  (a) FINISHED   — a final/last conf exists, and
  (b) REPRODUCIBLE — topology + an input file are present.
Anything that fails those guards is left untouched and reported, so an
in-flight or crashed run is never silently gutted.

Usage:
  prune_trajectories.py [ROOT ...]            # dry-run: show what would free
  prune_trajectories.py --execute [ROOT ...]  # actually delete
Default ROOT: experiments/chimera_v0/iterations
"""
import argparse
import sys
from pathlib import Path

# Any file whose name contains this is a trajectory (traj.dat, traj_relax.dat,
# traj_min.dat, md_traj.dat, pre_traj.dat, stage2_traj.dat, ...).
TRAJ_GLOB = "*traj*.dat"


def _has_glob(d: Path, *patterns):
    return any(any(d.glob(p)) for p in patterns)


def find_prunable(roots):
    """Yield (path, size, reason) for each trajectory file; reason='' if safe.

    Naming-agnostic: a dir's trajectories are safe to drop iff the run is
    FINISHED (some *final*.conf / *last*.conf was written) and REPRODUCIBLE
    (a topology *.top and an *input* file are present so it can be re-run).
    """
    seen = set()
    for root in roots:
        for f in Path(root).rglob(TRAJ_GLOB):
            d = f.parent
            if d not in seen:
                seen.add(d)
            if not f.is_file():
                continue
            if not _has_glob(d, "*final*.conf", "*last*.conf"):
                reason = "NOT FINISHED (no final/last conf)"
            elif not _has_glob(d, "*.top") or not _has_glob(d, "*input*"):
                reason = "NOT REPRODUCIBLE (missing top/input)"
            else:
                reason = ""  # safe
            yield f, f.stat().st_size, reason


def prune(roots, execute=False):
    safe_bytes = skip_bytes = 0
    safe, skipped = [], []
    for f, size, reason in find_prunable(roots):
        if reason:
            skipped.append((f, size, reason)); skip_bytes += size
        else:
            safe.append((f, size)); safe_bytes += size
            if execute:
                f.unlink(missing_ok=True)
    mb = lambda b: b / (1024 * 1024)
    verb = "Freed" if execute else "Would free"
    for f, size in sorted(safe, key=lambda x: -x[1]):
        print(f"  [{'drop' if execute else 'DROP'}] {mb(size):8.1f} MB  {f}")
    for f, size, reason in skipped:
        print(f"  [KEEP] {mb(size):8.1f} MB  {f}  <- {reason}")
    print(f"\n{verb}: {mb(safe_bytes):,.0f} MB across {len(safe)} files"
          f"  |  kept (unsafe): {mb(skip_bytes):,.0f} MB across {len(skipped)} files")
    if not execute and safe:
        print("Re-run with --execute to delete.")
    return safe_bytes


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("roots", nargs="*",
                    default=["experiments/chimera_v0/iterations"],
                    help="directories to scan")
    ap.add_argument("--execute", action="store_true", help="actually delete (default: dry-run)")
    args = ap.parse_args()
    roots = [Path(r) for r in args.roots]
    missing = [r for r in roots if not r.exists()]
    if missing:
        sys.exit(f"no such directory: {', '.join(map(str, missing))}")
    prune(roots, execute=args.execute)


if __name__ == "__main__":
    main()
