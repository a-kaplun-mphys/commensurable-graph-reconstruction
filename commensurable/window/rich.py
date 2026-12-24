"""A text with formulas, tables and pictures, which cannot be edited."""
import tkinter as tk

from .. import notation
from .theme import ACCENT, BAD, CHOSEN, GOOD, INK, MUTED, PALE, PAPER, scrolled

PART_TITLES = {"Used": "WHAT IS USED", "Computed": "WHAT IS COMPUTED", "Found": "WHAT IS FOUND", "Checked": "WHAT IS CHECKED"}


class Rich(tk.Text):
    """``write`` appends a text with a style; indices and names of vertices are shown as in the article (see notation.py)."""

    def __init__(self, parent, look, **options):
        px = look.px
        settings = {"wrap": "word", "relief": "flat", "background": PAPER, "foreground": INK, "padx": px(16), "pady": px(10), "borderwidth": 0, "highlightthickness": 0,
                    "spacing1": px(1), "spacing3": px(4), "cursor": "arrow", "font": look.fonts["normal"], "insertwidth": 0, "width": 40, "height": 6}
        super().__init__(parent, **{**settings, **options})
        self.look, self.fonts, self._tables = look, look.fonts, 0
        f = look.fonts
        for name, style in {
                "large": {"font": f["large"], "spacing1": px(4), "spacing3": px(8)}, "title": {"font": f["head"], "spacing1": px(4), "spacing3": px(8)},
                "head": {"font": f["head"], "spacing1": px(18), "spacing3": px(6)}, "item": {"font": f["bold"], "spacing1": px(12), "spacing3": px(4)},
                "part": {"font": f["part"], "foreground": CHOSEN, "spacing1": px(9), "spacing3": px(2)},
                "table": {"font": f["mono"], "foreground": "#344054", "spacing1": 0, "spacing3": 0, "wrap": "none", "lmargin1": px(14), "lmargin2": px(14)},
                "code": {"font": f["mono"], "background": PALE, "spacing1": 0, "spacing3": 0, "wrap": "none", "lmargin1": px(14), "lmargin2": px(14)},
                "muted": {"foreground": MUTED, "font": f["small"]}, "ok": {"foreground": GOOD, "font": f["bold"]}, "bad": {"foreground": BAD, "font": f["bold"]},
                "bold": {"font": f["bold"]}, "italic": {"font": f["italic"]}, "check": {"lmargin2": px(20)}, "bullet": {"lmargin1": px(12), "lmargin2": px(26)},
                "facts": {"tabs": (px(210),), "lmargin2": px(210), "spacing3": px(2)}, "link": {"foreground": CHOSEN, "font": f["normal"], "underline": True},
                "span_bold": {"font": f["bold"]}, "span_italic": {"font": f["italic"]}, "span_code": {"font": f["mono"], "background": PALE},
                "bullet2": {"lmargin1": px(32), "lmargin2": px(46)}, "quote": {"foreground": ACCENT},
                "var": {"font": f["italic"]}, "var_small": {"font": f["italic_small"]}, "sub": {"font": f["low"], "offset": -px(3)}, "sup": {"font": f["low"], "offset": px(4)}}.items():
            self.tag_configure(name, **style)
        self.tag_raise("sel")
        self.configure(state=tk.DISABLED)
        self.bind("<Button-1>", lambda _e: self.focus_set())
        for key, scroll in (("<Up>", lambda: self.yview_scroll(-2, "units")), ("<Down>", lambda: self.yview_scroll(2, "units")), ("<Prior>", lambda: self.yview_scroll(-1, "pages")),
                            ("<Next>", lambda: self.yview_scroll(1, "pages")), ("<Home>", lambda: self.yview_moveto(0)), ("<End>", lambda: self.yview_moveto(1))):
            self.bind(key, lambda e, s=scroll: None if e.state & 4 else s() or "break")      # with Ctrl the keys belong to the window

    def clear(self):
        self.configure(state=tk.NORMAL)
        for child in self.winfo_children():
            child.destroy()
        self.delete("1.0", tk.END)
        for tag in self.tag_names():
            if tag.startswith(("cells", "to:")):
                self.tag_delete(tag)
        self._tables = 0
        self.event_generate("<<Cleared>>")

    def done(self):
        self.configure(state=tk.DISABLED)

    def write(self, text, *tags, formulas=True):
        """Appends the text; in titles only the names are changed."""
        if not formulas or {"title", "head", "large", "item", "bold", "table", "code", "part"} & set(tags):
            self.insert(tk.END, notation.names(text) if formulas and "code" not in tags else text, tags)
            return
        for style, piece in notation.pieces(text):
            if style == "var" and "muted" in tags:
                style = "var_small"
            self.insert(tk.END, piece, tags + ((style,) if style else ()))

    def line(self, text, *tags, **options):
        self.write(text + "\n", *tags, **options)

    def parts(self, item):
        """What is used, computed, found and checked."""
        for name, lines in item.parts():
            self.line(PART_TITLES[name], "part")
            for kind, line in lines:
                if kind in ("ok", "bad"):
                    self.write("✓ " if kind == "ok" else "✗ ", kind, "check", formulas=False)
                    self.line(line, "check")
                elif kind:
                    self.line(line, kind)
                else:
                    self.line(line)

    def table(self, head, rows, caption="", margin=14):
        """A table with columns as wide as they have to be; a long text in the last column is wrapped."""
        px, font = self.look.px, self.fonts["normal"]
        self._tables += 1
        long = max((max(len(e) for e in row) for row in rows), default=0) > 30
        width = lambda text: sum((self.fonts["low"] if style in ("sub", "sup") else font).measure(piece) for style, piece in notation.pieces(text))
        widths = [max([width(row[k]) for row in rows if k < len(row)] + [width(head[k])]) for k in range(len(head))]
        tag, at, tabs = f"cells{self._tables}", px(margin), []
        if long:
            for w in widths[:-1]:
                at += min(w, px(330)) + px(18)
                tabs.append(at)
            options = {"tabs": tuple(tabs), "lmargin2": tabs[-1] if tabs else px(margin)}
        else:
            for w in widths[1:]:
                at += (widths[0] if not tabs else 0) + w + px(18)
                tabs += [at, "right"]
            options = {"tabs": tuple(tabs), "lmargin2": px(margin), "wrap": "none"}
        self.tag_configure(tag, lmargin1=px(margin), spacing1=px(2), spacing3=px(2), **options)
        self.line("\t".join(head), tag, "muted")
        for row in rows:
            self.line("\t".join(row), tag)
        if caption:
            self.line(caption, "muted")

    def picture(self, widget):
        """Puts a widget into the text."""
        pass_wheel(widget, self)
        self.window_create(tk.END, window=widget, padx=self.look.px(4), pady=self.look.px(6))


def pass_wheel(widget, target):
    """The wheel of the mouse over ``widget`` (and everything inside of it) moves ``target``."""
    def turn(event):
        target.yview_scroll(-3 if (event.num == 4 or event.delta > 0) else 3, "units")
        return "break"
    for key in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
        widget.bind(key, turn)
    for child in widget.winfo_children():
        pass_wheel(child, target)


def rich(parent, look, **options):
    """(frame, text)"""
    return scrolled(parent, lambda frame, **more: Rich(frame, look, **more), look, horizontal=True, **options)
