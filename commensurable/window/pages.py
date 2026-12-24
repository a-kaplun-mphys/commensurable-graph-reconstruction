"""The pages of the window which show the graph, the procedure and its results."""
import math
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .. import graphs, notation, painting, report
from ..details import details_of, details_text
from ..painting import CHOSEN, FAINT, MUTED, PAPER
from ..procedure import RELATION, SHORT_RELATION, edges_text, found_as, method_text, number_text, order_text, search_text, step_name, theorem_text
from .board import Board, write_file
from .panels import button
from .rich import rich
from .theme import BAD, GOOD, INK, LINE, NEW, PALE, SOFT, Tooltip, note, open_link, reveal, scrolled

CELL = (300, 236)                      # the smallest size of a picture in the page "All graphs"
FLOW_TIPS = {
    "D": "The boundary response: the pulses M_j(γ', γ) which arrive at γ' at the time (j+1)h after a unit pulse was sent from γ. Nothing else is used.",
    "R1": "Step 1. The pulses give the space ℋ of the values of the waves at the vertices, the operator A of the random walk, the total length and the vertices next to the "
          "boundary. A found vertex is a vector with the norm squared 1/valence.",
    "P": "Step 2. If a found vertex has exactly one open edge, the rest of its equation is the vector of the next vertex.",
    "C": "Step 3. The numbers F(k): pulses between found vertices through the unknown part. If edges between found vertices explain all of them, the graph is found. "
         "If not, there are hidden vertices.",
    "L": "Step 4. The unknown part is built outwards from the found vertices, layer by layer. The pulses F(2j−2) and F(2j−1) go j steps into it and back, so they test the "
         "layer j at once.",
    "E": "All graphs with the given response, if the search comes to its end (Theorem 1). Vertices of valence two are suppressed.",
    "S": "Leaf peeling. The response without the reflections at the boundary is the scattering matrix. Its first terms give the lengths of the boundary edges, the valences of "
         "their ends, and which of them have a common end.",
    "Q": "A sheaf is a vertex all of whose edges except one are boundary edges. It is removed, and the scattering matrix is recalculated for the smaller graph.",
    "K": "Every vertex reached has at least two edges which are not found: leaf peeling cannot go on. The recalculated data are given to Steps 3 and 4 of the article."}


class Page(ttk.Frame):
    """A page of the window. ``refresh`` shows the present state, ``opened`` is called when the page comes to the front."""

    def __init__(self, parent, app):
        super().__init__(parent, style="Paper.TFrame")
        self.app, self.look = app, app.look

    def toolbar(self):
        bar = tk.Frame(self, background=PALE, padx=self.look.px(10), pady=self.look.px(6))
        bar.pack(fill=tk.X)
        return bar

    def hint(self, surface, text, font="normal"):
        surface.text(surface.width / 2, surface.height / 2, text, MUTED, font)

    def refresh(self):
        pass

    def opened(self):
        pass


# ---------------------------------------------------------------------- the given graph
class GraphPage(Page):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        px, bar = self.look.px, self.toolbar()
        self.title = tk.Label(bar, background=PALE, foreground=INK, font=self.look.fonts["bold"], anchor="w")
        self.title.pack(side=tk.LEFT)
        self.place = tk.Label(bar, background=PALE, foreground=MUTED, font=self.look.fonts["small"], anchor="w")
        self.place.pack(side=tk.LEFT, padx=px(10))
        self.points, self.lengths, self.names = tk.BooleanVar(value=False), tk.BooleanVar(value=True), tk.BooleanVar(value=True)
        button(bar, "Save picture…", lambda: self.board.save(), "SVG, or TikZ for LaTeX (also with the right mouse button in every picture).").pack(side=tk.RIGHT)
        self.tools = [button(bar, "Arrange again", self.arrange, "Another picture of the same graph.")]
        self.tools[0].pack(side=tk.RIGHT, padx=px(6))
        for text, variable, tip in (("names", self.names, "Show the names of the vertices."), ("lengths", self.lengths, "Show the lengths of the edges."),
                                    ("subdivided", self.points, "Show the points of the subdivided graph: every edge is divided into edges of length h.")):
            box = ttk.Checkbutton(bar, text=text, variable=variable, command=self.draw)
            box.pack(side=tk.RIGHT, padx=(px(8), 0))
            Tooltip(box, tip)
            self.tools.append(box)
        self.board = Board(self, self.look, self.paint, menu=False, name="graph")
        self.board.pack(fill=tk.BOTH, expand=True)
        self.board.bind("<ButtonPress-1>", self._press)
        self.board.bind("<B1-Motion>", self._move)
        self.board.bind("<ButtonRelease-1>", self._release)
        self.board.bind("<Button-3>", self._menu)
        self._fit = self._held = self._drag = None
        self._moved, self.picked = False, []

    def refresh(self):
        self.picked = []
        model = self.app.model
        self.title.configure(text=model.title or ("Graph" if model.edges or model.types else "New graph"))
        for widget in self.tools:
            widget.configure(state=tk.DISABLED if model.response is not None else tk.NORMAL)
        self.place.configure(text=model.place)
        self.draw()

    def draw(self):
        self.board.draw()

    def paint(self, s):
        model, panel = self.app.model, self.app.editor
        if model.response is not None:
            self._paint_response(s)
            return
        if not model.positions:
            self.hint(s, "Add vertices and edges at the left side, choose an example, or make a random graph.")
            return
        edges = model.integer_edges()
        texts = [number_text(e[2]) for e in model.edges]
        finer = self.app.finer_step()
        if self.points.get() and finer > 1:
            edges = [(a, b, n * finer) for a, b, n in edges]
        fit = painting.paint_given(s, edges, model.positions, texts, {v: model.kinds[v] for v in model.listed}, model.hidden(), model.wrong, model.unfinished,
                                   set(panel.selected_vertices()) | set(self.picked), set(panel.selected_edges()), self._held, self.points.get(), self.lengths.get(), self.names.get())
        if s is self.board:
            self._fit = fit

    def _paint_response(self, s):
        run = self.app.model.response
        s.text(s.width / 2, 30, "Only the response is given", INK, "head")
        s.text(s.width / 2, 56, f"Boundary: {', '.join(map(notation.name, run.boundary[:12]))}. These numbers are all that is known. Press Reconstruct (F5).", MUTED, "small")
        painting.paint_response(s, run, run.boundary[0], box=(0, 70, s.width, s.height))

    def arrange(self):
        model = self.app.model
        if model.edges:
            model.remember()
            model.arrange(again=True)
            self.app.places_moved()

    # -- the mouse ------------------------------------------------------------------------
    def _vertex_at(self, event):
        if self._fit is None or self.app.model.response is not None:
            return None
        x, y = self.board.point(event)
        near = [(math.dist(self._fit(p), (x, y)), v) for v, p in self.app.model.positions.items()]
        best = min(near, default=(99, None))
        return best[1] if best[0] < 14 else None

    def _edge_at(self, event):
        model, (x, y) = self.app.model, self.board.point(event)
        if self._fit is None or not model.edges:
            return None
        lines = painting.curves(model.integer_edges(), model.positions)
        best = min(((min(math.dist(self._fit(p), (x, y)) for p in line), i) for i, line in enumerate(lines)), default=(99, None))
        return best[1] if best[0] < 9 else None

    def _press(self, event):
        self._drag, self._moved = self._vertex_at(event), False
        if self._drag is not None:
            self._held = self._fit

    def _move(self, event):
        if self._drag is not None:
            model = self.app.model
            if not self._moved:
                model.remember()
            self._moved = True
            model.positions[self._drag] = self._held.back(*self.board.point(event))
            model.loose.discard(self._drag)
            self.draw()

    def _release(self, _event):
        v, self._drag, self._held = self._drag, None, None
        if v is not None and self._moved:
            self.app.places_moved()
        elif v is not None:
            self.pick(v)
        else:
            self.picked = []
            self.draw()

    def pick(self, v):
        """The first and the second vertex clicked are the ends of the next edge."""
        self.picked = (self.picked + [v])[-2:]
        self.app.editor.pick(*self.picked)
        self.draw()
        if len(self.picked) == 2:
            self.picked = []

    def _menu(self, event):
        """Commands for the vertex or the edge under the mouse."""
        app, model = self.app, self.app.model
        menu, v, i = tk.Menu(self, tearoff=0), self._vertex_at(event), None
        if v is not None:
            name = notation.name(v)
            if model.kinds[v] == graphs.INTERIOR:
                menu.add_command(label=f"Attach a boundary edge at {name}", command=lambda: self._attach(v))
            menu.add_command(label=f"Delete {name}", command=lambda: app.editor.delete_vertices([v]))
            menu.add_separator()
        else:
            i = self._edge_at(event) if model.response is None else None
            if i is not None:
                a, b, _, text = model.edges[i]
                menu.add_command(label=f"Edge {notation.name(a)}–{notation.name(b)}, length {text}: select", command=lambda: self._select_edge(i))
                menu.add_command(label="Delete this edge", command=lambda: self._delete_edge(i))
                menu.add_separator()
        menu.add_command(label="Save the picture…", command=self.board.save)
        menu.add_command(label="Copy as TikZ (for LaTeX)", command=self.board.copy_tikz)
        menu.tk_popup(event.x_root, event.y_root)

    def _attach(self, v):
        self.app.editor.add_edge(self.app.model.next_name(graphs.BOUNDARY), v)

    def _select_edge(self, i):
        panel = self.app.editor
        self.app.left.select(0)
        panel.select_edge(i)

    def _delete_edge(self, i):
        self.app.model.remember()
        del self.app.model.edges[i]
        self.app.changed()


# ---------------------------------------------------------------------- the procedure step by step
class StepsPage(Page):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        px = self.look.px
        self.scheme = Board(self, self.look, self._paint_scheme, height=78, name="scheme")
        self.scheme.pack(fill=tk.X)
        self.scheme.configure(cursor="hand2")
        self.scheme.bind("<Motion>", lambda e: self._tip(self._box_at(e)))
        self.scheme.bind("<Leave>", lambda _e: self._tip(None))
        self.scheme.bind("<Button-1>", lambda e: self._go_to(self._box_at(e)))
        self._boxes, self._shown, self._window = [], None, None
        bar = tk.Frame(self, background=PALE, padx=px(10), pady=px(7))
        bar.pack(side=tk.BOTTOM, fill=tk.X)
        button(bar, "◀", lambda: app.move(-1), "The step before (←).", width=3).pack(side=tk.LEFT)
        button(bar, "▶", lambda: app.move(1), "The next step (→).", width=3).pack(side=tk.LEFT, padx=(px(3), px(8)))
        self.play_button = button(bar, "Play", self.play, "All steps one after another.", width=6)
        self.play_button.pack(side=tk.LEFT)
        self.slider = ttk.Scale(bar, from_=0, to=1, orient=tk.HORIZONTAL, command=self._slid)
        self.slider.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=px(12))
        self.label = tk.Label(bar, background=PALE, foreground=INK, font=self.look.fonts["ui"], width=25, anchor="w")
        self.label.pack(side=tk.LEFT)
        tk.Label(bar, text="graph", background=PALE, foreground=INK).pack(side=tk.LEFT, padx=(px(6), px(4)))
        self.graph_box = ttk.Combobox(bar, state="readonly", width=9)
        self.graph_box.pack(side=tk.LEFT)
        self.graph_box.bind("<<ComboboxSelected>>", lambda _e: app.choose(self.graph_box.current()))
        body = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        body.pack(fill=tk.BOTH, expand=True)
        picture, side = ttk.Frame(body, style="Paper.TFrame"), ttk.Frame(body, style="Paper.TFrame")
        body.add(picture, weight=3)
        body.add(side, weight=2)
        self.board = Board(picture, self.look, self._paint_step, width=540, height=300, name="step")
        self.board.pack(fill=tk.BOTH, expand=True)
        head = tk.Frame(side, background=PAPER, padx=px(10), pady=px(6))
        head.pack(fill=tk.X)
        box = ttk.Checkbutton(head, text="every detail", variable=app.detailed, command=self.refresh, style="Paper.TCheckbutton")
        box.pack(side=tk.RIGHT)
        Tooltip(box, "What is used, computed, found and checked in this step, with all numbers. The page Details contains the whole record, with the choices which were rejected.")
        self.used = Board(head, self.look, self._paint_used, height=24, width=250, menu=False)
        self.used.pack(side=tk.LEFT, fill=tk.X, expand=True)
        table = ttk.Frame(side, style="Paper.TFrame", padding=(px(10), 0, px(10), px(8)))
        table.pack(side=tk.BOTTOM, fill=tk.X)
        ttk.Label(table, text="Vertices found", style="Paper.TLabel").pack(anchor="w", pady=(px(4), px(3)))
        frame, self.table = scrolled(table, ttk.Treeview, self.look, horizontal=True, columns=("name", "valence", "open", "distance"), show="headings", height=6)
        frame.configure(width=px(340), height=self.table.winfo_reqheight() + px(13))
        frame.grid_propagate(False)                              # a long list of distances must not push the picture aside
        frame.pack(fill=tk.X)
        for column, text, width in (("name", "vertex", 56), ("valence", "valence", 68), ("open", "open edges", 96), ("distance", "distances d(γ, v)", 110)):
            self.table.heading(column, text=text, anchor="w" if column == "distance" else "center")
            self.table.column(column, width=px(width), anchor="w" if column == "distance" else "center", stretch=column == "distance")
        self.table.tag_configure("new", foreground=NEW)
        frame, self.text = rich(side, self.look, width=44, height=8)
        frame.configure(background=PAPER)
        frame.pack(fill=tk.BOTH, expand=True)
        self._playing = None

    # -- pictures -------------------------------------------------------------------------
    def _paint_scheme(self, s):
        solution = self.app.current
        kinds = [step.kind for step in solution.found.steps] if solution else []
        method = self.app.run.method if solution else self.app.method_key()
        boxes = painting.paint_scheme(s, method, kinds, self.app.step)
        if s is self.scheme:
            self._boxes = boxes

    def _paint_step(self, s):
        app, solution = self.app, self.app.current
        if solution is None:
            self.hint(s, "Press Reconstruct (F5)." if app.run is None else "The search was stopped." if app.run.status == "stopped" else "There is no such graph.")
            return
        painting.paint_step(s, app.run, solution, app.step, app.places[app.solution])

    def _paint_used(self, s):
        solution = self.app.current
        if solution is None:
            return
        step, x = solution.found.steps[self.app.step], 0
        labels = (("amplitudes: response", step.amplitudes), ("times: eikonals" if self.app.run.method == "space" else "times: arrivals", step.times))
        if sum(s.measure(label, "small") + 22 for label, _ in labels) > s.width:
            labels = [(label.partition(":")[0], on) for label, on in labels]
        for label, on in labels:
            width = s.measure(label, "small") + 16
            s.box(x, 2, x + width, 21, SOFT if on else "#f2f4f7", radius=5)
            s.text(x + width / 2, 11.5, label, painting.FOUND if on else LINE, "small")
            x += width + 6

    # -- the scheme --------------------------------------------------------------------------
    def _box_at(self, event):
        x, _ = self.scheme.point(event)
        return next((key for a, b, key in self._boxes if a <= x <= b), None)

    def _tip(self, key):
        if key == self._shown:
            return
        self._shown = key
        if self._window is not None:
            self._window.destroy()
            self._window = None
        if key is not None:
            x = next(a for a, _, k in self._boxes if k == key)
            self._window = note(self.scheme, FLOW_TIPS[key], self.scheme.winfo_rootx() + x * self.look.scale, self.scheme.winfo_rooty() + self.scheme.winfo_height() + 2)

    def _go_to(self, key):
        """A click on a box shows its first step."""
        solution = self.app.current
        if solution is None or key is None:
            return
        kinds = ["C" if s.kind == "C?" else s.kind for s in solution.found.steps]
        place = 0 if key == "D" else len(kinds) - 1 if key == "E" else kinds.index(key) if key in kinds else None
        if place is not None:
            self.app.go(place)

    # -- moving --------------------------------------------------------------------------------
    def _slid(self, value):
        solution = self.app.current
        if solution is not None:
            step = max(0, min(len(solution.found.steps) - 1, round(float(value))))
            if step != self.app.step:
                self.app.go(step, slide=False)

    def play(self):
        if self._playing is not None:
            self.pause()
            return
        solution = self.app.current
        if solution is None:
            return
        if self.app.step >= len(solution.found.steps) - 1:
            self.app.go(0)
        self.play_button.configure(text="Pause")
        self._playing = self.after(1300, self._tick)

    def _tick(self):
        solution = self.app.current
        if solution is None or self.app.step >= len(solution.found.steps) - 1:
            self.pause()
            return
        self.app.move(1)
        self._playing = self.after(1700, self._tick)

    def pause(self):
        if self._playing is not None:
            self.after_cancel(self._playing)
        self._playing = None
        self.play_button.configure(text="Play")

    def list_graphs(self):
        """The box with the numbers of the graphs."""
        run = self.app.run
        number = len(run.solutions) if run else 0
        self.graph_box.configure(values=[f"{k + 1} of {number}" for k in range(min(number, 500))])
        self.graph_box.set(f"{self.app.solution + 1} of {number}" if number else "")

    # -- texts -----------------------------------------------------------------------------------
    def refresh(self, slide=True):
        app, solution, text = self.app, self.app.current, self.text
        for board in (self.scheme, self.board, self.used):
            board.draw()
        self.list_graphs()
        self.table.delete(*self.table.get_children())
        text.clear()
        text.configure(state=tk.NORMAL)
        if solution is None:
            self.label.configure(text="")
            text.line("The steps appear here after the reconstruction (F5).", "muted", formulas=False)
            text.done()
            return
        found = solution.found
        step = found.steps[app.step]
        if slide:
            self.slider.configure(to=max(len(found.steps) - 1, 1))
            self.slider.set(app.step)
        self.label.configure(text=f"{step_name(step)}   ({app.step + 1} of {len(found.steps)})")
        text.line(step.title, "title")
        if app.detailed.get():
            for item in details_of(app.run).of_step(solution, app.step):
                text.line(item.title + (f"  –  {item.result}" if item.result else ""), "item")
                text.parts(item)
        else:
            for line in step.lines:
                text.line(line)
            if step.table:
                size = max(len(v) for v in step.table.values())
                text.line(f"The numbers F(k) = 2^(k+1)Φ(k) of the unknown part, k = {step.first} … {step.first + size - 1}; the pulse passes k+1 unknown points:", "muted")
                rows = list(step.table.items())[:21]
                if size < len(rows) <= 6:
                    text.table(["k"] + [f"F({a},{b})" for (a, b), _ in rows], [[str(step.first + i)] + [report.minus(v[i]) for _, v in rows] for i in range(size)])
                else:
                    text.table(["k"] + [str(step.first + i) for i in range(size)], [[f"F({a},{b})"] + [report.minus(e) for e in v] for (a, b), v in rows])
            if app.step == len(found.steps) - 1:
                good = all(c.passed for c in solution.checks)
                text.line("")
                text.write("✓ " if good else "✗ ", "ok" if good else "bad", formulas=False)
                text.line("The graph is complete. " + ("Its response is the given one, see the page Result." if good else "A CHECK FAILED, see the page Result."), formulas=False)
        text.done()
        opened = found.open[app.step]
        rows = [v for v in found.birth if v in found.distance and found.birth[v] <= app.step]
        font = self.look.fonts["ui"]
        widest = font.measure(self.table.heading("distance", "text")) + self.look.px(14)
        for v in sorted(rows, key=graphs._natural):
            distances = "   ".join(f"{notation.name(g)}: {app.run.measure(t)}" for g, t in zip(app.run.boundary, found.distance[v]))
            widest = max(widest, font.measure(distances) + self.look.px(14))
            self.table.insert("", tk.END, values=(notation.name(v), found.valence[v], opened.get(v, 0), distances), tags=("new",) if found.birth[v] == app.step else ())
        self.table.column("distance", minwidth=widest, width=widest)


# ---------------------------------------------------------------------- the whole record
class DetailsPage(Page):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        px, bar = self.look.px, self.toolbar()
        tk.Label(bar, text="Every step: what is used, computed, found and checked.", background=PALE, foreground=INK).pack(side=tk.LEFT)
        button(bar, "Save the record…", self.save, "The whole record with all numbers as a text file.").pack(side=tk.RIGHT)
        button(bar, "Refresh", lambda: self.fill(True), "Take over what the running search has done since.").pack(side=tk.RIGHT, padx=px(6))
        button(bar, "Way to the graph", self.show_way, "Opens the choices which lead to the graph chosen.").pack(side=tk.RIGHT)
        body = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        body.pack(fill=tk.BOTH, expand=True)
        frame, self.tree = scrolled(body, ttk.Treeview, self.look, columns=("result",), show="tree headings", selectmode="browse")
        self.keyboard = self.tree
        frame.configure(background=PAPER)
        self.tree.heading("#0", text="step", anchor="w")
        self.tree.heading("result", text="result", anchor="w")
        self.tree.column("#0", width=px(340), minwidth=px(150))
        self.tree.column("result", width=px(140), minwidth=px(80), stretch=False)
        body.add(frame, weight=2)
        self.side = ttk.PanedWindow(body, orient=tk.VERTICAL)
        body.add(self.side, weight=3)
        for status, color in (("good", GOOD), ("bad", BAD), ("same", LINE), ("open", NEW)):
            self.tree.tag_configure(status, foreground=color)
        self.tree.bind("<Configure>", self._columns)
        self.tree.bind("<<TreeviewOpen>>", lambda _e: self._open(self.tree.focus()))
        self.tree.bind("<<TreeviewSelect>>", lambda _e: self._show())
        frame, self.text = rich(self.side, self.look, width=52, height=14)
        frame.configure(background=PAPER)
        self.side.add(frame, weight=3)
        self.lower, self.board = scrolled(self.side, lambda f, **o: Board(f, self.look, self._paint, name="search", **o), self.look, horizontal=True, height=250)
        self._items, self._made_for, self.details, self._places = {}, None, None, []
        self.board.bind("<Button-1>", self._clicked)
        self.board.bind("<MouseWheel>", lambda e: self.board.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        for key, change in (("<Button-4>", -1), ("<Button-5>", 1)):
            self.board.bind(key, lambda _e, c=change: self.board.yview_scroll(c, "units"))

    def _columns(self, event):
        """Both columns share the width of the tree."""
        result = min(self.look.px(145), round(0.32 * event.width))
        self.tree.column("result", width=result)
        self.tree.column("#0", width=event.width - result)

    def has_record(self):
        run = self.app.run
        return run is not None and (run.space is not None if run.method == "space" else run.record.peeling is not None)

    def refresh(self):
        if self.app.pages.now is self:
            self.fill()
        else:
            self._made_for = None

    opened = refresh

    def fill(self, again=False):
        """The entries of the tree; the lower ones are made when they are opened."""
        run = self.app.run
        now = (id(run), run.status if run else "")
        if not again and now == self._made_for:
            return
        chosen = self._items.get(self.tree.focus())
        self._made_for = now
        self.tree.delete(*self.tree.get_children())
        self._items = {}
        self.details = details_of(run) if self.has_record() else None
        if self.details is None:
            self._show()
            return
        top = self._add("", self.details.items())
        keep = next((i for i in top if chosen is not None and self._items[i].title == chosen.title), None) or next(
            (i for i in top if self._items[i].key == "L" and self._items[i].node is not None), top[min(1, len(top) - 1)])
        for i in top:
            if self._items[i].key in ("R1", "S", "Q", "L"):
                self._open(i)
                self.tree.item(i, open=True)
        self.tree.focus(keep)
        self.tree.selection_set(keep)

    def _add(self, parent, items):
        out = []
        for item in items:
            i = self.tree.insert(parent, tk.END, text=notation.names(item.title), values=(notation.names(item.result),), tags=(item.status,) if item.status else ())
            self._items[i] = item
            if item.has_children:
                self.tree.insert(i, tk.END, text="…")
            out.append(i)
        return out

    def _open(self, i):
        """Makes the children of an entry when it is opened for the first time."""
        children = self.tree.get_children(i)
        if i in self._items and children and children[0] not in self._items:
            self.tree.delete(*children)
            self._add(i, self._items[i].children())

    def show_way(self):
        """Opens the entries which lead to the graph chosen."""
        solution = self.app.current
        if solution is None:
            return
        self.app.pages.select(self, keyboard=True)
        self.fill()
        self._go(solution.found.state.node)

    def _go(self, node):
        way, last = [], node
        while node is not None:
            way.append(node)
            node = node.parent
        place = next((i for i in self.tree.get_children() if self._items[i].key == ("L" if way else "C")), None)
        while place is not None:
            self._open(place)
            self.tree.item(place, open=True)
            deeper = next((i for i in self.tree.get_children(place) if i in self._items and self._items[i].node is not None
                           and any(self._items[i].node is node for node in way)), None)
            if deeper is None or self._items[place].node is last and last is not None:
                break
            place = deeper
        if place is not None:
            self.tree.focus(place)
            self.tree.selection_set(place)
            reveal(self.tree, place)

    def _show(self):
        text, item = self.text, self._items.get(self.tree.focus())
        text.clear()
        text.configure(state=tk.NORMAL)
        if item is None:
            text.line("The record appears here after the reconstruction (F5).", "muted", formulas=False)
        else:
            text.line(item.title, "title")
            if item.result:
                text.line(item.result[0].upper() + item.result[1:] + ".", item.status if item.status in ("ok", "bad") else "muted")
            text.parts(item)
        text.done()
        picture = item is not None and (item.node is not None or isinstance(item.key, tuple) and item.key[0] == "G" or item.key == "K" and self.app.current is not None)
        shown = str(self.lower) in self.side.panes()
        if picture and not shown:
            self.side.add(self.lower, weight=2)
        elif shown and not picture:
            self.side.forget(self.lower)
        if picture:
            self.after_idle(self.board.draw)

    def _paint(self, s):
        """The search as a tree, the partial graph of a choice in layers, or one of the graphs found."""
        app, item = self.app, self._items.get(self.tree.focus())
        if item is None:
            return
        inside = (0, 0, s.width, s.height)
        self._places = []
        if s is self.board:
            s.configure(scrollregion=(0, 0, 1, 1))
        if isinstance(item.key, tuple) and item.key[0] == "G" or item.key == "K":
            k = item.key[1] if item.key != "K" else app.solution
            solution = app.run.solutions[k]
            s.text(12, 14, f"Graph {k + 1}" if item.key != "K" else f"Where leaf peeling stops, on the graph {k + 1}", INK, "bold", "w")
            painting.paint_compared(s, app.run, solution.found.edges, app.places[k], None if item.key == "K" else solution.picture, (0, 18, s.width, s.height - 4), margin=40,
                                    found=solution.found)
        elif item.key == "L" or item.node is not None and not item.node.graph.nu:
            rows, layers = self.details.search_rows()
            width, height = painting.search_size(rows, layers)
            if s is self.board:
                k = self.look.scale
                s.configure(scrollregion=(0, 0, max(width, s.width) * k, max(height, s.height) * k), yscrollincrement=27 * k, xscrollincrement=20 * k)
            else:
                s.width, s.height = max(width, 200), height
            self._places = painting.paint_search(s, rows, layers, self.details.search_head(), app.current.found.state.node if app.current else None)
        elif item.node is not None:
            painting.paint_layers(s, app.run, item.node, inside)

    def _clicked(self, event):
        """A click on a choice in the tree of the search opens its entry."""
        x, y = self.board.point(event)
        node = next((key for (x0, y0, x1, y1), key in self._places if x0 <= x <= x1 and y0 <= y <= y1), None)
        if node is not None:
            self._go(node)

    def save(self):
        if not self.has_record():
            messagebox.showinfo("Save the record", "There is no record yet: press Reconstruct (F5).")
            return
        name = filedialog.asksaveasfilename(defaultextension=".txt", initialfile="record.txt", filetypes=[("Text files", "*.txt")])
        if name:
            write_file(self, name, details_text(self.app.run))


# ---------------------------------------------------------------------- the response and the distances
class ResponsePage(Page):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        px, bar = self.look.px, self.toolbar()
        tk.Label(bar, text="unit pulse sent from", background=PALE, foreground=INK).pack(side=tk.LEFT)
        self.source = tk.StringVar()
        self.box = ttk.Combobox(bar, textvariable=self.source, state="readonly", width=8)
        self.box.pack(side=tk.LEFT, padx=px(6))
        self.box.bind("<<ComboboxSelected>>", lambda _e: self.refresh())
        button(bar, "Save response…", app.save_response, "The numbers M_j as a file. It can be opened instead of a graph.").pack(side=tk.RIGHT)
        self.note = tk.Label(bar, background=PALE, foreground=MUTED, anchor="w")
        self.note.pack(side=tk.LEFT, padx=px(8), fill=tk.X, expand=True)
        split = ttk.PanedWindow(self, orient=tk.VERTICAL)
        split.pack(fill=tk.BOTH, expand=True)
        self.board = Board(split, self.look, self._paint, height=330, name="response")
        split.add(self.board, weight=4)
        frame, self.table = scrolled(split, ttk.Treeview, self.look, horizontal=True, columns=("time",), show="headings", height=7)
        split.add(frame, weight=1)
        self._again = (None, None)

    def _run(self):
        return self.app.run or self.app.model.response

    def refresh(self):
        run = self._run()
        self.table.delete(*self.table.get_children())
        if run is None:
            self.note.configure(text="")
            self.box.configure(values=())
            self.source.set("")
            self.table.configure(columns=("time",))
            self.table.heading("time", text="")
            self.board.draw()
            return
        self.box.configure(values=run.boundary)
        if self.source.get() not in run.boundary:
            self.source.set(run.boundary[0])
        self.note.configure(text=f"{len(run.pulses)} pulses for every pair.  Bars: given response" + ("; rings: graph found" if self.app.current else ""))
        self.board.draw()
        source, names = self.source.get(), run.boundary
        others = [source] + [g for g in names if g != source][:11]
        columns = ("time",) + tuple(f"c{k}" for k in range(len(others)))
        self.table.configure(columns=columns)
        self.table.heading("time", text="time")
        self.table.column("time", width=self.look.px(70), anchor="center", stretch=False)
        for column, g in zip(columns[1:], others):
            self.table.heading(column, text=f"M({notation.name(source)}, {notation.name(g)})")
            self.table.column(column, width=self.look.px(110), anchor="center", stretch=True)
        for j, row in enumerate(run.pulses[:400]):
            self.table.insert("", tk.END, values=[run.measure(j + 1)] + [report.minus(row[g, source]) for g in others])

    def _paint(self, s):
        run, solution = self._run(), self.app.current
        if run is None:
            self.hint(s, "The response is computed when the reconstruction starts (F5).")
            return
        again = None
        if solution is not None:
            if self._again[0] is not solution:
                self._again = (solution, graphs.pulses(solution.found.edges, run.boundary, len(run.pulses)))
            again = self._again[1]
        painting.paint_response(s, run, self.source.get() if self.source.get() in run.boundary else run.boundary[0], again)


class DistancesPage(Page):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.board = Board(self, self.look, self._paint, name="distances")
        self.board.pack(fill=tk.BOTH, expand=True)

    def refresh(self):
        self.board.draw()

    def _paint(self, s):
        if self.app.current is None:
            self.hint(s, "The distances appear here after the reconstruction (F5).")
        else:
            painting.paint_distances(s, self.app.run, self.app.current)


# ---------------------------------------------------------------------- the result
class ResultPage(Page):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        bar = self.toolbar()
        self.glue_box = ttk.Checkbutton(bar, text="Glue the points with equal waves (reduced graphs)", variable=app.glued, command=app.glue_changed)
        self.glue_box.pack(side=tk.LEFT)
        Tooltip(self.glue_box, "Points at which all waves from the boundary are equal can be glued without changing the response (Proposition 8). Two graphs related by gluing have "
                               "the same reduced graph.")
        button(bar, "Report", lambda: app.pages.select(app.report_page, keyboard=True), "The whole result as a document.").pack(side=tk.RIGHT)
        frame, self.text = rich(self, self.look, height=12)
        frame.configure(background=PAPER)
        frame.pack(side=tk.BOTTOM, fill=tk.X)
        self.board = Board(self, self.look, self._paint, name="result")
        self.board.pack(fill=tk.BOTH, expand=True)

    def _paint(self, s):
        app, run, solution = self.app, self.app.run, self.app.current
        if run is None:
            self.hint(s, "The comparison appears here after the reconstruction (F5).")
            return
        half, glued = s.width / 2, app.glued.get() and self._groups()
        s.line([(half, 16), (half, s.height - 16)], FAINT)
        if run.edges is not None:
            s.text(16, 18, "Given graph" + (", glued" if glued else ""), INK, "bold", "w")
            app.paint_graph(s, run.edges, app.model.positions, run.picture, (0, 24, half, s.height - 8), glued=glued)
        else:
            s.text(half / 2, s.height / 2, "Only the response was given.", MUTED)
        if solution is None:
            s.text(half * 1.5, s.height / 2, "Stopped." if run.status == "stopped" else "There is no such graph.", MUTED)
            return
        number = f" {app.solution + 1} of {len(run.solutions)}" if len(run.solutions) > 1 else ""
        s.text(half + 16, 18, "Graph found" + number + (", glued" if glued else ""), INK, "bold", "w")
        names = {v: f"{notation.name(v)} = {notation.name(w)}" for v, w in (solution.isometry or {}).items() if v not in run.boundary and v != w}
        app.paint_graph(s, solution.found.edges, app.places[app.solution], solution.picture, (half, 24, s.width, s.height - 8), names, glued, found=solution.found)

    def _groups(self):
        run, solution = self.app.run, self.app.current
        return any(p is not None and p.groups for p in (run.picture, solution.picture if solution else None))

    def refresh(self):
        run, solution, text = self.app.run, self.app.current, self.text
        self.glue_box.configure(state=tk.NORMAL if run is not None and self._groups() else tk.DISABLED)
        self.board.draw()
        text.clear()
        text.configure(state=tk.NORMAL)
        if run is not None:
            if solution is not None:
                text.line(RELATION[solution.relation], "item")
                for check in solution.checks:
                    text.write("✓ " if check.passed else "✗ ", "ok" if check.passed else "bad", "check", formulas=False)
                    text.line(check.text + ".", "check")
            text.line(search_text(run), "item")
            text.line(theorem_text(run))
            p, space = run.picture, run.space
            if p is not None and space is not None:
                text.line(f"The space ℋ_Γ{' (computed for the comparison)' if run.method != 'space' else ''} has dimension N = {space.N}. The subdivided graph has |V| = {p.size} "
                          f"interior vertices with {p.distinct} different vectors.", "muted")
            text.line(method_text(run), "muted")
            s = run.stats
            text.line(f"Step 4{order_text(run)}: {s.partial} partial graphs tested, {s.rejected} contradictions, {s.repeated} repetitions skipped; {run.seconds:.1f} s in all.", "muted")
        text.done()


# ---------------------------------------------------------------------- all graphs
class AllPage(Page):
    """Pictures of all graphs found, also while the search is running; only the visible ones are drawn."""

    def __init__(self, parent, app):
        super().__init__(parent, app)
        px, bar = self.look.px, self.toolbar()
        self.more_button = button(bar, "Find all graphs", app.find_all)
        self.more_button.pack(side=tk.LEFT)
        self.stop_button = button(bar, "Stop", app.stop, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=(px(4), px(10)))
        glue = ttk.Checkbutton(bar, text="glued", variable=app.glued, command=app.glue_changed)
        glue.pack(side=tk.RIGHT)
        Tooltip(glue, "Points with equal waves are glued. The graphs of one family have the same reduced graph (Proposition 8).")
        self.note = tk.Label(bar, background=PALE, foreground=INK, justify="left", anchor="w")
        self.note.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.note.bind("<Configure>", lambda e: self.note.configure(wraplength=max(200, e.width - 10)))
        bottom = tk.Frame(self, background=PALE, padx=px(10), pady=px(6))
        bottom.pack(side=tk.BOTTOM, fill=tk.X)
        self.buttons = [button(bottom, text, command, tip) for text, command, tip in (
            ("Save this graph…", self.save, "Save the graph chosen; it can be opened as a given graph."),
            ("Take as given graph", self.take, "The graph chosen becomes the given graph. Its response is the same."),
            ("Compare", lambda: app.pages.select(app.result_page, keyboard=True), "The graph chosen beside the given one, and its checks."),
            ("Details", app.details_way, "The choices which lead to the graph chosen."),
            ("Steps", lambda: app.pages.select(app.steps_page, keyboard=True), "How the graph chosen was found, step by step."))]
        for b in self.buttons:
            b.pack(side=tk.RIGHT, padx=(px(6), 0))
        self.text = tk.Label(bottom, background=PALE, foreground=INK, justify="left", anchor="w")
        self.text.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.text.bind("<Configure>", lambda e: self.text.configure(wraplength=max(200, e.width - 10)))
        frame = ttk.Frame(self)
        frame.pack(fill=tk.BOTH, expand=True)
        self.board = Board(frame, self.look, None, background=PALE, menu=False)
        self.scroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.board.yview)
        self.board.configure(yscrollcommand=self._scrolled)
        self.scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.board.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.board.bind("<Configure>", lambda _e: self.refresh())
        self.board.bind("<Button-1>", self._click)
        self.board.bind("<Double-Button-1>", lambda e: self._click(e) is not None and app.pages.select(app.steps_page, keyboard=True))
        self.board.bind("<MouseWheel>", lambda e: self.board.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        for key, change in (("<Button-4>", -1), ("<Button-5>", 1)):
            self.board.bind(key, lambda _e, c=change: self.board.yview_scroll(c, "units"))
        self._cells, self._waiting, self._grid_drawn = {}, None, None

    def busy(self, on):
        self.more_button.configure(state=tk.DISABLED if on else tk.NORMAL)
        self.stop_button.configure(state=tk.NORMAL if on else tk.DISABLED)

    def _grid(self):
        """(columns, width, height) of the cells: as large as possible if all of them fit into the window."""
        width, height, number = self.board.width - 12, self.board.height - 12, len(self.app.run.solutions) if self.app.run else 0
        most = max(1, int(width // CELL[0]))
        best = (0, most, width / most, max(CELL[1], min(0.72 * width / most, 330)))
        for columns in range(1, min(most, number) + 1):
            wide, high = width / columns, height / -(-number // columns)
            if high >= CELL[1]:
                best = max(best, (min(0.72 * wide, high), columns, wide, high))
        return best[1:]

    def refresh(self):
        board, run = self.board, self.app.run
        board.delete("all")
        self._cells = {}
        if board.winfo_width() < 50:
            return
        self._texts()
        if run is None or not run.solutions:
            board.configure(scrollregion=(0, 0, 1, 1))
            self.hint(board, "The graphs appear here after the reconstruction (F5)." if run is None else
                      "The search was stopped before a graph was found." if run.status == "stopped" else "There is no such graph.")
            return
        self._grid_drawn = self._grid()
        self._extent()
        self._draw()

    opened = refresh

    def more_found(self):
        """Graphs were found while the search goes on."""
        if self._grid() != self._grid_drawn:
            self.refresh()
        else:
            self._extent()
            self._texts()
            self._draw()

    def _extent(self):
        columns, _, high = self._grid()
        rows, k = -(-len(self.app.run.solutions) // columns), self.look.scale
        self.board.configure(scrollregion=(0, 0, self.board.winfo_width(), max((rows * high + 12) * k, self.board.winfo_height())), yscrollincrement=high * k / 4)

    def _scrolled(self, first, last):
        self.scroll.set(first, last)
        if self.app.run is not None and self.app.run.solutions and self._waiting is None:
            self._waiting = self.after(15, self._draw)

    def _draw(self):
        """Draws the visible cells which are not drawn yet, for a short time; then the window gets its turn."""
        if self._waiting is not None:
            self.after_cancel(self._waiting)
        self._waiting = None
        run, board = self.app.run, self.board
        if run is None or not run.solutions or board.winfo_width() < 50 or not board.winfo_viewable():
            return
        columns, _, high = self._grid()
        top = board.canvasy(0) / self.look.scale
        first = max(0, int((top - 6) // high)) * columns
        last = min(len(run.solutions), (int((top + board.height) // high) + 1) * columns)
        started = time.time()
        for k in range(first, last):
            if k not in self._cells:
                self._cell(k)
                if time.time() - started > 0.08:
                    self._waiting = self.after(5, self._draw)
                    return
        if len(self._cells) > 150:                              # forget the pictures which are far away
            for k in [k for k in self._cells if not first - 40 <= k < last + 40]:
                board.delete(*self._cells.pop(k))

    def _cell(self, k):
        app, s = self.app, self.board
        run, solution = app.run, app.run.solutions[k]
        columns, wide, high = self._grid()
        x, y = 6 + wide * (k % columns), 6 + high * (k // columns)
        frame = s.box(x + 4, y + 4, x + wide - 4, y + high - 4, PAPER, CHOSEN if k == app.solution else FAINT, 2 if k == app.solution else 1, 8)
        good = all(c.passed for c in solution.checks)
        s.text(x + 16, y + 20, f"Graph {k + 1}", INK, "bold", "w")
        color = {"isometric": GOOD, "gluing": "#7e22ce", "different": "#c2410c"}.get(solution.relation, MUTED)
        s.text(x + wide - 16, y + 20, (SHORT_RELATION[solution.relation] if solution.relation != "unknown" else "") if good else "A CHECK FAILED", color if good else BAD, "small", "e")
        app.paint_graph(s, solution.found.edges, app.places[k], solution.picture, (x + 6, y + 26, x + wide - 6, y + high - 24), glued=app.glued.get(), margin=30, note=False,
                        found=solution.found)
        p, words = solution.picture, [f"{len(solution.found.edges)} edges"]
        if p is not None:
            words.append("visible" if p.visible else "visible after gluing" if p.visible_after_gluing else "not visible")
        if solution.found.peeled:
            words.append(f"leaf peeling: {run.measure(painting.peeled_length(solution.found))} of {run.measure(sum(e[2] for e in solution.found.edges))}")
        if len(run.families) > 1:
            words.insert(0, f"family {solution.family + 1}")
        last = s.text(x + 16, y + high - 17, ",  ".join(words), MUTED, "small", "w")
        self._cells[k] = range(frame, last + 1)                 # the numbers of the items of this cell

    def _texts(self):
        run, solution = self.app.run, self.app.current
        if run is None:
            self.note.configure(text="")
        else:
            text = search_text(run)
            if len(run.families) > 1:
                text += (" No two of them are related by gluing." if len(run.families) == len(run.solutions) else
                         f" They form {len(run.families)} families; the graphs of one family are related by gluing.")
            given = next((k for k, one in enumerate(run.solutions) if one.relation == "isometric"), None)
            if given is not None and len(run.solutions) > 1:
                text += f" Graph {given + 1} is the given one."
            self.note.configure(text=text)
        for b in self.buttons:
            b.configure(state=tk.NORMAL if solution else tk.DISABLED)
        if solution is None:
            self.text.configure(text="")
            return
        edges = solution.found.edges
        listed = edges_text(run, edges) if len(edges) <= 10 else f"{len(edges)} edges"
        self.text.configure(text=notation.names(f"Graph {self.app.solution + 1}{found_as(solution)}: {listed}"))

    def _click(self, event):
        run = self.app.run
        if run is None or not run.solutions:
            return None
        columns, wide, high = self._grid()
        x, y = self.board.point(event)
        column = int((x - 6) // wide)
        k = int((y - 6) // high) * columns + column
        if not (0 <= column < columns and 0 <= k < len(run.solutions)):
            return None
        self.app.choose(k)
        return k

    def mark(self):
        """The frame of the graph chosen, and its text."""
        for k, items in self._cells.items():
            self.board.itemconfigure(items[0], outline=CHOSEN if k == self.app.solution else FAINT, width=(2 if k == self.app.solution else 1) * self.look.scale)
        self._texts()

    def see(self, k):
        columns, _, high = self._grid()
        scale = self.look.scale
        top, whole = high * (k // columns) * scale, (high * -(-len(self.app.run.solutions) // columns) + 12) * scale
        if not self.board.canvasy(0) <= top <= self.board.canvasy(0) + self.board.winfo_height() - high * scale:
            self.board.yview_moveto(top / whole)

    def _chosen_data(self):
        """The graph chosen in the format of the graph files."""
        solution, places = self.app.current, self.app.places[self.app.solution]
        return {"vertices": [{"name": v, "type": "boundary" if n == 1 else "interior", "position": [round(c, 4) for c in places[v]]} for v, n in solution.found.valence.items()],
                "edges": [{"a": a, "b": b, "length": number_text(self.app.run.h * n)} for a, b, n in solution.found.edges]}

    def save(self):
        if self.app.current is not None:
            name = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("Graph files", "*.json")], initialfile=f"graph {self.app.solution + 1}.json")
            if name:
                self.app.write_json(name, self._chosen_data())

    def take(self):
        if self.app.current is not None:
            data = self._chosen_data()
            if self.app.run.finer > 1:
                data["finer"] = self.app.run.finer
            self.app.load(data, f"Graph {self.app.solution + 1} with the response of: {self.app.model.title or 'the given graph'}")


# ---------------------------------------------------------------------- the report
class ReportPage(Page):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        px, bar = self.look.px, self.toolbar()
        tk.Label(bar, text="report", background=PALE, foreground=INK).pack(side=tk.LEFT)
        self.level = tk.StringVar(value=report.LEVELS["steps"])
        box = ttk.Combobox(bar, textvariable=self.level, values=list(report.LEVELS.values()), state="readonly", width=16)
        box.pack(side=tk.LEFT, padx=px(6))
        box.bind("<<ComboboxSelected>>", lambda _e: self.build())
        for text, command, tip in (("Copy", self.copy, "Copy the report as plain text."),
                                   ("Text…", lambda: self.save("txt"), "Save as plain text."),
                                   ("LaTeX…", lambda: self.save("tex"), "Save for LaTeX; the pictures are TikZ pictures."),
                                   ("Web page…", lambda: self.save("html"), "Save as a web page in one file, with all pictures. It can be printed or saved as PDF from the browser."),
                                   ("Open in the browser", self.browse, "Shows the report as a web page, for reading or printing.")):
            button(bar, text, command, tip).pack(side=tk.RIGHT, padx=(px(6), 0))
        frame, self.text = rich(self, self.look, padx=px(34), pady=px(18))
        self.keyboard = self.text
        frame.configure(background=PAPER)
        frame.pack(fill=tk.BOTH, expand=True)
        self._made_for = None
        self.document = None

    def _state(self):
        run = self.app.run
        return (id(run), run.status, len(run.solutions), self.app.solution, self.level.get()) if run is not None else None

    def refresh(self):
        if self.app.pages.now is self:
            self.opened()

    def opened(self):
        if self.document is None or self._made_for != self._state():
            self.build()

    def make(self):
        """The document of the present run, or None."""
        run = self.app.run
        if run is None or run.status == "running" or run.space is None and run.record.state is None:
            return None
        level = next(k for k, v in report.LEVELS.items() if v == self.level.get())
        return report.build(run, level, self.app.model.title, positions=self.app.places, chosen=self.app.solution)

    def build(self):
        self._made_for, self.document = self._state(), self.make()
        text = self.text
        text.clear()
        text.configure(state=tk.NORMAL)
        if self.document is None:
            text.line("The report appears here after the reconstruction (F5).", "muted", formulas=False)
            text.done()
            return
        text.line(self.document.title, "large")
        text.line(self.document.subtitle, "muted", formulas=False)
        for block in self.document.blocks:
            self._block(*block)
        text.done()

    def _board(self, picture, frame=False, rows=None):
        top, bottom = rows or report.rows_used([picture])
        holder = tk.Frame(self.text, background=PAPER, highlightthickness=1 if frame else 0, highlightbackground=FAINT)
        board = Board(holder, self.look, picture.paint, width=picture.width, height=bottom - top, name="picture")
        board.whole, board.offset = (picture.width, picture.height), (0.0, -top)
        board.pack()
        if picture.caption:
            tk.Label(holder, text=notation.names(picture.caption), background=PAPER, foreground=MUTED, font=self.look.fonts["small"], wraplength=self.look.px(picture.width - 8),
                     justify="center").pack(pady=(0, self.look.px(5)))
        return holder

    def _block(self, kind, *e):
        text, px = self.text, self.look.px
        if kind == "head":
            text.line(e[1], "head" if e[0] == 1 else "item")
        elif kind in ("text", "remark"):
            text.line(e[0])
        elif kind == "note":
            colors = {"good": ("#ecfdf5", "#10b981", GOOD), "open": ("#fff7ed", "#f59e0b", "#92400e"), "bad": ("#fef2f2", "#ef4444", BAD)}[e[0]]
            card = tk.Frame(text, background=colors[1])
            inside = tk.Frame(card, background=colors[0], padx=px(16), pady=px(10))
            inside.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(px(5), 0))
            tk.Label(inside, text=e[1], background=colors[0], foreground=colors[2], font=self.look.fonts["head"], anchor="w", justify="left", wraplength=px(660)).pack(anchor="w")
            tk.Label(inside, text=notation.names(e[2]), background=colors[0], foreground=INK, font=self.look.fonts["normal"], anchor="w", justify="left", wraplength=px(660)).pack(
                anchor="w", pady=(px(3), 0))
            text.picture(card)
            text.line("")
        elif kind == "facts":
            for name, value in e[0]:
                text.write(name + "\t", "facts", formulas=False)
                text.line(value, "facts")
        elif kind == "table":
            text.table(*e)
        elif kind == "figure":
            text.picture(self._board(e[0]))
            text.line("")
        elif kind == "gallery":
            rows = report.rows_used(e[0])
            for picture in e[0]:
                text.picture(self._board(picture, True, rows))
                text.write(" ", formulas=False)
            text.line("")
        elif kind == "step":
            label, title, lines, table, picture, details = e
            text.line(f"{label}. {title}", "item")
            if picture:
                text.picture(self._board(picture))
                text.line("")
            for line in lines:
                text.line(line)
            if table:
                text.table(*table)
            for name, result, parts in details:
                text.line(name + (f"  –  {result}" if result else ""), "bold")
                text.parts(_Parts(parts))
        elif kind == "checks":
            for good, line in e[0]:
                text.write("✓ " if good else "✗ ", "ok" if good else "bad", "check", formulas=False)
                text.line(line, "check")
        elif kind == "list":
            for line in e[0]:
                text.line("•  " + line, "bullet")
        elif kind == "tree":
            text.line("The whole record is in the page Details; the web page of this report contains it as well.", "muted")

    # -- files -------------------------------------------------------------------------------
    def _ready(self):
        if self.document is None or self._made_for != self._state():
            self.build()
        if self.document is None:
            messagebox.showinfo("Report", "There is no result yet: press Reconstruct (F5).")
        return self.document is not None

    def save(self, kind="html"):
        if not self._ready():
            return
        types = {"html": ("Web page", "*.html"), "tex": ("LaTeX", "*.tex"), "txt": ("Text", "*.txt")}
        name = filedialog.asksaveasfilename(defaultextension=f".{kind}", initialfile=f"report.{kind}", filetypes=[types[kind]] + [t for k, t in types.items() if k != kind])
        if name:
            ending = name.lower().rsplit(".", 1)[-1]
            write = {"html": report.to_html, "htm": report.to_html, "tex": report.to_latex}.get(ending, report.to_text)
            if write_file(self, name, write(self.document)):
                self.app.say(f"The report was saved: {name}")

    def copy(self):
        if self._ready():
            self.clipboard_clear()
            self.clipboard_append(report.to_text(self.document))
            self.app.say("The report was copied as text.")

    def browse(self):
        if self._ready():
            import pathlib
            import tempfile
            path = pathlib.Path(tempfile.gettempdir()) / "commensurable-graph-report.html"
            if write_file(self, str(path), report.to_html(self.document)):
                open_link(path.as_uri())


class _Parts:
    """The parts of an entry of the record which were already made."""

    def __init__(self, parts):
        self._parts = parts

    def parts(self):
        return self._parts
