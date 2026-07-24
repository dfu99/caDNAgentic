#!/usr/bin/env python3
"""Freeze the transcript-derived per-(shape, model) workflow results into a COMMITTED file.

The `ab_fidelity` / `3way` / `4way` reports (and ab_divergence / ab_fidelity_summary) need the
Workflow-regime token cost for each design. That data lives only in Claude Code session transcripts
under ~/.claude/projects/<encoded-repo-path>/... on the machine that ran them — so on any other
device (a Mac, the pod, a fresh clone) those reports could not be regenerated at all.

Running this on the dev host writes benchmark/workflow_results.json, which
design_infographic.workflow_results_merged() prefers over the transcripts. After that the reports
reproduce anywhere from committed data.

Usage:  python scripts/export_workflow_results.py        (re-run when new workflow runs land)
"""
import os, sys, json, datetime

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import design_infographic as di  # noqa: E402

OUT = os.path.join(ROOT, "benchmark", "workflow_results.json")


def main():
    merged = di._scan_workflow_transcripts()   # always the raw transcript scan, never the cache
    if not merged:
        print("No workflow transcripts found on this host — nothing to export.\n"
              "(That is expected anywhere except the machine that ran the Workflow A/B.)")
        return 1
    flat = {"%s|%s" % (sid, model): v for (sid, model), v in sorted(merged.items())}
    doc = {
        "_doc": "Per-(shape,model) results harvested from the Workflow-regime A/B run's Claude Code "
                "transcripts. Committed so reports regenerate on any machine. Regenerate with "
                "scripts/export_workflow_results.py on the host that holds the transcripts.",
        "exported": datetime.date.today().isoformat(),
        "n": len(flat),
        "results": flat,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(doc, open(OUT, "w"), indent=1, sort_keys=True)
    print("wrote %s  (%d entries, %d KB)" % (OUT, len(flat), os.path.getsize(OUT) // 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main())
