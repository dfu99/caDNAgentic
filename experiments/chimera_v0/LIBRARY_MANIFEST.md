# CADNAgentic Chimera Library Manifest

Last refreshed: 2026-05-15 (cron-tick — added J34+J34 barrel, saucers, +R+J34 extension).
All variants under `experiments/chimera_v0/iterations/`.
Total: ~170 variants spanning 6 eras. Sorted by SCAFFOLD max bond (splicer
attribution per lesson #107, decomposed eval). Lower = cleaner splice.

## ABSOLUTE LEADERBOARD (scaffold max, May 15)

| # | Variant | Scaffold | Staple | nt | WC-ready | Notes |
|---|---------|----------|--------|----|----------|-------|
| 1 | **J34+J34 barrel v12b** | **1.65** | 4.77 | 14760 | ✓ 97% | NEW RECORD; needs p8064 |
| 2 | R12+R12 sphere v12b | 1.69 | **0.43** | 3006 | ✓ 100% | full structure clean |
| 3 | dodeca+dodeca v12b | 1.69 | 2.79 | 9690 | ✓ 98% | |
| 4 | icosa+icosa v12b | 1.69 | 5.45 | 9602 | ✓ — | lesson #89 retracted |
| 5 | icosa+tetra v12b | 1.69 | 5.45 | 6321 | ✓ 98% | NEW (lesson #123) |
| 6 | R10+R10 sphere v12b | 1.72 | 0.46 | 1971 | ✓ 100% | |
| 7 | R10+R12 asym v12b | 1.72 | 0.46 | 2460 | — | |
| 8 | R9+R9 sphere v12b | 1.75 | 0.46 | 1632 | ✓ 100% | smallest sub-M13 |
| 9 | R9+R10 asym v12b | 1.75 | 0.46 | 1845 | — | |
| 10 | R12+R9 dome-cap v12b | 1.75 | 0.46 | 2304 | — | dome topology |
| 11 | tetra+tetra v12b | 1.85 | 2.92 | 1857 | — | first scaffold-clean pure-poly |
| 12 | dodeca+tetra v12b | 1.85 | 2.92 | 6321 | — | |
| 13 | dodeca+octa v12b | 1.87 | 4.94 | 7224 | — | NEW (lesson #123) |
| 14 | tetra+cube v12b | 1.87 | 2.92 | 2672 | — | |
| 15 | tetra+icosa v12b | 1.87 | 5.45 | 5138 | — | |
| 16 | tetra+J34 v12b | 1.92 | 4.77 | 7356 | ✓ 97% | NEW (lesson #126) |

Total scaffold-clean variants (<2 nm): 16. Tetra-hub combos dominate.

## NEW Saucer Family (poly base + hemi cap, lesson #125)

| Variant | Scaffold | nt | bbox |
|---------|----------|----|----|
| dodeca+R9 saucer | 2.60 | 6330 | 57 |
| dodeca+R10 saucer | 3.05 | 6543 | 57 |
| icosa+R9 saucer | 3.04 | 6330 | 55 |
| dodeca+R12 saucer | 3.31 | 7032 | 59 |

## NEW R+J34 Extension (large-hemi rotunda)

| Variant | Pair | Scaffold | nt |
|---------|------|----------|----|
| R15+J34 v12b | 3.04 | 3.20 | 8676 |
| R18+J34 v12b | 4.75 | 4.87 | 9810 |
| R20+J34 v12b | 6.01 | 6.14 | 10923 |
| R22+J34 v12b | 6.63 | 6.80 | 11486 |

## Predictor (lesson #128)

For any pair, `expected_pair_nm ≈ 0.40·|R_eff_a − R_eff_b| + 0.43`.
Use `effective_radius.py` to compute R_eff for any structure.
Threshold: `predicted_pair < 1.5 nm` → likely scaffold-clean.

## Five Era Hierarchy

1. **Dnaxis-only era** (NEW, lessons #108-#114): hemi+hemi spheres & ovoids.
   First scaffold-AND-staple-clean variants. Absolute leader R12+R12 sphere
   at 1.69 nm scaffold + 0.43 staple = 1.69 nm total max bond.
2. **Pure-poly V12b era** (NEW, lessons #115-#117): V12b auto-NN on
   pyDAEDALUS polyhedron pairs. Retracts lessons #88-#89. icosa+icosa
   goes from 20.30 → 1.69 nm (12x). 6 scaffold-clean pure-poly combos.
3. **Hemi+poly V12b era** (lessons #102-#106): V12b auto-NN with hemi
   base + polyhedron upper. R9 universal sweet spot. ~30 variants.
4. **Hemi+poly legacy v1/v4 era** (lessons #66-#101): centroid-distance
   splicer. ~60 variants. Mostly retracted/improved by V12b retests.
5. **Multi-cap V11 compose era** (lesson #96): multi-element pure-poly
   towers. ~10 variants. NOT yet ported to V12b.

## Era 1: Dnaxis-only Family (LEADERS)

| # | Variant | nt | Scaffold max | Staple max | Bbox | Notes |
|---|---------|----|--------------|------------|------|-------|
| 1 | `R12_R12_sphere_v12b` | 3006 | **1.69** | 0.43 | 23.9 | ABSOLUTE LEADER |
| 2 | `R10_R10_sphere_v12b` | 1971 | 1.72 | 0.46 | 21.6 | |
| 3 | `R9_R9_sphere_v12b` | 1632 | 1.75 | 0.46 | 19.4 | smallest sphere |
| 4 | `R9_R10_asym_v12b` | 1845 | 1.75 | 0.46 | — | smallest asymmetric |
| 5 | `R9_R12_ovoid_v12b` | 2334 | 1.75 | 0.46 | 23.9 | pear shape |
| 6 | `R10_R12_asym_v12b` | 2460 | 1.72 | 0.46 | — | clean asymmetric |
| 7 | `R12_R9_domecap_v12b` | 2304 | 1.75 | 0.46 | 23.9 | architectural dome-cap |
| 8 | `R15_R15_sphere_v12b` | 4707 | 2.06 | 0.42 | 30.7 | R≥15 emitter-limited |
| 9 | `R18_R18_sphere_v12b` | 6948 | 2.06 | 0.45 | 37.5 | biggest sub-M13 sphere |

## Era 2: Pure-poly V12b (NEW scaffold-clean)

| # | Variant | nt | Scaffold max | Legacy v1 | Speedup |
|---|---------|----|--------------|-----------|---------|
| 1 | `dodeca_dodeca_v12b` | 9690 | **1.69** | 6.90 | 4.1x |
| 2 | `icosa_icosa_v12b` | 9602 | **1.69** | 20.30 | **12.0x** |
| 3 | `tetra_tetra_v12b` | 1857 | 1.85 | 5.10 | 2.7x |
| 4 | `dodeca_tetra_v12b` | 6321 | 1.85 | 7.71 | 4.2x |
| 5 | `tetra_cube_v12b` | 2672 | 1.87 | — | — |
| 6 | `tetra_icosa_v12b` | 5138 | 1.87 | — | — |
| 7 | `cube_cube_v12b` | 3788 | 2.01 | 12.15 | 6.0x |
| 8 | `tetra_octa_v12b` | 2760 | 2.12 | 4.94 | 2.3x |
| 9 | `dodeca_icosa_v12b` | 9602 | 2.18 | — | — |
| 10 | `dodeca_cube_v12b` | 7136 | 2.59 | 15.30 | 5.9x |
| 11 | `tetra_dodeca_v12b` | 5226 | 2.68 | — | — |
| 12 | `octa_dodeca_v12b` | 6342 | 2.75 | 20.89 | 7.6x |
| 13 | `octa_octa_v12b` | 3876 | 2.80 | 5.15 | 1.8x |
| 14 | `octa_icosa_v12b` | 6254 | 2.82 | — | — |
| 15 | `cube_icosa_v12b` | 6254 | 3.14 | — | — |
| 16 | `octa_cube_v12b` | 3788 | 4.01 | — | — |

## Legacy table (eras 3-5) — sorted by max bond
Below: legacy variants ordered by max bond. Multiple variants retracted
(see lessons #116-#117).

## Library Statistics (refreshed 2026-05-15)

- **Total variants**: ~155 (123 prior + 32 new since 2026-05-13)
- **NEW scaffold-clean leaders**: R12+R12 sphere (1.69, full structure clean)
- **Era distribution**: dnaxis-only 19, pure-poly V12b 16, hemi+poly V12b ~30,
  legacy ~60, multi-cap V11 ~10, misc ~20
- **Smallest**: `chimera_R9_R9_sphere_v12b` (1632 nt = M13/4.4)
- **Largest**: `chimera_R25_R25_sphere_v12b` (13062 nt, custom scaffold)
- **Cleanest scaffold**: R12+R12 sphere & dodeca+dodeca & icosa+icosa (all 1.69 nm)
- **Cleanest total (scaffold+staple)**: R12+R12 sphere (1.69 nm full max)
- **Lessons retracted**: #87, #88, #89 (lesson #116)

## Library Statistics (legacy, pre-2026-05-13)

- **Total variants**: 123
- **Pass single-closed-loop scaffold**: 118/123
- **Fit pure M13** (≤7249 nt): 66/123
- **Need M13+p8064** (7250-15313 nt): 57/123
- **Smallest**: `chimera_R9_tetra_v12` (1623 nt)
- **Largest**: `chimera_3tier_J34_icosa_cap` (13506 nt)
- **Cleanest** (lowest max bond): `chimera_R10_dodeca_v12b` (2.79 nm)

## All Variants (sorted by max backbone bond)

| # | Variant | Family | nt | M13? | Scaf | Loops | Max bond | Median | Bbox (nm) | Notes |
|---|---------|--------|---:|:----:|----:|:----:|---------:|-------:|-----------|-------|
| 1 | `R10_dodeca_v12b` | R-sweep+J34 v1 | 5118 | ✓ | 3144 | 1 | **2.79** | 0.364 | 39x40x46 |  |
| 2 | `R12_dodeca_v12b` | R-sweep+J34 v1 | 5664 | ✓ | 3417 | 1 | **2.79** | 0.364 | 39x40x49 |  |
| 3 | `R9_dodeca_v12b` | R-sweep+J34 v1 | 4992 | ✓ | 3081 | 1 | **2.79** | 0.364 | 39x40x46 |  |
| 4 | `R10_cube_v12` | R-sweep+J34 v1 | 2564 | ✓ | 1560 | 1 | **2.89** | 0.364 | 21x21x25 |  |
| 5 | `R12_cube` | R-sweep+J34 v1 | 3110 | ✓ | 1833 | 1 | **2.89** | 0.382 | 21x21x27 |  |
| 6 | `R12_cube_v12` | R-sweep+J34 v1 | 3110 | ✓ | 1833 | 1 | **2.89** | 0.382 | 21x21x27 |  |
| 7 | `R9_cube_v12b` | R-sweep+J34 v1 | 2438 | ✓ | 1497 | 1 | **2.89** | 0.364 | 21x21x25 |  |
| 8 | `R10_tetra` | R-sweep+J34 v1 | 1749 | ✓ | 1032 | 1 | **2.92** | 0.389 | 18x18x20 |  |
| 9 | `R10_tetra_v12` | R-sweep+J34 v1 | 1749 | ✓ | 1032 | 1 | **2.92** | 0.389 | 18x18x20 |  |
| 10 | `R12_tetra` | R-sweep+J34 v1 | 2295 | ✓ | 1305 | 1 | **2.92** | 0.403 | 20x20x22 |  |
| 11 | `R12_tetra_v12` | R-sweep+J34 v1 | 2295 | ✓ | 1305 | 1 | **2.92** | 0.403 | 20x20x22 |  |
| 12 | `R9_tetra_v12` | R-sweep+J34 v1 | 1623 | ✓ | 969 | 1 | **2.92** | 0.401 | 16x16x20 |  |
| 13 | `R15_dodeca_v12b` | R-sweep+J34 v1 | 6546 | ✓ | 3858 | 1 | **3.85** | 0.364 | 39x40x51 |  |
| 14 | `R12_J34_v12b` | R-sweep+J34 v1 | 7794 | p8064 | 4737 | 1 | **4.77** | 0.362 | 39x38x45 |  |
| 15 | `R9_J34_v12b` | R-sweep+J34 v1 | 7122 | ✓ | 4401 | 1 | **4.77** | 0.362 | 39x38x43 |  |
| 16 | `R10_J34_v12b` | R-sweep+J34 v1 | 7248 | ✓ | 4464 | 1 | **4.77** | 0.362 | 39x38x43 |  |
| 17 | `R15` | R-sweep+J34 v1 | 8676 | p8064 | 5178 | 1 | **4.77** | 0.362 | 39x38x48 | cleanest no-splice baseline |
| 18 | `R15_octa_v4` | R+octa+v4 | 3552 | ✓ | 1350 | 1 | **4.94** | 0.392 | 26x26x22 | BREAKTHROUGH hemi+poly |
| 19 | `tetra_octa` | pure-poly | 2760 | ✓ | 1584 | 1 | **4.94** | 0.364 | 25x25x40 | LEADER pure-poly |
| 20 | `R10_octa_v12` | R-sweep+J34 v1 | 2652 | ✓ | 1560 | 1 | **4.94** | 0.364 | 25x25x29 |  |
| 21 | `R9_octa_v12b` | R-sweep+J34 v1 | 2526 | ✓ | 1497 | 1 | **4.94** | 0.364 | 25x25x29 |  |
| 22 | `tetra_4xocta_v11` | other | 7692 | p8064 | 4752 | 1 | **4.94** | 0.364 | 25x25x110 |  |
| 23 | `tetra_5xocta_v11` | other | 9336 | p8064 | 5808 | 1 | **4.94** | 0.364 | 25x25x133 |  |
| 24 | `tetra_octa_octa_octa_v11` | other | 6048 | ✓ | 3696 | 1 | **4.94** | 0.364 | 25x25x86 |  |
| 25 | `tetra_octa_octa_v11` | other | 4404 | ✓ | 2640 | 1 | **4.94** | 0.364 | 25x25x63 |  |
| 26 | `R18_dodeca_v12b` | R-sweep+J34 v1 | 7680 | p8064 | 4425 | 1 | **4.97** | 0.384 | 39x40x53 |  |
| 27 | `tetra_tetra` | pure-poly | 1857 | ✓ | 1056 | 1 | **5.10** | 0.364 | 17x20x31 | SMALLEST in library |
| 28 | `octa_octa` | pure-poly | 3876 | ✓ | 2112 | 1 | **5.15** | 0.364 | 25x25x49 |  |
| 29 | `octa_octa_octa_v11` | other | 5520 | ✓ | 3168 | 1 | **5.15** | 0.364 | 25x25x72 |  |
| 30 | `R18_octa_v4` | R+octa+v4 | 4686 | ✓ | 1917 | 1 | **5.37** | 0.408 | 31x31x24 |  |
| 31 | `tetra_icosa` | pure-poly | 5138 | ✓ | 3168 | 1 | **5.45** | 0.364 | 34x34x51 |  |
| 32 | `R12_icosa_v12b` | R-sweep+J34 v1 | 5576 | ✓ | 3417 | 1 | **5.45** | 0.364 | 34x34x42 |  |
| 33 | `R15_icosa_v12b` | R-sweep+J34 v1 | 6458 | ✓ | 3858 | 1 | **5.45** | 0.364 | 34x34x44 |  |
| 34 | `R16_icosa_v12b` | R-sweep+J34 v1 | 7004 | ✓ | 4131 | 1 | **5.45** | 0.364 | 34x34x46 |  |
| 35 | `R9_icosa_v12b` | R-sweep+J34 v1 | 4904 | ✓ | 3081 | 1 | **5.45** | 0.364 | 34x34x40 |  |
| 36 | `cube_icosa` | pure-poly | 6254 | ✓ | 3696 | 1 | **5.45** | 0.364 | 34x34x56 |  |
| 37 | `R10_icosa_v12b` | R-sweep+J34 v1 | 5030 | ✓ | 3144 | 1 | **5.45** | 0.364 | 34x34x40 |  |
| 38 | `tetra_octa_tetra_v11` | other | 3501 | ✓ | 2112 | 1 | **5.67** | 0.364 | 25x25x54 |  |
| 39 | `octa_icosa` | pure-poly | 6254 | ✓ | 3696 | 1 | **5.69** | 0.364 | 34x34x60 |  |
| 40 | `icosa_octa` | pure-poly | 7224 | ✓ | 3696 | 1 | **5.88** | 0.364 | 36x36x59 |  |
| 41 | `dodeca_octa` | pure-poly | 7224 | ✓ | 3696 | 1 | **6.05** | 0.364 | 40x40x65 | largest single-M13 fit |
| 42 | `cube_octa` | pure-poly | 3876 | ✓ | 2112 | 1 | **6.08** | 0.364 | 25x25x45 |  |
| 43 | `R18_icosa_v12_wide` | R-sweep+J34 v1 | 7592 | p8064 | 4425 | 1 | **6.08** | 0.385 | 34x34x46 |  |
| 44 | `R20_dodeca_v12b` | R-sweep+J34 v1 | 8604 | p8064 | 4887 | 1 | **6.15** | 0.389 | 39x40x55 |  |
| 45 | `octa_octa_v4` | R+octa+v4 | 3348 | ✓ | 1188 | 1 | **6.28** | 0.364 | 25x25x37 | v4 loses for matched poly (lesson #92) |
| 46 | `R18` | R-sweep+J34 v1 | 9810 | p8064 | 5745 | 1 | **6.30** | 0.362 | 39x38x50 |  |
| 47 | `R16_icosa_v12` | R-sweep+J34 v1 | 7004 | ✓ | 4131 | 1 | **6.47** | 0.364 | 34x34x46 |  |
| 48 | `R22_dodeca_v12b` | R-sweep+J34 v1 | 9234 | p8064 | 5202 | 1 | **6.68** | 0.396 | 39x40x55 |  |
| 49 | `R20_icosa_v12b` | R-sweep+J34 v1 | 8516 | p8064 | 4887 | 1 | **6.88** | 0.389 | 35x35x49 |  |
| 50 | `dodeca_dodeca` | pure-poly | 9690 | p8064 | 5280 | 1 | **6.90** | 0.364 | 40x40x83 |  |
| 51 | `v4_octa` | v4 splicer | 5610 | ✓ | 2379 | 1 | **6.95** | 0.398 | 35x35x26 |  |
| 52 | `R22_icosa_v12b` | R-sweep+J34 v1 | 9146 | p8064 | 5202 | 1 | **7.49** | 0.396 | 37x37x49 |  |
| 53 | `spliced` | R20+J34 v1 | 10734 | p8064 | 6207 | 1 | **7.67** | 0.362 | 39x38x52 |  |
| 54 | `R15_tetra` | R15+tetra v1 | 3177 | ✓ | 1746 | 1 | **7.70** | 0.394 | 26x26x24 |  |
| 55 | `dodeca_tetra` | pure-poly | 6057 | ✓ | 2717 | 1 | **7.71** | 0.364 | 40x40x51 |  |
| 56 | `R22` | R-sweep+J34 v1 | 11364 | p8064 | 6522 | 1 | **7.96** | 0.362 | 39x38x52 |  |
| 57 | `R18_icosa_v12` | R-sweep+J34 v1 | 7592 | p8064 | 4425 | 1 | **8.18** | 0.385 | 34x34x46 |  |
| 58 | `R18_dodeca_v12` | R-sweep+J34 v1 | 7680 | p8064 | 4425 | 1 | **8.22** | 0.384 | 39x40x53 |  |
| 59 | `R22_octa_v4` | R+octa+v4 | 6240 | ✓ | 2694 | 1 | **8.31** | 0.419 | 37x37x26 |  |
| 60 | `cube_dome` | R20+poly v1 | 6050 | ✓ | 3303 | 1 | **8.39** | 0.396 | 35x35x34 |  |
| 61 | `R15_octa_v1` | R-sweep+J34 v1 | 4080 | ✓ | 2274 | 1 | **8.51** | 0.390 | 26x26x33 |  |
| 62 | `R25_dodeca_v12b` | R-sweep+J34 v1 | 10746 | p8064 | 5958 | 1 | **8.71** | 0.395 | 43x43x57 |  |
| 63 | `octa_dodeca_v1` | pure-poly | 6342 | ✓ | 3696 | 1 | **8.73** | 0.364 | 39x40x66 | v1 rescue (V9 confirmed) |
| 64 | `R20_3xocta_multi` | R-sweep+J34 v1 | 8898 | p8064 | 4491 | 1 | **9.29** | 0.387 | 35x35x73 |  |
| 65 | `R20_3xocta_v11` | R-sweep+J34 v1 | 8898 | p8064 | 4491 | 1 | **9.29** | 0.387 | 35x35x73 |  |
| 66 | `R20_4xocta_v11` | R-sweep+J34 v1 | 10542 | p8064 | 5547 | 1 | **9.29** | 0.364 | 35x35x96 |  |
| 67 | `R20_octa_octa_multi` | R-sweep+J34 v1 | 7254 | p8064 | 3435 | 1 | **9.29** | 0.395 | 35x35x50 |  |
| 68 | `R18_icosa_v1` | R-sweep+J34 v1 | 7592 | p8064 | 4425 | 1 | **9.40** | 0.385 | 34x34x46 |  |
| 69 | `dodeca_dome` | R20+poly v1 | 8604 | p8064 | 4887 | 1 | **9.40** | 0.389 | 39x40x55 |  |
| 70 | `R20_icosa_v12` | R-sweep+J34 v1 | 8516 | p8064 | 4887 | 1 | **10.04** | 0.389 | 35x35x49 |  |
| 71 | `R25` | R-sweep+J34 v1 | 12876 | p8064 | 7278 | 1 | **10.53** | 0.391 | 43x43x54 |  |
| 72 | `icosa_tetra` | pure-poly | 6057 | ✓ | 2717 | 1 | **11.14** | 0.364 | 36x36x45 |  |
| 73 | `R25_octa_v4` | R+octa+v4 | 7752 | p8064 | 3450 | 1 | **11.14** | 0.399 | 43x43x28 |  |
| 74 | `octa_tetra` | pure-poly | 2709 | ✓ | 1133 | 1 | **11.35** | 0.364 | 25x25x35 |  |
| 75 | `octa_tetra_octa_v11` | other | 4353 | ✓ | 2189 | 1 | **11.35** | 0.364 | 25x25x58 |  |
| 76 | `tetra` | R20+poly v1 | 5235 | ✓ | 2775 | 1 | **11.52** | 0.399 | 35x35x29 |  |
| 77 | `3tier_icosa` | 3-tier | 9632 | p8064 | 5415 | 1 | **11.68** | 0.384 | 35x35x67 |  |
| 78 | `icosa` | R20+poly v1 | 8516 | p8064 | 4887 | 1 | **11.68** | 0.389 | 35x35x49 |  |
| 79 | `cube_cube` | pure-poly | 3356 | ✓ | 1321 | 1 | **12.15** | 0.364 | 21x21x32 | matched but cube upper fails (lesson #88) |
| 80 | `cube_tetra` | other | 2709 | ✓ | 1133 | 1 | **12.62** | 0.364 | 21x21x31 |  |
| 81 | `octa_dome` | R20+poly v1 | 6138 | ✓ | 3303 | 1 | **12.84** | 0.396 | 35x35x38 |  |
| 82 | `R15_cube_v4` | R+cube+v4 | 3560 | ✓ | 1483 | 1 | **14.17** | 0.392 | 26x26x21 |  |
| 83 | `R22_dodeca_v1` | R-sweep+J34 v1 | 9234 | p8064 | 5202 | 1 | **14.76** | 0.396 | 39x40x55 |  |
| 84 | `dodeca_cube` | pure-poly | 6704 | ✓ | 2905 | 1 | **15.30** | 0.364 | 40x40x52 |  |
| 85 | `dodeca_dodeca_v4` | R+dodeca+v4 | 8370 | p8064 | 2945 | 1 | **15.58** | 0.364 | 40x40x62 | v4 fails for dodeca (lesson #90) |
| 86 | `R15_tetra_v4` | R-sweep+J34 v1 | 2913 | ✓ | 1295 | 1 | **16.00** | 0.396 | 26x26x20 |  |
| 87 | `R18_dodeca_v4` | R+dodeca+v4 | 6360 | ✓ | 2090 | 1 | **16.26** | 0.399 | 38x40x33 |  |
| 88 | `R20_dodeca_v4` | R+dodeca+v4 | 7284 | p8064 | 2552 | 1 | **16.76** | 0.395 | 38x40x35 |  |
| 89 | `R15_dodeca_v4` | R+dodeca+v4 | 5226 | ✓ | 1523 | 1 | **16.79** | 0.379 | 38x40x31 |  |
| 90 | `R22_cube_v4` | R+cube+v4 | 6248 | ✓ | 2827 | 1 | **17.27** | 0.419 | 37x37x25 |  |
| 91 | `v4_tetra` | v4 splicer | 4971 | ✓ | 2324 | 1 | **18.77** | 0.400 | 35x35x24 |  |
| 92 | `icosa_icosa` | pure-poly | 8370 | p8064 | 3109 | 1 | **20.30** | 0.364 | 36x36x54 | matched but icosa upper fails (lesson #89) |
| 93 | `octa_dodeca` | pure-poly | 5022 | ✓ | 1361 | 1 | **20.89** | 0.364 | 38x40x46 | WORST hemi+poly (V5 picked v4) |
| 94 | `R20_icosa_v4` | R-sweep+J34 v1 | 7284 | p8064 | 2716 | 1 | **24.11** | 0.395 | 35x35x32 |  |
| 95 | `v4_R15` | v4 splicer | 6694 | ✓ | 2271 | 1 | **29.99** | 0.362 | 39x39x30 |  |
| 96 | `v2_R15` | v2 splicer | 5868 | ✓ | 2370 | 1 | **30.56** | 0.362 | 39x38x32 |  |
| 97 | `v4_R18` | v4 splicer | 7828 | p8064 | 2838 | 1 | **32.66** | 0.387 | 39x39x32 |  |
| 98 | `v2_R18` | v2 splicer | 7002 | ✓ | 2937 | 1 | **33.24** | 0.396 | 39x38x35 |  |
| 99 | `v4_upper` | v4 splicer | 8752 | p8064 | 3300 | 1 | **34.34** | 0.389 | 39x39x34 |  |
| 100 | `v5_K4` | v5 K-frag | 8752 | p8064 | 1054 | 2182* | **34.34** | 0.389 | 39x39x34 |  |
| 101 | `v5_K5` | v5 K-frag | 8752 | p8064 | 1054 | 2182* | **34.34** | 0.389 | 39x39x34 |  |
| 102 | `v6_K3` | v6 K-glue | 8752 | p8064 | 2799 | 3 | **34.34** | 0.389 | 39x39x34 |  |
| 103 | `v5_K2` | v5 K-frag | 8752 | p8064 | 1054 | 2182* | **34.90** | 0.389 | 39x39x34 |  |
| 104 | `v5_K3` | v5 K-frag | 8752 | p8064 | 1054 | 2182* | **34.90** | 0.389 | 39x39x34 |  |
| 105 | `3tier` | 3-tier | 9042 | p8064 | 3927 | 1 | **35.03** | 0.389 | 39x38x55 |  |
| 106 | `3tier_J34_icosa_cap` | 3-tier | 13506 | p8064 | 6039 | 1 | **35.03** | 0.364 | 39x38x75 | LARGEST in library |
| 107 | `v2_upper` | v2 splicer | 7926 | p8064 | 3399 | 1 | **35.03** | 0.394 | 39x38x37 |  |
| 108 | `v3_upper` | v3 splicer | 8822 | p8064 | 3403 | 1 | **35.14** | 0.389 | 39x39x34 |  |
| 109 | `v4_R22` | v4 splicer | 9382 | p8064 | 3615 | 1 | **35.28** | 0.396 | 39x39x34 |  |
| 110 | `v4_R15_glued` | v4 splicer | 6694 | ✓ | 2271 | 1 | **35.52** | 0.362 | 39x39x30 |  |
| 111 | `v4_R18_glued` | v4 splicer | 7828 | p8064 | 2838 | 1 | **35.52** | 0.387 | 39x39x32 |  |
| 112 | `v4_R22_glued` | v4 splicer | 9382 | p8064 | 3615 | 1 | **35.52** | 0.396 | 39x39x34 |  |
| 113 | `v4_glued` | v4 splicer | 8752 | p8064 | 3300 | 1 | **35.52** | 0.389 | 39x39x34 |  |
| 114 | `v6_K1` | v6 K-glue | 8752 | p8064 | 4226 | 1 | **35.52** | 0.389 | 39x39x34 |  |
| 115 | `v6_K1_smart` | v6 K-glue | 8752 | p8064 | 4226 | 1 | **35.52** | 0.389 | 39x39x34 |  |
| 116 | `v6_R15_K1` | v6 K-glue | 6694 | ✓ | 3197 | 1 | **35.52** | 0.362 | 39x39x30 |  |
| 117 | `v6_R18_K1` | v6 K-glue | 7828 | p8064 | 3764 | 1 | **35.52** | 0.387 | 39x39x32 |  |
| 118 | `v6_R22_K1` | v6 K-glue | 9382 | p8064 | 4541 | 1 | **35.52** | 0.396 | 39x39x34 |  |
| 119 | `v2_R22` | v2 splicer | 8556 | p8064 | 3714 | 1 | **35.81** | 0.405 | 39x38x37 |  |
| 120 | `v4_R25` | v4 splicer | 10894 | p8064 | 4371 | 1 | **37.60** | 0.395 | 43x43x36 |  |
| 121 | `v4_R25_glued` | v4 splicer | 10894 | p8064 | 4371 | 1 | **37.60** | 0.395 | 43x43x36 |  |
| 122 | `v6_R25_K1` | v6 K-glue | 10894 | p8064 | 5297 | 1 | **37.60** | 0.395 | 43x43x36 |  |
| 123 | `v2_R25` | v2 splicer | 10068 | p8064 | 4470 | 1 | **38.42** | 0.397 | 43x43x39 |  |

*Loops marked with `*` are non-circular (open-ended fragments).*

## V9 Splicer-Choice Rule (lessons #71-#93)

| Base type | Upper cap | Splicer | Lesson |
|-----------|-----------|---------|--------|
| HEMI (dnaxis) | octa, tetra | **v4** | #77, #92 |
| HEMI | cube, dodeca, icosa | v1 | #88-#90 |
| HEMI | J34 | v1 | #77 |
| POLY (pyDAEDALUS) | ANY | v1 | #92 |

Production splicer: `experiments/chimera_v0/splice_chimera_v9_base_aware.py`

## Splicer Versions

| Version | Capability |
|---------|-----------|
| v1 | centroid splicer (`splice_chimera.py`) |
| v2-v3 | early experiments (deprecated) |
| v4 | pair-aware splicer (`splice_chimera_v4.py`) |
| v5 | K-fragment cuts (deprecated) |
| v6 | K-glue (deprecated for hemi+poly) |
| V5-autopicker | avg-staple-length classifier (lesson #79; superseded) |
| V6-smart | + symmetry-mismatch warning (lesson #80) |
| V7-vertex | + alternative-base ranking (lesson #83+#84) |
| V8-refined | + upper-cap-name lookup (lesson #91) |
| **V9-base-aware** | + HEMI/POLY base detection (lesson #93) — PRODUCTION |
