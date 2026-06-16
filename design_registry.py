#!/usr/bin/env python3
"""design_registry.py — DETERMINISTIC design knowledge-graph / lookup table.

PI 2026-06-16: "Are you saving a knowledge-graph lookup table of designs? Don't just strew them
all out in memory ... you need deterministic memory caching strategies."

This is that cache. It NEVER trusts agent memory or context. Every record is REBUILT by scanning
the on-disk artifacts (the ground truth) — the iteration dirs, their oxDNA topologies, and their
MD verdicts. Re-runnable + idempotent: lose all context and you reconstruct the full catalog by
running `python design_registry.py build`. Designs cannot be lost to context degradation because
the index is derived from the files, not remembered.

Outputs (all under designs/):
  registry.jsonl   one JSON record per design, sorted by name — greppable, diffable, git-friendly
  registry.sqlite  the same records in a queryable table `designs` (+ `components` edges)
  CATALOG.md       human-readable rollup (counts by family/verdict + every STABLE design)

The graph: nodes = designs; each design links to its component shapes (e.g. chimera_R15_octa ->
{hemi_R15, octa}) and carries a `family` (technique) so designs cluster by how they were made.

Usage:
  python design_registry.py build                     # (re)scan -> jsonl + sqlite + CATALOG.md
  python design_registry.py stats                      # quick rollup
  python design_registry.py query --family composite   # filter
  python design_registry.py query --stable --min-nt 5000 --max-nt 60000
  python design_registry.py query --grep torus --json
"""
import argparse
import json
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent
ITER = REPO / "experiments/chimera_v0/iterations"
ARCHIVE = REPO / "experiments/chimera_v0/explore_archive.json"
FIGURES = REPO / "figures"
OUT = REPO / "designs"
JSONL = OUT / "registry.jsonl"
SQLITE = OUT / "registry.sqlite"
CATALOG = OUT / "CATALOG.md"

# family <- name prefix (technique provenance). Order matters: first match wins.
FAMILY_RULES = [
    ("letter", r"^letter_", "block-letter / text (voxel slab -> pyDAEDALUS wireframe)"),
    ("composite", r"^composite_", "multi-technique (facet+twist+curve on one manifold)"),
    ("chimera", r"^chimera_", "splice (DNAxiS-curved cap + faceted/polyhedral body)"),
    ("chimera", r"^cron_.*chimera", "splice (autonomous cron pair)"),
    ("sor", r"^sor_", "DNAxiS surface-of-revolution (curved)"),
    ("dnaxis", r"^(cron_)?dnaxis_", "DNAxiS curved shell"),
    ("mesh", r"^mesh_", "pyDAEDALUS wireframe (faceted)"),
]


def classify(name):
    for fam, pat, desc in FAMILY_RULES:
        if re.search(pat, name):
            return fam, desc
    return "other", "uncategorized"


def parse_components(name):
    """Heuristic graph edges: pull the shape tokens a design is built from.
    chimera_R15_octa_v4 -> ['hemi_R15', 'octa']; cron_..._A__...B -> [A, B]."""
    comps = []
    m = re.findall(r"R(\d+)", name)
    for r in m:
        comps.append(f"hemi_R{r}")
    # polyhedral / shape tokens
    for tok in ("octa", "cube", "tetra", "icosa", "dodeca", "dome", "sphere", "ellipsoid",
                "capsule", "cone", "paraboloid", "torus", "prism", "totem", "twisted", "helix",
                "J34", "J39", "J43", "snub", "icosidodeca"):
        if re.search(rf"(?<![A-Za-z]){re.escape(tok)}", name, re.I):
            comps.append(tok.lower())
    # cron pair split A__B
    if "__" in name:
        for part in name.split("__"):
            comps.append(part)
    # de-dup, keep order
    seen, out = set(), []
    for c in comps:
        if c not in seen:
            seen.add(c); out.append(c)
    return out


def verdict_from(frac):
    """Project convention: 0% staple shed = STABLE; the screen treated up to ~14% as MARGINAL."""
    if frac is None:
        return None
    if frac <= 1e-9:
        return "STABLE"
    if frac < 0.15:
        return "MARGINAL"
    return "UNSTABLE"


def top_n_nt(top_path):
    try:
        with open(top_path) as f:
            return int(f.readline().split()[0])
    except Exception:
        return None


def load_archive():
    """label -> behavioral descriptors (Rg0, fitness, MAP-Elites cell, generation)."""
    if not ARCHIVE.exists():
        return {}
    try:
        a = json.load(open(ARCHIVE))
    except Exception:
        return {}
    out = {}
    for cell, rec in (a.items() if isinstance(a, dict) else []):
        if not isinstance(rec, dict):
            continue
        lab = rec.get("label")
        if lab:
            out[lab] = {"cell": rec.get("cell", cell), "fitness": rec.get("fitness"),
                        "rg0": rec.get("rg0"), "gen": rec.get("gen")}
    return out


def scan():
    archive = load_archive()
    records = []
    if not ITER.exists():
        return records
    for d in sorted(ITER.iterdir()):
        if not d.is_dir():
            continue
        name = d.name
        fam, fam_desc = classify(name)
        rec = {"name": name, "family": fam, "family_desc": fam_desc,
               "components": parse_components(name)}
        # --- MD verdict (gold) ---
        dz = d / "md_pi" / "disassoc.json"
        n_nt = scaffold_len = n_staples = shed = verdict = None
        if dz.exists():
            try:
                j = json.load(open(dz))
                n_nt = j.get("n_nt")
                scaffold_len = j.get("scaffold_len")
                n_staples = j.get("n_staples")
                shed = j.get("final", {}).get("frac")
                verdict = j.get("verdict") or verdict_from(shed)
            except Exception:
                pass
        # --- fall back to topology header for size when no MD yet ---
        if n_nt is None:
            top = d / "chimera.top"
            if top.exists():
                n_nt = top_n_nt(top)
        rec.update({"n_nt": n_nt, "scaffold_len": scaffold_len, "n_staples": n_staples,
                    "shed_frac": shed, "verdict": verdict,
                    "md_validated": dz.exists(),
                    "has_oxdna": (d / "chimera.oxdna").exists(),
                    "has_video": (FIGURES / f"{name}.mp4").exists() or (FIGURES / f"{name}.gif").exists()})
        # --- archive descriptors (graph: behavioral coords) ---
        if name in archive:
            rec["archive"] = archive[name]
        try:
            rec["mtime_iso"] = datetime.fromtimestamp(d.stat().st_mtime, timezone.utc).strftime("%Y-%m-%d")
        except Exception:
            rec["mtime_iso"] = None
        records.append(rec)
    return records


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    recs = scan()
    # JSONL (sorted by name -> stable diff)
    with open(JSONL, "w") as f:
        for r in recs:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    # SQLite
    if SQLITE.exists():
        SQLITE.unlink()
    con = sqlite3.connect(SQLITE)
    con.execute("""CREATE TABLE designs(
        name TEXT PRIMARY KEY, family TEXT, family_desc TEXT, n_nt INTEGER,
        scaffold_len INTEGER, n_staples INTEGER, shed_frac REAL, verdict TEXT,
        md_validated INTEGER, has_oxdna INTEGER, has_video INTEGER, mtime_iso TEXT)""")
    con.execute("CREATE TABLE components(design TEXT, component TEXT)")
    con.execute("CREATE INDEX idx_family ON designs(family)")
    con.execute("CREATE INDEX idx_verdict ON designs(verdict)")
    for r in recs:
        con.execute("INSERT OR REPLACE INTO designs VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (r["name"], r["family"], r["family_desc"], r.get("n_nt"), r.get("scaffold_len"),
                     r.get("n_staples"), r.get("shed_frac"), r.get("verdict"),
                     int(r["md_validated"]), int(r["has_oxdna"]), int(r["has_video"]), r.get("mtime_iso")))
        for c in r["components"]:
            con.execute("INSERT INTO components VALUES (?,?)", (r["name"], c))
    con.commit()
    con.close()
    write_catalog(recs)
    return recs


def _rollup(recs):
    fam, verd = {}, {}
    for r in recs:
        fam[r["family"]] = fam.get(r["family"], 0) + 1
        v = r.get("verdict") or "(no MD yet)"
        verd[v] = verd.get(v, 0) + 1
    return fam, verd


def write_catalog(recs):
    fam, verd = _rollup(recs)
    built = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%MZ")
    stable = sorted([r for r in recs if r.get("verdict") == "STABLE"],
                    key=lambda r: (r["family"], r.get("n_nt") or 0))
    lines = []
    lines.append("# Design Catalog (auto-generated — do not hand-edit)\n")
    lines.append(f"Rebuilt from on-disk artifacts by `design_registry.py build` on {built}.")
    lines.append("This file is a CACHE; the source of truth is the iteration dirs. "
                 "Query with `python design_registry.py query ...` (see `--help`).\n")
    lines.append(f"*Total designs indexed: {len(recs)}*  "
                 f"({sum(1 for r in recs if r['md_validated'])} MD-validated)\n")
    lines.append("## By family (technique)\n")
    lines.append("| Family | Count | Technique |")
    lines.append("|--------|------:|-----------|")
    descs = {}
    for r in recs:                       # keep first-seen (canonical) desc per family
        descs.setdefault(r["family"], r["family_desc"])
    for k in sorted(fam, key=lambda x: -fam[x]):
        lines.append(f"| `{k}` | {fam[k]} | {descs.get(k,'')} |")
    lines.append("\n## By MD verdict\n")
    lines.append("| Verdict | Count |")
    lines.append("|---------|------:|")
    for k in sorted(verd, key=lambda x: -verd[x]):
        lines.append(f"| {k} | {verd[k]} |")
    lines.append(f"\n## STABLE designs (0% staple shed) — {len(stable)}\n")
    lines.append("| Design | Family | nt | scaffold | staples | video |")
    lines.append("|--------|--------|---:|---------:|--------:|:-----:|")
    for r in stable:
        lines.append(f"| `{r['name']}` | {r['family']} | {r.get('n_nt') or '?'} | "
                     f"{r.get('scaffold_len') or '?'} | {r.get('n_staples') or '?'} | "
                     f"{'✅' if r['has_video'] else ''} |")
    CATALOG.write_text("\n".join(lines) + "\n")


def load_jsonl():
    if not JSONL.exists():
        print("registry.jsonl missing — run `design_registry.py build` first", file=sys.stderr)
        sys.exit(1)
    return [json.loads(l) for l in open(JSONL) if l.strip()]


def cmd_stats(_):
    recs = load_jsonl()
    fam, verd = _rollup(recs)
    print(f"{len(recs)} designs indexed ({sum(1 for r in recs if r['md_validated'])} MD-validated)\n")
    print("by family:")
    for k in sorted(fam, key=lambda x: -fam[x]):
        print(f"  {k:12s} {fam[k]:4d}")
    print("by verdict:")
    for k in sorted(verd, key=lambda x: -verd[x]):
        print(f"  {str(k):12s} {verd[k]:4d}")


def cmd_query(a):
    recs = load_jsonl()
    def keep(r):
        if a.family and r["family"] != a.family:
            return False
        if a.stable and r.get("verdict") != "STABLE":
            return False
        if a.verdict and r.get("verdict") != a.verdict:
            return False
        if a.min_nt and (r.get("n_nt") or 0) < a.min_nt:
            return False
        if a.max_nt and (r.get("n_nt") or 1e18) > a.max_nt:
            return False
        if a.grep and a.grep.lower() not in r["name"].lower():
            return False
        return True
    hits = [r for r in recs if keep(r)]
    hits.sort(key=lambda r: (r["family"], r.get("n_nt") or 0))
    if a.json:
        print(json.dumps(hits, indent=2))
        return
    print(f"{len(hits)} match\n")
    for r in hits:
        v = r.get("verdict") or "-"
        print(f"  {r['name']:48s} {r['family']:10s} {str(r.get('n_nt') or '?'):>7} nt  {v}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build", help="rescan artifacts -> jsonl + sqlite + CATALOG.md")
    sub.add_parser("stats", help="quick rollup").set_defaults(func=cmd_stats)
    q = sub.add_parser("query", help="filter the registry")
    q.add_argument("--family")
    q.add_argument("--verdict")
    q.add_argument("--stable", action="store_true")
    q.add_argument("--min-nt", type=int, dest="min_nt")
    q.add_argument("--max-nt", type=int, dest="max_nt")
    q.add_argument("--grep")
    q.add_argument("--json", action="store_true")
    q.set_defaults(func=cmd_query)
    a = p.parse_args()
    if a.cmd == "build":
        recs = build()
        fam, verd = _rollup(recs)
        print(f"built registry: {len(recs)} designs -> {JSONL.name}, {SQLITE.name}, {CATALOG.name}")
        print("families:", dict(sorted(fam.items(), key=lambda x: -x[1])))
        print("verdicts:", dict(sorted(verd.items(), key=lambda x: -x[1])))
    else:
        a.func(a)


if __name__ == "__main__":
    main()
