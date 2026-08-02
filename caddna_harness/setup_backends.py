"""On-demand backend mirroring — the fallback that makes the REAL external-tool backends usable from a
standalone cadnagentic install, until their native full-fidelity ports land.

`cadnagentic setup-backends` clones the pinned tool repos (DNAxiS, pyDAEDALUS, PERDIX, TALOS, tacoxDNA,
cadnano2, oxDNA, autobreak) into the user's data dir and records that path as the harness REPO — then
the subprocess backends (methods.py) report available() = True and the router can drive the real tools.
`--link <dir>` instead records an EXISTING harness checkout (that already has .repos), which is instant.

OPT-IN + on the user's own machine: nothing GPL ships in the wheel; this pulls the repos only when the
user asks. paths.py reads the recorded path, so it takes effect on the next run.
"""
import os
import subprocess

# name -> (git url, pinned commit, on-disk dir under .repos)  — mirrors setup.sh
REPOS = {
    "cadnano2":  ("https://github.com/douglaslab/cadnano2.git",           "239ecc851407b64b44a8a4bdecdd5eb4848868f5", "cadnano2"),
    "oxDNA":     ("https://github.com/lorenzo-rovigatti/oxDNA.git",        "78818e7bc6853c42a9973a65772df3a9de2063c9", "oxDNA"),
    "tacoxDNA":  ("https://github.com/lorenzo-rovigatti/tacoxDNA.git",     "0723526c94fa77dd7f6d4d2a119a7b84cf18ca91", "tacoxDNA"),
    "autobreak": ("https://github.com/douglaslab/pyOrigamiBreak.git",      "1924cc0da97d318c97f1818922031f1e66d3d2c4", "autobreak"),
    "pyDAEDALUS":("https://github.com/lcbb/pyDAEDALUS.git",                "139f47bb27144a5121d8218a8fa4a61e9ae05832", "pyDAEDALUS"),
    "PERDIX":    ("https://github.com/lcbb/PERDIX.git",                    "8c667cbc0b6ba3fc48b0384ef07de37eaafaca32", "PERDIX"),
    "dnaxis":    ("https://github.com/dfu99/dnaxis.git",                   "bb4503e74a45f4101345ea0aedf7d32dc751d68d", "dnaxis"),
    "TALOS":     ("https://github.com/lcbb/TALOS.git",                     "816af443d1523263ce2e62a04535d55f55b538b0", "TALOS"),
}
HARNESS_URL = os.environ.get("CADDNA_HARNESS_URL", "https://github.com/dfu99/caDNAgentic.git")


def data_dir():
    return os.environ.get("CADDNA_HOME") or os.path.join(os.path.expanduser("~"), ".cadnagentic")


def config_path():
    return os.path.join(data_dir(), "repo_path")


def mirrored_repo():
    """The harness REPO recorded by a previous setup-backends/link, if it still exists."""
    try:
        cfg = config_path()
        if os.path.exists(cfg):
            r = open(cfg).read().strip()
            return r if r and os.path.isdir(r) else None
    except Exception:
        pass
    return None


def _record(repo_root):
    os.makedirs(data_dir(), exist_ok=True)
    with open(config_path(), "w") as f:
        f.write(repo_root)


def _looks_like_harness(d):
    return d and os.path.isdir(os.path.join(d, "experiments", "chimera_v0"))


def link(existing_dir, log=print):
    """Point cadnagentic at an EXISTING harness checkout (that already has experiments/ + .repos). Instant.
    For developers who already cloned caDNAgentic — the real backends light up immediately."""
    d = os.path.abspath(os.path.expanduser(existing_dir))
    if not _looks_like_harness(d):
        log("  [!!] %s is not a caDNAgentic harness checkout (no experiments/chimera_v0/)" % d)
        return {"ok": False, "repo": d}
    _record(d)
    log("Linked cadnagentic -> %s" % d)
    log("Recorded as REPO; restart cadnagentic. Run `cadnagentic backends` to see which lit up.")
    return {"ok": True, "repo": d}


def _clone(url, commit, dest, log):
    if os.path.isdir(os.path.join(dest, ".git")):
        log("  [skip] %s (already present)" % os.path.basename(dest)); return True
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    ok = subprocess.run(["git", "clone", "--quiet", url, dest]).returncode == 0
    if ok and commit:
        subprocess.run(["git", "-C", dest, "checkout", "--quiet", commit])
    log("  [%s] %s" % ("ok" if ok else "FAIL", os.path.basename(dest)))
    return ok


def install(target=None, harness_url=HARNESS_URL, log=print):
    """Clone the harness repo (for the experiments/ + scripts/ glue) + the pinned tool repos into
    `target`, then record it as REPO. Requires git (+ network). Returns a report dict."""
    target = os.path.abspath(os.path.expanduser(target or os.path.join(data_dir(), "repo")))
    os.makedirs(target, exist_ok=True)
    log("Mirroring backend repos into %s ..." % target)
    log("[1/2] harness glue (experiments/ scripts/ templates/):")
    harness = os.path.join(target, "harness")
    _clone(harness_url, None, harness, log)
    repo_root = harness if _looks_like_harness(harness) else target
    if not _looks_like_harness(repo_root):
        log("  [!!] could not obtain the harness glue (private repo? set CADDNA_HARNESS_URL or use "
            "--link <your caDNAgentic checkout>). The external tools below still clone into .repos.")
    reposdir = os.path.join(repo_root, ".repos")
    log("[2/2] pinned tool repos into %s:" % reposdir)
    results = {name: _clone(url, commit, os.path.join(reposdir, dname), log)
               for name, (url, commit, dname) in REPOS.items()}
    _record(repo_root)
    log("")
    log("Recorded REPO -> %s" % repo_root)
    log("oxDNA is cloned but NOT built (GPL, ~5-12 min). To build it: run this repo's setup.sh, or")
    log("  cmake+make in %s/.repos/oxDNA/build (see setup.sh)." % repo_root)
    log("Restart cadnagentic; `cadnagentic backends` shows which backends are now ON.")
    return {"ok": _looks_like_harness(repo_root), "repo": repo_root, "cloned": results}


def status_hint():
    """A one-line hint printed when external backends are OFF and no mirror is recorded — tells the user
    how to enable the real tools. Returns None if a mirror is already active."""
    if mirrored_repo():
        return None
    return ("Some design backends (DNAxiS/pyDAEDALUS/PERDIX/TALOS/cadnano-lattice) need their upstream "
            "repos. Enable them with:  cadnagentic setup-backends   (or --link <a caDNAgentic checkout>).")
