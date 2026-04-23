# Reproduction Checklist

Verify that all tools and designs work correctly after migration.

## Prerequisites

```bash
conda activate cn24-agentic
```

## 1. Template Verification

Both templates must pass all checks with 1 scaffold oligo.

```bash
python tools/cadnano_verifier.py templates/2x12_rectangle_cavity.json
python tools/cadnano_verifier.py templates/design_2x22_centered_v2.json
```

- [ ] 2x12 template: ALL CHECKS PASSED, 24 helices, 5036bp, 1 oligo
- [ ] 2x22 template: ALL CHECKS PASSED, 44 helices, 7432bp, 1 oligo

## 2. Cavity Variant Reproduction (pure JSON, no cadnano needed)

Generate 20/30/40nm cavity variants from the 2x12 template:

```bash
python tools/cavity_variant_sweep.py
```

Verify outputs:

```bash
python tools/cadnano_verifier.py results/cavity_variants/cavity_20nm_2x12_8064bp.json
python tools/cadnano_verifier.py results/cavity_variants/cavity_30nm_2x12_8064bp.json
python tools/cadnano_verifier.py results/cavity_variants/cavity_40nm_2x12_8064bp.json
```

- [ ] cavity_20nm: 24 helices, 8368bp, 1 oligo
- [ ] cavity_30nm: 24 helices, 8616bp, 1 oligo
- [ ] cavity_40nm: 24 helices, 8404bp, 1 oligo

Compare against stored designs:

```python
import json
for gap in [20, 30, 40]:
    s = json.load(open(f'designs/cavity_variants/cavity_{gap}nm_2x12_8064bp.json'))
    r = json.load(open(f'results/cavity_variants/cavity_{gap}nm_2x12_8064bp.json'))
    assert json.dumps(s, sort_keys=True) == json.dumps(r, sort_keys=True), f'{gap}nm mismatch!'
    print(f'cavity_{gap}nm: MATCH')
```

- [ ] All 3 designs match stored versions exactly

## 3. Cavity Sweep Reproduction (pure JSON, no cadnano needed)

Generate cross-sectional dimensions variants from the 2x22 template:

```bash
python tools/gen_cavity_sweep.py
```

Note: Step 3 (autoStaple/autoBreak) requires cadnano2 and will error. Steps 1-2 produce the scaffold-only designs.

Verify outputs:

```bash
python tools/cadnano_verifier.py results/cavity_sweep/cavity_40x26nm_2x22_pad6.json
python tools/cadnano_verifier.py results/cavity_sweep/cavity_45x26nm_2x22_pad6.json
python tools/cadnano_verifier.py results/cavity_sweep/cavity_50x26nm_2x22_pad6.json
```

- [ ] cavity_40x26nm: 44 helices, 7402bp, 1 oligo
- [ ] cavity_45x26nm: 44 helices, 7102bp, 1 oligo
- [ ] cavity_50x26nm: 44 helices, 6882bp, 1 oligo

Compare against stored designs:

```python
import json
for w in [40, 45, 50]:
    s = json.load(open(f'designs/cavity_sweep/cavity_{w}x26nm_2x22_pad6.json'))
    r = json.load(open(f'results/cavity_sweep/cavity_{w}x26nm_2x22_pad6.json'))
    assert json.dumps(s, sort_keys=True) == json.dumps(r, sort_keys=True), f'{w}nm mismatch!'
    print(f'cavity_{w}x26nm: MATCH')
```

- [ ] All 3 designs match stored versions exactly

## 4. Stored Design Verification

All pre-stored designs must pass verification:

```bash
for f in designs/cavity_variants/*.json designs/cavity_sweep/cavity_*.json designs/integrin_cavity/*.json; do
    echo "=== $(basename $f) ==="
    python tools/cadnano_verifier.py "$f"
done
```

- [ ] cavity_20nm_2x12_8064bp.json: PASS
- [ ] cavity_30nm_2x12_8064bp.json: PASS
- [ ] cavity_40nm_2x12_8064bp.json: PASS
- [ ] cavity_40x26nm_2x22_pad6.json: PASS
- [ ] cavity_45x26nm_2x22_pad6.json: PASS
- [ ] cavity_50x26nm_2x22_pad6.json: PASS
- [ ] design_2x22_stapled_x3.json: PASS

## Summary

| Check | Count | Status |
|-------|-------|--------|
| Template verification | 2 | |
| Cavity variant reproduction | 3 | |
| Cavity variant match | 3 | |
| Cavity sweep reproduction | 3 | |
| Cavity sweep match | 3 | |
| Stored design verification | 7 | |
| **Total** | **21** | |
