#!/usr/bin/env bash
# Render a grid of battery molecular models (initial routed structures), tube
# style, to show the geometric breadth. Local ChimeraX (pod runs MD meanwhile).
set -u
cd "$(dirname "$0")"
MOL=figures/mol/battery; mkdir -p "$MOL"
SET="arc150 scurve160 wave3 helix180 coil360 ring360"

still() {  # name
  local d="iterations/battery_$1" out="$MOL/$1.png"
  local W; W=$(mktemp -d /tmp/bstill_XXXX)
  oat oxDNA_PDB "$d/chimera.top" "$d/chimera.oxdna" 35 -o "$W/m.pdb" -q >/dev/null 2>&1 || { echo "oat fail $1"; return; }
  cat > "$W/s.cxc" <<EOF
set bgColor white
open $W/m.pdb
hide atoms
cartoon
cartoon style nucleic xsection oval width 16 thickness 16
color bychain
lighting soft
graphics silhouettes true width 1.8
view orient
turn x -20
save $(realpath -m "$out") width 560 height 560 supersample 1
exit
EOF
  timeout 240 chimerax --offscreen --nogui "$W/s.cxc" >/dev/null 2>&1
  [ -s "$out" ] && echo "ok $1" || echo "MISS $1"
  rm -rf "$W"
}

for n in $SET; do still "$n"; done

python3 << 'PYEOF'
from PIL import Image, ImageChops
import os
names="arc150 scurve160 wave3 helix180 coil360 ring360".split()
def trim(p,pad=10):
    im=Image.open(p).convert('RGB'); d=ImageChops.difference(im,Image.new('RGB',im.size,(255,255,255)))
    bb=d.getbbox();
    if bb: im=im.crop(bb)
    w,h=im.size; o=Image.new('RGB',(w+2*pad,h+2*pad),(255,255,255)); o.paste(im,(pad,pad)); return o
mol="figures/mol/battery"
tiles=[trim(f"{mol}/{n}.png") for n in names if os.path.exists(f"{mol}/{n}.png")]
if tiles:
    cell=max(max(t.size) for t in tiles)
    cols=3; rows=(len(tiles)+cols-1)//cols; gap=14
    W=cols*cell+(cols+1)*gap; H=rows*cell+(rows+1)*gap
    grid=Image.new('RGB',(W,H),(255,255,255))
    for i,t in enumerate(tiles):
        r,c=divmod(i,cols); x=gap+c*(cell+gap)+(cell-t.width)//2; y=gap+r*(cell+gap)+(cell-t.height)//2
        grid.paste(t,(x,y))
    grid.save("figures/mol/battery_grid.png"); print("wrote battery_grid.png",grid.size)
PYEOF
ls -la figures/mol/battery_grid.png 2>/dev/null
