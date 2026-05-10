"""Verify pyDAEDALUS+tacoxDNA pipeline output for the tetrahedron PLY round-trip.

PLY (`PLY_Files/01_tetrahedron.ply`) → pyDAEDALUS DX_cage_design → .cndo
→ tacoxDNA `CanDo_oxDNA.py` → .oxdna+.top. Committed output at
iterations/pydaedalus_first_runs/. We assert the contract on the .top.
"""

from pathlib import Path
from conftest import read_top, longest_strand_sid

PYD = Path(__file__).resolve().parents[1] / "experiments/chimera_v0/iterations/pydaedalus_first_runs"
TETRA_TOP = PYD / "01_tetrahedron_44_scaf_full_M13_singleXOVs_2026-05-02.cndo.top"
ICOSA_TOP = PYD / "05_icosahedron_44_scaf_full_M13_singleXOVs_2026-05-02.cndo.top"


def test_tetrahedron_files_present():
    assert TETRA_TOP.exists()
    assert TETRA_TOP.with_suffix(".oxdna").exists()


def test_tetrahedron_nt_count():
    n_nt, n_strands, _ = read_top(TETRA_TOP)
    assert n_nt == 1116, f"tetrahedron expected 1116 nt, got {n_nt}"
    assert n_strands == 11, f"tetrahedron expected 11 strands, got {n_strands}"


def test_tetrahedron_scaffold_almost_circular():
    """pyDAEDALUS emits scaffold as 1 linear chain (1 self-gap)."""
    _, _, rows = read_top(TETRA_TOP)
    sid = longest_strand_sid(rows)
    n_5end = sum(1 for r in rows if r[0] == sid and r[3] == -1)
    n_3end = sum(1 for r in rows if r[0] == sid and r[2] == -1)
    assert n_5end == 1 and n_3end == 1


def test_icosahedron_present_and_5580_nt():
    """Smoke check on the second pyDAEDALUS round-trip."""
    assert ICOSA_TOP.exists()
    n_nt, _, _ = read_top(ICOSA_TOP)
    assert n_nt == 5580, f"icosahedron expected 5580 nt, got {n_nt}"
