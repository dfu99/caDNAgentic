"""`cadnagentic --version` — package version + git sha + build date, so you always know WHICH build
you're running (the frozen-binary trap: a stale snapshot looks identical to a fresh one).

A frozen release bundles _buildinfo.py (written by packaging/build_standalone.sh at freeze time) with
the exact sha/date. An editable/dev checkout has no _buildinfo, so it reads the live git sha instead
and labels itself "editable" — so you can never confuse a shipped build with your working tree.
"""
import os


def _git_sha():
    try:
        import subprocess
        here = os.path.dirname(os.path.abspath(__file__))
        r = subprocess.run(["git", "-C", here, "rev-parse", "--short", "HEAD"],
                           capture_output=True, text=True, timeout=5)
        return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None
    except Exception:
        return None


def version_string():
    from . import __version__
    try:
        from . import _buildinfo as b   # present ONLY in a frozen release build
        sha = (getattr(b, "GIT_SHA", "") or "")[:9]
        return "cadnagentic %s  (release · %s · %s)" % (
            getattr(b, "VERSION", __version__), sha or "?", getattr(b, "BUILD_DATE", "?"))
    except Exception:
        sha = _git_sha()
        return "cadnagentic %s  (editable%s)" % (__version__, (" · " + sha) if sha else "")
