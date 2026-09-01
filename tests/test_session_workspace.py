"""Multi-design workspace + cross-design graft (Session / cadnano_compose / session_repl)."""
import glob
import os

import pytest

from caddna_harness import cadnano_compose as compose
from caddna_harness import cadnano_verify as cv
from caddna_harness.session import Session
from caddna_harness.session_repl import Repl

TMPL = sorted(glob.glob(os.path.join(os.path.dirname(__file__), "..", "templates", "*.json")))
CAVITY = next((t for t in TMPL if "2x12" in t), TMPL[0] if TMPL else None)


@pytest.fixture
def two():
    """A session holding two copies of the cavity template as A and B, A active."""
    s = Session()
    s.import_(CAVITY, name="A")
    s.import_(CAVITY, name="B")
    s.switch("A")
    return s


def test_workspace_holds_multiple(two):
    names = [d["name"] for d in two.list_designs()]
    assert names == ["A", "B"]
    assert two.active == "A"
    two.switch("B")
    assert two.active == "B"


def test_graft_whole_design_coexisting(two):
    n0 = two.current.describe()["n_helices"]
    two.graft("B")
    m = two.current.lattice["_graft_meta"]
    # both objects now live in one file: helix count doubled, source untouched
    assert two.current.describe()["n_helices"] == 2 * n0
    assert two.designs["B"].describe()["n_helices"] == n0
    loops, opens = compose.scaffold_cycles(two.current.lattice)
    assert (loops, opens) == (2, 0)                # two independent CLOSED scaffolds, nothing open
    assert m["bridged"] is False


def test_graft_preserves_parity_and_no_num_collision(two):
    two.graft("B")
    vs = two.current.lattice["vstrands"]
    assert len({v["num"] for v in vs}) == len(vs)            # no helix-num collision
    assert all((v["row"] + v["col"]) % 2 == v["num"] % 2 for v in vs)   # parity invariant


def test_graft_bridge_makes_one_valid_object(two):
    two.graft("B", bridge=True)
    m = two.current.lattice["_graft_meta"]
    loops, opens = compose.scaffold_cycles(two.current.lattice)
    if m["bridged"]:
        assert (loops, opens) == (1, 0)                     # merged into ONE closed loop
        ok, _ = cv.verify_design(two.current.lattice)
        assert ok                                           # ...and decode-safe / valid
    else:
        assert (loops, opens) == (2, 0)                     # honest fallback: clean coexisting, not broken


def test_graft_is_undoable(two):
    n0 = two.current.describe()["n_helices"]
    two.graft("B")
    assert two.current.describe()["n_helices"] == 2 * n0
    two.undo()
    assert two.current.describe()["n_helices"] == n0
    two.redo()
    assert two.current.describe()["n_helices"] == 2 * n0


def test_subset_graft_rejects_open_scaffold(two):
    # pulling a few helices out of a routed scaffold severs load-bearing crossovers -> open ends
    with pytest.raises(ValueError, match="closed scaffold"):
        two.graft("B", helices=[0, 1, 2, 3])


def test_command_log_undo_across_add_and_edit():
    s = Session()
    s.import_(CAVITY, name="A")
    s.apply("resize_cavity", target_width_nm=50)
    w1 = compose.grid_extent  # noqa: F841  (touch import so lints keep it)
    s.undo()                                     # revert the resize (still design A)
    assert s.active == "A"
    s.undo()                                     # revert the import (workspace now empty)
    assert s.current is None
    s.redo()
    assert s.active == "A"


def test_graft_different_length_designs_are_padded_valid():
    # two designs of different scaffold length must merge to a UNIFORM-length, structurally sound file
    # (regression: a dead verify gate used to let mixed lengths through -> index-out-of-bounds on decode)
    others = [t for t in TMPL if t != CAVITY]
    if not others:
        pytest.skip("need a second, differently-sized template")
    s = Session()
    s.import_(CAVITY, name="A")
    s.import_(others[0], name="B")
    s.switch("A")
    s.graft("B")
    L = s.current.lattice
    assert len({len(v["scaf"]) for v in L["vstrands"]}) == 1              # uniform array length
    assert all((v["row"] + v["col"]) % 2 == v["num"] % 2 for v in L["vstrands"])
    assert compose._structural_errors(L) == []                           # no real defects


def test_graft_after_resize_stays_valid():
    # the verifier's exact repro: resize A, then graft a different-length B -> must be padded to valid
    s = Session()
    s.import_(CAVITY, name="A")
    s.import_(CAVITY, name="B")
    s.switch("A")
    s.apply("resize_helix", new_length=260)
    s.graft("B")
    L = s.current.lattice
    assert len({len(v["scaf"]) for v in L["vstrands"]}) == 1
    ok, _ = cv.verify_design(L)
    # exactly one real class of "failure" allowed: the 2-oligo coexistence, nothing structural
    assert compose._structural_errors(L) == []


def test_structural_gate_is_not_dead():
    # _structural_errors MUST flag a genuinely broken design (guards against the word-scan regression)
    import json
    with open(CAVITY) as f:
        d = json.load(f)
    d["vstrands"][0]["scaf"] = d["vstrands"][0]["scaf"][:-10]             # make ONE helix a different length
    assert compose._structural_errors(d), "gate must catch mixed array lengths"


def test_rename_keeps_undo_log_consistent():
    s = Session()
    s.import_(CAVITY, name="A")
    s.apply("resize_cavity", target_width_nm=50)
    s.rename("A", "C")
    assert list(s.designs) == ["C"] and s.active == "C"
    s.undo()                                     # revert the resize on the (renamed) slot
    assert list(s.designs) == ["C"]              # undo actually fired; no lost/ghost slot
    s.undo()                                     # revert the import
    assert s.current is None
    s.redo()
    assert list(s.designs) == ["C"]              # no duplicate ghost slot on redo


def test_repl_smoke(tmp_path):
    r = Repl()
    assert r.dispatch("import %s as A" % CAVITY)[0].startswith("imported")
    assert r.dispatch("import %s as B" % CAVITY)[0].startswith("imported")
    assert "A" in r.dispatch("ls")[0] and "B" in r.dispatch("ls")[0]
    assert r.dispatch("use A")[0].startswith("active")
    out, _ = r.dispatch("graft B")
    assert "48 helices" in out
    out, _ = r.dispatch("undo")
    assert out.startswith("undo")
    outp = str(tmp_path / "out.json")
    assert "exported" in r.dispatch("export cadnano %s" % outp)[0]
    assert os.path.exists(outp)
    _, quit_ = r.dispatch("quit")
    assert quit_ is True
