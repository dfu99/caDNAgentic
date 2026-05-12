# CADNAgentic Chimera Library Manifest

Generated 2026-05-12. All variants live under `experiments/chimera_v0/iterations/`.
Total: 76 variants. Sorted by max backbone bond ascending (lower = cleaner routing).

## Library Statistics

- **Total variants**: 76
- **Pass single-closed-loop scaffold**: 71/76
- **Fit pure M13** (≤7249 nt): 38/76
- **Need M13+p8064** (7250-15313 nt): 38/76
- **Smallest**: `chimera_tetra_tetra` (1857 nt)
- **Largest**: `chimera_3tier_J34_icosa_cap` (13506 nt)
- **Cleanest** (lowest max bond): `chimera_R15` (4.77 nm)

## All Variants (sorted by max backbone bond)

| # | Variant | Family | nt | M13? | Scaf | Loops | Max bond | Median | Bbox (nm) | Notes |
|---|---------|--------|---:|:----:|----:|:----:|---------:|-------:|-----------|-------|
| 1 | `R15` | R-sweep+J34 v1 | 8676 | p8064 | 5178 | 1 | **4.77** | 0.362 | 39x38x48 | cleanest no-splice baseline |
| 2 | `R15_octa_v4` | R+octa+v4 | 3552 | ✓ | 1350 | 1 | **4.94** | 0.392 | 26x26x22 | BREAKTHROUGH hemi+poly |
| 3 | `tetra_octa` | pure-poly | 2760 | ✓ | 1584 | 1 | **4.94** | 0.364 | 25x25x40 | LEADER pure-poly |
| 4 | `tetra_tetra` | pure-poly | 1857 | ✓ | 1056 | 1 | **5.10** | 0.364 | 17x20x31 | SMALLEST in library |
| 5 | `octa_octa` | pure-poly | 3876 | ✓ | 2112 | 1 | **5.15** | 0.364 | 25x25x49 |  |
| 6 | `R18_octa_v4` | R+octa+v4 | 4686 | ✓ | 1917 | 1 | **5.37** | 0.408 | 31x31x24 |  |
| 7 | `tetra_icosa` | pure-poly | 5138 | ✓ | 3168 | 1 | **5.45** | 0.364 | 34x34x51 |  |
| 8 | `cube_icosa` | pure-poly | 6254 | ✓ | 3696 | 1 | **5.45** | 0.364 | 34x34x56 |  |
| 9 | `octa_icosa` | pure-poly | 6254 | ✓ | 3696 | 1 | **5.69** | 0.364 | 34x34x60 |  |
| 10 | `icosa_octa` | pure-poly | 7224 | ✓ | 3696 | 1 | **5.88** | 0.364 | 36x36x59 |  |
| 11 | `dodeca_octa` | pure-poly | 7224 | ✓ | 3696 | 1 | **6.05** | 0.364 | 40x40x65 | largest single-M13 fit |
| 12 | `cube_octa` | pure-poly | 3876 | ✓ | 2112 | 1 | **6.08** | 0.364 | 25x25x45 |  |
| 13 | `octa_octa_v4` | R+octa+v4 | 3348 | ✓ | 1188 | 1 | **6.28** | 0.364 | 25x25x37 | v4 loses for matched poly (lesson #92) |
| 14 | `R18` | R-sweep+J34 v1 | 9810 | p8064 | 5745 | 1 | **6.30** | 0.362 | 39x38x50 |  |
| 15 | `dodeca_dodeca` | pure-poly | 9690 | p8064 | 5280 | 1 | **6.90** | 0.364 | 40x40x83 |  |
| 16 | `v4_octa` | v4 splicer | 5610 | ✓ | 2379 | 1 | **6.95** | 0.398 | 35x35x26 |  |
| 17 | `spliced` | R20+J34 v1 | 10734 | p8064 | 6207 | 1 | **7.67** | 0.362 | 39x38x52 |  |
| 18 | `R15_tetra` | R15+tetra v1 | 3177 | ✓ | 1746 | 1 | **7.70** | 0.394 | 26x26x24 |  |
| 19 | `dodeca_tetra` | pure-poly | 6057 | ✓ | 2717 | 1 | **7.71** | 0.364 | 40x40x51 |  |
| 20 | `R22` | R-sweep+J34 v1 | 11364 | p8064 | 6522 | 1 | **7.96** | 0.362 | 39x38x52 |  |
| 21 | `R22_octa_v4` | R+octa+v4 | 6240 | ✓ | 2694 | 1 | **8.31** | 0.419 | 37x37x26 |  |
| 22 | `cube_dome` | R20+poly v1 | 6050 | ✓ | 3303 | 1 | **8.39** | 0.396 | 35x35x34 |  |
| 23 | `R15_octa_v1` | R-sweep+J34 v1 | 4080 | ✓ | 2274 | 1 | **8.51** | 0.390 | 26x26x33 |  |
| 24 | `octa_dodeca_v1` | pure-poly | 6342 | ✓ | 3696 | 1 | **8.73** | 0.364 | 39x40x66 | v1 rescue (V9 confirmed) |
| 25 | `dodeca_dome` | R20+poly v1 | 8604 | p8064 | 4887 | 1 | **9.40** | 0.389 | 39x40x55 |  |
| 26 | `R25` | R-sweep+J34 v1 | 12876 | p8064 | 7278 | 1 | **10.53** | 0.391 | 43x43x54 |  |
| 27 | `icosa_tetra` | pure-poly | 6057 | ✓ | 2717 | 1 | **11.14** | 0.364 | 36x36x45 |  |
| 28 | `R25_octa_v4` | R+octa+v4 | 7752 | p8064 | 3450 | 1 | **11.14** | 0.399 | 43x43x28 |  |
| 29 | `octa_tetra` | pure-poly | 2709 | ✓ | 1133 | 1 | **11.35** | 0.364 | 25x25x35 |  |
| 30 | `tetra` | R20+poly v1 | 5235 | ✓ | 2775 | 1 | **11.52** | 0.399 | 35x35x29 |  |
| 31 | `3tier_icosa` | 3-tier | 9632 | p8064 | 5415 | 1 | **11.68** | 0.384 | 35x35x67 |  |
| 32 | `icosa` | R20+poly v1 | 8516 | p8064 | 4887 | 1 | **11.68** | 0.389 | 35x35x49 |  |
| 33 | `cube_cube` | pure-poly | 3356 | ✓ | 1321 | 1 | **12.15** | 0.364 | 21x21x32 | matched but cube upper fails (lesson #88) |
| 34 | `cube_tetra` | other | 2709 | ✓ | 1133 | 1 | **12.62** | 0.364 | 21x21x31 |  |
| 35 | `octa_dome` | R20+poly v1 | 6138 | ✓ | 3303 | 1 | **12.84** | 0.396 | 35x35x38 |  |
| 36 | `R15_cube_v4` | R+cube+v4 | 3560 | ✓ | 1483 | 1 | **14.17** | 0.392 | 26x26x21 |  |
| 37 | `dodeca_cube` | pure-poly | 6704 | ✓ | 2905 | 1 | **15.30** | 0.364 | 40x40x52 |  |
| 38 | `dodeca_dodeca_v4` | R+dodeca+v4 | 8370 | p8064 | 2945 | 1 | **15.58** | 0.364 | 40x40x62 | v4 fails for dodeca (lesson #90) |
| 39 | `R15_tetra_v4` | R-sweep+J34 v1 | 2913 | ✓ | 1295 | 1 | **16.00** | 0.396 | 26x26x20 |  |
| 40 | `R18_dodeca_v4` | R+dodeca+v4 | 6360 | ✓ | 2090 | 1 | **16.26** | 0.399 | 38x40x33 |  |
| 41 | `R20_dodeca_v4` | R+dodeca+v4 | 7284 | p8064 | 2552 | 1 | **16.76** | 0.395 | 38x40x35 |  |
| 42 | `R15_dodeca_v4` | R+dodeca+v4 | 5226 | ✓ | 1523 | 1 | **16.79** | 0.379 | 38x40x31 |  |
| 43 | `R22_cube_v4` | R+cube+v4 | 6248 | ✓ | 2827 | 1 | **17.27** | 0.419 | 37x37x25 |  |
| 44 | `v4_tetra` | v4 splicer | 4971 | ✓ | 2324 | 1 | **18.77** | 0.400 | 35x35x24 |  |
| 45 | `icosa_icosa` | pure-poly | 8370 | p8064 | 3109 | 1 | **20.30** | 0.364 | 36x36x54 | matched but icosa upper fails (lesson #89) |
| 46 | `octa_dodeca` | pure-poly | 5022 | ✓ | 1361 | 1 | **20.89** | 0.364 | 38x40x46 | WORST hemi+poly (V5 picked v4) |
| 47 | `R20_icosa_v4` | R-sweep+J34 v1 | 7284 | p8064 | 2716 | 1 | **24.11** | 0.395 | 35x35x32 |  |
| 48 | `v4_R15` | v4 splicer | 6694 | ✓ | 2271 | 1 | **29.99** | 0.362 | 39x39x30 |  |
| 49 | `v2_R15` | v2 splicer | 5868 | ✓ | 2370 | 1 | **30.56** | 0.362 | 39x38x32 |  |
| 50 | `v4_R18` | v4 splicer | 7828 | p8064 | 2838 | 1 | **32.66** | 0.387 | 39x39x32 |  |
| 51 | `v2_R18` | v2 splicer | 7002 | ✓ | 2937 | 1 | **33.24** | 0.396 | 39x38x35 |  |
| 52 | `v4_upper` | v4 splicer | 8752 | p8064 | 3300 | 1 | **34.34** | 0.389 | 39x39x34 |  |
| 53 | `v5_K4` | v5 K-frag | 8752 | p8064 | 1054 | 2182* | **34.34** | 0.389 | 39x39x34 |  |
| 54 | `v5_K5` | v5 K-frag | 8752 | p8064 | 1054 | 2182* | **34.34** | 0.389 | 39x39x34 |  |
| 55 | `v6_K3` | v6 K-glue | 8752 | p8064 | 2799 | 3 | **34.34** | 0.389 | 39x39x34 |  |
| 56 | `v5_K2` | v5 K-frag | 8752 | p8064 | 1054 | 2182* | **34.90** | 0.389 | 39x39x34 |  |
| 57 | `v5_K3` | v5 K-frag | 8752 | p8064 | 1054 | 2182* | **34.90** | 0.389 | 39x39x34 |  |
| 58 | `3tier` | 3-tier | 9042 | p8064 | 3927 | 1 | **35.03** | 0.389 | 39x38x55 |  |
| 59 | `3tier_J34_icosa_cap` | 3-tier | 13506 | p8064 | 6039 | 1 | **35.03** | 0.364 | 39x38x75 | LARGEST in library |
| 60 | `v2_upper` | v2 splicer | 7926 | p8064 | 3399 | 1 | **35.03** | 0.394 | 39x38x37 |  |
| 61 | `v3_upper` | v3 splicer | 8822 | p8064 | 3403 | 1 | **35.14** | 0.389 | 39x39x34 |  |
| 62 | `v4_R22` | v4 splicer | 9382 | p8064 | 3615 | 1 | **35.28** | 0.396 | 39x39x34 |  |
| 63 | `v4_R15_glued` | v4 splicer | 6694 | ✓ | 2271 | 1 | **35.52** | 0.362 | 39x39x30 |  |
| 64 | `v4_R18_glued` | v4 splicer | 7828 | p8064 | 2838 | 1 | **35.52** | 0.387 | 39x39x32 |  |
| 65 | `v4_R22_glued` | v4 splicer | 9382 | p8064 | 3615 | 1 | **35.52** | 0.396 | 39x39x34 |  |
| 66 | `v4_glued` | v4 splicer | 8752 | p8064 | 3300 | 1 | **35.52** | 0.389 | 39x39x34 |  |
| 67 | `v6_K1` | v6 K-glue | 8752 | p8064 | 4226 | 1 | **35.52** | 0.389 | 39x39x34 |  |
| 68 | `v6_K1_smart` | v6 K-glue | 8752 | p8064 | 4226 | 1 | **35.52** | 0.389 | 39x39x34 |  |
| 69 | `v6_R15_K1` | v6 K-glue | 6694 | ✓ | 3197 | 1 | **35.52** | 0.362 | 39x39x30 |  |
| 70 | `v6_R18_K1` | v6 K-glue | 7828 | p8064 | 3764 | 1 | **35.52** | 0.387 | 39x39x32 |  |
| 71 | `v6_R22_K1` | v6 K-glue | 9382 | p8064 | 4541 | 1 | **35.52** | 0.396 | 39x39x34 |  |
| 72 | `v2_R22` | v2 splicer | 8556 | p8064 | 3714 | 1 | **35.81** | 0.405 | 39x38x37 |  |
| 73 | `v4_R25` | v4 splicer | 10894 | p8064 | 4371 | 1 | **37.60** | 0.395 | 43x43x36 |  |
| 74 | `v4_R25_glued` | v4 splicer | 10894 | p8064 | 4371 | 1 | **37.60** | 0.395 | 43x43x36 |  |
| 75 | `v6_R25_K1` | v6 K-glue | 10894 | p8064 | 5297 | 1 | **37.60** | 0.395 | 43x43x36 |  |
| 76 | `v2_R25` | v2 splicer | 10068 | p8064 | 4470 | 1 | **38.42** | 0.397 | 43x43x39 |  |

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
