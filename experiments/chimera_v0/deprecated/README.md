# Deprecated cadnano-era scripts

These scripts were the original cadnano-bound pipeline (cadnano JSON →
tacoxDNA → oxDNA). Superseded by the 2026-04-23/2026-04-24 architectural
pivot to a dnaxis + pyDAEDALUS dual-tool 3D-native pipeline (cadnano's
honeycomb lattice doesn't fit 3D shapes; tacoxDNA crashed on the chimera).

Pivot commit: `ca2f232` ("checkpoint 2026-04-27: AFK pipeline complete + 3D-native pivot").
Active replacement: `splice_chimera.py` + `emit_hemisphere_dnaxis.py` +
pyDAEDALUS-emitted .oxdna domes.

Kept here for git-blame reference only; do not import.
