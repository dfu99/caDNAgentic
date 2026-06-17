#!/usr/bin/env python3
"""montage_word.py — tile per-letter molecular stills into a word.

Each input PNG is an actual ChimeraX molecular render of one letter routed as
DNA. This trims each to its non-white content, pads to a common height, and
lays them left-to-right on white to spell the word. The result is still a row
of real molecular models — not a schematic.

Usage:
  montage_word.py --letters C=figures/mol/letter_C.png E=... L=... --word CELL \
                  --out figures/mol/word_CELL.png
"""
import argparse
from pathlib import Path

from PIL import Image


def trim(im, bg=(255, 255, 255), pad=18):
    """Crop white margins, leave a small uniform pad."""
    from PIL import ImageChops
    rgb = im.convert("RGB")
    diff = ImageChops.difference(rgb, Image.new("RGB", rgb.size, bg))
    bbox = diff.getbbox()
    if bbox:
        im = im.crop(bbox)
    w, h = im.size
    out = Image.new("RGB", (w + 2 * pad, h + 2 * pad), bg)
    out.paste(im.convert("RGB"), (pad, pad))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--letters", nargs="+", required=True,
                    help="LETTER=path.png pairs")
    ap.add_argument("--word", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--gap", type=int, default=26)
    args = ap.parse_args()

    bank = {}
    for spec in args.letters:
        k, p = spec.split("=", 1)
        bank[k.upper()] = trim(Image.open(p))

    tiles = [bank[c.upper()] for c in args.word]
    H = max(t.height for t in tiles)
    # scale each to common height, preserving aspect
    scaled = []
    for t in tiles:
        w = round(t.width * H / t.height)
        scaled.append(t.resize((w, H), Image.LANCZOS))
    W = sum(t.width for t in scaled) + args.gap * (len(scaled) - 1)
    canvas = Image.new("RGB", (W, H), (255, 255, 255))
    x = 0
    for t in scaled:
        canvas.paste(t, (x, 0))
        x += t.width + args.gap
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    canvas.save(args.out)
    print(f"wrote {args.out} ({W}x{H})")


if __name__ == "__main__":
    main()
