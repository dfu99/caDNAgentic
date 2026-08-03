"""Verify-in-the-loop generation — the reasoning shell around the deterministic geometry engine.

The native modalities are archetypal SCRIPTS (rings / DX-mesh / A-trail / lattice) followed by a FIXED
heuristic gate. That is fast and objective but cannot JUDGE: it can't see intent that lives only in the
language (a "10 nm pore"), it over-passes (we measured 32/42 shape-OK designs physically broken), and it
can't diagnose a failure and adapt. Correctness-to-intent is a reasoning problem, so it costs tokens.

This module keeps the deterministic layer as the EVIDENCE SUBSTRATE ($0 geometry + $0 measurement) and
wraps it in a metered LLM reasoning shell that VERIFIES against intent and CONTROLS the loop:

    spec      = extract_intent(prompt)                 # tokens, once  — richer than keyword routing
    loop (bounded by a $ budget):
        build     = route(spec, strategy)              # $0 deterministic geometry
        evidence  = measure(build, spec)               # $0: fidelity + physical integrity + dims
        verdict   = verify(prompt, spec, evidence)     # tokens: intent-match + soundness + diagnosis
        if accept: return build, evidence, verdict      # accept = HARD FLOORS ok AND LLM intent-match
        strategy  = decide_next(verdict)               # diagnose -> switch modality / re-param / escalate
    return best_effort, "unverified: <reason>"          # honest, bounded

Correctness properties:
  * ASYMMETRIC AUTHORITY — the LLM may REJECT a design that passes every metric, but may NOT accept one
    that fails a hard physical floor (grossly broken bonds / no design). It only ever adds scrutiny.
  * EVIDENCE-GROUNDED — the judge reasons over measured numbers, never the prompt alone (no rubber-stamp).
  * DETERMINISTIC CORE — geometry is reproducible; only judgment/control is stochastic. Verdicts are
    cache-warm across attempts via `--resume`, and `verify=False` restores the pure $0 path (unverified).
  * BOUNDED + METERED — a $ budget caps spend; the returned cost is the REAL billed token cost.
"""
import json
import os
import time

from . import stress_bench as sb
from . import structure_evals as se
from . import fidelity_target as ft
from . import agent as _agent

NM = 0.8518


def _new_cost():
    return {"cost_usd": 0.0, "input_tokens": 0, "output_tokens": 0, "total_tokens": 0,
            "api_calls": 0, "billed": True}


def _accrue(cost, run):
    """Accumulate the AUTHORITATIVE billed cost from one AgentRun (claude -p reports its own $, cache
    multipliers included — model-mix-safe, unlike re-pricing through a single-model table)."""
    c = run.cost or {}
    cost["cost_usd"] += (c.get("cost_usd") or 0.0)
    for k in ("input_tokens", "output_tokens", "total_tokens"):
        cost[k] += (c.get(k) or 0)
    cost["api_calls"] += 1
    if not c.get("billed"):
        cost["billed"] = False
    return cost

# per shape-family, the ordered candidate constructions the controller may switch between. Ordered by
# PHYSICAL soundness learned from the integrity scorecard: DX 2-helix is soundest (bond p99 ~0.57 nm),
# rings/6HB/1-helix are coarser pre-relaxation — so a sphere that fails integrity as rings is re-routed
# to dx2, which the verifier then accepts. The loop DISCOVERS this via the verifier's diagnosis.
CANDIDATES = {
    "curved": ["rings", "dx2", "vhelix"],
    "poly":   ["dx2", "wf1", "hb6", "vhelix"],
    "glyph":  ["wf2d"],
    "flat":   ["lattice"],
}
KIND_FAMILY = {"sor": "curved", "polyhedron": "poly", "mesh": "poly",
               "wireframe2d": "glyph", "lattice": "flat"}

INTENT_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["kind", "shape", "acceptance_criteria"],
    "properties": {
        "kind": {"type": "string", "enum": ["sor", "polyhedron", "mesh", "wireframe2d", "lattice"]},
        "shape": {"type": "string"},
        "diameter_nm": {"type": ["number", "null"]},
        "length_nm": {"type": ["number", "null"]},
        "aspect": {"type": ["number", "null"]},
        "glyph": {"type": ["string", "null"]},
        "helices": {"type": ["integer", "null"]},
        "features": {"type": "array", "items": {"type": "string"}},
        "acceptance_criteria": {"type": "array", "items": {"type": "string"}},
    },
}

VERDICT_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["intent_match", "physically_sound", "suggested_action", "diagnosis"],
    "properties": {
        "intent_match": {"type": "boolean"},
        "physically_sound": {"type": "boolean"},
        "unmet": {"type": "array", "items": {"type": "string"}},
        "diagnosis": {"type": "string"},
        "suggested_action": {"type": "string",
                             "enum": ["accept", "switch_modality", "reparam", "infeasible"]},
        "suggested_params": {"type": ["string", "null"]},
        "confidence": {"type": ["number", "null"]},
    },
}


# ---------------------------------------------------------------- deterministic substrate
def _spec_from_intent(it):
    """Map the LLM intent dict to a stress_bench-style build spec (family + geometry params)."""
    kind = it.get("kind", "sor")
    fam = KIND_FAMILY.get(kind, "curved")
    spec = {"id": (it.get("shape") or kind).replace(" ", "_"), "family": fam,
            "shape": it.get("shape") or ("sphere" if fam == "curved" else "octahedron")}
    if it.get("aspect"):
        spec["aspect"] = float(it["aspect"])
    if fam == "curved":
        nm = it.get("diameter_nm") or it.get("length_nm") or 30.0
        spec["radius"] = max(8, min(22, int(round(float(nm) / 2.5))))
    if fam == "glyph":
        spec["glyph"] = (it.get("glyph") or (it.get("shape") or "A"))[:1].upper()
    if fam == "flat":
        spec["helices"] = int(it.get("helices") or 12)
        spec["length"] = int(round(float(it.get("length_nm") or 57) * 3)) or 168
    return spec


def _mesh_VF(spec):
    import tempfile
    from . import proc_mesh
    from .fidelity_target import _parse_ply
    if spec["family"] == "poly":
        ply = proc_mesh.polyhedron_ply(spec["shape"], os.path.join(tempfile.mkdtemp(), "t.ply"))
    else:
        ply = proc_mesh.sor_ply(spec["shape"], os.path.join(tempfile.mkdtemp(), "t.ply"),
                                aspect=float(spec.get("aspect", 1.0)), n_sub=spec.get("n_sub", 1))
    return _parse_ply(ply)


def _default_params(modality, target_nm):
    """Seed the size knob near the requested diameter so reparam only fine-tunes. Empirical scales: rings
    diameter ~= 2*radius nm; a min_edge_bp=44 wireframe sphere ~= 55 nm (edge length scales with bp)."""
    t = target_nm or 32.0
    if modality == "rings":
        return {"radius": int(max(8, min(22, round(t / 2.0))))}
    if modality in ("dx2", "hb6"):
        return {"min_edge_bp": int(max(21, min(84, round(44 * t / 55.0))))}
    if modality in ("vhelix", "wf1"):
        return {"min_edge_bp": int(max(21, min(84, round(42 * t / 55.0))))}
    if modality == "wf2d":
        return {"edge_bp": 44}
    return {}


def _rescale_params(modality, params, measured_nm, target_nm):
    """Scale the size knob toward the target diameter (proportional control)."""
    if not (measured_nm and target_nm):
        return params
    r = target_nm / measured_nm
    p = dict(params)
    if modality == "rings" and "radius" in p:
        p["radius"] = int(max(8, min(22, round(p["radius"] * r))))
    elif "min_edge_bp" in p:
        p["min_edge_bp"] = int(max(21, min(96, round(p["min_edge_bp"] * r))))
    elif "edge_bp" in p:
        p["edge_bp"] = int(max(21, min(96, round(p["edge_bp"] * r))))
    return p


def _build(spec, modality, params, out_dir):
    """Deterministic geometry with an explicit size knob -> BuildResult ($0, reproducible)."""
    os.makedirs(out_dir, exist_ok=True)
    from .methods import BuildResult, _normalize
    try:
        if modality == "rings":
            from . import dnaxis_rings
            dnaxis_rings.rings_to_oxdna(spec["shape"], out_dir, radius=params.get("radius", 16),
                                        aspect=float(spec.get("aspect", 1.0)))
        elif modality in ("dx2", "vhelix", "hb6"):
            V, F = _mesh_VF(spec); meb = params.get("min_edge_bp", 44)
            if modality == "dx2":
                from . import mesh_dx; mesh_dx.mesh_dx_to_oxdna(V, F, out_dir, min_edge_bp=meb)
            elif modality == "vhelix":
                from . import vhelix_relax; vhelix_relax.relax_mesh_to_oxdna(V, F, out_dir, min_edge_bp=meb)
            else:
                from . import talos_bundle; talos_bundle.bundle_mesh_to_oxdna(V, F, out_dir, min_edge_bp=meb)
        elif modality == "wf1":
            from .route import route_ply
            ply = _mesh_ply(spec)
            route_ply(ply, out_dir, min_edge_bp=params.get("min_edge_bp", 42))
        elif modality == "wf2d":
            from . import perdix2d
            perdix2d.wireframe2d_to_oxdna(spec.get("glyph", "A"), out_dir, edge_bp=params.get("edge_bp", 44))
        elif modality == "lattice":
            from . import cadnano_generate as g, cadnano_oxdna
            dd = g.honeycomb_rectangle(spec.get("helices", 12), spec.get("length", 168))
            js = os.path.join(out_dir, "design.json"); g.save(dd, js)
            cadnano_oxdna.cadnano_to_oxdna(js, out_dir)
        return _normalize(out_dir, modality, params)
    except Exception as e:
        return BuildResult(False, modality, out_dir, note="%s: %s" % (type(e).__name__, str(e)[:120]))


def _mesh_ply(spec):
    import tempfile
    from . import proc_mesh
    if spec["family"] == "poly":
        return proc_mesh.polyhedron_ply(spec["shape"], os.path.join(tempfile.mkdtemp(), "t.ply"))
    return proc_mesh.sor_ply(spec["shape"], os.path.join(tempfile.mkdtemp(), "t.ply"),
                             aspect=float(spec.get("aspect", 1.0)))


def _dims_nm(design_dir):
    conf = os.path.join(design_dir, "design.oxdna")
    if not os.path.exists(conf):
        return None
    com, _ = se._read_conf(conf)
    if len(com) == 0:
        return None
    ext = (com.max(0) - com.min(0)) * NM
    return sorted([round(float(x), 1) for x in ext], reverse=True)


def measure(build, spec, out_dir):
    """$0 evidence bundle: shape fidelity + physical integrity (as-designed) + measured dimensions."""
    ev = {"built": bool(build.ok), "modality": build.method, "scaffold_nt": build.scaffold_nt,
          "n_nt": build.n_nt, "note": build.note[:120] if not build.ok else ""}
    if not build.ok:
        ev["floors_ok"] = False
        return ev
    # shape fidelity
    fid = None
    try:
        if spec["family"] != "flat":
            v = ft.score(build.oxdna, sb._target_for(spec)) or {}
            fid = {"verdict": v.get("verdict"),
                   "score": next((round(float(v[k]), 3) for k in ("iou", "egi_corr")
                                  if isinstance(v.get(k), (int, float))), None)}
    except Exception:
        fid = None
    ev["fidelity"] = fid
    # physical integrity (as-designed: bonds + strand; MD deferred to the accepted design)
    ig = se.integrity(out_dir)
    ev["bond"] = ig["bond"]; ev["helix"] = ig["helix"] if "helix" in ig else ig.get("helix")
    ev["integrity_passed"] = ig["passed"]; ev["integrity_reasons"] = ig["reasons"]
    ev["dims_nm"] = _dims_nm(out_dir)
    # HARD FLOOR: a build exists, has a fidelity target verdict (or is a lattice), and is not grossly
    # broken (a catastrophic bond => the LLM may not accept it no matter what).
    bmax = (ig["bond"] or {}).get("max_nm", 99)
    ev["floors_ok"] = bool(build.ok and (fid is None or fid.get("verdict") != "NO_DESIGN") and bmax < 5.0)
    return ev


def _evidence_text(spec, ev):
    L = ["modality: %s" % ev.get("modality"), "scaffold_nt: %s (ds ~%s total)" % (ev.get("scaffold_nt"), ev.get("n_nt"))]
    if ev.get("dims_nm"):
        L.append("measured bounding box (nm, sorted): %s" % ev["dims_nm"])
    f = ev.get("fidelity")
    if f:
        L.append("shape fidelity: %s (score %s)" % (f.get("verdict"), f.get("score")))
    b = ev.get("bond") or {}
    L.append("backbone bonds: mean %.2f nm, p99 %.2f nm, max %.2f nm, %.0f%% >1nm  "
             "(healthy p99<=1.3nm; a real crossover <=~1nm; oxDNA FENE bond diverges past ~0.9nm)"
             % (b.get("mean_nm", 0), b.get("p99_nm", 0), b.get("max_nm", 0), 100 * (b.get("frac_gt_1nm") or 0)))
    h = ev.get("helix") or {}
    L.append("strand stability: bond CV %.2f, kinks %.0f%%" % (h.get("bond_cv", 0), 100 * (h.get("kink_frac") or 0)))
    L.append("physical-integrity eval: %s%s" % ("PASS" if ev.get("integrity_passed") else "FAIL",
             ("" if ev.get("integrity_passed") else " (" + "; ".join(ev.get("integrity_reasons") or []) + ")")))
    return "\n".join(L)


# ---------------------------------------------------------------- reasoning shell (metered)
def extract_intent(prompt, model="fable", timeout=180):
    p = ("Extract a STRUCTURED design intent from this DNA-ORIGAMI request. Note: DNA-origami shapes are "
         "realized as WIREFRAME (edge/strut) or layered-lattice APPROXIMATIONS — a wireframe 'cage' sphere "
         "or polyhedron is the STANDARD realization. Do NOT invent constraints (sealed shell, solid, "
         "watertight, no openings) the user did not explicitly state. acceptance_criteria must contain ONLY "
         "the shape, its stated size in nm, and features the user EXPLICITLY named (pores, cavities, "
         "asymmetry, counts, lattice type). E.g. 'a 40 nm sphere' -> criteria: [is a sphere; diameter "
         "~40 nm] and nothing more. Request: %r\nReturn JSON only." % prompt)
    r = _agent.run_agent(p, model=model, schema=INTENT_SCHEMA, allowed_tools=["Read"], timeout=timeout)
    return (r.structured or {}), r


VERIFY_SYS = ("You are an adversarial DNA-origami design VERIFIER. You are given the user's request, the "
              "extracted intent, and the OBJECTIVE measured evidence for a BUILT candidate. Decide, grounded "
              "ONLY in the evidence (never assume): (1) intent_match — does it satisfy the shape, the stated "
              "size, and the EXPLICIT acceptance criteria? A WIREFRAME/cage or layered-lattice realization is "
              "a VALID DNA-origami approximation of a shape — do NOT reject a wireframe sphere/polyhedron for "
              "being open/strutted unless the user EXPLICITLY asked for a sealed/solid/watertight surface. "
              "(2) physically_sound — backbone bonds within range and not overstretched: right OUTLINE but "
              "bond p99 >~1.3 nm (past the ~0.9 nm FENE limit) is NOT sound. Default to REJECT when uncertain. "
              "If rejecting, diagnose WHY and pick suggested_action: switch_modality (try a different "
              "construction — good when the current one is physically unsound), reparam (adjust size only), or "
              "infeasible (no available construction can satisfy an explicit criterion, e.g. a pore). "
              "suggested_action=accept ONLY when BOTH intent_match and physically_sound hold.")


def verify(prompt, intent, spec, ev, model="fable", resume=None, timeout=240):
    p = ("USER REQUEST: %r\n\nEXTRACTED INTENT: %s\n\nACCEPTANCE CRITERIA: %s\n\nBUILT CANDIDATE EVIDENCE "
         "(modality=%s):\n%s\n\nAvailable alternative constructions for this shape: %s\nReturn the JSON verdict."
         % (prompt, json.dumps({k: intent.get(k) for k in ("kind", "shape", "diameter_nm", "features")}),
            intent.get("acceptance_criteria"), spec.get("_modality", ev.get("modality")),
            _evidence_text(spec, ev), CANDIDATES.get(spec["family"], [])))
    r = _agent.run_agent(p, model=model, schema=VERDICT_SCHEMA, allowed_tools=["Read"],
                         append_system=VERIFY_SYS, resume=resume, timeout=timeout)
    return (r.structured or {}), r


# ---------------------------------------------------------------- the loop
def generate_verified(prompt, out_dir=None, budget_usd=1.5, max_attempts=5,
                      models=("fable", "fable", "sonnet", "opus"), verify=True, log=print):
    """Full agentic repair loop. Deterministic geometry, metered LLM verification+control, verify by
    default. Returns a result dict with the accepted design + the REAL billed cost, or an honest
    'unverified' with the best attempt. Pass verify=False for the pure deterministic $0 path."""
    out_dir = out_dir or os.path.join(os.getcwd(), "verified_out")
    os.makedirs(out_dir, exist_ok=True)
    cost = _new_cost()
    t0 = time.time()

    # ---- 1. intent (LLM, or keyword fallback if verify off) ----
    if verify:
        intent, ir = extract_intent(prompt, model=models[0])
        _accrue(cost, ir); log("[intent] %s" % json.dumps({k: intent.get(k) for k in
                  ("kind", "shape", "diameter_nm", "features", "acceptance_criteria")})[:300])
    else:
        from . import router
        intent = router.resolve_intent(prompt); intent.setdefault("acceptance_criteria", [])
    if not intent.get("kind"):
        return {"ok": False, "reason": "could not extract intent", "cost": cost}
    spec = _spec_from_intent(intent)
    fam = spec["family"]
    candidates = list(CANDIDATES.get(fam, ["rings"]))

    target_nm = intent.get("diameter_nm") or intent.get("length_nm")
    attempts = []
    ci = 0                 # candidate-modality index
    mi = 0                 # model index (escalation)
    vsession = None        # keep the verifier session warm (cache) across attempts
    best = None
    cur_modality = None
    params = {}
    reparam_count = 0
    for a in range(1, max_attempts + 1):
        if verify and cost["cost_usd"] >= budget_usd:
            log("[budget] $%.2f reached" % cost["cost_usd"]); break
        modality = candidates[min(ci, len(candidates) - 1)]
        if modality != cur_modality:                    # new construction -> fresh size-seeded params
            cur_modality = modality; params = _default_params(modality, target_nm); reparam_count = 0
        spec["_modality"] = modality
        adir = os.path.join(out_dir, "attempt_%02d_%s" % (a, modality))
        build = _build(spec, modality, params, adir)
        ev = measure(build, spec, adir)
        rec = {"attempt": a, "modality": modality, "built": ev["built"],
               "fidelity": ev.get("fidelity"), "integrity_passed": ev.get("integrity_passed"),
               "bond_p99": (ev.get("bond") or {}).get("p99_nm"), "floors_ok": ev.get("floors_ok")}
        if best is None or (ev.get("integrity_passed") and not best.get("integrity_passed")):
            best = {**rec, "dir": adir}

        if not verify:                                  # deterministic $0 path — accept first floor-ok build
            if ev.get("floors_ok"):
                return _accept(out_dir, adir, spec, ev, None, cost, attempts + [rec], t0, verified=False)
            attempts.append(rec); ci += 1
            if ci >= len(candidates):
                break
            continue

        vmodel = models[min(mi, len(models) - 1)]
        verdict, vr = verify_fn(prompt, intent, spec, ev, model=vmodel, resume=vsession)
        _accrue(cost, vr); vsession = vr.session_id or vsession
        rec["verdict"] = {k: verdict.get(k) for k in ("intent_match", "physically_sound",
                          "suggested_action", "confidence")}
        rec["diagnosis"] = (verdict.get("diagnosis") or "")[:200]
        attempts.append(rec)
        accept = bool(ev.get("floors_ok") and verdict.get("intent_match") and verdict.get("physically_sound"))
        log("[%d] %-7s fid=%s bondp99=%s integ=%s -> LLM(%s): match=%s sound=%s act=%s $%.2f"
            % (a, modality, (ev.get("fidelity") or {}).get("score"), rec["bond_p99"],
               ev.get("integrity_passed"), vmodel.split("-")[1] if "-" in vmodel else vmodel,
               verdict.get("intent_match"), verdict.get("physically_sound"),
               verdict.get("suggested_action"), cost["cost_usd"]))
        # remember the best PHYSICALLY-SOUND candidate the judge saw (for an honest best-effort return)
        if ev.get("floors_ok") and verdict.get("physically_sound") and \
                (best is None or not best.get("physically_sound")):
            best = {**rec, "dir": adir, "physically_sound": True, "unmet": verdict.get("unmet")}
        if accept:
            return _accept(out_dir, adir, spec, ev, verdict, cost, attempts, t0, verified=True)
        # ---- controller: diagnose -> next strategy ----
        act = verdict.get("suggested_action")
        if act == "infeasible":
            log("[controller] verifier: INFEASIBLE with available constructions — %s"
                % (verdict.get("diagnosis") or "")[:120]); break
        # SIZE REPARAM: the candidate is (usually) physically sound but the wrong size -> scale the size
        # knob toward the target diameter and RETRY the SAME construction (bounded), not switch.
        if act == "reparam" and target_nm and ev.get("dims_nm") and reparam_count < 2:
            measured = sum(ev["dims_nm"]) / len(ev["dims_nm"])
            newp = _rescale_params(modality, params, measured, target_nm)
            if newp != params:
                params = newp; reparam_count += 1
                log("[reparam] %s measured %.0fnm, target %.0fnm -> %s" % (modality, measured, target_nm, params))
                continue
        if ci + 1 < len(candidates):                    # more constructions to try -> switch
            ci += 1
        elif (verdict.get("confidence") or 1.0) < 0.6 and mi + 1 < len(models):
            mi += 1                                      # ambiguous verdict -> re-judge last candidate, stronger model
        else:
            log("[controller] all constructions tried, none verified -> concluding"); break

    reason = "no available construction satisfies intent AND physical soundness"
    if best and best.get("physically_sound"):
        reason = "closest sound design is %s but intent unmet: %s" % (best.get("modality"), best.get("unmet"))
    return {"ok": False, "verified": False, "reason": reason,
            "best": best, "attempts": attempts, "cost": cost,
            "wall_s": round(time.time() - t0, 1)}


def _accept(out_dir, adir, spec, ev, verdict, cost, attempts, t0, verified):
    import shutil
    for ext in ("oxdna", "top"):
        src = os.path.join(adir, "design.%s" % ext)
        if os.path.exists(src):
            shutil.copy(src, os.path.join(out_dir, "design.%s" % ext))
    return {"ok": True, "verified": verified, "modality": ev.get("modality"),
            "design_dir": out_dir, "scaffold_nt": ev.get("scaffold_nt"), "n_nt": ev.get("n_nt"),
            "fidelity": ev.get("fidelity"), "integrity_passed": ev.get("integrity_passed"),
            "dims_nm": ev.get("dims_nm"),
            "verdict": verdict, "attempts": attempts, "cost": cost,
            "wall_s": round(time.time() - t0, 1)}


verify_fn = verify   # alias so the loop body reads clearly (verify() is also the public fn name)
