#!/usr/bin/env bash
# Direct oat->ChimeraX molecular stills (tube/cartoon style — the path proven to
# render on this OSMesa software-GL box; `nucleotides ladder` OOMs, so it's out).
set -u
cd "$(dirname "$0")"
MOL=figures/mol
mkdir -p "$MOL"

still() {  # name top conf out size turn timeout
  local name="$1" top="$2" conf="$3" out="$4" size="$5" turn="$6" tmo="$7"
  mkdir -p "$(dirname "$out")"
  local outabs; outabs=$(realpath -m "$out")  # ChimeraX `save` resolves relative paths from ITS cwd
  local W; W=$(mktemp -d /tmp/molstill_XXXX)
  echo "[batch] $name: oat convert…"
  if ! oat oxDNA_PDB "$top" "$conf" 35 -o "$W/m.pdb" -q >"$W/oat.log" 2>&1; then
    echo "[batch]   $name OAT FAIL"; rm -rf "$W"; return; fi
  cat > "$W/s.cxc" <<EOF
set bgColor white
open $W/m.pdb
hide atoms
cartoon
cartoon style nucleic xsection oval width 14 thickness 14
color bychain
lighting soft
graphics silhouettes true width 1.6
view orient
$turn
save $outabs width $size height $size supersample 1
exit
EOF
  echo "[batch] $name: chimerax render…"
  timeout "$tmo" chimerax --offscreen --nogui "$W/s.cxc" >"$W/cx.log" 2>&1
  if [ -s "$out" ]; then echo "[batch]   $name OK ($(du -h "$out"|cut -f1))"; \
    else echo "[batch]   $name MISS"; tail -5 "$W/cx.log"; fi
  rm -rf "$W"
}

# letters routed as actual DNA — gentle tilt keeps the glyph legible
for L in C E L; do
  still letter_$L iterations/letter_$L/chimera.top iterations/letter_$L/chimera.oxdna \
    "$MOL/letter_$L.png" 820 $'turn x -14\nturn y 6' 360
done

if [ -s "$MOL/letter_C.png" ] && [ -s "$MOL/letter_E.png" ] && [ -s "$MOL/letter_L.png" ]; then
  python montage_word.py --word CELL \
    --letters C=$MOL/letter_C.png E=$MOL/letter_E.png L=$MOL/letter_L.png \
    --out "$MOL/word_CELL_dna.png" 2>&1 | tail -2
fi

# totem — 3-technique STABLE composite, 45.7k nt (~1.1M atoms; heavy, best-effort)
still totem iterations/composite_totem/chimera.top \
  iterations/composite_totem/md_pi/relax_last.conf \
  "$MOL/totem_folded.png" 950 $'turn x -82\nturn y 10' 1200

echo "[batch] DONE"
ls -la "$MOL"/*.png 2>/dev/null
