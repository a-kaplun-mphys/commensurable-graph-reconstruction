"""The surface of painting.py in the window: a canvas which counts in pixels of 1/96 inch, on every screen."""
import math
import tkinter as tk
from tkinter import filedialog, messagebox

from ..painting import FAINT, INK, PAPER, Sheet


class Board(tk.Canvas):
    """``paint(surface)`` paints the picture; it is called when the size changes and by ``draw``. The menu of the right mouse button saves the picture."""

    def __init__(self, parent, look, paint=None, background=PAPER, menu=True, name="picture", **options):
        for key in ("width", "height"):
            if key in options:
                options[key] = look.px(options[key])
        super().__init__(parent, background=background, highlightthickness=0, **options)
        self.look, self.paint, self.name = look, paint, name
        self.offset = (0.0, 0.0)                                 # added to all coordinates: for many pictures on one canvas
        self.whole = None                                        # (width, height) of the picture if the canvas shows only a part of it
        self.bindtags(("Board", *self.bindtags()))               # whatever a page does with a click, it gives the picture the keyboard
        self.bind_class("Board", "<Button-1>", lambda e: e.widget.focus_set())
        if paint is not None:
            self.bind("<Configure>", lambda _e: self.draw())
        if menu:
            self.bind("<Button-3>", self._menu)
            self.bind("<Button-2>", self._menu)

    # -- size and events in pixels of 1/96 inch ----------------------------------------
    @property
    def width(self):
        return self.whole[0] if self.whole else self.winfo_width() / self.look.scale

    @property
    def height(self):
        return self.whole[1] if self.whole else self.winfo_height() / self.look.scale

    def point(self, event):
        """The place of a mouse event."""
        return self.canvasx(event.x) / self.look.scale, self.canvasy(event.y) / self.look.scale

    def draw(self):
        self.delete("all")
        if self.winfo_width() > 50 and self.paint is not None:
            self.paint(self)

    # -- what painting.py uses -----------------------------------------------------------
    def _at(self, *coordinates):
        k, (dx, dy) = self.look.scale, self.offset
        return [(c + (dy if i % 2 else dx)) * k for i, c in enumerate(coordinates)]

    def _dash(self, dash):
        return tuple(max(1, round(e * self.look.scale)) for e in dash) if dash else ()

    def line(self, points, color=INK, width=1.0, dash=None, smooth=False, arrow=False, round_ends=False):
        k = self.look.scale
        return self.create_line(*self._at(*[c for p in points for c in p]), fill=color, width=width * k, dash=self._dash(dash), smooth=smooth,
                                capstyle=tk.ROUND if round_ends else tk.BUTT, arrow=tk.LAST if arrow else tk.NONE, arrowshape=(6 * k, 7 * k, 3 * k))

    def circle(self, x, y, r, fill=None, outline=None, width=1.0, dash=None):
        return self.create_oval(*self._at(x - r, y - r, x + r, y + r), fill=fill or "", outline=outline or "", width=width * self.look.scale, dash=self._dash(dash))

    def box(self, x0, y0, x1, y1, fill=None, outline=None, width=1.0, radius=0, dash=None):
        options = {"fill": fill or "", "outline": outline or "", "width": width * self.look.scale, "dash": self._dash(dash)}
        r = min(radius, (x1 - x0) / 2, (y1 - y0) / 2)
        if r < 1:
            return self.create_rectangle(*self._at(x0, y0, x1, y1), **options)
        corners = (x0 + r, y0, x0 + r, y0, x1 - r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y0 + r, x1, y1 - r, x1, y1 - r, x1, y1, x1 - r, y1, x1 - r, y1, x0 + r, y1, x0 + r, y1,
                   x0, y1, x0, y1 - r, x0, y1 - r, x0, y0 + r, x0, y0 + r, x0, y0)
        return self.create_polygon(*self._at(*corners), smooth=True, **options)

    def text(self, x, y, text, color=INK, font="normal", anchor="center"):
        return self.create_text(*self._at(x, y), text=text, fill=color, font=self.look.fonts[font], anchor=anchor, justify="center" if anchor in ("center", "n", "s") else "left")

    def measure(self, text, font="normal"):
        return self.look.fonts[font].measure(text) / self.look.scale

    # -- the picture as a file -------------------------------------------------------------
    def sheet(self, wide=1.0):
        """The same picture on a sheet. It is only as large as the picture needs, so that a legend is not far away from a small graph in a large window."""
        def painted(width, height):
            sheet = Sheet(width, height, wide)
            self.paint(sheet)
            return sheet

        def drawn(sheet):
            """The length of all lines, without the line between two pictures."""
            return sum(math.dist(p, q) for kind, *e in sheet.items if kind == "line" and e[1] != FAINT for p, q in zip(e[0], e[0][1:]))

        best = painted(self.width, self.height)
        length, count = drawn(best), len(best.items)
        for smallest, size in ((160, lambda x: (best.width, x)), (420, lambda x: (x, best.height))):         # first the height, then the width
            low, high = smallest, best.height if smallest == 160 else best.width
            while high - low > 10:
                now = painted(*size((low + high) / 2))
                if len(now.items) == count and abs(drawn(now) - length) <= 0.002 * length:
                    best, high = now, (low + high) / 2
                else:
                    low = (low + high) / 2
        return best

    def svg(self):
        """The picture as SVG, without the empty border."""
        sheet = self.sheet()
        return sheet.svg(part=sheet.extent(12))

    def _menu(self, event):
        if self.paint is None:
            return
        menu = tk.Menu(self, tearoff=0)
        menu.add_command(label="Save the picture…", command=self.save)
        menu.add_command(label="Copy as TikZ (for LaTeX)", command=self.copy_tikz)
        menu.tk_popup(event.x_root, event.y_root)

    def save(self):
        name = filedialog.asksaveasfilename(parent=self, defaultextension=".svg", initialfile=f"{self.name}.svg",
                                            filetypes=[("SVG picture", "*.svg"), ("TikZ picture for LaTeX", "*.tex")])
        if name:
            write_file(self, name, self.sheet(1.2).tikz() if name.lower().endswith(".tex") else self.svg())

    def copy_tikz(self):
        self.clipboard_clear()
        self.clipboard_append(self.sheet(1.2).tikz())


def write_file(parent, name, text):
    """Writes a text file; a problem is shown."""
    try:
        with open(name, "w", encoding="utf-8") as handle:
            handle.write(text)
        return True
    except OSError as error:
        messagebox.showerror("Save", str(error), parent=parent)
        return False
