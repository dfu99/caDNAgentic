"""Place complementary staples on the populated chimera scaffold JSON."""

import argparse
import json
from pathlib import Path

EMPTY = [-1, -1, -1, -1]
ROOT = Path(__file__).resolve().parent.parent.parent


def place_staples(design: dict, target_staple_bp: int = 32) -> dict:
    """Place staples on every populated scaffold base.

    Each scaffold base gets a paired staple base at the same (helix, idx).
    Staple direction is OPPOSITE to scaffold (5'<->3' swapped).
    Staples are broken into oligos every `target_staple_bp` bases along each
    helix. The last oligo per helix may be shorter; if it would be <18 bp,
    we extend the previous oligo to absorb it.
    """
    by_num = {v["num"]: v for v in design["vstrands"]}
    oligo_lengths = []

    for v in design["vstrands"]:
        num = v["num"]
        scaf = v["scaf"]
        # Find runs of populated scaf entries
        runs = []
        cur = []
        for i, e in enumerate(scaf):
            if e != EMPTY:
                cur.append(i)
            else:
                if cur:
                    runs.append(cur)
                    cur = []
        if cur:
            runs.append(cur)

        for run in runs:
            n = len(run)
            # Decide oligo break points
            if n < 18:
                # too short for staple — skip
                continue
            cuts = list(range(0, n, target_staple_bp))
            cuts.append(n)
            # If last segment <18, merge with previous
            for k in range(len(cuts) - 1, 0, -1):
                if cuts[k] - cuts[k - 1] < 18 and k > 1:
                    cuts.pop(k - 1)

            # Place staple bases. Staple direction reversed from scaffold.
            is_even = (num % 2 == 0)
            for seg_start, seg_end in zip(cuts[:-1], cuts[1:]):
                seg = run[seg_start:seg_end]
                seg_len = len(seg)
                oligo_lengths.append(seg_len)
                for k_in_seg, abs_i in enumerate(seg):
                    # Staple is reverse of scaffold
                    if not is_even:
                        # scaf even: i-1 -> i -> i+1 ; staple goes i+1 -> i -> i-1
                        prev_h = num if k_in_seg > 0 else -1
                        prev_i = abs_i + 1 if k_in_seg > 0 else -1  # staple 5' is the LATER scaf idx
                        next_h = num if k_in_seg < seg_len - 1 else -1
                        next_i = abs_i - 1 if k_in_seg < seg_len - 1 else -1
                    else:
                        # scaf odd: i+1 -> i -> i-1; staple i-1 -> i -> i+1
                        prev_h = num if k_in_seg > 0 else -1
                        prev_i = abs_i - 1 if k_in_seg > 0 else -1
                        next_h = num if k_in_seg < seg_len - 1 else -1
                        next_i = abs_i + 1 if k_in_seg < seg_len - 1 else -1
                    v["stap"][abs_i] = [prev_h, prev_i, next_h, next_i]

    return design, oligo_lengths


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--in", dest="inp", type=Path,
                   default=ROOT / "experiments" / "chimera_v0" / "iterations" / "scaffold_v14_R20.json")
    p.add_argument("--out", type=Path,
                   default=ROOT / "experiments" / "chimera_v0" / "iterations" / "scaffold_v14_R20_stapled.json")
    p.add_argument("--target", type=int, default=32)
    args = p.parse_args()

    design = json.loads(args.inp.read_text())
    design, lengths = place_staples(design, args.target)
    args.out.write_text(json.dumps(design, indent=1))

    n_pop_scaf = sum(1 for v in design["vstrands"] for e in v["scaf"] if e != EMPTY)
    n_pop_stap = sum(1 for v in design["vstrands"] for e in v["stap"] if e != EMPTY)
    in_window = sum(1 for L in lengths if 18 <= L <= 50)
    print(f"Wrote: {args.out}")
    print(f"  Scaffold bp:       {n_pop_scaf}")
    print(f"  Staple bp:         {n_pop_stap}")
    print(f"  Staple oligos:     {len(lengths)}")
    print(f"  Length min/median/max: {min(lengths) if lengths else 0}/"
          f"{sorted(lengths)[len(lengths)//2] if lengths else 0}/"
          f"{max(lengths) if lengths else 0}")
    print(f"  In [18,50] window: {in_window}/{len(lengths)} ({100*in_window/max(1,len(lengths)):.0f}%)")


if __name__ == "__main__":
    main()
