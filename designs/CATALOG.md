# Design Catalog (auto-generated — do not hand-edit)

Rebuilt from on-disk artifacts by `design_registry.py build` on 2026-06-17 21:15Z.
This file is a CACHE; the source of truth is the iteration dirs. Query with `python design_registry.py query ...` (see `--help`).

*Total designs indexed: 933*  (352 MD-validated)

## By family (technique)

| Family | Count | Technique |
|--------|------:|-----------|
| `chimera` | 510 | splice (DNAxiS-curved cap + faceted/polyhedral body) |
| `mesh` | 115 | pyDAEDALUS wireframe (faceted) |
| `sor` | 106 | DNAxiS surface-of-revolution (curved) |
| `dnaxis` | 100 | DNAxiS curved shell |
| `other` | 92 | uncategorized |
| `letter` | 7 | block-letter / text (voxel slab -> pyDAEDALUS wireframe) |
| `composite` | 3 | multi-technique (facet+twist+curve on one manifold) |

## By MD verdict

| Verdict | Count |
|---------|------:|
| (no MD yet) | 581 |
| STABLE | 217 |
| UNSTABLE | 85 |
| MARGINAL | 50 |

## STABLE designs (0% staple shed) — 217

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
| `arch_poly_tetrahedron` | other | 1116 | 528 | 10 |  |
| `wireframe_tetrahedron_daedalus` | other | 1116 | 528 | 10 | ✅ |
| `battery_cone_bent` | other | 1596 | 798 | 21 |  |
| `battery_sor_cone` | other | 1596 | 798 | 21 |  |
| `arch_sor_sphere` | other | 1722 | 861 | 23 |  |
| `battery_sor_sphere` | other | 1722 | 861 | 22 |  |
| `arch_sor_paraboloid` | other | 2016 | 1008 | 25 |  |
| `arch_sor_cone` | other | 2058 | 1029 | 27 |  |
| `arch_poly_cube` | other | 2232 | 1056 | 20 |  |
| `arch_poly_octahedron` | other | 2232 | 1056 | 24 |  |
| `arch_sor_ellipsoid` | other | 2310 | 1155 | 30 |  |
| `battery_sor_ellipsoid` | other | 2310 | 1155 | 31 |  |
| `arch_sor_capsule` | other | 5250 | 2625 | 67 |  |
| `arch_poly_icosahedron` | other | 5580 | 2640 | 54 |  |
| `wireframe_icosahedron_daedalus` | other | 5580 | 2640 | 54 | ✅ |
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
| `battery_wide_arc90` | other | 9198 | 4599 | 120 |  |
| `battery_wide_helix` | other | 9198 | 4599 | 120 |  |
| `battery_long_arc180` | other | 9996 | 4998 | 125 |  |
| `battery_long_arc270` | other | 9996 | 4998 | 125 |  |
| `battery_long_arc90` | other | 9996 | 4998 | 125 |  |
| `battery_long_coil` | other | 9996 | 4998 | 125 |  |
| `battery_long_wave4` | other | 9996 | 4998 | 125 |  |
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
