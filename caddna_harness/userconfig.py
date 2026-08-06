"""Tiny persistent user config at ~/.cadnagentic/config.json — sticky preferences that survive across
sessions (the chosen planning model, so a `/model opus` isn't forgotten when you reopen the chat).

Deliberately minimal + best-effort: a broken/absent/unwritable config never raises, it just falls back
to defaults, so a read-only home or a corrupt file can't break startup. Honors $CADDNA_HOME (same home
the synth registry + backend mirror use)."""
import json
import os


def _home():
    return os.environ.get("CADDNA_HOME") or os.path.join(os.path.expanduser("~"), ".cadnagentic")


def _path():
    return os.path.join(_home(), "config.json")


def load():
    try:
        with open(_path()) as f:
            d = json.load(f)
            return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def get(key, default=None):
    return load().get(key, default)


def set(key, value):
    """Merge {key: value} into the config atomically (tmp + replace). Best-effort — returns value even
    if the write fails, so a read-only home never blocks the caller."""
    cfg = load()
    cfg[key] = value
    try:
        os.makedirs(_home(), exist_ok=True)
        tmp = _path() + ".tmp"
        with open(tmp, "w") as f:
            json.dump(cfg, f, indent=2)
        os.replace(tmp, _path())
    except Exception:
        pass
    return value
