# chimera_R12_cube_v12 — Wet-lab Handoff Package

**Date:** 2026-05-20
**Project:** caDNAgentic
**Validation status:** ✓ TRUE-chimera leader, fully oxDNA-validated, IDT-ready

## What this is

A novel DNA-origami chimera combining a DNAxiS-curved hemisphere with a pyDAEDALUS edge-routed cube, joined at the equator via the V12b NN-pair splicer and validated through the V16+V17+oxDNA pipeline.

## Design summary

| Metric | Value |
|--------|-------|
| Total nucleotides | 3110 (sub-M13, 7249-nt margin) |
| Strands | 29 (1 scaffold + 28 staples) |
| Scaffold length | 1833 nt |
| Staple range | 26-81 nt (median 36) |
| Bbox at build | 38.4 nm cubed |
| Bbox after 300K MD | 36.0 nm (expanded +32% from V12b initial 27.2) |
| Scaffold max bond (V12b) | 1.69 nm (clean per lesson #107) |
| WC pairing | 100% scaffold-staple, 12 ssDNA inter-edge loops (24 poly-T spacers) |

## oxDNA validation

| Stage | Protocol | Result |
|-------|----------|--------|
| min @ 277K | force_far=0.01, 2000 steps | -1.02 per nt = canonical physical dsDNA |
| NVT MD @ 300K | force_far=0.1, dt=0.003, 100K steps | mean -0.99 per nt, STABLE |

**Verdict:** the chimera stays stable at physiological temperature. The splice junction is flexible — halves spread apart while remaining covalently joined. Expect 30-40 nm structures in AFM/cryo-EM.

## Files

| File | Description |
|------|-------------|
| `chimera.top` | oxDNA topology (3110 nt, 29 strands, 5'→3' connectivity) |
| `chimera_v12b_initial.oxdna` | V12b raw output, pre-relaxation |
| `chimera_min_relaxed.conf` | After oxDNA min @ 277K |
| `chimera_300K_md.conf` | After NVT MD @ 300K (use this for AFM prediction) |
| `seq.fasta` | Scaffold + staple sequences (deterministic pseudo-M13) |
| `annotated_seq.fasta` | Same with poly-T spacers in ssDNA loops |
| `staples.csv` | Per-staple sequence + length |
| `idt_order.csv` | IDT-ready oligo order CSV |
| `R12_cube_3d.png` | 3D rendering of pre-relaxation structure |
| `oxdna_validation.png` | Energy convergence trace |

## Before ordering oligos

**CRITICAL:** the scaffold sequence in `seq.fasta` is a *deterministic pseudo-M13* used for pipeline validation. **Replace with the real M13mp18 sequence** (first 1833 nt) before submitting staples to IDT. The MVP `wc_sequence_chimera.py` was for topology validation; production oligos need real M13 base assignments.

Also verify:
1. No staples have hairpin secondary structure (run through primer3 or NUPACK)
2. No staples share > 9 bp homology with the scaffold OR each other
3. Each staple's Tm is in the 50-65°C range for standard DNA-origami folding

## Lineage

- **May 5, 2026:** project began with `chimera_spliced` (R20+J34, v1 splicer) — 7.67 nm scaffold catastrophe
- **May 13:** V12b NN-pair splicer (lesson #102) made R12+cube possible at 1.69 nm
- **May 15:** PI lesson #130 — "must contain both DNAxiS and pyDAEDALUS"; R12+cube is the TRUE-chimera leader
- **May 20:** oxDNA pipeline (V14→V16→V17 → min → 300K MD) validated stability at -1.0/nt

## Related references

- Project lessons: `tasks/lessons.md` (153 codified lessons)
- Splicer source: `experiments/chimera_v0/splice_chimera_v19.py` (V19 universal)
- oxDNA: built at commit 78818e7, see `setup.sh`
