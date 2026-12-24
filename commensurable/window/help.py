"""The pages Documentation and About."""
import platform
import re
import sys
import tkinter as tk
from tkinter import ttk

import flint

from .. import licenses, manual, native, version
from ..painting import FAINT, INK, MUTED, PAPER, paint_logo
from .board import Board
from .pages import Page
from .panels import button
from .rich import Rich, rich
from .theme import CHOSEN, PALE, Tooltip, link, open_link, reveal, scrolled


class ManualPage(Page):
    """The documentation with its contents, links and a search."""

    def __init__(self, parent, app):
        super().__init__(parent, app)
        px, bar = self.look.px, self.toolbar()
        self.back_button = button(bar, "◀ Back", self.back, "The page before.", state=tk.DISABLED)
        self.back_button.pack(side=tk.LEFT)
        tk.Label(bar, text="search", background=PALE, foreground=INK).pack(side=tk.LEFT, padx=(px(14), px(5)))
        self.wanted = tk.StringVar()
        entry = ttk.Entry(bar, textvariable=self.wanted, width=26)
        entry.pack(side=tk.LEFT)
        entry.bind("<Return>", lambda _e: self.search())
        Tooltip(entry, "Words to look for in the whole documentation; press Enter.")
        button(bar, "Find", self.search).pack(side=tk.LEFT, padx=px(5))
        button(bar, "Read on GitHub", lambda: open_link(version.GITHUB_URL + "/tree/main/docs"), "The same documentation in the browser.").pack(side=tk.RIGHT)
        body = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        body.pack(fill=tk.BOTH, expand=True)
        frame, self.tree = scrolled(body, ttk.Treeview, self.look, show="tree", selectmode="browse")
        frame.configure(background=PAPER)
        self.tree.column("#0", width=px(212))
        self.tree.bind("<<TreeviewSelect>>", lambda _e: self._selected())
        body.add(frame, weight=0)
        frame, self.text = rich(body, self.look, padx=px(22), pady=px(16), width=60)
        self.keyboard = self.text
        frame.configure(background=PAPER)
        body.add(frame, weight=1)
        self._past, self._now, self._ready, self._images, self._silent, self._tables = [], None, False, [], False, []
        self.text.bind("<Configure>", lambda _e: [fit() for fit in self._tables], add="+")

    def opened(self):
        if self._ready:
            return
        self._ready = True
        self.update_idletasks()                                  # the pictures and tables need the width of the page
        if not manual.available():
            self.text.configure(state=tk.NORMAL)
            self.text.line("The documentation was not found. It is in the folder docs of the project and on GitHub.", formulas=False)
            self.text.done()
            return
        for name, title, headings in manual.contents():
            top = self.tree.insert("", tk.END, iid=name, text=title, open=False)
            for mark, heading in headings:
                self.tree.insert(top, tk.END, iid=f"{name}#{mark}", text=heading)
        if self._now is None:
            self.show(manual.FILES[0])

    def _selected(self):
        chosen = self.tree.selection()
        if chosen and not self._silent and chosen[0] != self._now:
            self.show(chosen[0])

    def show(self, target, remember=True):
        """Shows a file, or a heading of it."""
        self.opened()
        name, _, mark = target.partition("#")
        if remember and self._now is not None and self._now != target:
            self._past.append(self._now)
            self.back_button.configure(state=tk.NORMAL)
        before, self._now = (self._now or "").partition("#")[0], target
        if before != name or remember is None:
            self._write(name)
        if mark and f"mark:{mark}" in self.text.mark_names():
            self.text.see(tk.END)
            self.text.see(f"mark:{mark}")
            self.text.yview(f"mark:{mark}")
        else:
            self.text.yview_moveto(0)
        self._silent = True
        if self.tree.exists(target):
            for other in manual.FILES:
                self.tree.item(other, open=other == name)
            self.tree.selection_set(target)
            reveal(self.tree, target)
        self.update_idletasks()
        self._silent = False

    def back(self):
        if self._past:
            self.show(self._past.pop(), remember=False)
        self.back_button.configure(state=tk.NORMAL if self._past else tk.DISABLED)

    def follow(self, target):
        """A link: inside of the documentation, of the program, or to the net."""
        if target.startswith("http"):
            open_link(target)
        elif target.startswith("program:"):
            kind, _, what = target[8:].partition("/")
            if kind == "example":
                self.app.open_example(what)
            else:
                self.app.open_page(what)
        else:
            name = (self._now or manual.FILES[0]).partition("#")[0]
            target = name + target if target.startswith("#") else target
            if target.partition("#")[0] in manual.FILES:
                self.show(target)
            else:
                open_link(f"{version.GITHUB_URL}/blob/main/docs/{target}" if not target.startswith("../") else f"{version.GITHUB_URL}/blob/main/{target[3:]}")

    # -- writing ----------------------------------------------------------------------------
    def _write(self, name):
        text = self.text
        text.clear()
        text.configure(state=tk.NORMAL)
        for mark in text.mark_names():
            if mark.startswith("mark:"):
                text.mark_unset(mark)
        self._images, self._tables = [], []
        for kind, *e in manual.load(name):
            if kind == "head":
                mark = f"mark:{manual.anchor(e[1])}"
                text.mark_set(mark, "end-1c")
                text.mark_gravity(mark, "left")
                text.line(manual.plain(e[1]), {1: "large", 2: "head"}.get(e[0], "item"), formulas=False)
            elif kind == "par":
                self._spans(e[0])
                text.line("", formulas=False)
            elif kind == "list":
                for number, depth, line in e[0]:
                    tag = "bullet2" if depth else "bullet"
                    text.write(f"{number}.  " if number else "•  ", tag, formulas=False)
                    self._spans(line, tag)
                    text.line("", formulas=False)
            elif kind == "table":
                self._table(*e)
            elif kind == "code":
                for line in e[0].split("\n"):
                    text.line(line, "code", formulas=False)
                text.line("", "muted", formulas=False)
            elif kind == "note":
                text.write("▎ ", "bullet", "quote", formulas=False)
                self._spans(e[0], "bullet")
                text.line("", formulas=False)
            elif kind == "picture":
                self._picture(*e)
            elif kind == "line":
                text.line("", formulas=False)
        text.done()

    def _spans(self, line, *tags):
        text = self.text
        for style, piece, target in manual.spans(line):
            if style == "link":
                tag = f"to:{target}"
                if tag not in text.tag_names():
                    text.tag_configure(tag)
                    text.tag_bind(tag, "<Button-1>", lambda _e, t=target: self.follow(t))
                    text.tag_bind(tag, "<Enter>", lambda _e: text.configure(cursor="hand2"))
                    text.tag_bind(tag, "<Leave>", lambda _e: text.configure(cursor="arrow"))
                text.write(piece, "link", tag, *tags, formulas=False)
            else:
                text.write(piece, *((style if style in ("sub", "sup") else f"span_{style}",) if style else ()), *tags, formulas=False)

    def _table(self, head, rows):
        """A table of texts: a frame with labels, whose links can be clicked. The columns share the width of the page."""
        px, look = self.look.px, self.look
        frame, labels = tk.Frame(self.text, background=FAINT), []
        for r, row in enumerate([head] + rows):
            for k, cell in enumerate(row[:len(head)]):
                parts = manual.spans(cell)
                if sum(t is not None for _, _, t in parts) > 1:  # several links in one cell
                    box = tk.Frame(frame, background=PAPER, padx=px(8), pady=px(4))
                    box.grid(row=r, column=k, sticky="nsew", padx=(1 if k == 0 else 0, 1), pady=(1 if r == 0 else 0, 1))
                    for _, piece, target in parts:
                        label = tk.Label(box, text=piece, background=PAPER, foreground=CHOSEN if target else INK, font=look.fonts["normal"], padx=0, pady=0, borderwidth=0,
                                         cursor="hand2" if target else "arrow")
                        label.pack(side=tk.LEFT, anchor="n")
                        if target:
                            label.bind("<Button-1>", lambda _e, t=target: self.follow(t))
                    continue
                target = next((t for _, _, t in parts if t), None)
                font = look.fonts["bold" if r == 0 else "mono" if len(parts) == 1 and parts[0][0] == "code" else "normal"]
                label = tk.Label(frame, text=manual.plain(cell), background=PALE if r == 0 else PAPER, foreground=MUTED if r == 0 else CHOSEN if target else INK, anchor="nw", justify="left",
                                 font=font, padx=px(8), pady=px(4), cursor="hand2" if target else "arrow")
                label.grid(row=r, column=k, sticky="nsew", padx=(1 if k == 0 else 0, 1), pady=(1 if r == 0 else 0, 1))
                if target:
                    label.bind("<Button-1>", lambda _e, t=target: self.follow(t))
                labels.append((k, label, font))
        last = [0]

        def fit():
            """Narrow columns get what they need, the others share the rest."""
            room = max(self.text.winfo_width(), px(300)) - px(2 * 22 + 16) - len(head) * (px(16) + 1)
            if room == last[0]:
                return
            last[0] = room
            needed = [max(look.fonts["normal"].measure(manual.plain(row[k])) for row in [head] + rows if k < len(row)) * 1.08 + px(6) for k in range(len(head))]
            widths, waiting = {}, sorted(range(len(head)), key=lambda k: needed[k])
            while waiting:
                share = room / len(waiting)
                k = waiting.pop(0)
                widths[k] = min(needed[k], share)
                room -= widths[k]
            for k, label, _ in labels:
                label.configure(wraplength=max(px(40), round(widths[k])))
        fit()
        self._tables.append(fit)
        self.text.picture(frame)
        self.text.line("", formulas=False)

    def _picture(self, caption, name):
        try:
            image = tk.PhotoImage(master=self, file=str(manual.FOLDER / name))
        except tk.TclError:
            self.text.line(f"[picture: {caption}]", "muted", formulas=False)
            return
        room, large = self.text.winfo_width() - self.look.px(2 * 22 + 16), round(self.look.scale - 0.25)
        if large > 1 and image.width() * large <= room:          # Tk can change the size of pictures only by whole numbers
            image = image.zoom(large)
        elif image.width() > 1.4 * max(room, 300):
            image = image.subsample(-(-image.width() // max(room, 300)))
        self._images.append(image)
        label = tk.Label(self.text, image=image, background=FAINT, padx=1, pady=1)
        self.text.picture(label)
        self.text.line("", formulas=False)
        if caption:
            self.text.line(caption, "muted", formulas=False)

    # -- search ---------------------------------------------------------------------------------
    def search(self):
        words = self.wanted.get().lower().split()
        if not words:
            return
        self.opened()
        found = []
        for name in manual.FILES:
            title = heading = ""
            mark = ""
            for kind, *e in manual.load(name):
                if kind == "head":
                    if e[0] == 1:
                        title = manual.plain(e[1])
                    heading, mark = manual.plain(e[1]), manual.anchor(e[1])
                content = " ".join(manual.plain(x) for x in ([e[1]] if kind == "head" else [e[0]] if kind in ("par", "note", "code") else [t for _, _, t in e[0]] if kind == "list" else
                                                             [c for row in [e[0]] + e[1] for c in row] if kind == "table" else []))
                if all(w in content.lower() for w in words):
                    found.append((f"{name}#{mark}", title, heading, content))
        text = self.text
        text.clear()
        text.configure(state=tk.NORMAL)
        text.line(f"“{self.wanted.get()}”: {len(found)} place{'s' if len(found) != 1 else ''}", "large", formulas=False)
        for target, title, heading, content in found[:80]:
            self._spans(f"[{title}{' – ' + heading if heading != title else ''}]({target})".replace("|", " "), "bold")
            text.line("", formulas=False)
            at = max(0, content.lower().find(words[0]) - 80)
            text.line(("…" if at else "") + content[at:at + 260] + ("…" if len(content) > at + 260 else ""), "bullet", formulas=False)
        text.done()
        text.yview_moveto(0)
        if self._now is not None:
            self._past.append(self._now)
            self.back_button.configure(state=tk.NORMAL)
        self._now = None


class LicenseWindow(tk.Toplevel):
    """The texts of the licenses of the program, of the libraries, of Python and Tk."""

    def __init__(self, app):
        super().__init__(app.root, background=PAPER)
        px = app.look.px
        self.title("Licenses")
        self.geometry(f"{px(860)}x{px(660)}")
        frame, text = rich(self, app.look, padx=px(26), pady=px(18))
        frame.pack(fill=tk.BOTH, expand=True)
        self.text, every = text, licenses.texts(str(self.tk.globalgetvar("tk_library")))
        text.clear()
        text.line("Licenses", "title", formulas=False)
        for names, _ in every:
            text.line("•  " + ", ".join(names), "bullet", formulas=False)
        for names, words in every:
            text.line(", ".join(names), "head", formulas=False)
            text.write(words + "\n", "code", formulas=False)
        text.done()
        text.focus_set()
        self.bind("<Escape>", lambda _e: self.destroy())


class AboutPage(Page):
    """Version, author, links, citation, and what the program runs on."""

    def __init__(self, parent, app):
        super().__init__(parent, app)
        look, px = self.look, self.look.px
        frame, text = scrolled(self, lambda f, **o: Rich(f, look, **o), look, padx=px(44), pady=px(28))
        self.keyboard = text
        frame.configure(background=PAPER)
        frame.pack(fill=tk.BOTH, expand=True)
        text.configure(state=tk.NORMAL)
        head = tk.Frame(text, background=PAPER)
        logo = Board(head, look, lambda s: paint_logo(s, 84), width=84, height=84, menu=False)
        logo.pack(side=tk.LEFT, padx=(0, px(20)))
        side = tk.Frame(head, background=PAPER)
        side.pack(side=tk.LEFT)
        tk.Label(side, text=version.APP_NAME, background=PAPER, foreground=INK, font=look.fonts["large"]).pack(anchor="w")
        tk.Label(side, text=f"Version {version.__version__}, {version.DATE}", background=PAPER, foreground=MUTED, font=look.fonts["normal"]).pack(anchor="w", pady=(px(2), px(8)))
        tk.Label(side, text=version.DESCRIPTION + ".", background=PAPER, foreground=INK, font=look.fonts["normal"], wraplength=px(620), justify="left").pack(anchor="w")
        text.picture(head)
        text.line("", formulas=False)

        text.line("Author and links", "head", formulas=False)
        text.line(f"{version.AUTHOR}, {version.AFFILIATION}", formulas=False)
        table = tk.Frame(text, background=PAPER)
        for r, (name, words, address) in enumerate((
                ("Program on GitHub", version.GITHUB_URL.replace("https://", ""), version.GITHUB_URL),
                ("Website of the author", version.AUTHOR_LINK_TEXT, version.AUTHOR_URL),
                ("ORCID", version.ORCID_URL.rsplit("/", 1)[-1], version.ORCID_URL),
                ("Report a problem", "GitHub issues", version.ISSUES_URL),
                ("Documentation", "open the page Documentation (F1)", lambda: app.open_page("manual")))):
            tk.Label(table, text=name, background=PAPER, foreground=MUTED, font=look.fonts["normal"]).grid(row=r, column=0, sticky="w", padx=(0, px(26)), pady=px(2))
            link(table, look, words, address).grid(row=r, column=1, sticky="w", pady=px(2))
        text.picture(table)
        text.line("", formulas=False)

        text.line("The article", "head", formulas=False)
        text.line(f"The program is supplementary to: {version.ARTICLE}", formulas=False)
        text.line("The names of steps, sections, theorems and figures in the program are those of the article. The page Documentation → The program and the article shows what belongs "
                  "to which section.", formulas=False)

        text.line("How to cite the program", "head", formulas=False)
        for line in version.CITATION.split("\n"):
            text.line(line, "code", formulas=False)
        text.line("", "muted", formulas=False)
        row = tk.Frame(text, background=PAPER)
        button(row, "Copy the citation (BibTeX)", lambda: self._copy(version.CITATION, "The citation was copied.")).pack(side=tk.LEFT)
        text.picture(row)
        text.line("", formulas=False)

        text.line("What is new in this version", "head", formulas=False)
        for line in news():
            text.write("•  ", "bullet", formulas=False)
            for style, piece, _ in manual.spans(line):
                text.write(piece, *((f"span_{style}",) if style else ()), "bullet", formulas=False)
            text.line("", formulas=False)

        text.line("This installation", "head", formulas=False)
        for name, value in self.system():
            text.write(name + "\t", "facts", formulas=False)
            text.line(value, "facts", formulas=False)
        row = tk.Frame(text, background=PAPER)
        button(row, "Copy these data", lambda: self._copy("\n".join(f"{a}: {b}" for a, b in self.system()), "The data of the installation were copied."),
               "Useful for the report of a problem.").pack(side=tk.LEFT)
        text.picture(row)
        text.line("", formulas=False)

        text.line("License", "head", formulas=False)
        text.line(f"© {version.YEAR} {version.AUTHOR}. The program is released under the {version.LICENSE}. It uses python-flint with FLINT, GMP and MPFR, SymPy, mpmath, Python and Tk, "
                  "which have licenses of their own.", formulas=False)
        row = tk.Frame(text, background=PAPER)
        button(row, "License texts", lambda: LicenseWindow(app), "The licenses of the program and of everything it contains.").pack(side=tk.LEFT)
        text.picture(row)
        text.line("", formulas=False)
        text.done()

    @staticmethod
    def system():
        return [("Version of the program", version.__version__), ("Inner loop of Step 4", native.text()), ("Python", f"{sys.version.split()[0]} ({platform.architecture()[0]})"),
                ("Tk", str(tk.Tcl().call("info", "patchlevel"))), ("python-flint", flint.__version__), ("System", platform.platform()),
                ("Form", "executable" if getattr(sys, "frozen", False) else "source code")]

    def _copy(self, text, message):
        self.clipboard_clear()
        self.clipboard_append(text)
        self.app.say(message)


def news():
    """The entries of the change log for this version."""
    path = manual.FOLDER.parent / "CHANGELOG.md"
    if not path.exists():
        return ["See the change log on GitHub."]
    text = path.read_text(encoding="utf-8")
    found = re.search(rf"^## \[{re.escape(version.__version__)}\].*?$(.*?)(?=^## \[|\Z)", text, re.M | re.S)
    entries = []
    for line in (found[1] if found else "").split("\n"):
        if re.match(r"^- ", line):
            entries.append(line[2:])
        elif line.startswith("  ") and line.strip() and entries:
            entries[-1] += " " + line.strip()
    return entries or ["See the change log on GitHub."]
