"""cadnano <-> scadnano conversion + Session/REPL wiring. The pure-JSON converter is validated for
self-consistency (round-trip) and, when the scadnano library is installed, against it as an oracle."""
import glob
import json
import os

import pytest

from caddna_harness import cadnano_scadnano as csc
from caddna_harness import cadnano_verify as cv
from caddna_harness.session import Session
from caddna_harness.session_repl import Repl

TMPL = sorted(glob.glob(os.path.join(os.path.dirname(__file__), "..", "templates", "*.json")))
CAVITY = next((t for t in TMPL if "2x12" in t), TMPL[0] if TMPL else None)


def _load(p):
    with open(p) as f:
        return json.load(f)


# ---------------------------------------------------------------- native (no scadnano lib needed)
def test_cadnano_to_scadnano_shape():
    sc = csc.cadnano_to_scadnano(_load(CAVITY))
    assert sc["grid"] == "honeycomb"
    assert len(sc["helices"]) == 24
    assert all(h["grid_position"] == [v["col"], v["row"]]
               for h, v in zip(sc["helices"], sorted(_load(CAVITY)["vstrands"], key=lambda x: x["num"])))
    scaf = [s for s in sc["strands"] if s.get("is_scaffold")]
    assert len(scaf) == 1 and scaf[0].get("circular") is True
    # forward-parity rule holds for every domain
    for s in sc["strands"]:
        is_scaf = bool(s.get("is_scaffold"))
        for d in s["domains"]:
            assert d["forward"] == ((is_scaf and d["helix"] % 2 == 0) or (not is_scaf and d["helix"] % 2 == 1))


def test_roundtrip_cadnano_scadnano_cadnano_verifies():
    back = csc.scadnano_to_cadnano(csc.cadnano_to_scadnano(_load(CAVITY)))
    ok, report = cv.verify_design(back)
    assert ok, report
    assert len(back["vstrands"]) == 24


def test_deletions_insertions_roundtrip():
    cad = _load(CAVITY)
    h0 = cad["vstrands"][0]
    occ = [i for i, c in enumerate(h0["scaf"]) if c != [-1, -1, -1, -1]]
    di, ii = occ[10], occ[20]
    h0["skip"][di] = -1
    h0["loop"][ii] = 2
    sc = csc.cadnano_to_scadnano(cad)
    dels = [(d["helix"], o) for s in sc["strands"] for d in s["domains"] for o in d.get("deletions", [])]
    ins = [(d["helix"], o, n) for s in sc["strands"] for d in s["domains"] for o, n in d.get("insertions", [])]
    assert (0, di) in dels and (0, ii, 2) in ins
    back = csc.scadnano_to_cadnano(sc)
    assert back["vstrands"][0]["skip"][di] == -1
    assert back["vstrands"][0]["loop"][ii] == 2


def test_scadnano_to_cadnano_rejects_non_lattice():
    sc = csc.cadnano_to_scadnano(_load(CAVITY))
    sc["grid"] = "none"
    with pytest.raises(ValueError, match="grid"):
        csc.scadnano_to_cadnano(sc)


def test_scadnano_to_cadnano_rejects_parity_violation():
    sc = csc.cadnano_to_scadnano(_load(CAVITY))
    # flip a scaffold domain's forward flag -> violates cadnano's fixed direction
    for s in sc["strands"]:
        if s.get("is_scaffold"):
            s["domains"][0]["forward"] = not s["domains"][0]["forward"]
            break
    with pytest.raises(ValueError, match="parity"):
        csc.scadnano_to_cadnano(sc)


# ---------------------------------------------------------------- Session / REPL wiring
def test_session_export_import_scadnano_roundtrip(tmp_path):
    s = Session()
    s.import_(CAVITY, name="A")
    out = str(tmp_path / "design.sc")
    s.export("scadnano", out)
    assert os.path.exists(out)
    s.import_(out, name="B")                       # scadnano import -> a second, editable LATTICE slot
    assert s.designs["B"].representation() == "lattice"
    ok, _ = cv.verify_design(s.designs["B"].lattice)
    assert ok


def test_repl_export_scadnano(tmp_path):
    r = Repl()
    r.dispatch("import %s as A" % CAVITY)
    out = str(tmp_path / "d.sc")
    msg, _ = r.dispatch("export scadnano %s" % out)
    assert "exported" in msg and os.path.exists(out)
    assert r.dispatch("import %s as B" % out)[0].startswith("imported")


# ---------------------------------------------------------------- oracle: validate against the real lib
scadnano = pytest.importorskip("scadnano")


def _scaffold_domain_set(sc_json):
    s = next(x for x in sc_json["strands"] if x.get("is_scaffold"))
    return sorted((d["helix"], d["forward"], d["start"], d["end"])
                  for d in s.get("domains", s.get("substrands")))


def test_matches_scadnano_library_from_cadnano():
    mine = csc.cadnano_to_scadnano(_load(CAVITY))
    lib = json.loads(scadnano.Design.from_cadnano_v2(json_dict=_load(CAVITY)).to_json())
    assert [h["grid_position"] for h in mine["helices"]] == [h["grid_position"] for h in lib["helices"]]
    assert _scaffold_domain_set(mine) == _scaffold_domain_set(lib)
    n_circ = lambda j: sum(1 for s in j["strands"] if not s.get("is_scaffold") and s.get("circular"))
    assert n_circ(mine) == n_circ(lib)


def test_scadnano_library_accepts_my_output():
    mine = csc.cadnano_to_scadnano(_load(CAVITY))
    d = scadnano.Design.from_scadnano_json_str(json.dumps(mine))       # lib parses it
    assert len(d.helices) == 24
    # the lib can re-export it to cadnano v2 -> proves my forward/parity is valid (lib raises otherwise)
    v2 = json.loads(d.to_cadnano_v2_json()) if hasattr(d, "to_cadnano_v2_json") else d.to_cadnano_v2_serializable()
    assert len(v2["vstrands"]) == 24
