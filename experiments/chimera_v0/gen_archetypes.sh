#!/usr/bin/env bash
# Populate the campaign with ALL shape archetypes (PI 2026-06-17: don't fixate on
# one archetype). One fresh representative per family -> oxDNA, within scaffold limits.
set -u
cd "$(dirname "$0")"
PLY=custom_ply; mkdir -p "$PLY"

# --- correct platonic solids + a low-res torus (coarse = synthesis scale) ---
python3 - <<'PY'
import numpy as np
P="custom_ply"
def write(name,V,F):
    V=np.array(V,float)
    with open(f"{P}/{name}.ply","w") as f:
        f.write(f"ply\nformat ascii 1.0\nelement vertex {len(V)}\nproperty float x\nproperty float y\nproperty float z\nelement face {len(F)}\nproperty list uchar int vertex_index\nend_header\n")
        for v in V: f.write(f"{v[0]:.5f} {v[1]:.5f} {v[2]:.5f}\n")
        for fc in F: f.write(f"{len(fc)} "+" ".join(map(str,fc))+"\n")
R=18.0
write("poly_octahedron",[[R,0,0],[-R,0,0],[0,R,0],[0,-R,0],[0,0,R],[0,0,-R]],
      [[0,2,4],[2,1,4],[1,3,4],[3,0,4],[2,0,5],[1,2,5],[3,1,5],[0,3,5]])
write("poly_tetrahedron",[[R,R,R],[R,-R,-R],[-R,R,-R],[-R,-R,R]],
      [[0,1,2],[0,3,1],[0,2,3],[1,3,2]])
c=R/np.sqrt(3); Vc=[[x,y,z] for x in(-c,c) for y in(-c,c) for z in(-c,c)]
write("poly_cube",Vc,[[0,1,3,2],[4,6,7,5],[0,2,6,4],[1,5,7,3],[0,4,5,1],[2,3,7,6]])
phi=(1+5**0.5)/2; s=R/np.sqrt(1+phi*phi)
Vi=[[-1,phi,0],[1,phi,0],[-1,-phi,0],[1,-phi,0],[0,-1,phi],[0,1,phi],
    [0,-1,-phi],[0,1,-phi],[phi,0,-1],[phi,0,1],[-phi,0,-1],[-phi,0,1]]
Vi=[[x*s,y*s,z*s] for x,y,z in Vi]
Fi=[[0,11,5],[0,5,1],[0,1,7],[0,7,10],[0,10,11],[1,5,9],[5,11,4],[11,10,2],
    [10,7,6],[7,1,8],[3,9,4],[3,4,2],[3,2,6],[3,6,8],[3,8,9],[4,9,5],
    [2,4,11],[6,2,10],[8,6,7],[9,8,1]]
write("poly_icosahedron",Vi,Fi)
# low-res torus (8x6 = 48 quads)
nu,nv,Rt,rt=8,6,14.0,5.0; Vt=[]
for i in range(nu):
    for j in range(nv):
        u=2*np.pi*i/nu; v=2*np.pi*j/nv
        Vt.append([(Rt+rt*np.cos(v))*np.cos(u),(Rt+rt*np.cos(v))*np.sin(u),rt*np.sin(v)])
Ft=[[i*nv+j,((i+1)%nu)*nv+j,((i+1)%nu)*nv+(j+1)%nv,i*nv+(j+1)%nv] for i in range(nu) for j in range(nv)]
write("poly_torus_lo",Vt,Ft)
print("wrote polyhedra + low-res torus")
PY

route(){ local out="iterations/arch_$1"; mkdir -p "$out"
  echo "[arch] route $1 <- $2.ply"
  python emit_mesh_pydaedalus.py --ply "$PLY/$2.ply" --out "$out" --turns "${3:-4}" >"$out/emit.log" 2>&1
  [ -s "$out/chimera.top" ] && echo "[arch]   OK $1 $(head -1 $out/chimera.top)" || { echo "[arch]   FAIL $1"; tail -2 "$out/emit.log"; }
}
# wireframe polyhedra (FACET)
route poly_octahedron  poly_octahedron
route poly_tetrahedron poly_tetrahedron
route poly_cube        poly_cube
route poly_icosahedron poly_icosahedron
# topological (genus / non-orientable)
route topo_torus  poly_torus_lo
route topo_mobius coarse_mobius
route topo_klein  coarse_klein
# wireframe vessels
route vessel_vase     coarse_vase
route vessel_mushroom coarse_mushroom
# composite (facet+twist+curve) + chimera (curved+poly splice) + letter
route composite_tprism  composite_twisted_prism
route chimera_capsulehex chimera_capsule_hex_prism
route letter_N letter_N

# SoR curved surfaces (DNAxiS principle)
for s in "sphere:--shape sphere --radius 13" "paraboloid:--shape paraboloid --radius 13 --aspect 1.5"; do
  name="${s%%:*}"; args="${s#*:}"; out="iterations/arch_sor_$name"; mkdir -p "$out"
  echo "[arch] dnaxis sor_$name"
  conda run -n cn24-agentic python emit_hemisphere_dnaxis.py $args --out "$out" --scaf p8064 >"$out/emit.log" 2>&1
  if [ -s "$out/hemisphere.top" ]; then cp "$out/hemisphere.top" "$out/chimera.top"; cp "$out/hemisphere.oxdna" "$out/chimera.oxdna"; cp "$out/chimera.oxdna" "$out/chimera.conf"; echo "[arch]   OK sor_$name $(head -1 $out/chimera.top)"; else echo "[arch]   FAIL sor_$name"; fi
done
echo "[arch] DONE"; for d in iterations/arch_*; do [ -s "$d/chimera.top" ] && echo "  $(basename $d): $(head -1 $d/chimera.top)"; done
