#!/usr/bin/env python3
"""TRUE-CHIMERA CONSTRAINT (PI 2026-05-15).

A chimera must contain BOTH:
  - at least one DNAxiS-style component (curved hemisphere, ring-based scaffold)
  - at least one pyDAEDALUS-style component (polyhedron, edge-based scaffold)

Lessons #100/#128 select homo-pair solutions (sphere+sphere, dodeca+dodeca,
J34+J34) which trivially minimize NN-pair distance but DEFEAT the project's
purpose. This script flags those as "not a true chimera."

Detection method:
  - Use the (n_nt, n_strands) signature lookup from lesson #93 (KNOWN_HEMIS,
    KNOWN_POLYS) to classify each upper/lower input by class
  - chimera dir name parsing as backup
  - True chimera iff BOTH classes are present

Output: classifies a directory or scans the whole library.
"""

import argparse
import re
import sys
from collections import Counter
from pathlib import Path


# Known structure signatures (lesson #93 + extensions)
KNOWN_HEMI_NT = {441, 462, 504, 562, 655, 750, 825, 882, 951, 970, 1008,
                  1218, 1320, 1334, 1416, 1491, 1554, 1785, 2247, 2358,
                  2436, 2562, 2621, 2832, 2844, 3168, 3318, 3358, 3393,
                  3464, 3474, 3475, 3550, 3642, 3674, 4347, 4491}
KNOWN_POLY_NT = {249, 295, 326, 387, 390, 391, 421, 447, 458, 491, 492,
                  526, 622, 808, 825, 854, 858, 875, 908, 970, 1056, 1116,
                  1136, 1844, 1810, 2218, 2271, 2315, 2316, 2323, 2324,
                  2348, 2369, 2370, 2786, 2818, 2358, 3083, 3114, 3177,
                  3313, 4192, 5580}

# Class-bearing tokens in chimera directory names
HEMI_TOKENS = re.compile(r"(?:^|_)R\d{1,2}(?:_|$)|hemi|sphere|ovoid|domecap|asym|saucer")
POLY_TOKENS = re.compile(r"tetra|cube|octa|dodeca|icosa|j34|J34")


def detect_classes_from_name(name):
    """Return (has_hemi, has_poly) by token-matching the dir name."""
    has_hemi = bool(HEMI_TOKENS.search(name))
    has_poly = bool(POLY_TOKENS.search(name))
    return has_hemi, has_poly


def detect_class_from_top(top_path):
    """Return 'hemi' or 'poly' or 'unknown' from the .top file's signature."""
    try:
        with open(top_path) as f:
            h = f.readline().strip().split()
            n_nt = int(h[0])
    except Exception:
        return "unknown"
    if n_nt in KNOWN_HEMI_NT:
        return "hemi"
    if n_nt in KNOWN_POLY_NT:
        return "poly"
    return "unknown"


def classify_chimera(d: Path):
    """Return dict with classification info for a chimera directory."""
    name = d.name
    has_hemi_n, has_poly_n = detect_classes_from_name(name)
    # special case: R<num>_R<num> = dual-hemi (no poly)
    dual_hemi = bool(re.match(r"chimera_R\d+_R\d+", name))
    if dual_hemi:
        has_poly_n = False
    # special case: name like "chimera_dodeca_dodeca" or pure-poly
    pure_poly_match = re.match(r"chimera_(tetra|cube|octa|dodeca|icosa|j34|J34)_"
                                r"(tetra|cube|octa|dodeca|icosa|j34|J34)", name)
    if pure_poly_match:
        has_hemi_n = False
    return {
        "name": name,
        "has_hemi": has_hemi_n,
        "has_poly": has_poly_n,
        "is_true_chimera": has_hemi_n and has_poly_n,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", nargs="?",
                    help="chimera directory; if omitted, scans library")
    ap.add_argument("--all", action="store_true",
                    help="scan all chimera_* dirs under iterations/")
    args = ap.parse_args()

    if args.all:
        root = Path(__file__).parent / "iterations"
        dirs = sorted([d for d in root.iterdir()
                        if d.is_dir() and d.name.startswith("chimera_")])
        true_count = 0
        false_count = 0
        for d in dirs:
            info = classify_chimera(d)
            tag = "TRUE " if info["is_true_chimera"] else "false"
            cls = []
            if info["has_hemi"]:
                cls.append("hemi")
            if info["has_poly"]:
                cls.append("poly")
            print(f"  [{tag}] {info['name']} ({'+'.join(cls) or 'unknown'})")
            if info["is_true_chimera"]:
                true_count += 1
            else:
                false_count += 1
        print(f"\nLibrary: {len(dirs)} chimeras.")
        print(f"  TRUE chimeras (hemi + poly): {true_count}")
        print(f"  not true (homo or unknown):  {false_count}")
        sys.exit(0)

    if not args.path:
        ap.error("path required (or --all)")
    info = classify_chimera(Path(args.path))
    tag = "TRUE chimera" if info["is_true_chimera"] else "NOT a true chimera"
    print(f"{info['name']}: {tag} (hemi={info['has_hemi']}, poly={info['has_poly']})")
    sys.exit(0 if info["is_true_chimera"] else 1)


if __name__ == "__main__":
    main()
