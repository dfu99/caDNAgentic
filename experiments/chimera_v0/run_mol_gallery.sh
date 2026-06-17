#!/usr/bin/env bash
# Render the "actual molecular model" gallery — real ChimeraX nucleotide cartoons
# of MD-folded DNA. ss=1 (software GL; ss=2 OOM-grinds on big structures).
# Each render is timeout-bounded so one slow structure can't block the rest.
set -u
cd "$(dirname "$0")"
MOL=figures/mol
mkdir -p "$MOL"

render() {  # name top conf out size turn timeout
  local name="$1" top="$2" conf="$3" out="$4" size="$5" turn="$6" tmo="$7"
  echo "[gallery] $name -> $out (size $size, ${tmo}s budget)"
  timeout "$tmo" python render_still_chimerax.py \
    --top "$top" --conf "$conf" --out "$out" --size "$size" --ss 1 \
    --turn "$turn" 2>&1 | tail -3
  [ -s "$out" ] && echo "[gallery]   OK $(du -h "$out" | cut -f1)" || echo "[gallery]   MISS $name"
}

# 1) HERO — twisted-prism composite, MD-folded (the MagicDNA twist DOF), 12.5k nt
render twisted_prism \
  iterations/composite_twisted_prism/chimera.top \
  iterations/composite_twisted_prism/md_pi/relax_last.conf \
  "$MOL/twisted_prism_folded.png" 1200 $'turn x -72\nturn y 16' 600

# 2) letters routed as actual DNA (gentle tilt keeps the glyph readable)
for L in C E L; do
  render letter_$L \
    iterations/letter_$L/chimera.top \
    iterations/letter_$L/chimera.oxdna \
    "$MOL/letter_$L.png" 900 $'turn x -16\nturn y 8' 360
done

# 3) spell CELL from the per-letter molecular renders
if [ -s "$MOL/letter_C.png" ] && [ -s "$MOL/letter_E.png" ] && [ -s "$MOL/letter_L.png" ]; then
  python montage_word.py --word CELL \
    --letters C=$MOL/letter_C.png E=$MOL/letter_E.png L=$MOL/letter_L.png \
    --out "$MOL/word_CELL_dna.png" 2>&1 | tail -2
fi

# 4) totem — tall 3-technique STABLE composite, 45.7k nt (heavy; best-effort, last)
render totem \
  iterations/composite_totem/chimera.top \
  iterations/composite_totem/md_pi/relax_last.conf \
  "$MOL/totem_folded.png" 1000 $'turn x -82\nturn y 10' 900

echo "[gallery] DONE"
ls -la "$MOL"/*.png 2>/dev/null
