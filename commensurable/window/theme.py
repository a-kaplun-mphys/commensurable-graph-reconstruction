"""The look of the window: colors, fonts, sizes, and small widgets which Tkinter does not have.

All sizes in the program are pixels of a screen with 96 dots per inch. On a screen with a higher resolution they are multiplied by ``Look.scale``, so the text
is sharp and the proportions stay the same. The style is the same on Windows and on Linux.
"""
import sys
import tkinter as tk
import webbrowser
from tkinter import font as tkfont, ttk

from ..painting import BAD, CHOSEN, FAINT, FONTS, FOUND, GOOD, INK, LINE, MUTED, NEW, PAPER

GROUND, PALE, HOVER, SOFT = "#f3f5f7", "#f9fafb", "#eef1f4", "#e7f6f3"
ACCENT, ACCENT_DARK = "#0f766e", "#0b5c56"


def sharp():
    """Windows: the program draws with the full resolution of the screen instead of being enlarged as a picture, and it has its own sign in the taskbar.
    To be called before the first window."""
    if sys.platform.startswith("win"):
        import ctypes
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Kaplun.CommensurableGraphReconstruction")
        except (AttributeError, OSError):
            pass
        for call in (lambda: ctypes.windll.shcore.SetProcessDpiAwareness(1), lambda: ctypes.windll.user32.SetProcessDPIAware()):
            try:
                call()
                return
            except (AttributeError, OSError):
                continue


class Look:
    """Fonts and sizes of one window; ``larger`` changes the size of all texts."""

    def __init__(self, root):
        self.root, self.change = root, 0
        self.scale = max(1.0, round(root.winfo_fpixels("1i") / 96, 2))
        families = set(tkfont.families(root))
        base = tkfont.nametofont("TkDefaultFont", root=root).actual("family")
        text = "Segoe UI" if "Segoe UI" in families else base
        mono = next((f for f in ("Cascadia Mono", "Consolas", "DejaVu Sans Mono", "Menlo") if f in families), "Courier New")
        self._sizes = {name: size for name, (size, _) in FONTS.items()}
        self.fonts = {name: tkfont.Font(root, family=text, size=size, weight="bold" if bold else "normal") for name, (size, bold) in FONTS.items()}
        for name, size, options in (("mono", 9, {"family": mono}), ("ui", 9 if text == "Segoe UI" else 10, {"family": text}), ("part", 8, {"family": text, "weight": "bold"}),
                                    ("link", 10, {"family": text, "underline": True}), ("italic", 10, {"family": text, "slant": "italic"}), ("italic_small", 9, {"family": text, "slant": "italic"}),
                                    ("low", 7, {"family": text}), ("tab", 10, {"family": text}), ("tab_bold", 10, {"family": text, "weight": "bold"})):
            self._sizes[name] = size
            self.fonts[name] = tkfont.Font(root, size=size, **options)
        for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
            tkfont.nametofont(name, root=root).configure(family=text, size=self._sizes["ui"], weight="normal")
        self._style()

    def px(self, n):
        return max(1, round(n * self.scale)) if n else 0

    def larger(self, step):
        """All texts become larger or smaller; 0: the usual size."""
        self.change = 0 if step == 0 else max(-2, min(8, self.change + step))
        for name, font in self.fonts.items():
            font.configure(size=self._sizes[name] + self.change)
        for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
            tkfont.nametofont(name, root=self.root).configure(size=self._sizes["ui"] + self.change)
        self._style()

    def _style(self):
        root, px, font = self.root, self.px, self.fonts["ui"]
        style = ttk.Style(root)
        style.theme_use("clam")
        root.configure(background=GROUND)
        style.configure(".", background=GROUND, foreground=INK, font=font, bordercolor=FAINT, lightcolor=PAPER, darkcolor=PAPER, troughcolor=HOVER, focuscolor=LINE,
                        selectbackground=CHOSEN, selectforeground=PAPER, insertcolor=INK)
        style.map(".", foreground=[("disabled", LINE)])
        # buttons
        style.configure("TButton", background=PAPER, bordercolor="#d0d5dd", lightcolor=PAPER, darkcolor=PAPER, relief="raised", padding=(px(9), px(4)), anchor="center",
                        focusthickness=0)
        style.map("TButton", background=[("disabled", GROUND), ("pressed", "#e4e7ec"), ("active", HOVER)], bordercolor=[("disabled", FAINT), ("active", LINE)],
                  lightcolor=[("pressed", "#e4e7ec")], darkcolor=[("pressed", "#e4e7ec")])
        style.configure("Accent.TButton", background=ACCENT, foreground=PAPER, bordercolor=ACCENT, lightcolor=ACCENT, darkcolor=ACCENT, font=self.fonts["bold"], padding=(px(12), px(7)))
        style.map("Accent.TButton", background=[("disabled", "#a7cfca"), ("pressed", ACCENT_DARK), ("active", "#0d6a63")], foreground=[("disabled", PAPER)],
                  bordercolor=[("disabled", "#a7cfca"), ("active", "#0d6a63")], lightcolor=[("disabled", "#a7cfca"), ("active", "#0d6a63")],
                  darkcolor=[("disabled", "#a7cfca"), ("active", "#0d6a63")])
        style.configure("Tool.TButton", padding=(px(8), px(3)), width=-5)
        style.configure("TMenubutton", background=PAPER, bordercolor="#d0d5dd", lightcolor=PAPER, darkcolor=PAPER, relief="raised", padding=(px(9), px(4)), arrowsize=px(4),
                        arrowcolor=MUTED)
        style.map("TMenubutton", background=[("active", HOVER)])
        # fields
        for name in ("TEntry", "TCombobox", "TSpinbox"):
            style.configure(name, fieldbackground=PAPER, background=PAPER, bordercolor="#d0d5dd", lightcolor=PAPER, darkcolor=PAPER, arrowcolor=MUTED, padding=px(3),
                            arrowsize=px(12) if name != "TSpinbox" else px(10))
            style.map(name, bordercolor=[("focus", ACCENT)], lightcolor=[("focus", ACCENT)], fieldbackground=[("disabled", GROUND), ("readonly", PAPER)],
                      foreground=[("disabled", LINE)], arrowcolor=[("disabled", FAINT)], selectbackground=[("readonly", PAPER)], selectforeground=[("readonly", INK)])
        root.option_add("*TCombobox*Listbox.background", PAPER)
        root.option_add("*TCombobox*Listbox.foreground", INK)
        root.option_add("*TCombobox*Listbox.selectBackground", SOFT)
        root.option_add("*TCombobox*Listbox.selectForeground", INK)
        root.option_add("*TCombobox*Listbox.font", font)
        root.option_add("*TCombobox*Listbox.borderWidth", 0)
        for name in ("TCheckbutton", "TRadiobutton"):
            style.configure(name, indicatorbackground=PAPER, indicatorforeground=PAPER, bordercolor=LINE, indicatorsize=px(12), indicatormargin=(0, 0, px(6), 0), padding=(0, px(2)),
                            upperbordercolor=LINE, lowerbordercolor=LINE)
            style.map(name, background=[("active", GROUND)], indicatorbackground=[("disabled", GROUND), ("selected", ACCENT)],
                      upperbordercolor=[("selected", ACCENT)], lowerbordercolor=[("selected", ACCENT)])
        # surfaces
        style.configure("Paper.TFrame", background=PAPER)
        style.configure("Paper.TLabel", background=PAPER)
        style.configure("Paper.TCheckbutton", background=PAPER)
        style.map("Paper.TCheckbutton", background=[("active", PAPER)])
        style.configure("Muted.TLabel", foreground=MUTED)
        style.configure("Card.TLabelframe", background=GROUND, bordercolor="#d0d5dd", lightcolor=GROUND, darkcolor=GROUND, relief="solid", borderwidth=1)
        style.configure("Card.TLabelframe.Label", background=GROUND, foreground=INK, font=self.fonts["bold"])
        style.configure("TNotebook", background=GROUND, bordercolor=FAINT, lightcolor=GROUND, darkcolor=GROUND, tabmargins=(0, 0, 0, 0))
        style.configure("TNotebook.Tab", background=GROUND, foreground=MUTED, bordercolor=GROUND, lightcolor=GROUND, darkcolor=GROUND, padding=(px(10), px(5)))
        style.map("TNotebook.Tab", background=[("selected", PAPER), ("active", HOVER)], foreground=[("selected", INK)], bordercolor=[("selected", FAINT)],
                  lightcolor=[("selected", PAPER)], darkcolor=[("selected", PAPER)], expand=[("selected", (0, 0, 0, 0))])
        # tables and bars
        style.configure("Treeview", background=PAPER, fieldbackground=PAPER, foreground=INK, bordercolor=FAINT, lightcolor=PAPER, darkcolor=PAPER,
                        rowheight=font.metrics("linespace") + px(6), indent=px(14), borderwidth=0, relief="flat")
        style.map("Treeview", background=[("selected", "#d9efec")], foreground=[("selected", INK)])
        style.configure("Treeview.Heading", background=PALE, foreground=MUTED, bordercolor=FAINT, lightcolor=PALE, darkcolor=PALE, relief="flat", padding=(px(6), px(4)))
        style.map("Treeview.Heading", background=[("active", HOVER)])
        for name in ("Vertical", "Horizontal"):
            sticky = "ns" if name == "Vertical" else "we"
            style.layout(f"{name}.TScrollbar", [(f"{name}.Scrollbar.trough", {"sticky": sticky, "children": [(f"{name}.Scrollbar.thumb", {"expand": "1", "sticky": "nswe"})]})])
            style.configure(f"{name}.TScrollbar", background="#c8ced6", troughcolor=PALE, bordercolor=PALE, lightcolor="#c8ced6", darkcolor="#c8ced6", arrowsize=px(11), width=px(11),
                            gripcount=0, relief="flat")
            style.map(f"{name}.TScrollbar", background=[("disabled", PALE), ("pressed", MUTED), ("active", LINE)], lightcolor=[("disabled", PALE), ("active", LINE)],
                      darkcolor=[("disabled", PALE), ("active", LINE)], bordercolor=[("disabled", PALE)])
        style.configure("Horizontal.TScale", background=PAPER, troughcolor="#d5dbe1", bordercolor=GROUND, lightcolor=ACCENT, darkcolor=ACCENT, sliderlength=px(18), gripcount=0)
        style.map("Horizontal.TScale", background=[("active", SOFT)])
        style.configure("Horizontal.TProgressbar", background=ACCENT, troughcolor=HOVER, bordercolor=HOVER, lightcolor=ACCENT, darkcolor=ACCENT, thickness=px(6))
        style.configure("TPanedwindow", background=GROUND)
        style.configure("Sash", sashthickness=px(6), gripcount=0, background=GROUND, lightcolor=GROUND, bordercolor=GROUND)


def open_link(address):
    webbrowser.open(address)


class Tooltip:
    """A text which appears when the mouse rests on a widget."""

    def __init__(self, widget, text):
        self.widget, self.text, self.window, self.waiting = widget, text, None, None
        widget.bind("<Enter>", self._wait, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")
        widget.bind("<Destroy>", self._hide, add="+")

    def _wait(self, _event=None):
        self._hide()
        self.waiting = self.widget.after(450, self._show)

    def _show(self):
        self.waiting = None
        if self.widget.winfo_viewable():
            self.window = note(self.widget, self.text, self.widget.winfo_rootx() + 12, self.widget.winfo_rooty() + self.widget.winfo_height() + 4)

    def _hide(self, _event=None):
        if self.waiting is not None:
            try:
                self.widget.after_cancel(self.waiting)
            except tk.TclError:
                pass
            self.waiting = None
        if self.window is not None:
            self.window.destroy()
            self.window = None


def note(widget, text, x, y):
    """A small window without a frame, inside of the screen."""
    window = tk.Toplevel(widget)
    window.wm_overrideredirect(True)
    scale = max(1.0, widget.winfo_fpixels("1i") / 96)
    label = tk.Label(window, text=text, background="#1f2937", foreground="#f9fafb", justify="left", wraplength=round(350 * scale), padx=round(9 * scale), pady=round(6 * scale))
    label.pack()
    window.update_idletasks()
    x = max(0, min(x, widget.winfo_screenwidth() - window.winfo_reqwidth() - 4))
    if y + window.winfo_reqheight() > widget.winfo_screenheight():
        y = widget.winfo_rooty() - window.winfo_reqheight() - 4
    window.wm_geometry(f"+{int(x)}+{int(y)}")
    return window


def link(parent, look, text, command, background=PAPER, **options):
    """A text which can be clicked; ``command``: a function or an address."""
    label = tk.Label(parent, text=text, foreground=CHOSEN, background=background, cursor="hand2", font=look.fonts["link"], **options)
    label.bind("<Button-1>", lambda _e: open_link(command) if isinstance(command, str) else command())
    return label


class Pages(ttk.Frame):
    """Pages with a row of tabs above them; pages added with ``side="right"`` have their tabs at the right end. Sends <<PageChanged>>."""

    def __init__(self, parent, look):
        super().__init__(parent)
        self.look, self.tabs, self.now = look, {}, None
        self.bar = tk.Frame(self, background=GROUND)
        self.bar.pack(fill=tk.X)
        tk.Frame(self, background="#d0d5dd", height=1).pack(fill=tk.X)
        self.body = ttk.Frame(self, style="Paper.TFrame")
        self.body.pack(fill=tk.BOTH, expand=True)

    def add(self, page, text, side="left", tip=""):
        px = self.look.px
        cell = tk.Frame(self.bar, background=GROUND, cursor="hand2")
        cell.pack(side=side)
        label = tk.Label(cell, text=text, font=self.look.fonts["tab"], background=GROUND, foreground=MUTED, padx=px(9), pady=px(6))
        label.pack()
        line = tk.Frame(cell, height=px(3), background=GROUND)
        line.pack(fill=tk.X)
        self.tabs[page] = (label, line)
        for widget in (cell, label, line):
            widget.bind("<Button-1>", lambda _e: self.select(page, keyboard=True))
        label.bind("<Enter>", lambda _e: label.configure(foreground=INK))
        label.bind("<Leave>", lambda _e: label.configure(foreground=INK if self.now is page else MUTED))
        if tip:
            Tooltip(label, tip)
        if self.now is None:
            self.select(page)

    def select(self, page, keyboard=False):
        """Shows a page. ``keyboard``: the keys belong to it from now on, and not to a list or a field at the left side."""
        if page is not self.now:
            if self.now is not None:
                label, line = self.tabs[self.now]
                label.configure(foreground=MUTED)
                line.configure(background=GROUND)
                self.now.pack_forget()
            self.now = page
            label, line = self.tabs[page]
            label.configure(foreground=INK)
            line.configure(background=ACCENT)
            page.pack(in_=self.body, fill=tk.BOTH, expand=True)
            page.lift()
            self.event_generate("<<PageChanged>>")
        if keyboard:
            getattr(page, "keyboard", self).focus_set()

    def step(self, change):
        """The next or the previous page."""
        pages = list(self.tabs)
        self.select(pages[(pages.index(self.now) + change) % len(pages)], keyboard=True)


class Scrolling(ttk.Frame):
    """A frame for widgets which gets a scroll bar if it is too high; the widgets belong into ``inside``."""

    def __init__(self, parent, look):
        super().__init__(parent)
        self.canvas = tk.Canvas(self, background=GROUND, highlightthickness=0, width=look.px(100), height=look.px(40), yscrollincrement=look.px(15))
        self.bar = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.bar.set)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.inside = ttk.Frame(self.canvas)
        self._item = self.canvas.create_window(0, 0, anchor="nw", window=self.inside)
        self.inside.bind("<Configure>", lambda _e: self._extent())
        self.canvas.bind("<Configure>", lambda e: (self.canvas.itemconfigure(self._item, width=e.width), self._extent()))

    def _extent(self):
        high, room = self.inside.winfo_reqheight(), self.canvas.winfo_height()
        self.canvas.configure(scrollregion=(0, 0, 1, max(high, room)))
        if high > room + 1:
            self.bar.pack(side=tk.RIGHT, fill=tk.Y, before=self.canvas)
        else:
            self.bar.pack_forget()

    def wheel(self, widget=None):
        """The wheel of the mouse moves the frame, also over the fields, whose values it would change otherwise."""
        def turn(event):
            self.canvas.yview_scroll(-2 if (event.num == 4 or event.delta > 0) else 2, "units")
            return "break"
        widget = widget or self.canvas
        for key in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            widget.bind(key, turn)
        for child in widget.winfo_children():
            self.wheel(child)


def scrolled(parent, widget_class, look, horizontal=False, frame_options=None, **options):
    """A widget with scroll bars in a frame: (frame, widget). The horizontal bar appears only if it is needed.

    A text knows only the width of its visible lines. If its bar disappeared as soon as no wide line is visible, it could hide the wide line by its own height and
    appear and disappear forever; so it stays until the text is cleared (<<Cleared>>).
    """
    frame = tk.Frame(parent, background="#d0d5dd", padx=1, pady=1) if frame_options is None else tk.Frame(parent, **frame_options)
    widget = widget_class(frame, **options)
    down = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=widget.yview)
    widget.configure(yscrollcommand=down.set)
    widget.grid(row=0, column=0, sticky="nsew")
    down.grid(row=0, column=1, sticky="ns")
    if horizontal:
        across = ttk.Scrollbar(frame, orient=tk.HORIZONTAL, command=widget.xview)

        def moved(first, last):
            across.set(first, last)
            if float(first) > 0 or float(last) < 1:
                across.grid(row=1, column=0, sticky="ew")
            elif not isinstance(widget, tk.Text):
                across.grid_remove()
        widget.configure(xscrollcommand=moved)
        widget.bind("<<Cleared>>", lambda _e: across.grid_remove())
    frame.rowconfigure(0, weight=1)
    frame.columnconfigure(0, weight=1)
    return frame, widget


def visible(tree, item):
    """Whether the whole line of an entry is visible in a list."""
    box = tree.bbox(item)
    return bool(box) and box[1] + box[3] <= tree.winfo_height()


def reveal(tree, *items):
    """Scrolls a list until these entries are visible, the last one in any case. The list must be drawn in between: only then it knows which lines it shows."""
    for item in items:
        tree.update_idletasks()
        tree.see(item)
    tree.update_idletasks()
    if tree.bbox(items[-1]) and not visible(tree, items[-1]):    # for Tk a line is visible if a part of it is
        tree.yview_scroll(1, "units")


__all__ = ["ACCENT", "BAD", "CHOSEN", "FAINT", "FOUND", "GOOD", "GROUND", "HOVER", "INK", "LINE", "Look", "MUTED", "NEW", "PALE", "PAPER", "Pages", "SOFT", "Scrolling", "Tooltip", "link", "note",
           "open_link", "reveal", "scrolled", "sharp", "visible"]
