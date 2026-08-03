"""Rich chat input — a Claude-Code-style slash-command autocomplete popup and a framed input box.

prompt_toolkit is a BASE dependency (the default UX, not an add-on), so this is what you get out of the
box. It still degrades safely to plain input() when stdin/stdout isn't a TTY (piped / non-interactive
runs) or, defensively, if prompt_toolkit is somehow missing from an old install — in which case it says
so once rather than silently dropping the box.

read_input(commands, key) is the single entry point the chat/shell loops call instead of input():
  - a rounded input frame ("chatbox"),
  - a completion menu that pops up the moment the line starts with "/", each entry showing its help,
  - command history (↑/↓) and fish-style auto-suggest from history,
  - a persistent bottom hint bar.
"""
import os
import sys

from . import ui

_SESSIONS = {}   # keyed by loop name so each backend keeps its own history
_WARNED = {}     # one-time notices (e.g. prompt_toolkit missing)


def _prompt_toolkit():
    try:
        import prompt_toolkit  # noqa: F401
        return prompt_toolkit
    except Exception:
        return None


def rich_available():
    """True when we can (and should) use the rich input: prompt_toolkit present and a real terminal."""
    try:
        return bool(_prompt_toolkit()) and sys.stdin.isatty() and sys.stdout.isatty()
    except Exception:
        return False


def _make_session(commands):
    from prompt_toolkit import PromptSession
    from prompt_toolkit.completion import Completer, Completion
    from prompt_toolkit.history import InMemoryHistory
    from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
    from prompt_toolkit.styles import Style

    class SlashCompleter(Completer):
        """Pops the command menu as soon as the line starts with '/', matching by prefix and showing
        each command's one-line help as the completion meta — the Claude-Code autofill behavior."""
        def get_completions(self, document, complete_event):
            t = document.text_before_cursor
            if not t.startswith("/"):
                return
            for name, desc in commands:
                if name.startswith(t) and name != t:
                    yield Completion(name, start_position=-len(t), display=name, display_meta=desc)

    style = Style.from_dict({
        "frame": "#5f7080",
        "label": "#2fe0b8 bold",
        "hint": "#5f7080",
        "bottom-toolbar": "#8aa0b4 bg:#12202c",
        "completion-menu.completion": "bg:#12335c #c3ccd6",
        "completion-menu.completion.current": "bg:#2fe0b8 #06120c bold",
        "completion-menu.meta.completion": "bg:#16202b #8aa0b4",
        "completion-menu.meta.completion.current": "bg:#1c3350 #c3ccd6",
    })
    return PromptSession(history=InMemoryHistory(), style=style,
                         completer=SlashCompleter(), complete_while_typing=True,
                         auto_suggest=AutoSuggestFromHistory(), reserve_space_for_menu=7)


def read_input(commands, key="chat", label="cadnagentic"):
    """Read one line of input. `commands` is a list of (name, description) for the / autocomplete.
    Rich (framed box + slash popup + history) on a TTY with prompt_toolkit; plain input() otherwise.
    Raises EOFError / KeyboardInterrupt exactly like input() so callers handle exit unchanged."""
    if not rich_available():
        # if the user IS at a real terminal but prompt_toolkit is missing, say so once — don't let the
        # rich UX vanish silently (that's the "half of users never know it exists" failure mode).
        try:
            if _prompt_toolkit() is None and sys.stdin.isatty() and not _WARNED.get("pt"):
                _WARNED["pt"] = True
                print(ui.dim("  (plain input — run `pip install prompt_toolkit` for the input box + / menu)"))
        except Exception:
            pass
        return input(ui.prompt("you › "))
    from prompt_toolkit.formatted_text import HTML
    sess = _SESSIONS.get(key)
    if sess is None:
        sess = _make_session(commands)
        _SESSIONS[key] = sess

    # the "chatbox": a rounded top rule with a label, then the entry line — redrawn by prompt_toolkit,
    # so it reads as a framed input the way Claude Code's box does.
    message = HTML('<frame>╭─ </frame><label>%s</label> '
                   '<hint>· type <b>/</b> for commands</hint>\n'
                   '<frame>╰❯ </frame>' % label)

    def toolbar():
        return HTML(' <b>/help</b> commands   <b>/model</b> switch   <b>/report</b> report   '
                    '<b>/exit</b> quit   <hint>↑↓ history · tab to complete</hint>')

    return sess.prompt(message, bottom_toolbar=toolbar)


def fullscreen_available():
    """Whether to use the full-screen chat (input pinned at the bottom). Same conditions as the rich
    input, unless CADNAGENTIC_NO_FULLSCREEN is set (then use the inline framed prompt instead)."""
    return rich_available() and os.environ.get("CADNAGENTIC_NO_FULLSCREEN") not in ("1", "true")


def run_fullscreen_chat(turn, commands, model_label="", intro=None):
    """Claude-Code-style full-screen chat: the transcript scrolls in a top pane and the input box is
    PINNED to the bottom. `turn(user_text) -> 'quit'|None` runs one turn and PRINTS its output normally;
    that stdout is captured and appended to the transcript, so the chat's existing print()s need no
    rewiring. Synchronous per turn (the screen refreshes when the turn completes).

    `intro` (optional) seeds the transcript with the rich welcome body (the categorical panel +
    'Try something like…' examples) so the full-screen chat surfaces the SAME onboarding as the inline
    path — the colored wordmark/helix banner stays pinned above; this seeds the scrollable pane below it."""
    import io
    import re
    from contextlib import redirect_stdout
    from prompt_toolkit import Application
    from prompt_toolkit.layout import Layout
    from prompt_toolkit.layout.containers import HSplit, FloatContainer, Float, Window
    from prompt_toolkit.layout.controls import FormattedTextControl
    from prompt_toolkit.layout.menus import CompletionsMenu
    from prompt_toolkit.formatted_text import ANSI
    from prompt_toolkit.widgets import TextArea, Frame
    from prompt_toolkit.key_binding import KeyBindings
    from prompt_toolkit.completion import Completer, Completion
    from prompt_toolkit.styles import Style

    ESC = re.compile(r"\033\[[0-9;]*m")
    default_intro = ("  cadnagentic — describe a shape (\"a 30 nm sphere\", \"an octahedron\", \"letter A\"), "
                     "then refine it.  /help for commands · /exit to quit")
    transcript = TextArea(
        read_only=True, scrollbar=True, focusable=True, wrap_lines=True,
        text=ESC.sub("", intro if intro else default_intro) + "\n")

    class SlashCompleter(Completer):
        def get_completions(self, document, complete_event):
            t = document.text_before_cursor
            if not t.startswith("/"):
                return
            for name, desc in commands:
                if name.startswith(t) and name != t:
                    yield Completion(name, start_position=-len(t), display=name, display_meta=desc)

    input_area = TextArea(height=1, multiline=False, prompt="❯ ", wrap_lines=False,
                          completer=SlashCompleter(), complete_while_typing=True)

    def emit(text):
        transcript.text += ESC.sub("", text) + "\n"
        transcript.buffer.cursor_position = len(transcript.text)      # keep scrolled to the bottom

    def on_accept(buff):
        user = buff.text.strip()
        input_area.text = ""
        if not user:
            return
        emit("\nyou › " + user)
        if user.lower().lstrip("/:") in ("quit", "exit", "q"):
            app.exit(); return
        cap = io.StringIO()
        r = None
        try:
            with redirect_stdout(cap):
                r = turn(user)
        except Exception as e:
            cap.write("  error: %s: %s\n" % (type(e).__name__, e))
        out = cap.getvalue().rstrip("\n")
        if out:
            emit(out)
        if r == "quit":
            app.exit()

    input_area.accept_handler = on_accept

    kb = KeyBindings()

    @kb.add("c-c")
    @kb.add("c-d")
    def _(event):
        event.app.exit()

    style = Style.from_dict({
        "frame.border": "#2fe0b8",
        "frame.label": "#2fe0b8 bold",
        "completion-menu.completion": "bg:#12335c #c3ccd6",
        "completion-menu.completion.current": "bg:#2fe0b8 #06120c bold",
        "completion-menu.meta.completion": "bg:#16202b #8aa0b4",
    })
    # Header: the DNA-helix + gradient wordmark logo (ui.banner), rendered in truecolor via ANSI. In the
    # inline chat this was printed by _welcome(); the full-screen transcript dropped it, so re-add it as a
    # pinned top banner so the concept-art logo is back.
    panes = []
    try:
        banner_str = ui.banner()
        if banner_str and banner_str.strip():
            panes.append(Window(FormattedTextControl(ANSI(banner_str)),
                                height=banner_str.count("\n") + 1, always_hide_cursor=True))
    except Exception:
        pass
    panes += [transcript, Frame(input_area, title="cadnagentic · %s" % model_label)]

    # A custom full-screen Application does NOT get the floating completions menu that
    # PromptSession.prompt() injects automatically — the completer still computes matches, but there is
    # nowhere to DRAW them. Wrap the body in a FloatContainer with a cursor-anchored CompletionsMenu so
    # the /command popup renders again (styled by the completion-menu.* rules above).
    body = HSplit(panes)
    root = FloatContainer(content=body, floats=[
        Float(xcursor=True, ycursor=True, content=CompletionsMenu(max_height=8, scroll_offset=1))])
    app = Application(layout=Layout(root, focused_element=input_area), full_screen=True,
                      key_bindings=kb, style=style, mouse_support=True)
    app.run()
    return 0
