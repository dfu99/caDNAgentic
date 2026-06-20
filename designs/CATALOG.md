# Design Catalog (auto-generated — do not hand-edit)

Rebuilt from on-disk artifacts by `design_registry.py build` on 2026-06-20 06:30Z.
This file is a CACHE; the source of truth is the iteration dirs. Query with `python design_registry.py query ...` (see `--help`).

*Total designs indexed: 1295*  (697 MD-validated)

## By family (technique)

| Family | Count | Technique |
|--------|------:|-----------|
| `chimera` | 510 | splice (DNAxiS-curved cap + faceted/polyhedral body) |
| `other` | 454 | uncategorized |
| `mesh` | 115 | pyDAEDALUS wireframe (faceted) |
| `sor` | 106 | DNAxiS surface-of-revolution (curved) |
| `dnaxis` | 100 | DNAxiS curved shell |
| `letter` | 7 | block-letter / text (voxel slab -> pyDAEDALUS wireframe) |
| `composite` | 3 | multi-technique (facet+twist+curve on one manifold) |

## By MD verdict

| Verdict | Count |
|---------|------:|
| (no MD yet) | 598 |
| STABLE | 557 |
| UNSTABLE | 85 |
| MARGINAL | 55 |

## STABLE designs (0% staple shed) — 557

| Design | Family | nt | scaffold | staples | video |
|--------|--------|---:|---------:|--------:|:-----:|
| `chimera_R10_J43_v19_v16_v17` | chimera | 12022 | 7544 | 94 |  |
| `chimera_hextube_p8064` | chimera | 15300 | 7260 | 180 | ✅ |
| `chimera_domed_hex_prism_proof` | chimera | 34428 | 16764 | 403 |  |
| `chimera_domed_oct_prism_proof` | chimera | 52240 | 25520 | 623 |  |
| `chimera_cone_to_poly_tube_proof` | chimera | 60240 | 29040 | 685 |  |
| `composite_twisted_prism` | composite | 12568 | 5984 | 156 | ✅ |
| `composite_helix_ramp` | composite | 43860 | 21120 | 477 |  |
| `composite_totem` | composite | 45756 | 22308 | 582 | ✅ |
| `dnaxis_cone` | dnaxis | 1596 | 798 | 20 | ✅ |
| `dnaxis_sphere` | dnaxis | 2226 | 1113 | 28 | ✅ |
| `dnaxis_ellipsoid_prolate_R12` | dnaxis | 2310 | 1155 | 32 |  |
| `dnaxis_ellipsoid` | dnaxis | 3066 | 1533 | 40 | ✅ |
| `dnaxis_paraboloid` | dnaxis | 3318 | 1659 | 45 | ✅ |
| `dnaxis_sphere_big` | dnaxis | 3570 | 1785 | 47 | ✅ |
| `dnaxis_capsule_R12` | dnaxis | 3612 | 1806 | 46 |  |
| `dnaxis_capsule` | dnaxis | 4116 | 2058 | 53 | ✅ |
| `mesh_tetrahedron` | mesh | 1116 | 528 | 10 | ✅ |
| `mesh_tetrahedron_t5` | mesh | 1380 | 660 | 16 | ✅ |
| `mesh_triangular_bipyramid_J12` | mesh | 1674 | 792 | 17 | ✅ |
| `mesh_triangular_bipyramid_J12_t5` | mesh | 2070 | 990 | 26 | ✅ |
| `mesh_cube` | mesh | 2232 | 1056 | 20 | ✅ |
| `mesh_octahedron` | mesh | 2232 | 1056 | 24 | ✅ |
| `mesh_triangular_bipyramid_J12_t6` | mesh | 2466 | 1188 | 31 | ✅ |
| `mesh_octahedron_t5` | mesh | 2760 | 1320 | 36 | ✅ |
| `mesh_pentagonal_bipyramid_J13` | mesh | 2790 | 1320 | 29 | ✅ |
| `mesh_truncated_tetrahedron` | mesh | 3348 | 1584 | 30 | ✅ |
| `mesh_pentagonal_bipyramid_J13_t5` | mesh | 3450 | 1650 | 44 | ✅ |
| `mesh_reinforced_cube` | mesh | 3876 | 1848 | 41 | ✅ |
| `mesh_pentagonal_bipyramid_J13_t6` | mesh | 4110 | 1980 | 53 | ✅ |
| `mesh_triakis_tetrahedron` | mesh | 4140 | 1980 | 45 | ✅ |
| `mesh_cuboctahedron` | mesh | 4464 | 2112 | 48 | ✅ |
| `mesh_gyroelongated_square_bipyramid_J17` | mesh | 4464 | 2112 | 44 | ✅ |
| `mesh_rhombic_dodecahedron` | mesh | 4464 | 2112 | 44 | ✅ |
| `mesh_gyroelongated_pentagonal_pyramid_J11` | mesh | 4650 | 2200 | 47 | ✅ |
| `mesh_triakis_tetrahedron_t5` | mesh | 4932 | 2376 | 57 | ✅ |
| `mesh_cuboctahedron_t5` | mesh | 5520 | 2640 | 72 | ✅ |
| `mesh_gyroelongated_square_bipyramid_J17_t5` | mesh | 5520 | 2640 | 68 | ✅ |
| `mesh_rhombic_dodecahedron_t5` | mesh | 5520 | 2640 | 68 | ✅ |
| `mesh_dodecahedron` | mesh | 5580 | 2640 | 50 | ✅ |
| `mesh_icosahedron` | mesh | 5580 | 2640 | 54 | ✅ |
| `mesh_icosahedron_with_unused_vertex` | mesh | 5580 | 2640 | 54 | ✅ |
| `mesh_gyroelongated_pentagonal_pyramid_J11_t5` | mesh | 5750 | 2750 | 72 | ✅ |
| `mesh_square_gyrobicupola_J29` | mesh | 5952 | 2816 | 64 | ✅ |
| `mesh_gyroelongated_square_bipyramid_J17_t6` | mesh | 6576 | 3168 | 83 | ✅ |
| `mesh_truncated_cube` | mesh | 6696 | 3168 | 60 | ✅ |
| `mesh_truncated_octahedron` | mesh | 6696 | 3168 | 60 | ✅ |
| `mesh_dodecahedron_t5` | mesh | 6900 | 3300 | 80 | ✅ |
| `mesh_icosahedron_with_unused_vertex_t5` | mesh | 6900 | 3300 | 84 | ✅ |
| `mesh_tetrakis_hexahedron` | mesh | 7224 | 3432 | 76 | ✅ |
| `mesh_square_gyrobicupola_J29_t5` | mesh | 7360 | 3520 | 96 | ✅ |
| `mesh_heptagonal_bipyramid` | mesh | 8218 | 4004 | 106 | ✅ |
| `mesh_dodecahedron_t6` | mesh | 8220 | 3960 | 91 | ✅ |
| `mesh_icosahedron_with_unused_vertex_t6` | mesh | 8220 | 3960 | 103 | ✅ |
| `mesh_triakis_octahedron` | mesh | 8280 | 3960 | 93 | ✅ |
| `mesh_rhombicuboctahedron` | mesh | 8928 | 4224 | 96 | ✅ |
| `mesh_nested_cube` | mesh | 9120 | 4400 | 112 | ✅ |
| `mesh_pentagonal_orthocupolarotunda_J32` | mesh | 9300 | 4400 | 100 | ✅ |
| `mesh_heptagonal_bipyramid_t5` | mesh | 9758 | 4774 | 118 | ✅ |
| `mesh_deltoidal_icositetrahedron` | mesh | 9984 | 4752 | 116 | ✅ |
| `mesh_nested_octahedron` | mesh | 10332 | 5016 | 133 | ✅ |
| `mesh_gyroelongated_square_bicupola_J45` | mesh | 10416 | 4928 | 104 | ✅ |
| `mesh_elongated_pentagonal_gyrobicupola_J39` | mesh | 11160 | 5280 | 120 | ✅ |
| `mesh_icosidodecahedron` | mesh | 11160 | 5280 | 120 | ✅ |
| `mesh_pentagonal_orthobirotunda_J34` | mesh | 11160 | 5280 | 120 | ✅ |
| `mesh_rhombic_triacontahedron` | mesh | 11160 | 5280 | 104 | ✅ |
| `mesh_snub_cube` | mesh | 11160 | 5280 | 108 | ✅ |
| `mesh_heptagonal_bipyramid_t6` | mesh | 11914 | 5852 | 145 | ✅ |
| `mesh_pentagonal_icositetrahedron` | mesh | 13272 | 6336 | 137 | ✅ |
| `mesh_truncated_cuboctahedron` | mesh | 13392 | 6336 | 120 | ✅ |
| `mesh_elongated_pentagonal_gyrobicupola_J39_t5` | mesh | 13800 | 6600 | 180 | ✅ |
| `mesh_rhombic_triacontahedron_t5` | mesh | 13800 | 6600 | 164 | ✅ |
| `mesh_elongated_pentagonal_gyrobirotunda_J43` | mesh | 14880 | 7040 | 160 | ✅ |
| `mesh_elongated_pentagonal_gyrobicupola_J39_t6` | mesh | 16440 | 7920 | 211 | ✅ |
| `mesh_truncated_dodecahedron` | mesh | 16740 | 7920 | 150 | ✅ |
| `mesh_truncated_icosahedron` | mesh | 16740 | 7920 | 150 | ✅ |
| `mesh_disdyakis_dodecahedron` | mesh | 17616 | 8448 | 216 | ✅ |
| `mesh_pentakis_dodecahedron` | mesh | 18060 | 8580 | 184 | ✅ |
| `mesh_triakis_icosahedron` | mesh | 20700 | 9900 | 237 | ✅ |
| `mesh_truncated_icosahedron_t5` | mesh | 20700 | 9900 | 240 | ✅ |
| `mesh_pentakis_dodecahedron_t5` | mesh | 22020 | 10560 | 261 | ✅ |
| `mesh_small_stell_dodecahedron` | mesh | 22020 | 10560 | 262 | ✅ |
| `mesh_ball` | mesh | 22320 | 10560 | 204 | ✅ |
| `mesh_rhombic_hexecontahedron` | mesh | 22320 | 10560 | 224 | ✅ |
| `mesh_truncated_icosahedron_t6` | mesh | 24660 | 11880 | 271 | ✅ |
| `mesh_double_torus` | mesh | 24856 | 11968 | 294 | ✅ |
| `mesh_enneagonal_trapezohedron` | mesh | 29664 | 14652 | 330 | ✅ |
| `mesh_doublehelix` | mesh | 30040 | 14520 | 337 | ✅ |
| `mesh_torus` | mesh | 34344 | 16632 | 394 | ✅ |
| `mesh_enneagonal_trapezohedron_t5` | mesh | 36792 | 18216 | 420 | ✅ |
| `mesh_goldberg_dk5dgD` | mesh | 39060 | 18480 | 350 | ✅ |
| `mesh_enneagonal_trapezohedron_t6` | mesh | 44712 | 22176 | 509 | ✅ |
| `auto_00178` | other | 672 | 336 | 9 |  |
| `auto_00226` | other | 672 | 336 | 9 |  |
| `auto_00274` | other | 672 | 336 | 9 |  |
| `auto_00022` | other | 714 | 357 | 9 |  |
| `auto_00031` | other | 714 | 357 | 9 |  |
| `auto_00166` | other | 714 | 357 | 9 |  |
| `auto_00082` | other | 756 | 378 | 10 |  |
| `auto_00085` | other | 1008 | 504 | 13 |  |
| `auto_00115` | other | 1008 | 504 | 13 |  |
| `auto_00172` | other | 1008 | 504 | 13 |  |
| `auto_00214` | other | 1008 | 504 | 13 |  |
| `auto_00277` | other | 1008 | 504 | 14 |  |
| `auto_00280` | other | 1008 | 504 | 13 |  |
| `auto_00289` | other | 1008 | 504 | 13 |  |
| `auto_00292` | other | 1008 | 504 | 13 |  |
| `auto_00334` | other | 1008 | 504 | 13 |  |
| `auto_00346` | other | 1008 | 504 | 14 |  |
| `auto_00355` | other | 1008 | 504 | 13 |  |
| `auto_00043` | other | 1092 | 546 | 14 |  |
| `auto_00070` | other | 1092 | 546 | 14 |  |
| `arch_poly_tetrahedron` | other | 1116 | 528 | 10 |  |
| `auto_00018` | other | 1116 | 528 | 10 |  |
| `auto_00021` | other | 1116 | 528 | 10 |  |
| `auto_00045` | other | 1116 | 528 | 10 |  |
| `auto_00051` | other | 1116 | 528 | 10 |  |
| `auto_00108` | other | 1116 | 528 | 10 |  |
| `auto_00111` | other | 1116 | 528 | 10 |  |
| `auto_00117` | other | 1116 | 528 | 10 |  |
| `auto_00138` | other | 1116 | 528 | 10 |  |
| `auto_00156` | other | 1116 | 528 | 10 |  |
| `auto_00159` | other | 1116 | 528 | 10 |  |
| `auto_00165` | other | 1116 | 528 | 10 |  |
| `auto_00168` | other | 1116 | 528 | 10 |  |
| `auto_00171` | other | 1116 | 528 | 10 |  |
| `auto_00177` | other | 1116 | 528 | 10 |  |
| `auto_00180` | other | 1116 | 528 | 10 |  |
| `auto_00189` | other | 1116 | 528 | 10 |  |
| `auto_00201` | other | 1116 | 528 | 10 |  |
| `auto_00231` | other | 1116 | 528 | 10 |  |
| `auto_00243` | other | 1116 | 528 | 10 |  |
| `auto_00264` | other | 1116 | 528 | 10 |  |
| `auto_00273` | other | 1116 | 528 | 10 |  |
| `auto_00285` | other | 1116 | 528 | 10 |  |
| `auto_00288` | other | 1116 | 528 | 10 |  |
| `auto_00303` | other | 1116 | 528 | 10 |  |
| `auto_00339` | other | 1116 | 528 | 10 |  |
| `auto_00342` | other | 1116 | 528 | 10 |  |
| `auto_00345` | other | 1116 | 528 | 10 |  |
| `auto_00354` | other | 1116 | 528 | 10 |  |
| `wireframe_tetrahedron_daedalus` | other | 1116 | 528 | 10 | ✅ |
| `auto_00184` | other | 1134 | 567 | 15 |  |
| `auto_00298` | other | 1302 | 651 | 17 |  |
| `auto_00010` | other | 1344 | 672 | 18 |  |
| `auto_00046` | other | 1344 | 672 | 18 |  |
| `auto_00130` | other | 1386 | 693 | 18 |  |
| `auto_00058` | other | 1428 | 714 | 20 |  |
| `auto_00097` | other | 1428 | 714 | 20 |  |
| `auto_00238` | other | 1428 | 714 | 19 |  |
| `auto_00004` | other | 1554 | 777 | 21 |  |
| `auto_00049` | other | 1554 | 777 | 20 |  |
| `auto_00163` | other | 1554 | 777 | 20 |  |
| `auto_00262` | other | 1554 | 777 | 21 |  |
| `auto_00013` | other | 1596 | 798 | 21 |  |
| `auto_00340` | other | 1596 | 798 | 21 |  |
| `battery_cone_bent` | other | 1596 | 798 | 21 |  |
| `battery_sor_cone` | other | 1596 | 798 | 21 |  |
| `auto_00199` | other | 1680 | 840 | 22 |  |
| `arch_sor_sphere` | other | 1722 | 861 | 23 |  |
| `auto_00025` | other | 1722 | 861 | 23 |  |
| `auto_00148` | other | 1722 | 861 | 22 |  |
| `auto_00211` | other | 1722 | 861 | 22 |  |
| `auto_00217` | other | 1722 | 861 | 23 |  |
| `battery_sor_sphere` | other | 1722 | 861 | 22 |  |
| `auto_00112` | other | 1764 | 882 | 24 |  |
| `auto_00343` | other | 1764 | 882 | 23 |  |
| `auto_00208` | other | 1848 | 924 | 25 |  |
| `auto_00316` | other | 1848 | 924 | 24 |  |
| `auto_00142` | other | 1890 | 945 | 25 |  |
| `auto_00310` | other | 1890 | 945 | 24 |  |
| `arch_sor_paraboloid` | other | 2016 | 1008 | 25 |  |
| `auto_00055` | other | 2016 | 1008 | 26 |  |
| `auto_00106` | other | 2016 | 1008 | 26 |  |
| `auto_00205` | other | 2016 | 1008 | 27 |  |
| `arch_sor_cone` | other | 2058 | 1029 | 27 |  |
| `auto_00037` | other | 2100 | 1050 | 27 |  |
| `auto_00247` | other | 2100 | 1050 | 28 |  |
| `auto_00133` | other | 2142 | 1071 | 28 |  |
| `auto_00154` | other | 2184 | 1092 | 28 |  |
| `auto_00145` | other | 2226 | 1113 | 29 |  |
| `auto_00223` | other | 2226 | 1113 | 31 |  |
| `auto_00283` | other | 2226 | 1113 | 29 |  |
| `arch_poly_cube` | other | 2232 | 1056 | 20 |  |
| `arch_poly_octahedron` | other | 2232 | 1056 | 24 |  |
| `auto_00024` | other | 2232 | 1056 | 24 |  |
| `auto_00027` | other | 2232 | 1056 | 20 |  |
| `auto_00030` | other | 2232 | 1056 | 24 |  |
| `auto_00033` | other | 2232 | 1056 | 20 |  |
| `auto_00039` | other | 2232 | 1056 | 20 |  |
| `auto_00042` | other | 2232 | 1056 | 20 |  |
| `auto_00048` | other | 2232 | 1056 | 20 |  |
| `auto_00057` | other | 2232 | 1056 | 20 |  |
| `auto_00063` | other | 2232 | 1056 | 24 |  |
| `auto_00066` | other | 2232 | 1056 | 24 |  |
| `auto_00072` | other | 2232 | 1056 | 20 |  |
| `auto_00078` | other | 2232 | 1056 | 20 |  |
| `auto_00090` | other | 2232 | 1056 | 20 |  |
| `auto_00102` | other | 2232 | 1056 | 20 |  |
| `auto_00123` | other | 2232 | 1056 | 20 |  |
| `auto_00126` | other | 2232 | 1056 | 20 |  |
| `auto_00129` | other | 2232 | 1056 | 24 |  |
| `auto_00135` | other | 2232 | 1056 | 24 |  |
| `auto_00141` | other | 2232 | 1056 | 20 |  |
| `auto_00147` | other | 2232 | 1056 | 24 |  |
| `auto_00150` | other | 2232 | 1056 | 20 |  |
| `auto_00153` | other | 2232 | 1056 | 20 |  |
| `auto_00183` | other | 2232 | 1056 | 20 |  |
| `auto_00192` | other | 2232 | 1056 | 20 |  |
| `auto_00195` | other | 2232 | 1056 | 24 |  |
| `auto_00204` | other | 2232 | 1056 | 24 |  |
| `auto_00207` | other | 2232 | 1056 | 20 |  |
| `auto_00210` | other | 2232 | 1056 | 20 |  |
| `auto_00213` | other | 2232 | 1056 | 24 |  |
| `auto_00216` | other | 2232 | 1056 | 20 |  |
| `auto_00219` | other | 2232 | 1056 | 20 |  |
| `auto_00222` | other | 2232 | 1056 | 24 |  |
| `auto_00228` | other | 2232 | 1056 | 24 |  |
| `auto_00234` | other | 2232 | 1056 | 24 |  |
| `auto_00237` | other | 2232 | 1056 | 20 |  |
| `auto_00240` | other | 2232 | 1056 | 24 |  |
| `auto_00252` | other | 2232 | 1056 | 24 |  |
| `auto_00255` | other | 2232 | 1056 | 20 |  |
| `auto_00258` | other | 2232 | 1056 | 24 |  |
| `auto_00261` | other | 2232 | 1056 | 20 |  |
| `auto_00267` | other | 2232 | 1056 | 24 |  |
| `auto_00270` | other | 2232 | 1056 | 20 |  |
| `auto_00276` | other | 2232 | 1056 | 24 |  |
| `auto_00279` | other | 2232 | 1056 | 20 |  |
| `auto_00282` | other | 2232 | 1056 | 20 |  |
| `auto_00297` | other | 2232 | 1056 | 24 |  |
| `auto_00300` | other | 2232 | 1056 | 20 |  |
| `auto_00309` | other | 2232 | 1056 | 20 |  |
| `auto_00318` | other | 2232 | 1056 | 20 |  |
| `auto_00321` | other | 2232 | 1056 | 20 |  |
| `auto_00324` | other | 2232 | 1056 | 20 |  |
| `auto_00327` | other | 2232 | 1056 | 24 |  |
| `auto_00330` | other | 2232 | 1056 | 20 |  |
| `auto_00336` | other | 2232 | 1056 | 24 |  |
| `auto_00348` | other | 2232 | 1056 | 24 |  |
| `auto_00351` | other | 2232 | 1056 | 20 |  |
| `auto_00357` | other | 2232 | 1056 | 24 |  |
| `auto_00319` | other | 2268 | 1134 | 29 |  |
| `arch_sor_ellipsoid` | other | 2310 | 1155 | 30 |  |
| `auto_00229` | other | 2310 | 1155 | 29 |  |
| `auto_00328` | other | 2310 | 1155 | 31 |  |
| `battery_sor_ellipsoid` | other | 2310 | 1155 | 31 |  |
| `auto_00337` | other | 2352 | 1176 | 30 |  |
| `auto_00079` | other | 2394 | 1197 | 31 |  |
| `auto_00313` | other | 2394 | 1197 | 32 |  |
| `auto_00331` | other | 2478 | 1239 | 35 |  |
| `auto_00061` | other | 2520 | 1260 | 33 |  |
| `arch_sor_paraboloid2` | other | 2814 | 1407 | 37 |  |
| `auto_00001` | other | 2898 | 1449 | 37 |  |
| `auto_00151` | other | 2940 | 1470 | 37 |  |
| `auto_00064` | other | 2982 | 1491 | 39 |  |
| `auto_00067` | other | 2982 | 1491 | 39 |  |
| `auto_00109` | other | 2982 | 1491 | 39 |  |
| `auto_00136` | other | 2982 | 1491 | 39 |  |
| `auto_00235` | other | 3066 | 1533 | 39 |  |
| `auto_00100` | other | 3108 | 1554 | 40 |  |
| `auto_00232` | other | 3150 | 1575 | 41 |  |
| `auto_00352` | other | 3150 | 1575 | 41 |  |
| `auto_00187` | other | 3192 | 1596 | 43 |  |
| `auto_00250` | other | 3192 | 1596 | 43 |  |
| `auto_00202` | other | 3318 | 1659 | 45 |  |
| `auto_00028` | other | 3402 | 1701 | 43 |  |
| `auto_00175` | other | 3402 | 1701 | 44 |  |
| `auto_00157` | other | 3444 | 1722 | 45 |  |
| `auto_00193` | other | 3444 | 1722 | 45 |  |
| `auto_00259` | other | 3486 | 1743 | 46 |  |
| `auto_00052` | other | 3570 | 1785 | 45 |  |
| `auto_00244` | other | 3570 | 1785 | 47 |  |
| `auto_00019` | other | 3696 | 1848 | 49 |  |
| `auto_00091` | other | 3696 | 1848 | 48 |  |
| `auto_00268` | other | 3696 | 1848 | 48 |  |
| `auto_00094` | other | 3738 | 1869 | 46 |  |
| `auto_00124` | other | 3738 | 1869 | 48 |  |
| `auto_00220` | other | 3738 | 1869 | 50 |  |
| `auto_00241` | other | 3738 | 1869 | 49 |  |
| `auto_00103` | other | 4032 | 2016 | 51 |  |
| `auto_00265` | other | 4032 | 2016 | 51 |  |
| `auto_00325` | other | 4032 | 2016 | 51 |  |
| `auto_00169` | other | 4074 | 2037 | 53 |  |
| `auto_00286` | other | 4074 | 2037 | 54 |  |
| `auto_00127` | other | 4158 | 2079 | 55 |  |
| `auto_00307` | other | 4158 | 2079 | 55 |  |
| `auto_00196` | other | 4536 | 2268 | 60 |  |
| `auto_00349` | other | 4536 | 2268 | 59 |  |
| `auto_00256` | other | 4872 | 2436 | 64 |  |
| `auto_00301` | other | 5040 | 2520 | 66 |  |
| `arch_sor_capsule` | other | 5250 | 2625 | 67 |  |
| `auto_00034` | other | 5376 | 2688 | 71 |  |
| `auto_00304` | other | 5376 | 2688 | 68 |  |
| `auto_00007` | other | 5544 | 2772 | 73 |  |
| `auto_00121` | other | 5544 | 2772 | 73 |  |
| `arch_poly_icosahedron` | other | 5580 | 2640 | 54 |  |
| `auto_00036` | other | 5580 | 2640 | 54 |  |
| `auto_00054` | other | 5580 | 2640 | 54 |  |
| `auto_00060` | other | 5580 | 2640 | 54 |  |
| `auto_00069` | other | 5580 | 2640 | 54 |  |
| `auto_00075` | other | 5580 | 2640 | 54 |  |
| `auto_00081` | other | 5580 | 2640 | 54 |  |
| `auto_00084` | other | 5580 | 2640 | 54 |  |
| `auto_00087` | other | 5580 | 2640 | 54 |  |
| `auto_00093` | other | 5580 | 2640 | 54 |  |
| `auto_00096` | other | 5580 | 2640 | 54 |  |
| `auto_00099` | other | 5580 | 2640 | 54 |  |
| `auto_00105` | other | 5580 | 2640 | 54 |  |
| `auto_00114` | other | 5580 | 2640 | 54 |  |
| `auto_00120` | other | 5580 | 2640 | 54 |  |
| `auto_00132` | other | 5580 | 2640 | 54 |  |
| `auto_00162` | other | 5580 | 2640 | 54 |  |
| `auto_00174` | other | 5580 | 2640 | 54 |  |
| `auto_00186` | other | 5580 | 2640 | 54 |  |
| `auto_00198` | other | 5580 | 2640 | 54 |  |
| `auto_00225` | other | 5580 | 2640 | 54 |  |
| `auto_00246` | other | 5580 | 2640 | 54 |  |
| `auto_00249` | other | 5580 | 2640 | 54 |  |
| `auto_00291` | other | 5580 | 2640 | 54 |  |
| `auto_00294` | other | 5580 | 2640 | 54 |  |
| `auto_00306` | other | 5580 | 2640 | 54 |  |
| `auto_00312` | other | 5580 | 2640 | 54 |  |
| `auto_00315` | other | 5580 | 2640 | 54 |  |
| `auto_00333` | other | 5580 | 2640 | 54 |  |
| `wireframe_icosahedron_daedalus` | other | 5580 | 2640 | 54 | ✅ |
| `auto_00002` | other | 5586 | 2793 | 73 |  |
| `auto_00005` | other | 5586 | 2793 | 73 |  |
| `auto_00008` | other | 5586 | 2793 | 73 |  |
| `auto_00011` | other | 5586 | 2793 | 73 |  |
| `auto_00014` | other | 5586 | 2793 | 73 |  |
| `auto_00017` | other | 5586 | 2793 | 73 |  |
| `auto_00023` | other | 5586 | 2793 | 73 |  |
| `auto_00029` | other | 5586 | 2793 | 73 |  |
| `auto_00032` | other | 5586 | 2793 | 73 |  |
| `auto_00035` | other | 5586 | 2793 | 73 |  |
| `auto_00038` | other | 5586 | 2793 | 73 |  |
| `auto_00041` | other | 5586 | 2793 | 73 |  |
| `auto_00044` | other | 5586 | 2793 | 73 |  |
| `auto_00047` | other | 5586 | 2793 | 73 |  |
| `auto_00050` | other | 5586 | 2793 | 73 |  |
| `auto_00053` | other | 5586 | 2793 | 73 |  |
| `auto_00056` | other | 5586 | 2793 | 73 |  |
| `auto_00059` | other | 5586 | 2793 | 73 |  |
| `auto_00062` | other | 5586 | 2793 | 73 |  |
| `auto_00065` | other | 5586 | 2793 | 73 |  |
| `auto_00068` | other | 5586 | 2793 | 73 |  |
| `auto_00071` | other | 5586 | 2793 | 73 |  |
| `auto_00074` | other | 5586 | 2793 | 73 |  |
| `auto_00077` | other | 5586 | 2793 | 73 |  |
| `auto_00080` | other | 5586 | 2793 | 73 |  |
| `auto_00083` | other | 5586 | 2793 | 73 |  |
| `auto_00086` | other | 5586 | 2793 | 73 |  |
| `auto_00089` | other | 5586 | 2793 | 73 |  |
| `auto_00092` | other | 5586 | 2793 | 73 |  |
| `auto_00095` | other | 5586 | 2793 | 73 |  |
| `auto_00101` | other | 5586 | 2793 | 73 |  |
| `auto_00104` | other | 5586 | 2793 | 73 |  |
| `auto_00107` | other | 5586 | 2793 | 73 |  |
| `auto_00110` | other | 5586 | 2793 | 73 |  |
| `auto_00113` | other | 5586 | 2793 | 73 |  |
| `auto_00116` | other | 5586 | 2793 | 73 |  |
| `auto_00122` | other | 5586 | 2793 | 73 |  |
| `auto_00125` | other | 5586 | 2793 | 73 |  |
| `auto_00128` | other | 5586 | 2793 | 73 |  |
| `auto_00131` | other | 5586 | 2793 | 73 |  |
| `auto_00134` | other | 5586 | 2793 | 73 |  |
| `auto_00137` | other | 5586 | 2793 | 73 |  |
| `auto_00140` | other | 5586 | 2793 | 73 |  |
| `auto_00143` | other | 5586 | 2793 | 73 |  |
| `auto_00146` | other | 5586 | 2793 | 73 |  |
| `auto_00152` | other | 5586 | 2793 | 73 |  |
| `auto_00155` | other | 5586 | 2793 | 73 |  |
| `auto_00158` | other | 5586 | 2793 | 73 |  |
| `auto_00161` | other | 5586 | 2793 | 73 |  |
| `auto_00164` | other | 5586 | 2793 | 73 |  |
| `auto_00167` | other | 5586 | 2793 | 73 |  |
| `auto_00170` | other | 5586 | 2793 | 73 |  |
| `auto_00173` | other | 5586 | 2793 | 73 |  |
| `auto_00176` | other | 5586 | 2793 | 73 |  |
| `auto_00179` | other | 5586 | 2793 | 73 |  |
| `auto_00182` | other | 5586 | 2793 | 73 |  |
| `auto_00185` | other | 5586 | 2793 | 73 |  |
| `auto_00188` | other | 5586 | 2793 | 73 |  |
| `auto_00191` | other | 5586 | 2793 | 73 |  |
| `auto_00194` | other | 5586 | 2793 | 73 |  |
| `auto_00197` | other | 5586 | 2793 | 73 |  |
| `auto_00200` | other | 5586 | 2793 | 73 |  |
| `auto_00203` | other | 5586 | 2793 | 73 |  |
| `auto_00206` | other | 5586 | 2793 | 73 |  |
| `auto_00209` | other | 5586 | 2793 | 73 |  |
| `auto_00212` | other | 5586 | 2793 | 73 |  |
| `auto_00215` | other | 5586 | 2793 | 73 |  |
| `auto_00218` | other | 5586 | 2793 | 73 |  |
| `auto_00221` | other | 5586 | 2793 | 73 |  |
| `auto_00224` | other | 5586 | 2793 | 73 |  |
| `auto_00227` | other | 5586 | 2793 | 73 |  |
| `auto_00230` | other | 5586 | 2793 | 73 |  |
| `auto_00233` | other | 5586 | 2793 | 73 |  |
| `auto_00236` | other | 5586 | 2793 | 73 |  |
| `auto_00239` | other | 5586 | 2793 | 73 |  |
| `auto_00242` | other | 5586 | 2793 | 73 |  |
| `auto_00245` | other | 5586 | 2793 | 73 |  |
| `auto_00248` | other | 5586 | 2793 | 73 |  |
| `auto_00251` | other | 5586 | 2793 | 73 |  |
| `auto_00254` | other | 5586 | 2793 | 73 |  |
| `auto_00257` | other | 5586 | 2793 | 73 |  |
| `auto_00260` | other | 5586 | 2793 | 73 |  |
| `auto_00263` | other | 5586 | 2793 | 73 |  |
| `auto_00266` | other | 5586 | 2793 | 73 |  |
| `auto_00269` | other | 5586 | 2793 | 73 |  |
| `auto_00272` | other | 5586 | 2793 | 73 |  |
| `auto_00275` | other | 5586 | 2793 | 73 |  |
| `auto_00278` | other | 5586 | 2793 | 73 |  |
| `auto_00281` | other | 5586 | 2793 | 73 |  |
| `auto_00284` | other | 5586 | 2793 | 73 |  |
| `auto_00287` | other | 5586 | 2793 | 73 |  |
| `auto_00290` | other | 5586 | 2793 | 73 |  |
| `auto_00293` | other | 5586 | 2793 | 73 |  |
| `auto_00296` | other | 5586 | 2793 | 73 |  |
| `auto_00299` | other | 5586 | 2793 | 73 |  |
| `auto_00302` | other | 5586 | 2793 | 73 |  |
| `auto_00305` | other | 5586 | 2793 | 73 |  |
| `auto_00308` | other | 5586 | 2793 | 73 |  |
| `auto_00311` | other | 5586 | 2793 | 73 |  |
| `auto_00314` | other | 5586 | 2793 | 73 |  |
| `auto_00317` | other | 5586 | 2793 | 73 |  |
| `auto_00320` | other | 5586 | 2793 | 73 |  |
| `auto_00326` | other | 5586 | 2793 | 73 |  |
| `auto_00329` | other | 5586 | 2793 | 73 |  |
| `auto_00332` | other | 5586 | 2793 | 73 |  |
| `auto_00335` | other | 5586 | 2793 | 73 |  |
| `auto_00338` | other | 5586 | 2793 | 73 |  |
| `auto_00344` | other | 5586 | 2793 | 73 |  |
| `auto_00347` | other | 5586 | 2793 | 73 |  |
| `auto_00350` | other | 5586 | 2793 | 73 |  |
| `auto_00353` | other | 5586 | 2793 | 73 |  |
| `auto_00356` | other | 5586 | 2793 | 73 |  |
| `battery_arc120` | other | 5586 | 2793 | 70 |  |
| `battery_arc150` | other | 5586 | 2793 | 70 |  |
| `battery_arc240` | other | 5586 | 2793 | 70 |  |
| `battery_arc30` | other | 5586 | 2793 | 70 |  |
| `battery_arc300` | other | 5586 | 2793 | 70 |  |
| `battery_arc90` | other | 5586 | 2793 | 70 |  |
| `battery_coil_mod` | other | 5586 | 2793 | 73 |  |
| `battery_coil_tw360` | other | 5586 | 2793 | 73 |  |
| `battery_double_arc` | other | 5586 | 2793 | 73 |  |
| `battery_helix180` | other | 5586 | 2793 | 70 |  |
| `battery_ring360` | other | 5586 | 2793 | 70 |  |
| `battery_scurve160` | other | 5586 | 2793 | 70 |  |
| `battery_scurve90` | other | 5586 | 2793 | 70 |  |
| `battery_spring_lowtw` | other | 5586 | 2793 | 73 |  |
| `battery_wave2` | other | 5586 | 2793 | 70 |  |
| `battery_wave3` | other | 5586 | 2793 | 70 |  |
| `battery_wave_safe` | other | 5586 | 2793 | 73 |  |
| `curved_bundle_dnaxis_v1` | other | 5586 | 2793 | 70 |  |
| `spec_hook` | other | 5586 | 2793 | 73 |  |
| `spec_spring` | other | 5586 | 2793 | 73 |  |
| `spec_zigzag` | other | 5586 | 2793 | 73 |  |
| `auto_00295` | other | 5754 | 2877 | 77 |  |
| `auto_00040` | other | 6972 | 3486 | 94 |  |
| `auto_00088` | other | 7854 | 3927 | 104 |  |
| `auto_00139` | other | 7854 | 3927 | 101 |  |
| `auto_00160` | other | 8400 | 4200 | 111 |  |
| `auto_00118` | other | 8904 | 4452 | 116 |  |
| `auto_00253` | other | 8988 | 4494 | 121 |  |
| `auto_00322` | other | 8988 | 4494 | 122 |  |
| `battery_wide_arc90` | other | 9198 | 4599 | 120 |  |
| `battery_wide_helix` | other | 9198 | 4599 | 120 |  |
| `battery_long_arc180` | other | 9996 | 4998 | 125 |  |
| `battery_long_arc270` | other | 9996 | 4998 | 125 |  |
| `battery_long_arc90` | other | 9996 | 4998 | 125 |  |
| `battery_long_coil` | other | 9996 | 4998 | 125 |  |
| `battery_long_wave4` | other | 9996 | 4998 | 125 |  |
| `auto_00076` | other | 10794 | 5397 | 144 |  |
| `arch_vessel_vase` | other | 12156 | 5808 | 154 |  |
| `coarse_vase` | other | 12156 | 5808 | 158 | ✅ |
| `arch_composite_tprism` | other | 12568 | 5984 | 148 |  |
| `coarse_bulb` | other | 13476 | 6468 | 173 | ✅ |
| `coarse_sphere` | other | 14490 | 6930 | 190 | ✅ |
| `coarse_flask` | other | 16908 | 8184 | 223 | ✅ |
| `coarse_mushroom` | other | 17292 | 8316 | 219 | ✅ |
| `coarse_torus` | other | 17536 | 8448 | 196 | ✅ |
| `gallery_bunny` | other | 90304 | 44132 | 1104 | ✅ |
| `sor_cone_R11_a2` | sor | 1008 | 504 | 13 | ✅ |
| `sor_paraboloid_R10_a2` | sor | 1008 | 504 | 13 | ✅ |
| `sor_sphere_R10` | sor | 1008 | 504 | 13 | ✅ |
| `sor_cone_R12_a1p5` | sor | 1092 | 546 | 14 |  |
| `sor_ellipsoid_prolate_R9_a2p5` | sor | 1260 | 630 | 16 |  |
| `sor_ellipsoid_prolate_R10_a1p6` | sor | 1344 | 672 | 17 | ✅ |
| `sor_paraboloid_R11_a2` | sor | 1386 | 693 | 19 | ✅ |
| `sor_paraboloid_R12_a1p5` | sor | 1554 | 777 | 20 |  |
| `sor_sphere_R12` | sor | 1554 | 777 | 20 |  |
| `sor_ellipsoid_prolate_R10_a2` | sor | 1680 | 840 | 24 |  |
| `sor_ellipsoid_prolate_R12_a1p4` | sor | 1974 | 987 | 26 |  |
| `sor_ellipsoid_prolate_R10_a2p5` | sor | 2016 | 1008 | 26 | ✅ |
| `sor_cone_R14_a2` | sor | 2058 | 1029 | 27 | ✅ |
| `sor_paraboloid_R12_a2` | sor | 2184 | 1092 | 29 | ✅ |
| `sor_sphere_R14` | sor | 2226 | 1113 | 29 |  |
| `sor_ellipsoid_prolate_R10_a2p6` | sor | 2310 | 1155 | 31 | ✅ |
| `sor_ellipsoid_prolate_R12_a1p6` | sor | 2310 | 1155 | 30 | ✅ |
| `sor_superquadric_R12_n4` | sor | 2436 | 1218 | 33 |  |
| `sor_capsule_R10` | sor | 2520 | 1260 | 32 |  |
| `sor_superquadric_R12_n8` | sor | 2520 | 1260 | 36 |  |
| `sor_ellipsoid_prolate_R12_a2` | sor | 2772 | 1386 | 37 | ✅ |
| `sor_ellipsoid_prolate_R15_a1p1` | sor | 2814 | 1407 | 37 | ✅ |
| `sor_sphere_R16` | sor | 2982 | 1491 | 39 |  |
| `sor_cone_R16_a2` | sor | 3066 | 1533 | 40 |  |
| `sor_ellipsoid_prolate_R16_a1p1` | sor | 3066 | 1533 | 41 |  |
| `sor_paraboloid_R14_a2` | sor | 3318 | 1659 | 44 | ✅ |
| `sor_ellipsoid_prolate_R12_a2p6` | sor | 3528 | 1764 | 45 | ✅ |
| `sor_ellipsoid_prolate_R14_a1p6` | sor | 3528 | 1764 | 45 |  |
| `sor_sphere_R18` | sor | 3570 | 1785 | 47 |  |
| `sor_ellipsoid_prolate_R16_a1p3` | sor | 3612 | 1806 | 48 |  |
| `sor_capsule_R11_a1p6` | sor | 3738 | 1869 | 48 | ✅ |
| `sor_ellipsoid_prolate_R15_a1p5` | sor | 3780 | 1890 | 50 |  |
| `sor_ellipsoid_prolate_R15_a1p6` | sor | 3864 | 1932 | 50 |  |
| `sor_ellipsoid_prolate_R18_a1p1` | sor | 4032 | 2016 | 54 |  |
| `sor_ellipsoid_prolate_R14_a2` | sor | 4074 | 2037 | 56 | ✅ |
| `sor_ellipsoid_prolate_R16_a1p5` | sor | 4158 | 2079 | 56 |  |
| `sor_paraboloid_R18_a1p5` | sor | 4200 | 2100 | 55 |  |
| `sor_ellipsoid_prolate_R12_a3` | sor | 4242 | 2121 | 53 |  |
| `sor_ellipsoid_prolate_R19_a1p1` | sor | 4326 | 2163 | 57 |  |
| `sor_capsule_R12_a1p5` | sor | 4494 | 2247 | 58 |  |
| `sor_ellipsoid_prolate_R20` | sor | 4494 | 2247 | 59 |  |
| `sor_paraboloid_R16_a2` | sor | 4536 | 2268 | 59 | ✅ |
| `sor_ellipsoid_prolate_R18_a1p3` | sor | 4662 | 2331 | 64 |  |
| `sor_ellipsoid_prolate_R17_a1p5` | sor | 4872 | 2436 | 65 |  |
| `sor_ellipsoid_prolate_R20_a1p1` | sor | 4998 | 2499 | 67 |  |
| `sor_ellipsoid_prolate_R17_a1p6` | sor | 5250 | 2625 | 71 |  |
| `sor_ellipsoid_prolate_R18_a1p5` | sor | 5250 | 2625 | 70 |  |
| `sor_ellipsoid_prolate_R14_a2p6` | sor | 5292 | 2646 | 69 | ✅ |
| `sor_ellipsoid_prolate_R19_a1p3` | sor | 5376 | 2688 | 71 |  |
| `sor_ellipsoid_prolate_R16_a1p9` | sor | 5460 | 2730 | 74 |  |
| `sor_ellipsoid_prolate_R20_a1p3` | sor | 5712 | 2856 | 77 |  |
| `sor_capsule_R14_a1p3` | sor | 5754 | 2877 | 78 |  |
| `sor_ellipsoid_prolate_R16_a2p1` | sor | 6006 | 3003 | 77 |  |
| `sor_ellipsoid_prolate_R19_a1p5` | sor | 6006 | 3003 | 81 |  |
| `sor_capsule_R14_a1p5` | sor | 6258 | 3129 | 80 |  |
| `sor_ellipsoid_prolate_R20_a1p5` | sor | 6468 | 3234 | 85 |  |
| `sor_capsule_R14_a1p6` | sor | 6678 | 3339 | 91 | ✅ |
| `sor_ellipsoid_prolate_R19_a1p7` | sor | 6720 | 3360 | 92 |  |
| `sor_ellipsoid_prolate_R18_a1p9` | sor | 6762 | 3381 | 90 |  |
| `sor_ellipsoid_prolate_R16_a2p5` | sor | 6972 | 3486 | 95 |  |
| `sor_ellipsoid_prolate_R18_a2p1` | sor | 7392 | 3696 | 99 |  |
| `sor_ellipsoid_prolate_R20_a1p7` | sor | 7560 | 3780 | 102 |  |
| `sor_ellipsoid_prolate_R19_a1p9` | sor | 7644 | 3822 | 101 |  |
| `sor_ellipsoid_prolate_R17_a2p5` | sor | 7938 | 3969 | 103 |  |
| `sor_ellipsoid_prolate_R20_a1p9` | sor | 8274 | 4137 | 113 |  |
| `sor_capsule_R16_a1p5` | sor | 8358 | 4179 | 113 |  |
| `sor_ellipsoid_prolate_R19_a2p1` | sor | 8358 | 4179 | 112 |  |
| `sor_ellipsoid_prolate_R18_a2p5` | sor | 8568 | 4284 | 114 |  |
| `sor_ellipsoid_prolate_R20_a2p1` | sor | 8988 | 4494 | 122 |  |
| `sor_ellipsoid_prolate_R19_a2p5` | sor | 9660 | 4830 | 128 |  |
| `sor_ellipsoid_prolate_R20_a2p3` | sor | 10080 | 5040 | 133 |  |
| `sor_ellipsoid_prolate_R20_a2p5` | sor | 10794 | 5397 | 144 |  |
| `sor_ellipsoid_prolate_R20_a2p7` | sor | 11466 | 5733 | 151 |  |
| `sor_ellipsoid_prolate_R20_a2p9` | sor | 12558 | 6279 | 166 |  |
