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
