"""Verify the dnaxis hemisphere emitter (R=20 nm) output invariants.

We don't re-run the emitter (depends on the dnaxis library + ~minutes of
compute); we verify the committed output matches the contract: 4494 nt,
60 strands, single linear scaffold with one self-gap that splice_chimera
later closes.
"""

from pathlib import Path
from conftest import read_top, longest_strand_sid

HEMI = Path(__file__).resolve().parents[1] / "experiments/chimera_v0/iterations/dnaxis_hemi"


def test_hemisphere_files_present():
    assert (HEMI / "hemisphere.top").exists()
    assert (HEMI / "hemisphere.oxdna").exists()
    assert (HEMI / "hemisphere.conf").exists()


def test_hemisphere_total_nt_R20():
    n_nt, n_strands, _ = read_top(HEMI / "hemisphere.top")
    assert n_nt == 4494, f"R=20 hemisphere expected 4494 nt, got {n_nt}"
    assert n_strands == 60, f"R=20 hemisphere expected 60 strands, got {n_strands}"


def test_hemisphere_scaffold_is_almost_circular():
    """dnaxis emits scaffold as a linear chain with ONE self-gap; splice_chimera
    closes it. Confirm: exactly 1 chain end on each side."""
    _, _, rows = read_top(HEMI / "hemisphere.top")
    sid = longest_strand_sid(rows)
    n_5end = sum(1 for r in rows if r[0] == sid and r[3] == -1)
    n_3end = sum(1 for r in rows if r[0] == sid and r[2] == -1)
    assert n_5end == 1 and n_3end == 1, \
        f"hemi scaffold should be a single linear chain (1 of each end), got 5':{n_5end} 3':{n_3end}"


def test_hemisphere_scaffold_length():
    """Scaffold should be exactly half of total nt (each bp gets a scaffold partner)."""
    n_nt, _, rows = read_top(HEMI / "hemisphere.top")
    sid = longest_strand_sid(rows)
    scaf_len = sum(1 for r in rows if r[0] == sid)
    assert scaf_len == n_nt // 2, \
        f"R=20 hemi scaffold expected {n_nt // 2} nt, got {scaf_len}"
