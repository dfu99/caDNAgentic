#!/usr/bin/env python3
"""report_single — the nominal design-infographic report for ONE design dir.

Same fixed 7-column format as scripts/design_infographic.py (Trial·notes | Prompt | Token cost |
bp scaffold | Schematic | Design | Relaxed), driven by that module's build_report() so a single
freshly-generated shape gets the canonical report — filling what exists and honestly marking what
is still missing (e.g. "MD not run" when there is no relaxed.conf yet).

Usage:
  python scripts/report_single.py <design_dir> --prompt "Make a 30 nm sphere" --shape sphere \
      [--token "0 tok · $0.00 (local, no-LLM)"] [--trial "single design · sphere"] [--notes "..."]
Writes figures/report_single_<date>.{html,pdf} and prints their paths.
"""
import os, sys, argparse, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design_infographic as di


def build(design_dir, prompt, shape="sphere", token=None, trial=None, notes=None, color="#7fb3ff"):
    d = os.path.abspath(design_dir)
    # oxDNA files: prefer design.*, fall back to the emitter's chimera.*
    top = di._pick(os.path.join(d, "design.top"), os.path.join(d, "chimera.top"))
    conf = di._pick(os.path.join(d, "design.oxdna"), os.path.join(d, "chimera.oxdna"),
                    os.path.join(d, "design.conf"), os.path.join(d, "chimera.conf"))
    scaf, nnt = di.scaffold_len_from_top(top) if top else (None, None)
    stem = os.path.basename(d.rstrip("/")) or "design"
    sch = di.render_ideal(shape, os.path.join(di.CACHE, "single_%s_ideal.png" % stem), color=color)
    design = di.render_structure(top, conf, os.path.join(di.CACHE, "single_%s_design.png" % stem)) if (top and conf) else None
    # relaxed only if MD has been run
    rt = di._pick(os.path.join(d, "relaxed.top"), top)
    rc = di._pick(os.path.join(d, "relaxed.conf"), os.path.join(d, "relax_last.conf"))
    relaxed = di.render_structure(rt, rc, os.path.join(di.CACHE, "single_%s_relax.png" % stem)) if (rt and rc) else None

    row = {
        "group": "%s  &mdash;  %s" % (stem, prompt),
        "trial": trial or ("single design &middot; %s" % shape),
        "notes": notes or ("as-designed" + ("" if relaxed else " &middot; MD not run yet")),
        "prompt": prompt,
        "token_cost": token or "n/a",
        "scaffold_nt": scaf, "n_nt": nnt,
        "schematic": sch, "design": design, "relaxed": relaxed,
    }
    cav = di.COLS_DOC + ["<b>This report</b>: one freshly-generated design. Columns with no data yet are marked "
                         "honestly (\"no design\" / \"MD not run\") rather than left blank."]
    today = datetime.date.today().isoformat()
    title = "Design report &mdash; %s" % stem
    subtitle = "One design, the nominal caDNAgentic format: prompt &rarr; schematic &rarr; as-designed &rarr; relaxed, with scaffold bp. %s." % today
    pdf = di.build_report([row], title, subtitle, cav, "report_single_%s" % today)
    html = os.path.join(di.FIG, "report_single_%s.html" % today)
    return {"ok": bool(pdf), "pdf": pdf, "html": html if os.path.exists(html) else None,
            "scaffold_nt": scaf, "n_nt": nnt, "design_rendered": bool(design), "relaxed_rendered": bool(relaxed)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("design_dir")
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--shape", default="sphere")
    ap.add_argument("--token", default=None)
    ap.add_argument("--trial", default=None)
    ap.add_argument("--notes", default=None)
    a = ap.parse_args()
    import json
    print(json.dumps(build(a.design_dir, a.prompt, shape=a.shape, token=a.token, trial=a.trial, notes=a.notes),
                     indent=2, default=str))
