"""`cadnagentic session` — a deterministic REPL over the multi-design workspace (no LLM).

This is the interactive surface for Session: hold several designs at once, switch between them, edit the
active one, and `graft` pieces from one into another — the free-form, re-enterable workflow (import -> edit
-> export -> edit again -> import another -> move pieces across) that a fixed pipeline can't express.

Every command maps to a Session method; dispatch() returns a text line and is import-testable without a
tty. Errors are reported and the loop continues.
"""
import os
import shlex

from .session import Session

HELP = """commands (a workspace of named designs; one is ACTIVE):
  import <path> [as <name>]      load cadnano .json / scadnano .sc (editable) or oxDNA dir (3D-only)
  new <prompt...>                generate a native design from a prompt; becomes active
  ls                             list workspace designs (* = active)
  use <name> | switch <name>     make <name> the active design
  rename <old> <new>             rename a workspace slot
  close <name>                   drop a design from the workspace
  graft <src> [helices=1,2,3] [bridge]
                                 copy <src>'s helices into the ACTIVE design (move pieces between designs);
                                 helices= selects a subset (default all); `bridge` merges the scaffolds
  resize-cavity <nm>             widen/narrow the active design's cavity to <nm>
  move-cavity <col>              move the cavity centre to column <col>
  add-staples [target=42] [minleg=3]   (re)generate + break staples
  resize-helix <len>             set every helix length
  crossover <a> <b> <idx>        add a full (double) crossover between helices a,b at idx
  analyze                        3D structural report on the active design
  verify                         cadnano structural check (8 failure modes)
  export <cadnano|scadnano|oxdna|pdb> <path>    write the active design out
  undo | redo                    step the workspace history
  state                          full workspace state as JSON
  help                           this text
  quit | exit                    leave"""


def _fmt(v):
    import json
    return json.dumps(v, default=str, indent=2)


class Repl:
    def __init__(self, sess=None):
        self.sess = sess or Session()

    def _active_or_err(self):
        if self.sess.current is None:
            raise RuntimeError("no active design — `import <path>` or `new <prompt>` first")

    def dispatch(self, line):
        """Run one command line; return (output_text, should_quit)."""
        line = (line or "").strip()
        if not line:
            return "", False
        try:
            toks = shlex.split(line)
        except ValueError:
            toks = line.split()
        cmd, rest = toks[0].lower(), toks[1:]

        if cmd in ("quit", "exit", "q"):
            return "bye", True
        if cmd in ("help", "?", "h"):
            return HELP, False
        if cmd in ("ls", "designs"):
            rows = self.sess.list_designs()
            if not rows:
                return "(workspace empty)", False
            return "\n".join(
                "%s %-16s %-9s %s helices" % ("*" if r["active"] else " ", r["name"],
                                              r.get("representation", "?"), r.get("n_helices", "?"))
                for r in rows), False
        if cmd == "import":
            path = rest[0] if rest else None
            if not path:
                return "usage: import <path> [as <name>]", False
            name = rest[2] if len(rest) >= 3 and rest[1] == "as" else None
            self.sess.import_(os.path.expanduser(path), name=name)
            return "imported -> active %r (%d designs)" % (self.sess.active, len(self.sess.designs)), False
        if cmd == "new":
            if not rest:
                return "usage: new <prompt...>", False
            self.sess.new(" ".join(rest))
            return "generated -> active %r" % self.sess.active, False
        if cmd in ("use", "switch"):
            self.sess.switch(rest[0]); return "active -> %r" % self.sess.active, False
        if cmd == "rename":
            self.sess.rename(rest[0], rest[1]); return "renamed %r -> %r" % (rest[0], rest[1]), False
        if cmd == "close":
            self.sess.close(rest[0]); return "closed %r -> active %r" % (rest[0], self.sess.active), False
        if cmd == "graft":
            if not rest:
                return "usage: graft <src> [helices=1,2,3] [bridge]", False
            src = rest[0]
            helices = None
            bridge = False
            for tok in rest[1:]:
                if tok == "bridge":
                    bridge = True
                elif tok.startswith("helices="):
                    helices = [int(x) for x in tok.split("=", 1)[1].split(",") if x != ""]
            self.sess.graft(src, helices=helices, bridge=bridge)
            m = self.sess.current.lattice.get("_graft_meta", {})
            return "grafted %r into %r -> %d helices, %s scaffold loop(s)%s" % (
                src, self.sess.active, self.sess.current.describe()["n_helices"],
                m.get("scaffold_loops", "?"), " (bridged)" if m.get("bridged") else ""), False
        if cmd == "resize-cavity":
            self._active_or_err()
            self.sess.apply("resize_cavity", target_width_nm=float(rest[0])); return "cavity resized", False
        if cmd == "move-cavity":
            self._active_or_err()
            self.sess.apply("move_cavity", target_center_col=int(rest[0])); return "cavity moved", False
        if cmd == "add-staples":
            self._active_or_err()
            kw = {}
            for tok in rest:
                if tok.startswith("target="):
                    kw["target_bp"] = int(tok.split("=", 1)[1])
                elif tok.startswith("minleg="):
                    kw["min_leg"] = int(tok.split("=", 1)[1])
            self.sess.apply("add_staples", **kw); return "staples added", False
        if cmd == "resize-helix":
            self._active_or_err()
            self.sess.apply("resize_helix", new_length=int(rest[0])); return "helices resized", False
        if cmd == "crossover":
            self._active_or_err()
            self.sess.apply("full_crossover", a_num=int(rest[0]), b_num=int(rest[1]), idx=int(rest[2]))
            return "crossover added", False
        if cmd == "analyze":
            self._active_or_err(); return _fmt(self.sess.analyze()), False
        if cmd == "verify":
            self._active_or_err(); return _fmt(self.sess.verify()), False
        if cmd == "export":
            self._active_or_err()
            if len(rest) < 2:
                return "usage: export <cadnano|scadnano|oxdna|pdb> <path>", False
            out = self.sess.export(rest[0], os.path.expanduser(rest[1]))
            return "exported -> %s" % out, False
        if cmd == "undo":
            r = self.sess.undo(); return ("undo -> active %r" % self.sess.active) if r is not None else "nothing to undo", False
        if cmd == "redo":
            r = self.sess.redo(); return ("redo -> active %r" % self.sess.active) if r is not None else "nothing to redo", False
        if cmd == "state":
            return _fmt(self.sess.state()), False
        return "unknown command %r (try `help`)" % cmd, False


def run():
    r = Repl()
    print("cadnagentic session — multi-design workspace (deterministic, no LLM). `help` for commands, `quit` to exit.")
    while True:
        try:
            line = input("session%s> " % ("[%s]" % r.sess.active if r.sess.active else ""))
        except (EOFError, KeyboardInterrupt):
            print(); break
        try:
            out, quit_ = r.dispatch(line)
        except Exception as e:                             # keep the REPL alive on any command error
            print("  error: %s" % e); continue
        if out:
            print(out)
        if quit_:
            break
    return 0
