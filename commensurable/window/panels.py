"""The panel at the left side: the editor of the graph, the library of examples, random graphs, and the card which starts the reconstruction."""
import random
import tkinter as tk
from dataclasses import replace
from tkinter import messagebox, ttk

from .. import graphs, random_graphs
from ..examples import BY_KEY, GROUPS, LIBRARY
from ..procedure import METHODS, names_text, number_text
from .rich import Rich
from .theme import BAD, CHOSEN, GROUND, INK, MUTED, SOFT, Scrolling, Tooltip, reveal, scrolled, visible

UNFINISHED = "#b45309"
TIME_LIMITS = {"none": None, "10 s": 10, "1 min": 60, "5 min": 300, "30 min": 1800}


def button(parent, text, command, tip="", style="Tool.TButton", **options):
    b = ttk.Button(parent, text=text, command=command, style=style, **options)
    if tip:
        Tooltip(b, tip)
    return b


class EditorPanel(ttk.Frame):
    """Vertices with a type and edges with a length."""

    def __init__(self, parent, app):
        super().__init__(parent, padding=app.look.px(8))
        self.app, self.look = app, app.look
        px = self.look.px
        row = ttk.Frame(self)
        row.pack(fill=tk.X, pady=(0, px(8)))
        for text, command, tip in (("Open…", app.open_file, "Open a graph or a response (Ctrl+O)."),
                                   ("Save…", app.save_graph, "Save the graph with its picture (Ctrl+S)."),
                                   ("Undo", app.undo, "Take back the last change of the graph (Ctrl+Z)."),
                                   ("Clear", app.clear, "Start with an empty graph.")):
            b = button(row, text, command, tip, width=6)
            b.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, px(4)))
            if text == "Undo":
                self.undo_button = b
        ttk.Label(self, text="Add vertices, then join them by edges: two names and a length. The same name twice makes a loop. g1 is shown as γ₁ in the pictures.",
                  style="Muted.TLabel", wraplength=px(345), justify="left").pack(anchor="w", pady=(0, px(6)))
        row = ttk.Frame(self)
        row.pack(fill=tk.X, pady=(0, px(6)))
        ttk.Label(row, text="name").pack(side=tk.LEFT)
        self.name_var = tk.StringVar()
        entry = ttk.Entry(row, textvariable=self.name_var, width=6)
        entry.pack(side=tk.LEFT, padx=(px(4), px(8)))
        Tooltip(entry, "The name of the new vertex. Leave it empty for the next free one: g1, g2, … on the boundary, v1, v2, … inside.")
        for text, kind, tip in (("+ Boundary", graphs.BOUNDARY, "A new boundary vertex: in the end it must have exactly one edge."),
                                ("+ Interior", graphs.INTERIOR, "A new interior vertex: in the end it must have at least two edges (a loop counts twice).")):
            button(row, text, lambda k=kind: self.add_vertex(k), tip).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, px(4)))
        row = ttk.Frame(self)
        row.pack(fill=tk.X, pady=(0, px(8)))
        self.a_var, self.b_var, self.length_var = tk.StringVar(), tk.StringVar(), tk.StringVar(value="1")
        self.end_boxes = []
        for text, variable in (("from", self.a_var), ("to", self.b_var)):
            ttk.Label(row, text=text).pack(side=tk.LEFT)
            entry = ttk.Combobox(row, textvariable=variable, width=4)
            entry.pack(side=tk.LEFT, padx=(px(3), px(5)))
            entry.bind("<Return>", lambda _e: self.add_edge())
            Tooltip(entry, "Choose a vertex or type its name. A new name creates a vertex whose type follows from the valence.")
            self.end_boxes.append(entry)
        ttk.Label(row, text="length").pack(side=tk.LEFT)
        entry = ttk.Entry(row, textvariable=self.length_var, width=5)
        entry.pack(side=tk.LEFT, padx=(px(3), px(5)))
        entry.bind("<Return>", lambda _e: self.add_edge())
        Tooltip(entry, "An exact number: 2, 0.7, 5/3, sqrt(2), 3*sqrt(2)/2. The ratios of the lengths must be rational.")
        button(row, "+ Edge", self.add_edge, "A new edge between these vertices (Enter).").pack(side=tk.LEFT, expand=True, fill=tk.X)
        lists = ttk.Frame(self)
        lists.pack(fill=tk.BOTH, expand=True)
        for column, weight in ((0, 13), (1, 11)):
            lists.columnconfigure(column, weight=weight, uniform="lists")
        lists.rowconfigure(0, weight=1)
        self.vertex_list = self._list(lists, 0, (("name", 52, "w"), ("type", 66, "w"), ("edges", 56, "center")))
        self.edge_list = self._list(lists, 1, (("edge", 88, "w"), ("length", 68, "w")))
        self.vertex_list.bind("<<TreeviewSelect>>", lambda _e: app.graph_page.draw())
        self.vertex_list.bind("<Delete>", lambda _e: self.delete_vertices())
        self.vertex_list.bind("<Double-Button-1>", lambda _e: self._pick_listed())
        self.edge_list.bind("<<TreeviewSelect>>", lambda _e: self._edge_selected())
        self.edge_list.bind("<Delete>", lambda _e: self.delete_edges())
        row = ttk.Frame(lists)
        row.grid(row=1, column=0, sticky="ew", padx=(0, px(4)), pady=(px(5), 0))
        menu_button = ttk.Menubutton(row, text="Type", width=5)
        menu = tk.Menu(menu_button, tearoff=0)
        for text, kind in (("boundary", graphs.BOUNDARY), ("interior", graphs.INTERIOR), ("by the valence", None)):
            menu.add_command(label=text, command=lambda k=kind: self.set_type(k))
        menu_button.configure(menu=menu)
        menu_button.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, px(4)))
        Tooltip(menu_button, "Give the selected vertices this type. “By the valence”: the type is not fixed.")
        button(row, "Delete", self.delete_vertices, "Delete the selected vertices and their edges.", width=5).pack(side=tk.LEFT, expand=True, fill=tk.X)
        row = ttk.Frame(lists)
        row.grid(row=1, column=1, sticky="ew", padx=(px(4), 0), pady=(px(5), 0))
        button(row, "Set length", self.set_length, "Give the selected edges the length typed above.", width=8).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, px(4)))
        button(row, "Delete", self.delete_edges, "Delete the selected edges.", width=5).pack(side=tk.LEFT, expand=True, fill=tk.X)
        self.info = ttk.Label(self, text="", wraplength=px(345), justify="left")

    def _list(self, parent, column, columns):
        px = self.look.px
        frame, table = scrolled(parent, ttk.Treeview, self.look, columns=[name for name, _, _ in columns], show="headings", height=4, selectmode="extended")
        for name, width, anchor in columns:
            table.heading(name, text=name, anchor=anchor)
            table.column(name, width=px(width), minwidth=px(30), anchor=anchor, stretch=True)
        table.tag_configure("bad", foreground=BAD)
        table.tag_configure("open", foreground=UNFINISHED)
        frame.grid(row=0, column=column, sticky="nsew", padx=(0, px(4)) if column == 0 else (px(4), 0))
        return table

    # -- the lists --------------------------------------------------------------------
    @property
    def model(self):
        return self.app.model

    def selected_vertices(self):
        return [self.model.listed[int(i)] for i in self.vertex_list.selection() if int(i) < len(self.model.listed)]

    def selected_edges(self):
        return [int(i) for i in self.edge_list.selection() if int(i) < len(self.model.edges)]

    def select_edge(self, i):
        self.edge_list.selection_set(str(i))
        reveal(self.edge_list, str(i))

    def refresh(self):
        """The tables after a change of the graph."""
        model, tables = self.model, (self.vertex_list, self.edge_list)
        chosen_vertices, chosen_edges = {self.vertex_list.set(i, "name") for i in self.vertex_list.selection()}, self.edge_list.selection()
        for table in tables:
            table.delete(*table.get_children())
        for i, v in enumerate(model.listed):
            state = "bad" if v in model.wrong else "open" if v in model.unfinished else ""
            self.vertex_list.insert("", tk.END, iid=str(i), values=(v, model.kinds[v], f"{model.count.get(v, 0)}{'!' if state else ''}"), tags=(state,) if state else ())
        for i, (a, b, _, text) in enumerate(model.edges):
            self.edge_list.insert("", tk.END, iid=str(i), values=(f"{a} – {b}", text))
        self.vertex_list.selection_set([str(i) for i, v in enumerate(model.listed) if v in chosen_vertices])
        self.edge_list.selection_set([i for i in chosen_edges if int(i) < len(model.edges)])
        for box in self.end_boxes:
            box.configure(values=model.listed)
        self.undo_button.configure(state=tk.NORMAL if model.can_undo else tk.DISABLED)
        self.explain()

    def explain(self):
        """What is wrong or missing; the facts of a correct graph are in the last line of the window."""
        text, status = self.app.describe_given()
        if status in ("bad", "open"):
            self.info.configure(text=text, foreground=BAD if status == "bad" else UNFINISHED)
            self.info.pack(anchor="w", pady=(self.look.px(8), 0))
        else:
            self.info.pack_forget()

    # -- changes ------------------------------------------------------------------------
    def add_vertex(self, kind):
        name = self.name_var.get().strip() or self.model.next_name(kind)
        if name in self.model.kinds:
            messagebox.showerror("Add vertex", f"There is already a vertex {name}. Its type can be changed below the list of the vertices.")
            return
        self.model.remember()
        self.model.response = None
        self.model.types[name] = kind
        self.name_var.set("")
        self.app.changed(f"{'Boundary' if kind == graphs.BOUNDARY else 'Interior'} vertex {name} was added.")

    def set_type(self, kind):
        """Fixes the type of the selected vertices; None: it follows from the valence."""
        chosen = self.selected_vertices()
        if not chosen:
            messagebox.showinfo("Type of a vertex", "Select one or more vertices in the list.")
            return
        self.model.remember()
        linked = {v for e in self.model.edges for v in e[:2]}
        for v in chosen:
            if kind is not None:
                self.model.types[v] = kind
            elif v in linked:                                    # a vertex without edges needs a type
                self.model.types.pop(v, None)
        self.app.changed()

    def delete_vertices(self, names=None):
        chosen = set(names or self.selected_vertices())
        if chosen:
            self.model.remember()
            self.vertex_list.selection_set([])
            self.edge_list.selection_set([])
            self.model.edges = [e for e in self.model.edges if not chosen & set(e[:2])]
            self.model.types = {v: kind for v, kind in self.model.types.items() if v not in chosen}
            self.app.changed()

    def _pick_listed(self):
        """A double click in the list does the same as a click on the vertex in the picture."""
        chosen = self.selected_vertices()
        if len(chosen) == 1:
            self.app.graph_page.pick(chosen[0])

    def _value(self):
        try:
            return graphs.parse_length(self.length_var.get())
        except graphs.GraphError as error:
            messagebox.showerror("Length", str(error))
            return None

    def add_edge(self, a=None, b=None):
        a, b = a or self.a_var.get().strip(), b or self.b_var.get().strip()
        if not a or not b:
            messagebox.showinfo("Add edge", "Type the names of both ends of the edge (or click two vertices in the picture).")
            return
        value = self._value()
        if value is not None:
            self.model.remember()
            self.model.response = None
            self.model.edges.append([a, b, value, self.length_var.get().strip()])
            self.a_var.set("")
            self.b_var.set("")
            self.app.changed()

    def set_length(self):
        chosen = self.selected_edges()
        if not chosen:
            messagebox.showinfo("Set length", "Select one or more edges in the list.")
            return
        value = self._value()
        if value is not None:
            self.model.remember()
            for i in chosen:
                self.model.edges[i] = self.model.edges[i][:2] + [value, self.length_var.get().strip()]
            self.app.changed()

    def delete_edges(self):
        chosen = set(self.selected_edges())
        if chosen:
            self.model.remember()
            self.model.edges = [e for i, e in enumerate(self.model.edges) if i not in chosen]
            self.edge_list.selection_set([])
            self.app.changed()

    def _edge_selected(self):
        chosen = self.selected_edges()
        if len(chosen) == 1:
            self.length_var.set(self.model.edges[chosen[0]][3])
        self.app.graph_page.draw()

    def pick(self, first, second=None):
        """Puts the vertices clicked in the picture into the fields."""
        self.a_var.set(first)
        self.b_var.set(second or "")


class ExamplesPanel(ttk.Frame):
    """The library: a click opens the example."""

    def __init__(self, parent, app):
        super().__init__(parent, padding=app.look.px(8))
        self.app, self.look = app, app.look
        px = self.look.px
        row = ttk.Frame(self)
        row.pack(fill=tk.X, pady=(0, px(6)))
        ttk.Label(row, text="search").pack(side=tk.LEFT)
        self.wanted = tk.StringVar()
        entry = ttk.Entry(row, textvariable=self.wanted)
        entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(px(6), 0))
        Tooltip(entry, "A word of the title or of the description, e.g. “gluing”, “Table 2”, “hidden”.")
        self.wanted.trace_add("write", lambda *_: self._fill())
        split = ttk.PanedWindow(self, orient=tk.VERTICAL)
        split.pack(fill=tk.BOTH, expand=True)
        frame, self.tree = scrolled(split, ttk.Treeview, self.look, columns=("graphs",), show="tree headings", selectmode="browse", height=10)
        self.tree.heading("#0", text="example", anchor="w")
        self.tree.heading("graphs", text="graphs", anchor="center")
        self.tree.column("#0", width=px(262), stretch=True)
        self.tree.column("graphs", width=px(66), stretch=False, anchor="center")
        self.tree.tag_configure("group", font=self.look.fonts["bold"], foreground="#0b5c56", background=SOFT)
        self.tree.tag_configure("example", foreground=INK)
        self.tree.bind("<<TreeviewSelect>>", lambda _e: self._selected())
        self.tree.bind("<Double-Button-1>", lambda _e: self._double())
        self.tree.bind("<Map>", lambda _e: self.after(50, lambda: (self.tree.yview_moveto(0), self._see())))
        split.add(frame, weight=3)
        below, self.text = scrolled(split, lambda f, **o: Rich(f, self.look, **o), self.look, height=9, width=30, padx=px(10), pady=px(6))
        split.add(below, weight=2)
        self._silent = False
        self._fill()

    def _fill(self):
        words = self.wanted.get().lower().split()
        self.tree.delete(*self.tree.get_children())
        for group in GROUPS:
            fitting = [e for e in LIBRARY if e.group == group and all(w in f"{e.title} {e.text} {e.place} {e.group} {e.key}".lower() for w in words)]
            if fitting:
                top = self.tree.insert("", tk.END, iid=f"group:{group}", text=group, open=True, tags=("group",))
                for e in fitting:
                    self.tree.insert(top, tk.END, iid=e.key, text=e.title, values=("?" if e.secret else e.graphs,), tags=("example",))

    def show(self, key):
        """Marks an example which was opened in another way."""
        if not self.tree.exists(key):
            self.wanted.set("")
        self._silent = True
        self.tree.selection_set(key)
        self.tree.focus(key)
        self._see()
        self.update_idletasks()
        self._silent = False
        self._describe(BY_KEY[key])

    def _see(self):
        """Shows the example chosen, with the name of its group if there is room."""
        chosen = self.tree.selection()
        if chosen:
            self.tree.update_idletasks()
            if not visible(self.tree, chosen[0]):
                reveal(self.tree, self.tree.parent(chosen[0]) or chosen[0], chosen[0])

    def _selected(self):
        chosen = self.tree.selection()
        if self._silent or not chosen:
            return
        if chosen[0] in BY_KEY:
            if self.app.example != chosen[0]:
                self.app.open_example(chosen[0], mark=False)
            self._describe(BY_KEY[chosen[0]])

    def _double(self):
        chosen = self.tree.selection()
        if chosen and chosen[0] in BY_KEY:
            self.app.find_all()

    def _describe(self, e):
        text = self.text
        text.clear()
        text.configure(state=tk.NORMAL)
        text.line(e.title, "item")
        if e.place:
            text.line(f"In the article: {e.place}", "muted")
        text.line(e.text)
        if not e.secret:
            text.line(e.result, "muted")
        if e.slow:
            text.line("The complete search takes some seconds.", "muted")
        text.done()


class RandomPanel(ttk.Frame):
    """Random graphs of many kinds."""

    LABELS = {"interior": "interior vertices", "boundary": "boundary vertices", "cycles": "independent cycles", "valence": "largest valence", "hidden": "hidden vertices",
              "rows": "rows", "columns": "columns"}

    USUAL = {"any": {"interior": "5", "boundary": "3", "cycles": "4", "hidden": "", "valence": ""}, "tree": {"interior": "5", "boundary": "8", "valence": ""},
             "regular": {"interior": "6", "boundary": "4", "hidden": "", "valence": "3"}, "square": {"rows": "3", "columns": "3", "boundary": "8"},
             "hexagons": {"rows": "2", "columns": "2"}, "present": {}}

    def __init__(self, parent, app):
        super().__init__(parent, padding=app.look.px(8))
        self.app, self.look = app, app.look
        px = self.look.px
        self.vars = {name: tk.StringVar(value=value) for name, value in (
            ("interior", "5"), ("boundary", "3"), ("cycles", "4"), ("valence", ""), ("hidden", ""), ("rows", "3"), ("columns", "3"), ("shortest", "1"), ("longest", "3"),
            ("step", "1"), ("seed", ""))}
        self.kind = tk.StringVar(value=random_graphs.KINDS["any"].title)
        self.place, self.lengths, self.wish = (tk.StringVar(value=next(iter(table.values()))) for table in (random_graphs.PLACES, random_graphs.LENGTHS, random_graphs.WISHES))
        self.loops, self.multiple, self.leaves = tk.BooleanVar(value=True), tk.BooleanVar(value=True), tk.BooleanVar(value=False)
        self.fields, self._arranged = {}, None
        self.body = Scrolling(self, self.look)
        self.body.pack(fill=tk.BOTH, expand=True)
        grid = self.grid = self.body.inside
        for column in (1, 3):
            grid.columnconfigure(column, weight=1, uniform="fields")

        def choice(name, text, variable, table, tip):
            label, box = ttk.Label(grid, text=text), ttk.Combobox(grid, textvariable=variable, values=list(table), state="readonly", width=20)
            Tooltip(box, tip)
            self.fields[name] = (label, box)

        def field(name, text, tip, low=None):
            label = ttk.Label(grid, text=text)
            box = ttk.Entry(grid, textvariable=self.vars[name], width=6) if low is None else ttk.Spinbox(grid, from_=low, to=10 ** 6, textvariable=self.vars[name], width=4)
            Tooltip(box, tip)
            self.fields[name] = (label, box)

        def check(name, text, variable, tip):
            box = ttk.Checkbutton(grid, text=text, variable=variable, command=self._explain)
            Tooltip(box, tip)
            self.fields[name] = (box,)

        choice("kind", "kind", self.kind, [k.title for k in random_graphs.KINDS.values()], "What sort of graph.")
        self.about = ttk.Label(grid, style="Muted.TLabel", wraplength=px(335), justify="left")
        field("interior", "interior vertices", "The number of the interior vertices.", 1)
        field("boundary", "boundary vertices", "The number of the boundary vertices.", 1)
        field("rows", "rows", "The number of the rows of the lattice.", 1)
        field("columns", "columns", "The number of the columns of the lattice.", 1)
        field("cycles", "cycles", "The number of the independent cycles (edges − vertices + 1).", 0)
        field("hidden", "hidden vertices", "Exactly this number of hidden vertices. Leave it empty for any number.", 0)
        field("valence", "largest valence", "The largest valence of an interior vertex; empty: no bound. For regular graphs: the valence of all interior vertices.", 3)
        check("loops", "loops", self.loops, "Edges from a vertex to itself are allowed.")
        check("multiple", "parallel edges", self.multiple, "Several edges between the same two vertices are allowed.")
        choice("place", "boundary edges", self.place, list(random_graphs.PLACES.values()), "Where the boundary edges are attached.")
        field("shortest", "lengths from", "The lengths are random multiples of the step, from this number of steps …", 1)
        field("longest", "to", "… up to this number.", 1)
        choice("lengths", "they are", self.lengths, list(random_graphs.LENGTHS.values()), "How often the lengths occur.")
        check("leaves", "all boundary edges have length 1 (one step)", self.leaves, "The other edges have the lengths described above.")
        field("step", "step h", "An exact number: 1, 0.5, 1/3, sqrt(2).")
        field("seed", "seed", "The same number gives the same graph again. Leave it empty for a new graph every time.")
        choice("wish", "property", self.wish, list(random_graphs.WISHES.values()),
               "Random graphs are drawn until one has this property. For most of the properties the program has to look for the other graphs with the same response.")
        self.note = ttk.Label(self, wraplength=px(345), justify="left")
        self.note.pack(side=tk.BOTTOM, anchor="w")
        frame = ttk.Frame(self)
        frame.pack(side=tk.BOTTOM, fill=tk.X, pady=(px(8), px(4)))
        self.make_button = button(frame, "Make a graph", self.make, "Draws a graph with these options and shows it (Ctrl+R).", "Accent.TButton")
        self.make_button.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, px(6)))
        button(frame, "Series…", self.series, "Reconstructs many random graphs with these options and gives statistics, as in Table 3 of the article.", "TButton").pack(
            side=tk.LEFT, fill=tk.Y)
        self.last = ""
        for variable in list(self.vars.values()) + [self.kind, self.place, self.lengths, self.wish]:
            variable.trace_add("write", lambda *_: self._explain())
        self.body.wheel()
        self._explain()

    def _arrange(self, kind):
        """Only the fields which the kind uses are shown."""
        if self._arranged == kind:
            return
        before, self._arranged = self._arranged, kind
        if before == "regular":                                  # the valence of a regular graph is not a bound for the other kinds
            self.vars["valence"].set("")
        elif kind == "regular" and not self.vars["valence"].get().strip():
            self.vars["valence"].set("3")
        try:
            fits = not random_graphs.problem(self.options(), self.given())
        except ValueError:
            fits = False
        if not fits:                                             # the numbers do not fit to the kind: take some which do
            for name, value in self.USUAL.get(kind, self.USUAL["any"]).items():
                self.vars[name].set(value)
        px, uses = self.look.px, random_graphs.KINDS[kind].uses
        for widget in self.grid.winfo_children():
            widget.grid_remove()
        row = 0

        def put(names):
            """Fields side by side."""
            nonlocal row
            names = [n for n in names if n in uses or n in ("shortest", "longest", "step", "seed")]
            for k, name in enumerate(names):
                label, box = self.fields[name]
                label.grid(row=row + k // 2, column=2 * (k % 2), sticky="w", padx=(0 if k % 2 == 0 else px(10), px(6)), pady=px(2))
                box.grid(row=row + k // 2, column=2 * (k % 2) + 1, sticky="ew", pady=px(2))
            row += (len(names) + 1) // 2

        def wide(name):
            nonlocal row
            label, box = self.fields[name]
            label.grid(row=row, column=0, sticky="w", padx=(0, px(6)), pady=px(2))
            box.grid(row=row, column=1, columnspan=3, sticky="ew", pady=px(2))
            row += 1

        wide("kind")
        self.about.grid(row=row, column=0, columnspan=4, sticky="w", pady=(px(1), px(5)))
        row += 1
        self.fields["valence"][0].configure(text="valence" if kind == "regular" else "largest valence")
        put(("interior", "boundary", "rows", "columns", "cycles", "hidden", "valence"))
        checks = [name for name in ("loops", "multiple") if name in uses]
        for k, name in enumerate(checks):
            self.fields[name][0].grid(row=row, column=2 * k, columnspan=2, sticky="w", padx=(0 if k == 0 else px(10), 0), pady=px(2))
        row += bool(checks)
        if "place" in uses:
            wide("place")
        put(("shortest", "longest"))
        wide("lengths")
        self.fields["leaves"][0].grid(row=row, column=0, columnspan=4, sticky="w", pady=px(2))
        row += 1
        put(("step", "seed"))
        wide("wish")

    @staticmethod
    def _key(table, text):
        return next(k for k, v in table.items() if (v if isinstance(v, str) else v.title) == text)

    def options(self):
        """The options of the panel; raises ValueError with an explanation."""
        kind = self._key(random_graphs.KINDS, self.kind.get())
        out = {"kind": kind, "place": self._key(random_graphs.PLACES, self.place.get()), "lengths": self._key(random_graphs.LENGTHS, self.lengths.get()),
               "loops": self.loops.get(), "multiple": self.multiple.get(), "leaves": self.leaves.get(), "step": self.vars["step"].get().strip() or "1"}
        uses = random_graphs.KINDS[kind].uses + ("shortest", "longest")
        for name, empty in (("interior", None), ("boundary", None), ("cycles", None), ("rows", None), ("columns", None), ("shortest", None), ("longest", None), ("hidden", -1), ("valence", 0)):
            if name not in uses:
                continue
            text = self.vars[name].get().strip()
            if not text and empty is not None:
                out[name] = empty
            elif text.isdecimal():
                out[name] = int(text)
            else:
                raise ValueError(f"{self.LABELS.get(name, 'the lengths').capitalize()}: a whole number is needed" + (f", not “{text}”." if text else "."))
        text = self.vars["seed"].get().strip()
        if text and not text.isdecimal():
            raise ValueError("The seed must be a whole number, or empty.")
        return random_graphs.Options(**out, seed=int(text) if text else None)

    def wish_key(self):
        return self._key(random_graphs.WISHES, self.wish.get())

    def given(self):
        """The edges of the graph in the window, for the kind “the present graph with new lengths”."""
        return [(a, b) for a, b, _, _ in self.app.model.edges]

    def _explain(self):
        """Which options the kind uses, and what to expect."""
        key = self._key(random_graphs.KINDS, self.kind.get())
        self.about.configure(text=random_graphs.KINDS[key].text)
        self._arrange(key)
        try:
            o = self.options()
            reason = random_graphs.problem(o, self.given())
        except ValueError as error:
            reason = str(error)
        self.make_button.configure(state=tk.DISABLED if reason else tk.NORMAL)
        if reason:
            self.note.configure(text=reason, foreground=BAD)
            return
        length, hidden = random_graphs.expected(o, self.given())
        text = self.last + f"Total length about {length:.0f} steps."
        if hidden > 0:
            text += (f" {'At least ' if o.hidden < 0 and o.kind != 'hexagons' else ''}{hidden} interior vert{'ex has' if hidden == 1 else 'ices have'} no boundary edge; "
                     "the time of the search grows with this number.")
        if length > 150:
            text += " The arithmetic is exact, so for long graphs already the first step takes a while; it can be stopped."
        self.note.configure(text=text, foreground=MUTED)

    def make(self):
        try:
            o = self.options()
        except ValueError as error:
            messagebox.showerror("Random graph", str(error))
            return
        wish, given = self.wish_key(), self.given()
        if wish == "any":
            try:
                self._made((random_graphs.make(o, given), 1), False)
            except random_graphs.NoGraph as error:
                messagebox.showerror("Random graph", str(error))
            return
        from ..solver import Control
        self.app.work(lambda job: random_graphs.find(o, wish, Control(job.stopped, job.progress), given), self._made, "Random graph")

    def _made(self, value, stopped):
        if value is None:
            self.app.say("Stopped." if stopped else "")
            return
        data, trials = value
        present = self._key(random_graphs.KINDS, self.kind.get()) == "present"
        self.last = f"Last seed: {data['seed']}. "
        title = self.app.model.title if present else "Random graph"
        self.app.load(data, title or "Graph with new lengths", data["description"] + (f" Found after {trials} trials." if trials > 1 else ""), keep_places=present)

    def series(self):
        try:
            o = self.options()
            reason = random_graphs.problem(o, self.given())
        except ValueError as error:
            reason = str(error)
        if reason:
            messagebox.showerror("Series", reason)
            return
        from .series import SeriesWindow
        self.window = SeriesWindow(self.app, replace(o, seed=o.seed if o.seed is not None else random.SystemRandom().randint(1, 900_000)), self.given())


class RunCard(ttk.Labelframe):
    """The buttons which start the reconstruction, and its options."""

    def __init__(self, parent, app):
        super().__init__(parent, text=" Reconstruct from the response ", style="Card.TLabelframe", padding=app.look.px(8))
        self.app, self.look = app, app.look
        px = self.look.px
        self.run_button = button(self, "▶  Reconstruct   (F5)", app.find_one, "The response of the graph is computed; after that only the response is used.", "Accent.TButton")
        self.run_button.pack(fill=tk.X)
        row = ttk.Frame(self)
        row.pack(fill=tk.X, pady=(px(6), 0))
        self.all_button = button(row, "Find all graphs   (F6)", app.find_all, "Runs the search to its end: all graphs with the same boundary and the same response.", "TButton")
        self.all_button.pack(side=tk.LEFT, expand=True, fill=tk.X)
        self.stop_button = button(row, "Stop", app.stop, "Stops the search (Esc). The graphs found so far are kept.", "TButton", state=tk.DISABLED, width=7)
        self.stop_button.pack(side=tk.LEFT, padx=(px(6), 0))
        self.bar = ttk.Progressbar(self, mode="indeterminate", style="Horizontal.TProgressbar")
        first = ttk.Frame(self)
        first.pack(fill=tk.X, pady=(px(8), 0))
        self.below_bar = first
        ttk.Label(first, text="method").pack(side=tk.LEFT, padx=(0, px(8)))
        method = ttk.Combobox(first, textvariable=app.method, values=list(METHODS.values()), state="readonly", width=30)
        method.pack(side=tk.LEFT, expand=True, fill=tk.X)
        Tooltip(method, "How the part of the graph near the boundary is found. Space of the vertices: Steps 1 and 2 of the article. Leaf peeling: the sheaves of boundary edges are "
                        "removed one after another, and the data are recalculated for the smaller graph; it stops at the cycles. Then both go on with Steps 3 and 4, and they "
                        "give the same graphs.")
        self.more = tk.Label(self, background=GROUND, foreground=CHOSEN, cursor="hand2", font=self.look.fonts["ui"], anchor="w", padx=0)
        self.more.pack(fill=tk.X, pady=(px(4), 0))
        self.more.bind("<Button-1>", lambda _e: self.show_more(not self.opened))
        grid = self.grid = ttk.Frame(self)
        grid.columnconfigure(1, weight=1)
        label = lambda text, row: ttk.Label(grid, text=text).grid(row=row, column=0, sticky="w", padx=(0, px(8)), pady=px(2))
        label("step", 1)
        row = ttk.Frame(grid)
        row.grid(row=1, column=1, sticky="ew", pady=px(2))
        ttk.Label(row, text="h /").pack(side=tk.LEFT)
        finer = ttk.Spinbox(row, textvariable=app.finer, from_=1, to=20, width=3, command=app.step_changed)
        finer.pack(side=tk.LEFT, padx=(px(4), px(14)))
        finer.bind("<KeyRelease>", lambda _e: app.step_changed())
        Tooltip(finer, "h is the largest number such that all lengths are its multiples. With h/2, h/3, … the program looks for graphs in a larger class, and there may be more of "
                       "them with the same response (Section 9.2, question 4).")
        ttk.Label(row, text="time limit").pack(side=tk.LEFT, padx=(0, px(6)))
        limit = ttk.Combobox(row, textvariable=app.time_limit, values=list(TIME_LIMITS), width=7, state="readonly")
        limit.pack(side=tk.LEFT)
        Tooltip(limit, "The search can also be stopped at any time. The program says whether it was complete.")
        label("Step 4", 2)
        row = ttk.Frame(grid)
        row.grid(row=2, column=1, sticky="ew", pady=px(2))
        small = ttk.Checkbutton(row, text="small valences first, from ≤", variable=app.small_first)
        small.pack(side=tk.LEFT)
        Tooltip(small, "The order of Step 4. The partial graphs are considered in the order of increasing largest valence of the new vertices, so the expensive part with large valences "
                       "comes last. Usually the first graph is found faster. The graphs found are the same, in another order. If the search is stopped, the program says up to which "
                       "valence it is complete.")
        start = ttk.Spinbox(row, textvariable=app.start_valence, from_=2, to=99, width=3)
        start.pack(side=tk.LEFT, padx=px(4))
        Tooltip(start, "The first bound: the search begins with all valences up to this number, then the bound grows by one each time. If you know that the hidden vertices have "
                       "valences up to n, a natural choice is n.")

        def switch(*_):
            start.configure(state="normal" if app.small_first.get() else "disabled")
        app.small_first.trace_add("write", switch)
        switch()
        self.message = ttk.Label(self, text="", foreground="#0b5c56", wraplength=px(345), justify="left")
        self.message.pack(side=tk.BOTTOM, anchor="w", pady=(px(4), 0))
        self.opened = False
        for variable in (app.finer, app.time_limit, app.small_first, app.start_valence):
            variable.trace_add("write", lambda *_: self.show_more(self.opened))
        self.show_more(False)

    def show_more(self, on):
        """Shows or hides the options which are seldom needed; those which differ from the usual ones are named also if they are hidden."""
        app, self.opened = self.app, on
        changed = [text for text, differs in ((f"step h/{app.finer.get()}", app.finer_step() > 1), (f"time limit {app.time_limit.get()}", app.time_limit.get() != "none"),
                                              ("small valences first", app.small_first.get())) if differs]
        self.more.configure(text=("▾ " if on else "▸ ") + "more options" + (": " + ", ".join(changed) if changed and not on else ""))
        if on:
            self.grid.pack(fill=tk.X, after=self.more)
        else:
            self.grid.pack_forget()

    def busy(self, on):
        for b in (self.run_button, self.all_button):
            b.configure(state=tk.DISABLED if on else tk.NORMAL)
        self.stop_button.configure(state=tk.NORMAL if on else tk.DISABLED)
        if on:
            self.bar.pack(fill=tk.X, pady=(self.look.px(8), 0), before=self.below_bar)
            self.bar.start(18)
        else:
            self.bar.stop()
            self.bar.pack_forget()


def facts_of(model, finer):
    """The given graph in words: (text, status)."""
    if model.response is not None:
        run = model.response
        return f"Only the response is given: boundary {names_text(run.boundary)}, step h = {number_text(run.h)}, {len(run.pulses)} pulses for every pair.", ""
    if not model.kinds:
        return "The graph is empty.", "muted"
    if model.wrong or model.unfinished:
        pick = lambda group, test: names_text([v for v in model.listed if v in group and test(model.count.get(v, 0))], 8)
        groups = (("Boundary vertices with more than one edge", pick(model.wrong, lambda n: True)), ("No edges yet", pick(model.unfinished, lambda n: n == 0)),
                  ("Interior vertices with only one edge", pick(model.unfinished, lambda n: n == 1)))
        return "\n".join(f"{title}: {names}." for title, names in groups if names), "bad" if model.wrong else "open"
    try:
        graphs.check([tuple(e[:3]) for e in model.edges])
        h, numbers = graphs.common_step([e[2] for e in model.edges])
    except graphs.GraphError as error:
        return str(error), "bad"
    edges, total = model.integer_edges(), sum(numbers)
    hidden = graphs.hidden_vertices(edges)
    valence = graphs.valences(edges)
    inside = sum(n > 1 for n in valence.values())
    count = lambda n, one, many: f"{n} {one if n == 1 else many}"
    step = f"h = {number_text(h)}" + (f", divided by {finer}: {number_text(h / finer)}" if finer > 1 else "")
    text = (f"{count(inside, 'interior vertex', 'interior vertices')}, {count(len(valence) - inside, 'boundary edge', 'boundary edges')}, "
            f"{count(len(edges) - len(valence) + 1, 'independent cycle', 'independent cycles')}.  Step {step}, total length |Ω| = {number_text(h * total)}"
            + (f" = {total}h" if h != 1 else "") + ".  "
            + (f"Hidden {'vertex' if len(hidden) == 1 else 'vertices'}: {names_text(hidden)}." if hidden else "No hidden vertices: Steps 1–3 suffice (Theorem 3)."))
    if total * finer > 90:
        text += " Many edges in the subdivided graph: the exact computation can take a while."
    return text, ""
