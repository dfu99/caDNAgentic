# CADNAgentic Chimera Library Manifest

Generated 2026-05-12. All variants live under `experiments/chimera_v0/iterations/`.
Total: 87 variants. Sorted by max backbone bond ascending (lower = cleaner routing).

## Library Statistics

- **Total variants**: 87
- **Pass single-closed-loop scaffold**: 82/87
- **Fit pure M13** (≤7249 nt): 43/87
- **Need M13+p8064** (7250-15313 nt): 44/87
- **Smallest**: `chimera_tetra_tetra` (1857 nt)
- **Largest**: `chimera_3tier_J34_icosa_cap` (13506 nt)
- **Cleanest** (lowest max bond): `chimera_R15` (4.77 nm)

## All Variants (sorted by max backbone bond)

| # | Variant | Family | nt | M13? | Scaf | Loops | Max bond | Median | Bbox (nm) | Notes |
|---|---------|--------|---:|:----:|----:|:----:|---------:|-------:|-----------|-------|
| 1 | `R15` | R-sweep+J34 v1 | 8676 | p8064 | 5178 | 1 | **4.77** | 0.362 | 39x38x48 | cleanest no-splice baseline |
| 2 | `R15_octa_v4` | R+octa+v4 | 3552 | ✓ | 1350 | 1 | **4.94** | 0.392 | 26x26x22 | BREAKTHROUGH hemi+poly |
| 3 | `tetra_octa` | pure-poly | 2760 | ✓ | 1584 | 1 | **4.94** | 0.364 | 25x25x40 | LEADER pure-poly |
| 4 | `tetra_4xocta_v11` | other | 7692 | p8064 | 4752 | 1 | **4.94** | 0.364 | 25x25x110 |  |
| 5 | `tetra_5xocta_v11` | other | 9336 | p8064 | 5808 | 1 | **4.94** | 0.364 | 25x25x133 |  |
| 6 | `tetra_octa_octa_octa_v11` | other | 6048 | ✓ | 3696 | 1 | **4.94** | 0.364 | 25x25x86 |  |
| 7 | `tetra_octa_octa_v11` | other | 4404 | ✓ | 2640 | 1 | **4.94** | 0.364 | 25x25x63 |  |
| 8 | `tetra_tetra` | pure-poly | 1857 | ✓ | 1056 | 1 | **5.10** | 0.364 | 17x20x31 | SMALLEST in library |
| 9 | `octa_octa` | pure-poly | 3876 | ✓ | 2112 | 1 | **5.15** | 0.364 | 25x25x49 |  |
| 10 | `octa_octa_octa_v11` | other | 5520 | ✓ | 3168 | 1 | **5.15** | 0.364 | 25x25x72 |  |
| 11 | `R18_octa_v4` | R+octa+v4 | 4686 | ✓ | 1917 | 1 | **5.37** | 0.408 | 31x31x24 |  |
| 12 | `tetra_icosa` | pure-poly | 5138 | ✓ | 3168 | 1 | **5.45** | 0.364 | 34x34x51 |  |
| 13 | `cube_icosa` | pure-poly | 6254 | ✓ | 3696 | 1 | **5.45** | 0.364 | 34x34x56 |  |
| 14 | `tetra_octa_tetra_v11` | other | 3501 | ✓ | 2112 | 1 | **5.67** | 0.364 | 25x25x54 |  |
| 15 | `octa_icosa` | pure-poly | 6254 | ✓ | 3696 | 1 | **5.69** | 0.364 | 34x34x60 |  |
| 16 | `icosa_octa` | pure-poly | 7224 | ✓ | 3696 | 1 | **5.88** | 0.364 | 36x36x59 |  |
| 17 | `dodeca_octa` | pure-poly | 7224 | ✓ | 3696 | 1 | **6.05** | 0.364 | 40x40x65 | largest single-M13 fit |
| 18 | `cube_octa` | pure-poly | 3876 | ✓ | 2112 | 1 | **6.08** | 0.364 | 25x25x45 |  |
| 19 | `octa_octa_v4` | R+octa+v4 | 3348 | ✓ | 1188 | 1 | **6.28** | 0.364 | 25x25x37 | v4 loses for matched poly (lesson #92) |
| 20 | `R18` | R-sweep+J34 v1 | 9810 | p8064 | 5745 | 1 | **6.30** | 0.362 | 39x38x50 |  |
| 21 | `dodeca_dodeca` | pure-poly | 9690 | p8064 | 5280 | 1 | **6.90** | 0.364 | 40x40x83 |  |
| 22 | `v4_octa` | v4 splicer | 5610 | ✓ | 2379 | 1 | **6.95** | 0.398 | 35x35x26 |  |
| 23 | `spliced` | R20+J34 v1 | 10734 | p8064 | 6207 | 1 | **7.67** | 0.362 | 39x38x52 |  |
| 24 | `R15_tetra` | R15+tetra v1 | 3177 | ✓ | 1746 | 1 | **7.70** | 0.394 | 26x26x24 |  |
| 25 | `dodeca_tetra` | pure-poly | 6057 | ✓ | 2717 | 1 | **7.71** | 0.364 | 40x40x51 |  |
| 26 | `R22` | R-sweep+J34 v1 | 11364 | p8064 | 6522 | 1 | **7.96** | 0.362 | 39x38x52 |  |
| 27 | `R22_octa_v4` | R+octa+v4 | 6240 | ✓ | 2694 | 1 | **8.31** | 0.419 | 37x37x26 |  |
| 28 | `cube_dome` | R20+poly v1 | 6050 | ✓ | 3303 | 1 | **8.39** | 0.396 | 35x35x34 |  |
| 29 | `R15_octa_v1` | R-sweep+J34 v1 | 4080 | ✓ | 2274 | 1 | **8.51** | 0.390 | 26x26x33 |  |
| 30 | `octa_dodeca_v1` | pure-poly | 6342 | ✓ | 3696 | 1 | **8.73** | 0.364 | 39x40x66 | v1 rescue (V9 confirmed) |
| 31 | `R20_3xocta_multi` | R-sweep+J34 v1 | 8898 | p8064 | 4491 | 1 | **9.29** | 0.387 | 35x35x73 |  |
| 32 | `R20_3xocta_v11` | R-sweep+J34 v1 | 8898 | p8064 | 4491 | 1 | **9.29** | 0.387 | 35x35x73 |  |
| 33 | `R20_4xocta_v11` | R-sweep+J34 v1 | 10542 | p8064 | 5547 | 1 | **9.29** | 0.364 | 35x35x96 |  |
| 34 | `R20_octa_octa_multi` | R-sweep+J34 v1 | 7254 | p8064 | 3435 | 1 | **9.29** | 0.395 | 35x35x50 |  |
| 35 | `dodeca_dome` | R20+poly v1 | 8604 | p8064 | 4887 | 1 | **9.40** | 0.389 | 39x40x55 |  |
| 36 | `R25` | R-sweep+J34 v1 | 12876 | p8064 | 7278 | 1 | **10.53** | 0.391 | 43x43x54 |  |
| 37 | `icosa_tetra` | pure-poly | 6057 | ✓ | 2717 | 1 | **11.14** | 0.364 | 36x36x45 |  |
| 38 | `R25_octa_v4` | R+octa+v4 | 7752 | p8064 | 3450 | 1 | **11.14** | 0.399 | 43x43x28 |  |
| 39 | `octa_tetra` | pure-poly | 2709 | ✓ | 1133 | 1 | **11.35** | 0.364 | 25x25x35 |  |
| 40 | `octa_tetra_octa_v11` | other | 4353 | ✓ | 2189 | 1 | **11.35** | 0.364 | 25x25x58 |  |
| 41 | `tetra` | R20+poly v1 | 5235 | ✓ | 2775 | 1 | **11.52** | 0.399 | 35x35x29 |  |
| 42 | `3tier_icosa` | 3-tier | 9632 | p8064 | 5415 | 1 | **11.68** | 0.384 | 35x35x67 |  |
| 43 | `icosa` | R20+poly v1 | 8516 | p8064 | 4887 | 1 | **11.68** | 0.389 | 35x35x49 |  |
| 44 | `cube_cube` | pure-poly | 3356 | ✓ | 1321 | 1 | **12.15** | 0.364 | 21x21x32 | matched but cube upper fails (lesson #88) |
| 45 | `cube_tetra` | other | 2709 | ✓ | 1133 | 1 | **12.62** | 0.364 | 21x21x31 |  |
| 46 | `octa_dome` | R20+poly v1 | 6138 | ✓ | 3303 | 1 | **12.84** | 0.396 | 35x35x38 |  |
| 47 | `R15_cube_v4` | R+cube+v4 | 3560 | ✓ | 1483 | 1 | **14.17** | 0.392 | 26x26x21 |  |
| 48 | `dodeca_cube` | pure-poly | 6704 | ✓ | 2905 | 1 | **15.30** | 0.364 | 40x40x52 |  |
| 49 | `dodeca_dodeca_v4` | R+dodeca+v4 | 8370 | p8064 | 2945 | 1 | **15.58** | 0.364 | 40x40x62 | v4 fails for dodeca (lesson #90) |
| 50 | `R15_tetra_v4` | R-sweep+J34 v1 | 2913 | ✓ | 1295 | 1 | **16.00** | 0.396 | 26x26x20 |  |
| 51 | `R18_dodeca_v4` | R+dodeca+v4 | 6360 | ✓ | 2090 | 1 | **16.26** | 0.399 | 38x40x33 |  |
| 52 | `R20_dodeca_v4` | R+dodeca+v4 | 7284 | p8064 | 2552 | 1 | **16.76** | 0.395 | 38x40x35 |  |
| 53 | `R15_dodeca_v4` | R+dodeca+v4 | 5226 | ✓ | 1523 | 1 | **16.79** | 0.379 | 38x40x31 |  |
| 54 | `R22_cube_v4` | R+cube+v4 | 6248 | ✓ | 2827 | 1 | **17.27** | 0.419 | 37x37x25 |  |
| 55 | `v4_tetra` | v4 splicer | 4971 | ✓ | 2324 | 1 | **18.77** | 0.400 | 35x35x24 |  |
| 56 | `icosa_icosa` | pure-poly | 8370 | p8064 | 3109 | 1 | **20.30** | 0.364 | 36x36x54 | matched but icosa upper fails (lesson #89) |
| 57 | `octa_dodeca` | pure-poly | 5022 | ✓ | 1361 | 1 | **20.89** | 0.364 | 38x40x46 | WORST hemi+poly (V5 picked v4) |
| 58 | `R20_icosa_v4` | R-sweep+J34 v1 | 7284 | p8064 | 2716 | 1 | **24.11** | 0.395 | 35x35x32 |  |
| 59 | `v4_R15` | v4 splicer | 6694 | ✓ | 2271 | 1 | **29.99** | 0.362 | 39x39x30 |  |
| 60 | `v2_R15` | v2 splicer | 5868 | ✓ | 2370 | 1 | **30.56** | 0.362 | 39x38x32 |  |
| 61 | `v4_R18` | v4 splicer | 7828 | p8064 | 2838 | 1 | **32.66** | 0.387 | 39x39x32 |  |
| 62 | `v2_R18` | v2 splicer | 7002 | ✓ | 2937 | 1 | **33.24** | 0.396 | 39x38x35 |  |
| 63 | `v4_upper` | v4 splicer | 8752 | p8064 | 3300 | 1 | **34.34** | 0.389 | 39x39x34 |  |
| 64 | `v5_K4` | v5 K-frag | 8752 | p8064 | 1054 | 2182* | **34.34** | 0.389 | 39x39x34 |  |
| 65 | `v5_K5` | v5 K-frag | 8752 | p8064 | 1054 | 2182* | **34.34** | 0.389 | 39x39x34 |  |
| 66 | `v6_K3` | v6 K-glue | 8752 | p8064 | 2799 | 3 | **34.34** | 0.389 | 39x39x34 |  |
| 67 | `v5_K2` | v5 K-frag | 8752 | p8064 | 1054 | 2182* | **34.90** | 0.389 | 39x39x34 |  |
| 68 | `v5_K3` | v5 K-frag | 8752 | p8064 | 1054 | 2182* | **34.90** | 0.389 | 39x39x34 |  |
| 69 | `3tier` | 3-tier | 9042 | p8064 | 3927 | 1 | **35.03** | 0.389 | 39x38x55 |  |
| 70 | `3tier_J34_icosa_cap` | 3-tier | 13506 | p8064 | 6039 | 1 | **35.03** | 0.364 | 39x38x75 | LARGEST in library |
| 71 | `v2_upper` | v2 splicer | 7926 | p8064 | 3399 | 1 | **35.03** | 0.394 | 39x38x37 |  |
| 72 | `v3_upper` | v3 splicer | 8822 | p8064 | 3403 | 1 | **35.14** | 0.389 | 39x39x34 |  |
| 73 | `v4_R22` | v4 splicer | 9382 | p8064 | 3615 | 1 | **35.28** | 0.396 | 39x39x34 |  |
| 74 | `v4_R15_glued` | v4 splicer | 6694 | ✓ | 2271 | 1 | **35.52** | 0.362 | 39x39x30 |  |
| 75 | `v4_R18_glued` | v4 splicer | 7828 | p8064 | 2838 | 1 | **35.52** | 0.387 | 39x39x32 |  |
| 76 | `v4_R22_glued` | v4 splicer | 9382 | p8064 | 3615 | 1 | **35.52** | 0.396 | 39x39x34 |  |
| 77 | `v4_glued` | v4 splicer | 8752 | p8064 | 3300 | 1 | **35.52** | 0.389 | 39x39x34 |  |
| 78 | `v6_K1` | v6 K-glue | 8752 | p8064 | 4226 | 1 | **35.52** | 0.389 | 39x39x34 |  |
| 79 | `v6_K1_smart` | v6 K-glue | 8752 | p8064 | 4226 | 1 | **35.52** | 0.389 | 39x39x34 |  |
| 80 | `v6_R15_K1` | v6 K-glue | 6694 | ✓ | 3197 | 1 | **35.52** | 0.362 | 39x39x30 |  |
| 81 | `v6_R18_K1` | v6 K-glue | 7828 | p8064 | 3764 | 1 | **35.52** | 0.387 | 39x39x32 |  |
| 82 | `v6_R22_K1` | v6 K-glue | 9382 | p8064 | 4541 | 1 | **35.52** | 0.396 | 39x39x34 |  |
| 83 | `v2_R22` | v2 splicer | 8556 | p8064 | 3714 | 1 | **35.81** | 0.405 | 39x38x37 |  |
| 84 | `v4_R25` | v4 splicer | 10894 | p8064 | 4371 | 1 | **37.60** | 0.395 | 43x43x36 |  |
| 85 | `v4_R25_glued` | v4 splicer | 10894 | p8064 | 4371 | 1 | **37.60** | 0.395 | 43x43x36 |  |
| 86 | `v6_R25_K1` | v6 K-glue | 10894 | p8064 | 5297 | 1 | **37.60** | 0.395 | 43x43x36 |  |
| 87 | `v2_R25` | v2 splicer | 10068 | p8064 | 4470 | 1 | **38.42** | 0.397 | 43x43x39 |  |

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
