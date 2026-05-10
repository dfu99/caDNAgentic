"""Verify chimera integrity after splice_chimera.py runs.

The splicer fuses dnaxis hemisphere + pyDAEDALUS J34 dome scaffolds into
ONE closed loop. We assert the contract on the committed chimera_spliced
output (R=20+J34) and on the R-sweep variants.
"""

from pathlib import Path
import pytest
from conftest import read_top, longest_strand_sid, scaffold_components

ITER = Path(__file__).resolve().parents[1] / "experiments/chimera_v0/iterations"


@pytest.mark.parametrize("dirname,expected_nt", [
    ("chimera_spliced", 10734),  # R=20+J34
    ("chimera_R15", 8676),
    ("chimera_R18", 9810),
    ("chimera_R22", 11364),
    ("chimera_R25", 12876),
    ("chimera_icosa", 8516),     # R=20+icosa alt-dome
])
def test_chimera_total_nt(dirname, expected_nt):
    n_nt, _, _ = read_top(ITER / dirname / "chimera.top")
    assert n_nt == expected_nt, f"{dirname} expected {expected_nt} nt, got {n_nt}"


@pytest.mark.parametrize("dirname", [
    "chimera_spliced", "chimera_R15", "chimera_R18",
    "chimera_R22", "chimera_R25", "chimera_icosa",
])
def test_chimera_scaffold_is_single_closed_loop(dirname):
    """Splicer's contract: scaffold = exactly 1 component, circular."""
    _, _, rows = read_top(ITER / dirname / "chimera.top")
    sid = longest_strand_sid(rows)
    comps = scaffold_components(rows, sid)
    assert len(comps) == 1, f"{dirname}: scaffold has {len(comps)} components, expected 1"
    length, circular = comps[0]
    assert circular, f"{dirname}: scaffold not circular"
    assert length > 4000, f"{dirname}: scaffold len {length} suspiciously short"


def test_chimera_fits_scaffold_budget():
    """R=20+J34 must fit in M13+p8064 (15313 nt)."""
    n_nt, _, _ = read_top(ITER / "chimera_spliced" / "chimera.top")
    assert n_nt <= 15313, f"R20+J34 chimera ({n_nt} nt) exceeds M13+p8064 budget"
