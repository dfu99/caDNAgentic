#!/usr/bin/env python3
"""Reconcile the all-structures manifest verdicts against on-disk ground truth.
Under concurrent MD the daemon can record NOT_RUN for a design whose disassoc.json
lands a moment later (sh timeout race). The design dir is always the source of
truth; this re-reads each auto_* design's disassoc.json and corrects the manifest
verdict/frac in place. Idempotent. Cron hourly:
  0 * * * * /usr/bin/python3 .../reconcile_manifest.py >> .../logs/reconcile.log 2>&1
"""
import json, os, time
EXP = os.path.dirname(os.path.abspath(__file__))
ITER = os.path.join(EXP, "iterations")
MAN = os.path.abspath(os.path.join(EXP, "..", "..", "designs", "all_structures_manifest.jsonl"))

def disassoc_verdict(name):
    dj = os.path.join(ITER, name, "md_pi", "disassoc.json")
    if not os.path.exists(dj):
        return None, None
    try:
        D = json.load(open(dj))
        return D.get("verdict"), D.get("final", {}).get("frac")
    except Exception:
        return None, None

def main():
    if not os.path.exists(MAN):
        return
    lines = open(MAN).read().splitlines()
    out = []; fixed = 0
    for ln in lines:
        try:
            r = json.loads(ln)
        except Exception:
            out.append(ln); continue
        name = r.get("name", "")
        if name.startswith("auto_") and r.get("verdict") in (None, "NOT_RUN", "?"):
            v, f = disassoc_verdict(name)
            if v and v != r.get("verdict"):
                r["verdict"] = v; r["frac"] = f; r["reconciled"] = True; fixed += 1
        out.append(json.dumps(r))
    if fixed:
        tmp = MAN + ".tmp"
        with open(tmp, "w") as fh:
            fh.write("\n".join(out) + "\n")
        os.replace(tmp, MAN)
    print("[%s] reconciled %d stale verdicts" % (time.strftime("%Y-%m-%d %H:%M:%S"), fixed))

if __name__ == "__main__":
    main()
