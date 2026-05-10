# Attempted iterations (dead-ends)

Each subdir is an exploratory pyDAEDALUS run that did NOT make it into the
active chimera pipeline. Kept for reproducibility / future debugging.

| Dir              | What it tried                                                         | Why dead-ended                                                                                |
| ---------------- | --------------------------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| `j34_pyd`        | J34 pentagonal orthobirotunda with **doubleXOVs** routing (33 bp).    | Active variant uses singleXOVs (`iterations/j34_singleXO/`); doubleXOVs not used downstream.  |
| `trunc_icosa_pyd` | Truncated icosahedron (J13) doubleXOVs routing.                      | tacoxDNA's `CanDo_oxDNA.py` raises "error processing circular strand" on this `.cndo`. Blocked. |
| `v14_dome_pyd`   | V14 freq-2 dome geometry only (PNG previews, no `.cndo`).             | Pre-pivot geometry sketches; superseded by dnaxis hemisphere + J34 dome chimera.              |
| `v14_full_pyd`   | V14 freq-2 full sphere geometry (PNG previews, no `.cndo`).           | Same as above — pre-pivot exploration.                                                         |

If any of these resurfaces as needed (e.g., truncated icosa once the tacoxDNA
bug is patched), promote it back up to `iterations/`.
