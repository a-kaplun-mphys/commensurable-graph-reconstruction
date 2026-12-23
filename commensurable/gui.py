"""Window of the program: graph editor, the procedure step by step, response, distances, result."""
import json
import math
import queue
import sys
import threading
import time
import tkinter as tk
import webbrowser
from dataclasses import replace
from tkinter import filedialog, messagebox, ttk

from . import graphs, native, version
from .details import details_of, details_text
from .drawing import curves, label_point, layers_layout, layout, part
from .examples import EXAMPLES, impossible, random_graph
from .procedure import (METHODS, RELATION, SHORT_RELATION, edges_text, from_graph, from_response, load_edges, load_types, names_text, number_text, reconstruct, report,
                        report_short, found_as, order_text, response_to_dict, method_text, step_name, search_text, theorem_text)
from .solver import Cancelled, Control

INK, MUTED, LINE, FAINT = "#111827", "#667085", "#98a2b3", "#e4e7ec"
FOUND, NEW, OPEN, BOUNDARY = "#0f766e", "#d97706", "#98a2b3", "#475467"
GOOD, BAD = "#047857", "#b91c1c"
CHOSEN = "#1d4ed8"
UNFINISHED = "#b45309"                 # a vertex which needs more edges
REST, LIMIT = "#3b82f6", "#dc2626"      # leaf peeling: what is found after it, and the bars where it stops
CELL = (300, 236)                      # the smallest size of a picture in the tab "All graphs"
PART_TITLES = {"Used": "WHAT IS USED", "Computed": "WHAT IS COMPUTED", "Found": "WHAT IS FOUND", "Checked": "WHAT IS CHECKED"}
GROUPS = ("#7e22ce", "#1d4ed8", "#be185d", "#a16207", "#0e7490", "#4d7c0f", "#c2410c", "#6d28d9")
FONT, SMALL, BOLD, TITLE = ("TkDefaultFont", 10), ("TkDefaultFont", 9), ("TkDefaultFont", 10, "bold"), ("TkDefaultFont", 13, "bold")

TIME_LIMITS = {"none": None, "10 s": 10, "1 min": 60, "5 min": 300, "30 min": 1800}

FLOW = (("R1", "Step 1: response →\nspace of the vertices"), ("P", "Step 2: pass along\none open edge"), ("C?", "Compare\nthe pulses"),
        ("C", "Step 3: close by\nthe last edges"), ("L", "Step 4: hidden vertices,\nlayer by layer"))
PEELING_FLOW = (("S", "The boundary edges\nfrom the first returns"), ("Q", "Peel a sheaf,\nrecalculate the data"),
                ("K", "The core:\nthe peeling ends")) + FLOW[2:]
FLOW_TIPS = {
    "R1": "Step 1. The pulses give the vertex space, the random walk A, the total length and the vertices next to the boundary.",
    "P": "Step 2. If a found vertex has one open edge, the rest of its equation is the vector of the next vertex.",
    "C?": "Step 3. The numbers F(k): pulses between two found vertices through the unknown part. If all of them are explained "
          "by edges, the graph is complete. If not, there are hidden vertices.",
    "C": "Step 3. The remaining edges are read off the numbers F(k).",
    "S": "The response without the reflections at the boundary is the scattering matrix. Its first terms give the lengths of the boundary edges, "
         "the valences of their ends, and which of them have a common end.",
    "Q": "A sheaf is a vertex all of whose edges except one are boundary edges. It is removed, and the scattering matrix is recalculated for the "
         "smaller graph.",
    "K": "Every vertex reached has at least two edges which are not found: leaf peeling cannot go on. The recalculated data are given to "
         "Steps 3 and 4 of the article.",
    "L": "Step 4. The unknown part is built outwards from the found vertices, one step h at a time. The pulses F(2j-2), F(2j-1) "
         "go j steps into it and back, so they test the layer j at once."}

GUIDE = """1. The graph
   - Choose an example, a random graph, or build the graph. '+ Boundary' and '+ Interior' add a vertex of this type, with
     the next free name (g1, g2, ... and v1, v2, ...) or with the name typed before. Then join them: choose or type two names
     and a length, then 'Add edge'. Loops (the same name twice) and parallel edges are allowed. New names typed for an edge
     create vertices, too; their type follows from the valence.
   - The boundary vertices are the vertices of valence one: the waves are sent and received there. If a vertex was added
     as a boundary vertex and has not exactly one edge, or as an interior vertex and has less than two, it is marked, and the
     reconstruction does not start: add or delete edges, or change the type below the list of the vertices.
   - The lengths must be commensurable: 2, 0.7, 5/3, or 3*sqrt(2) and sqrt(2). The step h is found automatically.
     For lengths with irrational ratios use the program Metric Graph Propagation.
   - Clicking two vertices in the picture (or a double click in the list) puts their names in the fields; vertices can be
     dragged.

2. Reconstruct (F5)
   The program computes the boundary response of the graph and then uses only this response. The graph is
   not used again until the final comparison. A response can also be opened from a file, without any graph.

3. The tabs
   - Procedure: the graph found so far. Orange: found in this step; green: found before; dashed: open edges,
     whose other ends are not known yet. On the right: what was computed, and the table of the found vertices.
     'Every detail' replaces the short text by the full one: what is used, computed, found and checked.
   - Details: the whole record as a tree. For every step: what is used, what is computed, what is found, what is
     checked. For Step 4 all the choices are listed, also those which were rejected, with the reason. A picture shows the
     layers of the chosen partial graph. 'Save the record' writes everything to a text file.
     Numbering: the partial graph 3.1 has two layers, the choice 3 in the layer 1 and after it the choice 1 in the layer 2;
     3.1.2 continues it by the choice 2 in the layer 3. The vertices of the layer 2 are y2.1, y2.2, ...
   - Response: the given pulses (bars) and those of the graph found (rings).
   - Distances: the eikonal coordinates of the found vertices, i.e. their distances to the boundary vertices.
   - Result: the given graph and the graph found, the checks, and what the theorems say. Coloured rings of one
     colour mark points at which all the waves are equal; such points can be glued.
   - All graphs: pictures of all the graphs found, while the search is running, too. A click chooses the graph which
     the other tabs show; a double click opens its steps.

4. The procedure (Reconstruction of Kirchhoff graphs with commensurable edge lengths ..., Section 5)
   Step 1. The pulses give a space with an operator A (the random walk on the graph divided into pieces of length h)
       and one vector for every boundary vertex. A vertex v of the graph is a vector with norm squared 1/valence.
   Step 2. If a found vertex has one open edge, the next vertex along it is found.
   Step 3. If all the pulses through the unknown part are explained by edges between found vertices, the graph is
       complete.
   Step 4. Otherwise there are hidden vertices. The unknown part is built in layers: the layer j contains the points
       at the distance j*h from the found vertices. Only the first j layers influence the pulses F(k) with k < 2j, so
       every layer is tested as soon as it is added, and wrong choices are dropped early.
   The response gives the amplitudes, the eikonals give the times.
   Order of Step 4: usually every choice is followed to its end before the next one. With 'small valences first' the partial graphs are
   considered in the order of increasing largest valence of the new vertices: at first all the valences up to the given number,
   then the bound grows by one each time. The graphs found are the same, but the expensive part with large valences comes last,
   so the first graph is usually found faster. If such a search is stopped, the program says up to which valence it is complete.

   Method 'leaf peeling' (S. Avdonin, P. Kurasov) instead of Steps 1 and 2: the first returns of the waves show the boundary
   edges, their lengths, the valences of their ends, and which of them have a common end. A vertex all of whose edges except
   one are boundary edges (a sheaf) is removed, the data are recalculated for the smaller graph, and so on. A tree is found
   completely. If there are cycles, the peeling stops at the core; the recalculated data are then given to Steps 3 and 4.
   Both methods give the same graphs. In the pictures the part found by leaf peeling is green, the part found after it is
   blue, and red bars across the edges show the places where the peeling stops.

5. What is guaranteed
   - Every graph found has the given response (Theorem 1).
   - 'Find all graphs' runs the search to its end. Then ALL the Kirchhoff graphs with lengths that are multiples of h
     and with this response are found. If there is only one, the graph is determined by its response.
   - If every branching vertex of the cyclic part has a tree or a boundary edge, Steps 1-3 suffice (Theorem 3). The
     graph is then the only one without hidden vertices; graphs with hidden vertices may have the same response.
   - There is no limit on the number of the hidden vertices, but the time grows with it. The search can be stopped,
     or a time limit can be set; the program always says whether the search was complete."""


class Tooltip:
    def __init__(self, widget, text):
        self.widget, self.text, self.window = widget, text, None
        widget.bind("<Enter>", self._show, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _show(self, _event=None):
        if self.window is None:
            self.window = tk.Toplevel(self.widget)
            self.window.wm_overrideredirect(True)
            self.window.wm_geometry(f"+{self.widget.winfo_rootx() + 12}+"
                                    f"{self.widget.winfo_rooty() + self.widget.winfo_height() + 4}")
            tk.Label(self.window, text=self.text, background="#fffbe6", relief="solid", borderwidth=1, justify="left",
                     wraplength=340, padx=6, pady=3).pack()

    def _hide(self, _event=None):
        if self.window is not None:
            self.window.destroy()
            self.window = None


class Frame2D:
    """Transformation of the plane of a picture to a rectangle of a canvas."""

    def __init__(self, points, box, margin=46):
        x0, y0, x1, y1 = box
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        width, height = max(xs) - min(xs) or 1e-6, max(ys) - min(ys) or 1e-6
        self.scale = min((x1 - x0 - 2 * margin) / width, (y1 - y0 - 2 * margin) / height, 190)
        self.scale = max(self.scale, 1.0)
        self.cx, self.cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        self.mx, self.my = (x0 + x1) / 2, (y0 + y1) / 2

    def __call__(self, p):
        return self.mx + (p[0] - self.cx) * self.scale, self.my + (p[1] - self.cy) * self.scale

    def back(self, x, y):
        return (x - self.mx) / self.scale + self.cx, (y - self.my) / self.scale + self.cy


class _Positions(dict):
    """Positions of the vertices of the graphs found, computed when a graph is shown for the first time."""

    def __init__(self, window):
        super().__init__()
        self.window = window

    def __missing__(self, number):
        self[number] = self.window._positions_of(self.window.run.solutions[number])
        return self[number]


class ReconstructionGUI:
    def __init__(self, root):
        self.root = root
        root.title(f"{version.APP_NAME} {version.__version__}")
        root.geometry(f"{min(1420, root.winfo_screenwidth() - 40)}x{min(860, root.winfo_screenheight() - 110)}")
        root.minsize(1060, 640)
        self.edges = []                    # given graph: [a, b, exact length, text]
        self.types = {}                    # vertices whose type was chosen; the type of the others follows from the valence
        self.kinds, self._listed = {}, []  # the types of all the vertices; the vertices in the order of the list
        self.count, self.wrong, self.unfinished = {}, set(), set()     # valences; vertices with too many or too few edges for their type
        self._loose = set()                # vertices without edges which were not placed by hand
        self.positions = {}
        self.run = None
        self.given_response = None         # Run made from a response file
        self.solution = 0
        self.step = 0
        self.found_positions = []
        self.thread, self.stop_flag, self.queue = None, threading.Event(), queue.Queue()
        self._drag, self._picked, self._playing, self._transform = None, [], None, None
        self.details = None                # Details of the run shown
        self._items, self._tree_of = {}, None       # entries of the tree of details; the run and the state it was made for
        self._cells, self._waiting, self._reduced, self._drawn_grid = {}, None, {}, None
        self.detailed = tk.BooleanVar(value=False)
        self.method = tk.StringVar(value=METHODS["space"])
        self.small_first = tk.BooleanVar(value=False)       # the order of Step 4
        self.start_valence = tk.StringVar(value="2")
        self.random_loops, self.random_multiple = tk.BooleanVar(value=True), tk.BooleanVar(value=True)
        self.glued = tk.BooleanVar(value=False)
        self._build()
        self.load_example("main example of the article (Figure 1)")
        self.root.after(80, self._poll)

    # ------------------------------------------------------------------ layout
    def _build(self):
        menubar = tk.Menu(self.root)
        menu = tk.Menu(menubar, tearoff=0)
        examples = tk.Menu(menu, tearoff=0)
        for name in EXAMPLES:
            examples.add_command(label=name, command=lambda n=name: self.load_example(n))
        menu.add_cascade(label="Examples", menu=examples)
        menu.add_command(label="Random graph...", command=self.random_dialog)
        menu.add_separator()
        menu.add_command(label="Open graph or response...", accelerator="Ctrl+O", command=self.open_file)
        menu.add_command(label="Save graph...", accelerator="Ctrl+S", command=self.save_graph)
        menu.add_command(label="Save response...", command=self.save_response)
        menu.add_command(label="Save report...", command=self.save_report)
        menu.add_command(label="Save the detailed record...", command=self.save_details)
        menu.add_separator()
        menu.add_command(label="Exit", command=self.root.destroy)
        menubar.add_cascade(label="File", menu=menu)
        menu = tk.Menu(menubar, tearoff=0)
        menu.add_command(label="Reconstruct", accelerator="F5", command=self.start)
        menu.add_command(label="Find all graphs", command=self.more)
        menu.add_command(label="Stop", accelerator="Esc", command=self.stop)
        menu.add_separator()
        for name in METHODS.values():
            menu.add_radiobutton(label="Method: " + name, variable=self.method, value=name)
        menu.add_checkbutton(label="Step 4: small valences first", variable=self.small_first)
        menu.add_separator()
        menu.add_checkbutton(label="Show every detail of the steps", variable=self.detailed, command=self._fill_explanation)
        menubar.add_cascade(label="Compute", menu=menu)
        menu = tk.Menu(menubar, tearoff=0)
        menu.add_command(label="Guide and the procedure", command=self.show_guide)
        menu.add_command(label="About", command=self.show_about)
        menubar.add_cascade(label="Help", menu=menu)
        self.root.config(menu=menubar)
        self.root.bind("<F5>", lambda _e: self.start())
        self.root.bind("<Escape>", lambda _e: self.stop())
        self.root.bind("<Control-o>", lambda _e: self.open_file())
        self.root.bind("<Control-s>", lambda _e: self.save_graph())
        for key, change in (("<Left>", -1), ("<Right>", 1)):
            self.root.bind(key, lambda e, c=change: None if e.widget.winfo_class() in
                           ("TEntry", "Entry", "Text", "TCombobox", "Listbox", "TNotebook", "Treeview") else self._arrow(c))

        paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True)
        left, right = ttk.Frame(paned, padding=6), ttk.Frame(paned)
        paned.add(left, weight=0)
        paned.add(right, weight=1)
        self.left_tabs = ttk.Notebook(left, width=392)
        self.left_tabs.pack(fill=tk.BOTH, expand=True)
        setup, text_tab = ttk.Frame(self.left_tabs, padding=6), ttk.Frame(self.left_tabs, padding=6)
        self.left_tabs.add(setup, text="Setup")
        self.left_tabs.add(text_tab, text="Report")
        self._build_setup(setup)
        self._build_report(text_tab)

        self.tabs = ttk.Notebook(right)
        self.tabs.pack(fill=tk.BOTH, expand=True, padx=(0, 6), pady=6)
        self.graph_tab, self.steps_tab, self.details_tab, self.response_tab, self.distance_tab, self.result_tab, self.all_tab = (
            ttk.Frame(self.tabs) for _ in range(7))
        for tab, name in ((self.graph_tab, "Given graph"), (self.steps_tab, "Procedure"), (self.details_tab, "Details"),
                          (self.response_tab, "Response"), (self.distance_tab, "Distances"), (self.result_tab, "Result"),
                          (self.all_tab, "All graphs")):
            self.tabs.add(tab, text=f"  {name}  ")
        self.tabs.bind("<<NotebookTabChanged>>", lambda _e: self._tab_opened())
        self.graph_canvas = self._canvas(self.graph_tab, self.draw_given)
        self.graph_canvas.bind("<ButtonPress-1>", self._press)
        self.graph_canvas.bind("<B1-Motion>", self._move_vertex)
        self.graph_canvas.bind("<ButtonRelease-1>", self._release)
        self._build_steps(self.steps_tab)
        self._build_details(self.details_tab)
        bar = ttk.Frame(self.response_tab, padding=(8, 6))
        bar.pack(fill=tk.X)
        ttk.Label(bar, text="Source of the pulse:").pack(side=tk.LEFT)
        self.source = tk.StringVar()
        self.source_box = ttk.Combobox(bar, textvariable=self.source, state="readonly", width=10)
        self.source_box.pack(side=tk.LEFT, padx=6)
        self.source_box.bind("<<ComboboxSelected>>", lambda _e: self.draw_response())
        self.response_note = ttk.Label(bar, foreground=MUTED)
        self.response_note.pack(side=tk.LEFT, padx=8)
        self.response_canvas = self._canvas(self.response_tab, self.draw_response)
        self.distance_canvas = self._canvas(self.distance_tab, self.draw_distances)
        self._build_result(self.result_tab)
        self._build_all(self.all_tab)

    def _canvas(self, parent, draw, **options):
        canvas = tk.Canvas(parent, background="white", highlightthickness=0, **options)
        canvas.pack(fill=tk.BOTH, expand=True)
        canvas.bind("<Configure>", lambda _e: draw())
        return canvas

    @staticmethod
    def _hint(parent, text):
        label = ttk.Label(parent, text=text, foreground=MUTED, wraplength=354, justify="left")
        label.pack(anchor="w", pady=(0, 4))
        return label

    def _build_setup(self, tab):
        row = ttk.Frame(tab)
        row.pack(fill=tk.X, pady=(0, 6))
        button = ttk.Menubutton(row, text="Examples ▾")
        menu = tk.Menu(button, tearoff=0)
        for name in EXAMPLES:
            menu.add_command(label=name, command=lambda n=name: self.load_example(n))
        button.configure(menu=menu)
        button.pack(side=tk.LEFT, expand=True, fill=tk.X)
        for text, command, tip in (("Random...", self.random_dialog, "A random graph with chosen numbers of vertices and cycles, with or without loops and multiple edges."),
                                   ("Open...", self.open_file, "Open a graph or a response (Ctrl+O). Graph files are common "
                                                               "with Metric Graph Propagation."),
                                   ("Clear", self.clear, "Start from an empty graph.")):
            b = ttk.Button(row, text=text, command=command, width={"Random...": 9, "Open...": 6}.get(text, 5))
            b.pack(side=tk.LEFT, padx=(3, 0))
            Tooltip(b, tip)

        box = ttk.LabelFrame(tab, text=" ① The graph ", padding=6)
        box.pack(fill=tk.BOTH, expand=True)
        self._hint(box, "Add vertices, then join them: two names and a length (the same name twice makes a loop).")
        row = ttk.Frame(box)
        row.pack(fill=tk.X, pady=(0, 4))
        ttk.Label(row, text="name").pack(side=tk.LEFT)
        self.name_var = tk.StringVar()
        entry = ttk.Entry(row, textvariable=self.name_var, width=6)
        entry.pack(side=tk.LEFT, padx=(3, 6))
        Tooltip(entry, "The name of the new vertex. Leave it empty for the next free one: g1, g2, … on the boundary, v1, v2, … inside.")
        for text, kind, tip in (("+ Boundary", graphs.BOUNDARY, "A new boundary vertex: in the end it must have exactly one edge."),
                                ("+ Interior", graphs.INTERIOR, "A new interior vertex: in the end it must have at least two edges (a loop counts "
                                                                "twice).")):
            b = ttk.Button(row, text=text, command=lambda k=kind: self.add_vertex(k))
            b.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 3))
            Tooltip(b, tip)
        row = ttk.Frame(box)
        row.pack(fill=tk.X, pady=(0, 6))
        self.a_var, self.b_var, self.length_var = tk.StringVar(), tk.StringVar(), tk.StringVar(value="1")
        self.end_boxes = []
        for text, variable in (("from", self.a_var), ("to", self.b_var)):
            ttk.Label(row, text=text).pack(side=tk.LEFT)
            entry = ttk.Combobox(row, textvariable=variable, width=5)
            entry.pack(side=tk.LEFT, padx=(2, 4))
            entry.bind("<Return>", lambda _e: self.add_edge())
            Tooltip(entry, "Choose a vertex or type its name. A new name creates a vertex whose type follows from the valence.")
            self.end_boxes.append(entry)
        ttk.Label(row, text="length").pack(side=tk.LEFT)
        entry = ttk.Entry(row, textvariable=self.length_var, width=5)
        entry.pack(side=tk.LEFT, padx=(2, 4))
        entry.bind("<Return>", lambda _e: self.add_edge())
        b = ttk.Button(row, text="Add edge", command=self.add_edge, width=8)
        b.pack(side=tk.LEFT, expand=True, fill=tk.X)
        Tooltip(b, "Enter")
        lists = ttk.Frame(box)
        lists.pack(fill=tk.BOTH, expand=True)
        for column in (0, 1):
            lists.columnconfigure(column, weight=1, uniform="lists")
        lists.rowconfigure(1, weight=1)
        self.vertex_list, self.edge_list = (self._list(lists, column, title) for column, title in enumerate(("Vertices", "Edges")))
        self.vertex_list.bind("<<ListboxSelect>>", lambda _e: self.draw_given())
        self.vertex_list.bind("<Delete>", lambda _e: self.delete_vertices())
        self.vertex_list.bind("<Double-Button-1>", lambda _e: self._pick_listed())
        self.edge_list.bind("<<ListboxSelect>>", lambda _e: self._edge_selected())
        self.edge_list.bind("<Delete>", lambda _e: self.delete_edges())
        row = ttk.Frame(lists)
        row.grid(row=2, column=0, sticky="ew", padx=(0, 3), pady=(3, 0))
        button = ttk.Menubutton(row, text="Type ▾", width=7)
        menu = tk.Menu(button, tearoff=0)
        for text, kind in (("boundary", graphs.BOUNDARY), ("interior", graphs.INTERIOR), ("by the valence", None)):
            menu.add_command(label=text, command=lambda k=kind: self.set_type(k))
        button.configure(menu=menu)
        button.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 3))
        Tooltip(button, "Give the selected vertices this type. 'By the valence': the type is not fixed.")
        b = ttk.Button(row, text="Delete", command=self.delete_vertices, width=7)
        b.pack(side=tk.LEFT, expand=True, fill=tk.X)
        Tooltip(b, "Delete the selected vertices and their edges.")
        row = ttk.Frame(lists)
        row.grid(row=2, column=1, sticky="ew", padx=(3, 0), pady=(3, 0))
        for text, command, tip in (("Set length", self.set_length, "Give the selected edges the length typed above."),
                                   ("Delete", self.delete_edges, "Delete the selected edges.")):
            b = ttk.Button(row, text=text, command=command, width=9 if text == "Set length" else 7)
            b.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 3 if text == "Set length" else 0))
            Tooltip(b, tip)
        self.info = ttk.Label(box, text="", wraplength=354, justify="left")
        self.info.pack(anchor="w", pady=(6, 0))

        box = ttk.LabelFrame(tab, text=" ② Reconstruct from the response ", padding=6)
        box.pack(fill=tk.X, pady=6)
        self.run_button = ttk.Button(box, text="▶  Reconstruct   (F5)", command=self.start)
        self.run_button.pack(fill=tk.X, ipady=4)
        Tooltip(self.run_button, "The response of the graph is computed; after that only the response is used.")
        row = ttk.Frame(box)
        row.pack(fill=tk.X, pady=(4, 0))
        self.more_button = ttk.Button(row, text="Find all graphs", command=self.more)
        self.more_button.pack(side=tk.LEFT, expand=True, fill=tk.X)
        Tooltip(self.more_button, "Run the search to its end: all the graphs with the same boundary and the same response.")
        self.stop_button = ttk.Button(row, text="Stop", command=self.stop, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=(4, 0))
        row = ttk.Frame(box)
        row.pack(fill=tk.X, pady=(6, 0))
        ttk.Label(row, text="method:").pack(side=tk.LEFT)
        method = ttk.Combobox(row, textvariable=self.method, values=list(METHODS.values()), width=30, state="readonly")
        method.pack(side=tk.LEFT, padx=4, fill=tk.X, expand=True)
        Tooltip(method, "How the part of the graph near the boundary is found. Vertex space: Steps 1 and 2 of the article. Leaf peeling: the sheaves of "
                        "boundary edges are removed one after another, and the data are recalculated for the smaller graph; it finds trees and stops at the "
                        "cycles. Then both go on with Steps 3 and 4, and they give the same graphs.")
        row = ttk.Frame(box)
        row.pack(fill=tk.X, pady=(6, 0))
        ttk.Label(row, text="time limit:").pack(side=tk.LEFT)
        self.time_limit = tk.StringVar(value="none")
        limit = ttk.Combobox(row, textvariable=self.time_limit, values=list(TIME_LIMITS), width=8, state="readonly")
        limit.pack(side=tk.LEFT, padx=4)
        Tooltip(limit, "The search can also be stopped at any time. The program says whether it was complete.")
        detailed = ttk.Checkbutton(row, text="every detail of the steps", variable=self.detailed, command=self._fill_explanation)
        detailed.pack(side=tk.LEFT, padx=(8, 0))
        Tooltip(detailed, "In the tab Procedure: what is used, computed, found and checked in every step, with all the numbers. "
                          "The tab Details always contains the whole record, with the choices which were rejected.")
        row = ttk.Frame(box)
        row.pack(fill=tk.X, pady=(2, 0))
        small = ttk.Checkbutton(row, text="small valences first: ≤", variable=self.small_first)
        small.pack(side=tk.LEFT)
        Tooltip(small, "The order of Step 4. The partial graphs are considered in the order of increasing largest valence of the new vertices, so the "
                       "expensive part with large valences comes last. Usually the first graph is found faster. The graphs found are the same, in another "
                       "order. If the search is stopped, the program says up to which valence it is complete.")
        start = ttk.Spinbox(row, textvariable=self.start_valence, from_=2, to=99, width=3)
        start.pack(side=tk.LEFT, padx=4)
        Tooltip(start, "The first bound: the search begins with all the valences up to this number, then the bound grows by one each time. "
                       "If you know that the hidden vertices have valences up to n, a natural choice is n.")
        ttk.Label(row, text="then +1 each time").pack(side=tk.LEFT)

        def switch(*_):
            start.configure(state="normal" if self.small_first.get() else "disabled")
        self.small_first.trace_add("write", switch)
        switch()
        self.progress = ttk.Label(box, text="", foreground="#1d4ed8", wraplength=354, justify="left")
        self.progress.pack(anchor="w")

    @staticmethod
    def _list(parent, column, title):
        """A list with a title and a scroll bar in a column of ``parent``."""
        padding = (0, 3) if column == 0 else (3, 0)
        ttk.Label(parent, text=title, foreground=MUTED, font=SMALL).grid(row=0, column=column, sticky="w", padx=padding)
        frame = ttk.Frame(parent)
        frame.grid(row=1, column=column, sticky="nsew", padx=padding)
        box = tk.Listbox(frame, height=4, width=10, selectmode=tk.EXTENDED, exportselection=False, activestyle="none")
        scroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=box.yview)
        box.configure(yscrollcommand=scroll.set)
        box.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        return box

    def _build_report(self, tab):
        frame = ttk.Frame(tab)
        frame.pack(fill=tk.BOTH, expand=True)
        self.report_text = tk.Text(frame, wrap="none", font=("Courier New", 9), width=46, state=tk.DISABLED)
        sy = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.report_text.yview)
        sx = ttk.Scrollbar(frame, orient=tk.HORIZONTAL, command=self.report_text.xview)
        self.report_text.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        self.report_text.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        ttk.Button(tab, text="Copy report", command=self.copy_report).pack(fill=tk.X, pady=(4, 0))

    def _build_steps(self, tab):
        self.flow = tk.Canvas(tab, background="white", height=66, highlightthickness=0)
        self.flow.pack(fill=tk.X)
        self.flow.bind("<Configure>", lambda _e: self.draw_flow())
        self.flow.bind("<Motion>", self._flow_hover)
        self.flow.bind("<Leave>", lambda _e: self._flow_tip(None))
        controls = ttk.Frame(tab, padding=(8, 6))
        controls.pack(side=tk.BOTTOM, fill=tk.X)
        self.back_button = ttk.Button(controls, text="◀", width=4, command=lambda: self.move(-1))
        self.back_button.pack(side=tk.LEFT)
        self.next_button = ttk.Button(controls, text="▶", width=4, command=lambda: self.move(1))
        self.next_button.pack(side=tk.LEFT, padx=(2, 8))
        self.play_button = ttk.Button(controls, text="Play", width=7, command=self.play)
        self.play_button.pack(side=tk.LEFT)
        self.slider = ttk.Scale(controls, from_=0, to=1, orient=tk.HORIZONTAL, command=self._slider)
        self.slider.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10)
        self.step_label = ttk.Label(controls, text="", width=27)
        self.step_label.pack(side=tk.LEFT)
        ttk.Label(controls, text="Graph:").pack(side=tk.LEFT, padx=(8, 3))
        self.solution_var = tk.StringVar()
        self.solution_box = ttk.Combobox(controls, textvariable=self.solution_var, state="readonly", width=8)
        self.solution_box.pack(side=tk.LEFT)
        self.solution_box.bind("<<ComboboxSelected>>", lambda _e: self._choose(self.solution_box.current()))
        body = ttk.PanedWindow(tab, orient=tk.HORIZONTAL)
        body.pack(fill=tk.BOTH, expand=True)
        picture, side = ttk.Frame(body), ttk.Frame(body, padding=(8, 6))
        body.add(picture, weight=3)
        body.add(side, weight=2)
        self.step_canvas = self._canvas(picture, self.draw_step, width=560)
        head = ttk.Frame(side)
        head.pack(fill=tk.X)
        ttk.Checkbutton(head, text="Every detail", variable=self.detailed, command=self._fill_explanation).pack(side=tk.RIGHT)
        self.used = tk.Canvas(head, height=26, width=300, highlightthickness=0, background=self._background())
        self.used.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.explain = self._text(side, height=10, width=48)
        self.explain.master.pack(fill=tk.BOTH, expand=True, pady=(4, 6))
        ttk.Label(side, text="Vertices found").pack(anchor="w")
        frame = ttk.Frame(side)
        frame.pack(fill=tk.BOTH, expand=False)
        self.table = ttk.Treeview(frame, columns=("name", "valence", "open", "distance"), show="headings", height=6)
        for column, text, width in (("name", "vertex", 58), ("valence", "valence", 58), ("open", "open", 48),
                                    ("distance", "distances to the boundary", 210)):
            self.table.heading(column, text=text)
            self.table.column(column, width=width, anchor="w" if column == "distance" else "center", stretch=column == "distance")
        scroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        self.table.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.table.tag_configure("new", foreground=NEW)

    @staticmethod
    def _text(parent, **options):
        """A text with scroll bars (its frame has to be packed) and the styles of the record."""
        frame = ttk.Frame(parent)
        text = tk.Text(frame, wrap="word", relief="flat", font=FONT, state=tk.DISABLED, background="white", padx=8, pady=6,
                       spacing1=1, spacing3=4, **options)
        sy = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=text.yview)
        sx = ttk.Scrollbar(frame, orient=tk.HORIZONTAL, command=text.xview)
        text.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        text.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        text.tag_configure("title", font=TITLE, spacing3=8)
        text.tag_configure("item", font=BOLD, spacing1=12, spacing3=4)
        text.tag_configure("part", font=("TkDefaultFont", 8, "bold"), foreground=CHOSEN, spacing1=8, spacing3=2)
        text.tag_configure("table", font=("Courier New", 9), foreground="#344054", spacing1=0, spacing3=0, wrap="none", lmargin1=14)
        text.tag_configure("muted", foreground=MUTED, font=SMALL)
        text.tag_configure("ok", foreground=GOOD, font=BOLD)
        text.tag_configure("bad", foreground=BAD, font=BOLD)
        text.tag_configure("check", lmargin2=18)
        return text

    @staticmethod
    def _write_parts(text, item):
        """Writes what is used, computed, found and checked."""
        for name, lines in item.parts():
            text.insert(tk.END, PART_TITLES[name] + "\n", "part")
            for kind, line in lines:
                if kind in ("ok", "bad"):
                    text.insert(tk.END, "✓ " if kind == "ok" else "✗ ", (kind, "check"))
                    text.insert(tk.END, line + "\n", "check")
                else:
                    text.insert(tk.END, line + "\n", kind)

    # ------------------------------------------------------------------ the tab "Details"
    def _build_details(self, tab):
        bar = ttk.Frame(tab, padding=(8, 6))
        bar.pack(fill=tk.X)
        ttk.Label(bar, text="Every step: what is used, computed, found and checked.").pack(side=tk.LEFT)
        for text, command, tip in (("Save the record...", self.save_details, "The whole record with all the numbers as a text file."),
                                   ("Refresh", lambda: self._fill_tree(True), "Take over what the running search has done since."),
                                   ("Way to the graph", self.show_way, "Open the choices which lead to the graph chosen.")):
            button = ttk.Button(bar, text=text, command=command)
            button.pack(side=tk.RIGHT, padx=(6, 0))
            Tooltip(button, tip)
        body = ttk.PanedWindow(tab, orient=tk.HORIZONTAL)
        body.pack(fill=tk.BOTH, expand=True)
        left, self.details_side = ttk.Frame(body), ttk.PanedWindow(body, orient=tk.VERTICAL)
        body.add(left, weight=2)
        body.add(self.details_side, weight=3)
        self.tree = ttk.Treeview(left, columns=("result",), show="tree headings", selectmode="browse")
        self.tree.heading("#0", text="step", anchor="w")
        self.tree.heading("result", text="result", anchor="w")
        self.tree.column("#0", width=330, minwidth=160)
        self.tree.column("result", width=165, minwidth=80, stretch=False)
        sy = ttk.Scrollbar(left, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sy.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        left.rowconfigure(0, weight=1)
        left.columnconfigure(0, weight=1)
        for status, color in (("good", GOOD), ("bad", BAD), ("same", LINE), ("open", NEW)):
            self.tree.tag_configure(status, foreground=color)
        self.tree.bind("<<TreeviewOpen>>", lambda _e: self._open_item(self.tree.focus()))
        self.tree.bind("<<TreeviewSelect>>", lambda _e: self._show_item())
        self.details_text = self._text(self.details_side, height=16, width=60)
        self.details_side.add(self.details_text.master, weight=3)
        self.details_frame = ttk.Frame(self.details_side)
        self.details_canvas = self._canvas(self.details_frame, self._draw_item, height=250)

    def _has_record(self):
        run = self.run
        return run is not None and (run.space is not None if run.method == "space" else run.record.peeling is not None)

    def _fill_tree(self, again=False):
        """The entries of the tree; the lower ones are made when they are opened."""
        run = self.run
        now = (id(run), run.status if run else "")
        if not again and now == self._tree_of:
            return
        chosen = self._items.get(self.tree.focus())
        self._tree_of = now
        self.tree.delete(*self.tree.get_children())
        self._items = {}
        self.details = details_of(run) if self._has_record() else None
        if self.details is None:
            self._show_item()
            return
        top = self._add_items("", self.details.items())
        keep = next((i for i in top if chosen is not None and self._items[i].title == chosen.title), top[min(1, len(top) - 1)])
        for i in top:
            if self._items[i].key in ("R1", "S", "Q", "L"):
                self._open_item(i)
                self.tree.item(i, open=True)
        self.tree.focus(keep)
        self.tree.selection_set(keep)

    def _add_items(self, parent, items):
        out = []
        for item in items:
            i = self.tree.insert(parent, tk.END, text=item.title, values=(item.result,), tags=(item.status,) if item.status else ())
            self._items[i] = item
            if item.has_children:
                self.tree.insert(i, tk.END, text="…")
            out.append(i)
        return out

    def _open_item(self, i):
        """Makes the children of an entry when it is opened for the first time."""
        children = self.tree.get_children(i)
        if i in self._items and children and children[0] not in self._items:
            self.tree.delete(*children)
            self._add_items(i, self._items[i].children())

    def show_way(self):
        """Opens the entries which lead to the graph chosen."""
        solution = self.current
        if solution is None:
            return
        self.tabs.select(self.details_tab)
        self._fill_tree()
        node, way = solution.found.state.node, []
        while node is not None:
            way.append(node)
            node = node.parent
        key = "L" if way else "C"
        place = next((i for i in self.tree.get_children() if self._items[i].key == key), None)
        while place is not None:
            self._open_item(place)
            self.tree.item(place, open=True)
            deeper = next((i for i in self.tree.get_children(place) if i in self._items and self._items[i].node is not None
                           and any(self._items[i].node is node for node in way)), None)
            if deeper is None:
                break
            place = deeper
        if place is not None:
            self.tree.focus(place)
            self.tree.selection_set(place)
            self.tree.see(place)

    def _show_item(self):
        text, item = self.details_text, self._items.get(self.tree.focus())
        text.configure(state=tk.NORMAL)
        text.delete("1.0", tk.END)
        if item is None:
            text.insert(tk.END, "The record appears here after the reconstruction (F5).\n", "muted")
        else:
            text.insert(tk.END, item.title + "\n", "title")
            if item.result:
                text.insert(tk.END, item.result[0].upper() + item.result[1:] + ".\n", item.status if item.status in ("ok", "bad") else "muted")
            self._write_parts(text, item)
        text.configure(state=tk.DISABLED)
        picture = item is not None and (item.node is not None and item.node.graph.nu or isinstance(item.key, tuple) and item.key[0] == "G"
                                        or item.key == "K" and self.current is not None)
        shown = str(self.details_frame) in self.details_side.panes()
        if picture and not shown:
            self.details_side.add(self.details_frame, weight=2)
        elif shown and not picture:
            self.details_side.forget(self.details_frame)
        if picture:
            self._draw_item()

    def _draw_item(self):
        """The partial graph of a choice in Step 4, drawn in layers, or one of the graphs found."""
        canvas, item = self.details_canvas, self._items.get(self.tree.focus())
        canvas.delete("all")
        width, height = canvas.winfo_width(), canvas.winfo_height()
        if item is None or width < 50:
            return
        if isinstance(item.key, tuple) and item.key[0] == "G":
            k = item.key[1]
            canvas.create_text(12, 14, anchor="w", font=BOLD, fill=INK, text=f"Graph {k + 1}")
            self._draw_compared(canvas, self.run.solutions[k].found.edges, self.found_positions[k], self.run.solutions[k].picture,
                                (0, 18, width, height - 4), margin=40, found=self.run.solutions[k].found)
            return
        if item.key == "K" and self.current is not None:
            canvas.create_text(12, 14, anchor="w", font=BOLD, fill=INK, text=f"Where leaf peeling stops, on the graph {self.solution + 1}")
            self._draw_compared(canvas, self.current.found.edges, self.found_positions[self.solution], None, (0, 18, width, height - 4), margin=40,
                                found=self.current.found)
            return
        node, record = item.node, self.run.record
        if node is None or not node.graph.nu:
            return
        g, names = node.graph, [record.state.names[x] for x in record.active]
        ends = {len(g.nu) - len(node.ends) + a: r for a, r in enumerate(node.ends) if r}
        columns, bends = layers_layout(g, len(names))
        last = max(g.layer)
        left, right = 60, width - 70
        at = lambda column: left + (right - left) * column / max(last, 1)
        place = {}
        for column, members in enumerate(columns):
            for k, v in enumerate(members):
                place[v] = (at(column), 40 + (height - 56) * (k + 0.5) / len(members))
        for column in range(last + 1):
            x = at(column)
            if column:
                canvas.create_rectangle(x - 26, 30, x + 26, height - 8, fill="#fff7ed" if column == last else "#f0fdfa", outline="")
            canvas.create_text(x, 16, text="found" if column == 0 else f"layer {column}", font=SMALL, fill=MUTED)
        color = lambda y: NEW if g.layer[y] == last else FOUND
        for y in range(len(g.nu)):
            for v, m in enumerate(g.roots[y]):
                self._bundle(canvas, place["v", v], place[y], m, color(y))
            for z, m in g.near[y].items():
                if z < y and g.layer[z] < g.layer[y]:
                    self._bundle(canvas, place[z], place[y], m, color(y))
                elif z < y:
                    (x0, y0), (x1, y1) = place[z], place[y]
                    for k in range(m):
                        bend = 16 + 9 * bends[z, y] + 7 * k
                        canvas.create_line(x0, y0, x0 + bend, (y0 + y1) / 2, x1, y1, smooth=True, fill=color(y), width=2)
                elif z == y:
                    x0, y0 = place[y]
                    for k in range(m // 2):
                        r = 7 + 3 * k
                        canvas.create_oval(x0 - r, y0 - 2 * r, x0 + r, y0, outline=color(y), width=2)
        for y, r in ends.items():
            x0, y0 = place[y]
            for k in range(r):
                canvas.create_line(x0, y0, x0 + 34, y0 + 9 * (k - (r - 1) / 2), fill=OPEN, width=2, dash=(4, 3))
        for v, name in enumerate(names):
            x, y = place["v", v]
            canvas.create_oval(x - 6, y - 6, x + 6, y + 6, fill=FOUND, outline="")
            canvas.create_text(x - 12, y, text=name, anchor="e", font=BOLD, fill=FOUND)
        for y in range(len(g.nu)):
            x0, y0 = place[y]
            r = 3.5 if g.nu[y] == 2 else 6
            canvas.create_oval(x0 - r, y0 - r, x0 + r, y0 + r, fill="white" if g.nu[y] == 2 else color(y), outline=color(y), width=2)
            loops = g.near[y].get(y, 0) // 2
            canvas.create_text(x0 - 4, y0 - (12 if not loops else 20 + 6 * (loops - 1)), text=g.name(y) + (f" ({g.nu[y]})" if g.nu[y] > 2 else ""), font=SMALL, fill=INK)
        title = f"Partial graph {g.number}" if node.kind == "graph" and node.status != "repeated" else f"Layer {last}"
        canvas.create_text(8, height - 10, anchor="w", font=SMALL, fill=MUTED, text=f"{title}.  (…): valence"
                           + ("; dashed: open edges" if ends else ""))

    @staticmethod
    def _bundle(canvas, p, q, count, color):
        """Parallel edges between two points."""
        nx, ny = -(q[1] - p[1]), q[0] - p[0]
        norm = math.hypot(nx, ny) or 1
        for k in range(count):
            d = 24 * (k - (count - 1) / 2)
            canvas.create_line(*p, (p[0] + q[0]) / 2 + d * nx / norm, (p[1] + q[1]) / 2 + d * ny / norm, *q, smooth=True, fill=color, width=2)

    def save_details(self):
        if not self._has_record():
            messagebox.showinfo("Save the record", "There is no record yet: press Reconstruct (F5).")
            return
        name = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text files", "*.txt")])
        if name:
            self._write(name, details_text(self.run))

    # ------------------------------------------------------------------ the tab "All graphs"
    def _build_all(self, tab):
        bar = ttk.Frame(tab, padding=(8, 6))
        bar.pack(fill=tk.X)
        self.all_more = ttk.Button(bar, text="Find all graphs", command=self.more)
        self.all_more.pack(side=tk.LEFT)
        self.all_stop = ttk.Button(bar, text="Stop", command=self.stop, state=tk.DISABLED)
        self.all_stop.pack(side=tk.LEFT, padx=(4, 10))
        self.all_note = ttk.Label(bar, text="", justify="left")
        self.all_note.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.all_note.bind("<Configure>", lambda e: self.all_note.configure(wraplength=max(200, e.width - 10)))
        glue = ttk.Checkbutton(bar, text="Glued (reduced graphs)", variable=self.glued, command=self._glue_changed)
        glue.pack(side=tk.RIGHT)
        Tooltip(glue, "Points with equal waves are glued. The graphs of one family have the same reduced graph (Proposition 8).")
        bottom = ttk.Frame(tab, padding=(8, 6))
        bottom.pack(side=tk.BOTTOM, fill=tk.X)
        self.all_buttons = []
        for text, command, tip in (("Save this graph...", self.save_found, "Save the graph chosen; it can be opened as a given graph."),
                                   ("Compare", lambda: self.tabs.select(self.result_tab), "The graph chosen beside the given one, and its checks."),
                                   ("Details", self.show_way, "The choices which lead to the graph chosen."),
                                   ("Steps", lambda: self.tabs.select(self.steps_tab), "How the graph chosen was found, step by step.")):
            button = ttk.Button(bottom, text=text, command=command)
            button.pack(side=tk.RIGHT, padx=(6, 0))
            Tooltip(button, tip)
            self.all_buttons.append(button)
        self.all_text = ttk.Label(bottom, text="", justify="left")
        self.all_text.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.all_text.bind("<Configure>", lambda e: self.all_text.configure(wraplength=max(200, e.width - 10)))
        frame = ttk.Frame(tab)
        frame.pack(fill=tk.BOTH, expand=True)
        self.all_canvas = tk.Canvas(frame, background="#f9fafb", highlightthickness=0)
        self.all_scroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.all_canvas.yview)
        self.all_canvas.configure(yscrollcommand=self._all_scrolled)
        self.all_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.all_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.all_canvas.bind("<Configure>", lambda _e: self.draw_all())
        self.all_canvas.bind("<Button-1>", lambda e: self._all_click(e))
        self.all_canvas.bind("<Double-Button-1>", lambda e: self._all_click(e) is not None and self.tabs.select(self.steps_tab))
        self.all_canvas.bind("<MouseWheel>", lambda e: self.all_canvas.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        for key, change in (("<Button-4>", -1), ("<Button-5>", 1)):
            self.all_canvas.bind(key, lambda _e, c=change: self.all_canvas.yview_scroll(c, "units"))

    def _grid(self):
        """(columns, width, height) of the cells: as large as possible if all of them fit into the window."""
        width, height = self.all_canvas.winfo_width() - 12, self.all_canvas.winfo_height() - 12
        number = len(self.run.solutions) if self.run else 0
        most = max(1, width // CELL[0])
        best = (0, most, width / most, max(CELL[1], min(0.72 * width / most, 330)))
        for columns in range(1, min(most, number) + 1):
            wide, high = width / columns, height / -(-number // columns)
            if high >= CELL[1]:
                best = max(best, (min(0.72 * wide, high), columns, wide, high))
        return best[1:]

    def draw_all(self):
        """All the graphs found; only the visible pictures are drawn."""
        canvas, run = self.all_canvas, self.run
        canvas.delete("all")
        self._cells = {}
        if canvas.winfo_width() < 50:
            return
        self._all_texts()
        if run is None or not run.solutions:
            canvas.configure(scrollregion=(0, 0, 1, 1))
            text = ("The graphs appear here after the reconstruction (F5)." if run is None else
                    "The search was stopped before a graph was found." if run.status == "stopped" else "There is no such graph.")
            canvas.create_text(canvas.winfo_width() / 2, canvas.winfo_height() / 2, text=text, font=FONT, fill=MUTED)
            return
        self._drawn_grid = self._grid()
        self._all_extent()
        self._draw_visible()

    def _all_extent(self):
        columns, _, high = self._grid()
        rows = -(-len(self.run.solutions) // columns)
        self.all_canvas.configure(scrollregion=(0, 0, self.all_canvas.winfo_width(), max(rows * high + 12, self.all_canvas.winfo_height())),
                                  yscrollincrement=high / 4)

    def _all_scrolled(self, first, last):
        self.all_scroll.set(first, last)
        if self.run is not None and self.run.solutions and self._waiting is None:
            self._waiting = self.root.after(15, self._draw_visible)

    def _draw_visible(self):
        """Draws the visible cells which are not drawn yet, for a short time; then the window gets its turn."""
        if self._waiting is not None:
            self.root.after_cancel(self._waiting)
        self._waiting = None
        run, canvas = self.run, self.all_canvas
        if run is None or not run.solutions or canvas.winfo_width() < 50 or not canvas.winfo_viewable():
            return
        columns, _, high = self._grid()
        top = canvas.canvasy(0)
        first = max(0, int((top - 6) // high)) * columns
        last = min(len(run.solutions), (int((top + canvas.winfo_height()) // high) + 1) * columns)
        started = time.time()
        for k in range(first, last):
            if k not in self._cells:
                self._draw_cell(k)
                if time.time() - started > 0.08:
                    self._waiting = self.root.after(5, self._draw_visible)
                    return
        if len(self._cells) > 150:                              # forget the pictures which are far away
            for k in [k for k in self._cells if not first - 40 <= k < last + 40]:
                canvas.delete(*self._cells.pop(k))

    def _draw_cell(self, k):
        canvas, solution = self.all_canvas, self.run.solutions[k]
        columns, wide, high = self._grid()
        x, y = 6 + wide * (k % columns), 6 + high * (k // columns)
        frame = canvas.create_rectangle(x + 4, y + 4, x + wide - 4, y + high - 4, fill="white", width=2,
                                        outline=CHOSEN if k == self.solution else FAINT)
        good = all(c.passed for c in solution.checks)
        canvas.create_text(x + 14, y + 18, anchor="w", font=BOLD, fill=INK, text=f"Graph {k + 1}")
        color = {"isometric": GOOD, "gluing": "#7e22ce", "different": "#c2410c"}.get(solution.relation, MUTED)
        canvas.create_text(x + wide - 14, y + 18, anchor="e", font=SMALL, fill=color if good else BAD,
                           text=(SHORT_RELATION[solution.relation] if solution.relation != "unknown" else "") if good else "A CHECK FAILED")
        self._draw_compared(canvas, solution.found.edges, self.found_positions[k], solution.picture,
                            (x + 6, y + 24, x + wide - 6, y + high - 22), glued=self.glued.get(), margin=30, note=False, found=solution.found)
        p = solution.picture
        words = [f"{len(solution.found.edges)} edges"]
        if p is not None:
            words.append("visible" if p.visible else "visible after gluing" if p.visible_after_gluing else "not visible")
        if solution.found.peeled:
            words.append(f"leaf peeling: {self.run.measure(self._peeled_length(solution.found))} of "
                         f"{self.run.measure(sum(e[2] for e in solution.found.edges))}")
        if len(self.run.families) > 1:
            words.insert(0, f"family {solution.family + 1}")
        last = canvas.create_text(x + 14, y + high - 15, anchor="w", font=SMALL, fill=MUTED, text=",  ".join(words))
        self._cells[k] = range(frame, last + 1)                 # the numbers of the items of this cell

    def _all_texts(self):
        run, solution = self.run, self.current
        if run is None:
            self.all_note.configure(text="")
        else:
            text = search_text(run)
            if len(run.families) > 1:
                text += f" They form {len(run.families)} families; the graphs of one family are related by gluing."
            self.all_note.configure(text=text)
        for button in self.all_buttons:
            button.configure(state=tk.NORMAL if solution else tk.DISABLED)
        if solution is None:
            self.all_text.configure(text="")
            return
        edges = solution.found.edges
        listed = edges_text(run, edges[:40]) + (f", … ({len(edges)} edges)" if len(edges) > 40 else "")
        self.all_text.configure(text=f"Graph {self.solution + 1}{found_as(solution)}: {listed}")

    def _all_click(self, event):
        if self.run is None or not self.run.solutions:
            return None
        columns, wide, high = self._grid()
        column = int((event.x - 6) // wide)
        k = int((self.all_canvas.canvasy(event.y) - 6) // high) * columns + column
        if not (0 <= column < columns and 0 <= k < len(self.run.solutions)):
            return None
        self._choose(k)
        return k

    def _mark_chosen(self):
        """The frame of the graph chosen, and its text."""
        for k, items in self._cells.items():
            self.all_canvas.itemconfigure(items[0], outline=CHOSEN if k == self.solution else FAINT)
        self._all_texts()

    def _glue_changed(self):
        self.draw_result()
        self.draw_all()

    def save_found(self):
        solution = self.current
        if solution is None:
            return
        name = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON files", "*.json")],
                                            initialfile=f"graph {self.solution + 1}.json")
        if name:
            count = solution.found.valence
            data = {"vertices": [{"name": v, "type": "boundary" if n == 1 else "interior"} for v, n in count.items()],
                    "edges": [{"a": a, "b": b, "length": str(self.run.h * n)} for a, b, n in solution.found.edges]}
            self._write(name, json.dumps(data, indent=2, ensure_ascii=False))

    def _tab_opened(self):
        chosen = self.tabs.select()
        if chosen == str(self.details_tab):
            self._fill_tree()
        elif chosen == str(self.all_tab):
            self.root.after_idle(self._draw_visible)

    def _arrow(self, change):
        """Left and right: the next step, in the tab with all the graphs the next graph."""
        if self.tabs.select() != str(self.all_tab):
            self.move(change)
        elif self.current is not None:
            k = self.solution + change
            if 0 <= k < len(self.run.solutions):
                self._choose(k)
                columns, _, high = self._grid()
                top, whole = high * (k // columns), high * -(-len(self.run.solutions) // columns) + 12
                if not self.all_canvas.canvasy(0) <= top <= self.all_canvas.canvasy(0) + self.all_canvas.winfo_height() - high:
                    self.all_canvas.yview_moveto(top / whole)

    def _background(self):
        return ttk.Style().lookup("TFrame", "background") or self.root.cget("background")

    def _build_result(self, tab):
        self.result_text = tk.Text(tab, wrap="word", height=12, relief="flat", font=FONT, state=tk.DISABLED,
                                   background="#f9fafb", padx=14, pady=10, spacing3=3)
        self.result_text.pack(side=tk.BOTTOM, fill=tk.X)
        self.result_text.tag_configure("head", font=BOLD, spacing1=6)
        self.result_text.tag_configure("good", foreground=GOOD, font=BOLD)
        self.result_text.tag_configure("bad", foreground=BAD, font=BOLD)
        self.result_text.tag_configure("muted", foreground=MUTED)
        bar = ttk.Frame(tab, padding=(8, 5))
        bar.pack(fill=tk.X)
        self.glue_box = ttk.Checkbutton(bar, text="Glue the points with equal waves (reduced graphs)", variable=self.glued,
                                        command=self._glue_changed)
        self.glue_box.pack(side=tk.LEFT)
        Tooltip(self.glue_box, "Points at which all the waves from the boundary are equal can be glued without changing the "
                               "response (Proposition 8). Two graphs related by gluing have the same reduced graph.")
        self.result_canvas = self._canvas(tab, self.draw_result)

    # ------------------------------------------------------------------ the given graph
    def load_example(self, name):
        self._set_graph(EXAMPLES[name], EXAMPLES[name]["description"])

    def _set_graph(self, data, note=""):
        try:
            edges = [(a, b, value) for a, b, value in load_edges(data)]
            types = load_types(data)
        except (KeyError, ValueError, TypeError) as error:
            messagebox.showerror("Graph", str(error))
            return
        self.edges = [[a, b, value, str(e["length"])] for (a, b, value), e in zip(edges, data["edges"])]
        self.types = types
        self.positions = {}
        self.given_response = None
        self._changed(note)

    def _integer_edges(self):
        """Edges with integer lengths for the pictures; equal lengths if they are not commensurable."""
        if not self.edges:
            return []
        try:
            _, numbers = graphs.common_step([e[2] for e in self.edges])
        except graphs.GraphError:
            numbers = [1] * len(self.edges)
        return [(e[0], e[1], n) for e, n in zip(self.edges, numbers)]

    def _changed(self, note=""):
        """The graph was changed: old results are invalid."""
        self.stop()
        self.run, self.solution, self.step, self.found_positions, self._reduced = None, 0, 0, {}, {}
        self._picked = []
        self._stop_playing()
        self._fill_vertices()
        chosen = self.edge_list.curselection()
        self.edge_list.delete(0, tk.END)
        for a, b, _, text in self.edges:
            self.edge_list.insert(tk.END, f"{a} – {b}     {text}" + ("     (loop)" if a == b else ""))
        for i in chosen:
            if i < len(self.edges):
                self.edge_list.selection_set(i)
        self._place()
        self._update_info()
        self.progress.configure(text=note)
        self._set_report("Press Reconstruct (F5): the data, the steps and the checks appear here.")
        self._fill_tree()
        self._refresh()
        self.tabs.select(self.graph_tab)

    def _classify(self):
        """All the vertices (the boundary first) and their types: the type chosen or, if there is none, that given by the valence."""
        edges = [tuple(e[:3]) for e in self.edges]
        self.count = graphs.valences(edges)
        self.kinds = {v: graphs.BOUNDARY if n == 1 else graphs.INTERIOR for v, n in self.count.items()}
        self.kinds.update(self.types)
        errors = graphs.type_errors(edges, self.types)
        self.wrong = {v for v in errors if self.types[v] == graphs.BOUNDARY and self.count.get(v, 0) > 1}
        self.unfinished = set(errors) - self.wrong              # more edges are needed
        self._listed = sorted(self.kinds, key=lambda v: (self.kinds[v] != graphs.BOUNDARY, graphs._natural(v)))

    def _place(self):
        """Positions of all the vertices; those without edges are put beside the graph until they are moved or joined."""
        names, linked = self._listed, {v for e in self.edges for v in e[:2]}
        known = {v: p for v, p in self.positions.items() if v in self.kinds and not (v in self._loose and v in linked)}
        if not linked <= set(known):
            start = {v: p for v, p in known.items() if v in linked}
            known.update(layout(self._integer_edges(), previous=start if len(start) > 1 else None))
        self._loose = {v for v in names if v not in linked and (v not in known or v in self._loose)}
        fixed = [p for v, p in known.items() if v not in self._loose]
        right, top = max((p[0] for p in fixed), default=0.0), min((p[1] for p in fixed), default=0.0)
        rows = max(4, math.ceil(math.sqrt(len(self._loose))))
        for k, v in enumerate(v for v in names if v in self._loose):
            known[v] = (right + (0.9 if fixed else 0) + 0.8 * (k // rows), top + 0.6 * (k % rows))
        self.positions = known

    def _fill_vertices(self):
        """The list of the vertices with their types; grey: the type follows from the valence."""
        chosen = {self._listed[i] for i in self.vertex_list.curselection()}
        self._classify()
        self.vertex_list.delete(0, tk.END)
        for i, v in enumerate(self._listed):
            text, n = f"{v}  {self.kinds[v]}", self.count.get(v, 0)
            if v in self.wrong or v in self.unfinished:
                text += f", {n or 'no'} edge{'s' if n != 1 else ''}" + ("!" if v in self.wrong else "")
            self.vertex_list.insert(tk.END, text)
            self.vertex_list.itemconfigure(i, foreground=BAD if v in self.wrong else UNFINISHED if v in self.unfinished else
                                           INK if v in self.types else MUTED)
            if v in chosen:
                self.vertex_list.selection_set(i)
        for box in self.end_boxes:
            box.configure(values=self._listed)

    def next_name(self, kind):
        """The next free name: g1, g2, ... or v1, v2, ..., or as most of the vertices of this type in the graph are called."""
        used = [v.rstrip("0123456789") for v in self._listed if self.kinds[v] == kind and v[-1:].isdigit()]
        prefix = max(dict.fromkeys(used), key=used.count) if used else "g" if kind == graphs.BOUNDARY else "v"
        k = 1
        while f"{prefix}{k}" in self.kinds:
            k += 1
        return f"{prefix}{k}"

    def add_vertex(self, kind):
        name = self.name_var.get().strip() or self.next_name(kind)
        if name in self.kinds:
            messagebox.showerror("Add vertex", f"There is already a vertex {name}. Its type can be changed below the list of the vertices.")
            return
        self.given_response = None
        self.types[name] = kind
        self.name_var.set("")
        self._changed(f"{'Boundary' if kind == graphs.BOUNDARY else 'Interior'} vertex {name} was added.")

    def set_type(self, kind):
        """Fixes the type of the selected vertices; None: it follows from the valence."""
        chosen = [self._listed[i] for i in self.vertex_list.curselection()]
        if not chosen:
            messagebox.showinfo("Type of a vertex", "Select one or more vertices in the list.")
            return
        linked = {v for e in self.edges for v in e[:2]}
        for v in chosen:
            if kind is not None:
                self.types[v] = kind
            elif v in linked:                                    # a vertex without edges needs a type
                self.types.pop(v, None)
        self._changed()

    def delete_vertices(self):
        chosen = {self._listed[i] for i in self.vertex_list.curselection()}
        if chosen:
            self.vertex_list.selection_clear(0, tk.END)
            self.edge_list.selection_clear(0, tk.END)
            self.edges = [e for e in self.edges if not chosen & set(e[:2])]
            self.types = {v: kind for v, kind in self.types.items() if v not in chosen}
            self._changed()

    def _pick_listed(self):
        """A double click in the list does the same as a click on the vertex in the picture."""
        chosen = self.vertex_list.curselection()
        if len(chosen) == 1:
            self._pick(self._listed[chosen[0]])
            self.draw_given()

    def _update_info(self):
        if self.given_response is not None:
            run = self.given_response
            self.info.configure(text=f"Only the response is given: boundary {names_text(run.boundary)}, step h = "
                                     f"{number_text(run.h)}, {len(run.pulses)} pulses per pair.", foreground=INK)
            return
        if not self.kinds:
            self.info.configure(text="The graph is empty.", foreground=MUTED)
            return
        if self.wrong or self.unfinished:
            pick = lambda group, test: names_text([v for v in self._listed if v in group and test(self.count.get(v, 0))], 8)
            groups = (("Boundary vertices with more than one edge", pick(self.wrong, lambda n: True)),
                      ("No edges yet", pick(self.unfinished, lambda n: n == 0)),
                      ("Interior vertices with only one edge", pick(self.unfinished, lambda n: n == 1)))
            self.info.configure(text="\n".join(f"{title}: {names}." for title, names in groups if names),
                                foreground=BAD if self.wrong else UNFINISHED)
            return
        try:
            graphs.check([tuple(e[:3]) for e in self.edges])
            edges = self._checked()
            h = graphs.common_step([e[2] for e in self.edges])[0]
        except graphs.GraphError as error:
            self.info.configure(text=str(error), foreground=BAD)
            return
        total = sum(e[2] for e in edges)
        hidden = graphs.hidden_vertices(edges)
        cycles = len(edges) - len(graphs.valences(edges)) + 1
        text = (f"Boundary: {names_text(graphs.boundary_of(edges))}. Independent cycles: {cycles}.\n"
                f"Step h = {number_text(h)}, total length {number_text(h * total)} = {total}h.\n")
        text += (f"Hidden vertices: {names_text(hidden)}." if hidden else
                 "No hidden vertices: Steps 1–3 suffice (Theorem 3).")
        if total > 90:
            text += "\nMany pieces of length h: the exact computation can take a while."
        self.info.configure(text=text, foreground=INK)

    def _checked(self):
        graphs.common_step([e[2] for e in self.edges])
        return self._integer_edges()

    def add_edge(self):
        a, b = self.a_var.get().strip(), self.b_var.get().strip()
        if not a or not b:
            messagebox.showinfo("Add edge", "Type the names of both ends of the edge (or click two vertices in the picture).")
            return
        try:
            value = graphs.parse_length(self.length_var.get())
        except graphs.GraphError as error:
            messagebox.showerror("Length", str(error))
            return
        self.given_response = None
        self.edges.append([a, b, value, self.length_var.get().strip()])
        self.a_var.set("")
        self.b_var.set("")
        self._changed()

    def set_length(self):
        chosen = self.edge_list.curselection()
        if not chosen:
            messagebox.showinfo("Set length", "Select one or more edges in the list.")
            return
        try:
            value = graphs.parse_length(self.length_var.get())
        except graphs.GraphError as error:
            messagebox.showerror("Length", str(error))
            return
        for i in chosen:
            self.edges[i][2:] = [value, self.length_var.get().strip()]
        self._changed()

    def delete_edges(self):
        chosen = set(self.edge_list.curselection())
        if chosen:
            self.edges = [e for i, e in enumerate(self.edges) if i not in chosen]
            self.edge_list.selection_clear(0, tk.END)
            self._changed()

    def _edge_selected(self):
        chosen = self.edge_list.curselection()
        if len(chosen) == 1:
            self.length_var.set(self.edges[chosen[0]][3])
        self.draw_given()

    def clear(self):
        self.edges, self.types, self.positions, self.given_response = [], {}, {}, None
        self._changed("Add the first vertex or type the first edge.")

    def random_dialog(self):
        window = tk.Toplevel(self.root)
        window.title("Random graph")
        window.transient(self.root)
        window.resizable(False, False)
        frame = ttk.Frame(window, padding=14)
        frame.pack()
        values = {}
        for row, (key, text, start, low) in enumerate((
                ("interior", "interior vertices", 4, 1), ("boundary", "boundary vertices", 3, 1),
                ("cycles", "independent cycles", 3, 0), ("longest", "longest edge, in steps", 3, 1))):
            ttk.Label(frame, text=text).grid(row=row, column=0, sticky="w", pady=2)
            values[key] = tk.StringVar(value=str(start))
            ttk.Spinbox(frame, from_=low, to=10 ** 9, textvariable=values[key], width=8).grid(row=row, column=1, padx=(10, 0))
        for row, (variable, text, tip) in enumerate((
                (self.random_loops, "allow loops", "Edges from a vertex to itself. One vertex can have several of them."),
                (self.random_multiple, "allow multiple edges", "Several edges between the same two vertices.")), 4):
            box = ttk.Checkbutton(frame, text=text, variable=variable, command=lambda: explain())
            box.grid(row=row, column=0, columnspan=2, sticky="w", pady=(6 if row == 4 else 0, 0))
            Tooltip(box, tip)
        note = ttk.Label(frame, foreground=MUTED, wraplength=290, justify="left")
        note.grid(row=6, column=0, columnspan=2, pady=8, sticky="w")

        def read():
            return {key: int(variable.get()) for key, variable in values.items()}

        def options():
            return {"loops": self.random_loops.get(), "multiple": self.random_multiple.get()}

        def explain(*_):
            """What to expect of these numbers; there are no limits except those of the graphs themselves."""
            try:
                n = read()
            except ValueError:
                note.configure(text="Type four integers.", foreground=BAD)
                return
            reason = impossible(n["interior"], n["boundary"], n["cycles"], **options())
            if reason:
                note.configure(text=reason, foreground=BAD)
                return
            length = (n["interior"] - 1 + n["cycles"] + n["boundary"]) * (n["longest"] + 1) / 2
            text = f"Total length about {length:.0f} steps."
            hidden = n["interior"] - n["boundary"]
            if hidden > 0:
                text += (f" At least {hidden} interior vert{'ex has' if hidden == 1 else 'ices have'} no boundary edge and may be "
                         "hidden; the time of the search grows with their number.")
            if length > 150:
                text += " The arithmetic is exact, so for long graphs already the first step takes a while; it can be stopped."
            note.configure(text=text, foreground=MUTED)

        def make():
            try:
                data = random_graph(**read(), **options())
            except ValueError as error:
                message = "Type four integers." if "invalid literal" in str(error) else str(error)
                messagebox.showerror("Random graph", message, parent=window)
                return
            self._set_graph(data, "Random graph.")

        for variable in values.values():
            variable.trace_add("write", explain)
        explain()
        row = ttk.Frame(frame)
        row.grid(row=7, column=0, columnspan=2, sticky="e")
        ttk.Button(row, text="Make a graph", command=make).pack(side=tk.LEFT)
        ttk.Button(row, text="Close", command=window.destroy).pack(side=tk.LEFT, padx=(6, 0))

    # ------------------------------------------------------------------ files
    def open_file(self):
        name = filedialog.askopenfilename(filetypes=[("JSON files", "*.json"), ("All files", "*.*")])
        if not name:
            return
        try:
            with open(name, encoding="utf-8") as handle:
                data = json.load(handle)
            if "response" in data:
                run = from_response(data)
            else:
                self._set_graph(data, "")
                return
        except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
            messagebox.showerror("Open", f"The file cannot be read: {error}")
            return
        self.edges, self.types, self.positions = [], {}, {}
        self.given_response = run
        self._changed("Only the response is given.")

    def save_graph(self):
        if not self.edges and not self.types:
            messagebox.showinfo("Save graph", "There is no given graph.")
            return
        name = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON files", "*.json")])
        if name:
            data = {"vertices": [{"name": v, "type": self.kinds[v]} for v in self._listed],
                    "edges": [{"a": a, "b": b, "length": text} for a, b, _, text in self.edges]}
            self._write(name, json.dumps(data, indent=2, ensure_ascii=False))

    def save_response(self):
        try:
            run = self.run or self.given_response
            if run is None:
                edges = [tuple(e[:3]) for e in self.edges]
                graphs.check(edges, self.types)
                run = from_graph(edges)
        except graphs.GraphError as error:
            messagebox.showerror("Save response", str(error))
            return
        name = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON files", "*.json")])
        if name:
            self._write(name, json.dumps(response_to_dict(run)))

    def save_report(self):
        name = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text files", "*.txt")])
        if name:
            self._write(name, self.report_text.get("1.0", tk.END))

    @staticmethod
    def _write(name, text):
        try:
            with open(name, "w", encoding="utf-8") as handle:
                handle.write(text)
        except OSError as error:
            messagebox.showerror("Save", str(error))

    def copy_report(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(self.report_text.get("1.0", tk.END))

    def _set_report(self, text):
        self.report_text.configure(state=tk.NORMAL)
        self.report_text.delete("1.0", tk.END)
        self.report_text.insert("1.0", text)
        self.report_text.configure(state=tk.DISABLED)

    # ------------------------------------------------------------------ computation in the background
    def start(self):
        self._launch(1)

    def more(self):
        self._launch(None)

    def _launch(self, wanted):
        """Looks for one graph, or for all of them (``wanted`` is None)."""
        if self.thread is not None:
            return
        try:
            if self.given_response is not None:
                run = self.given_response
            elif self.run is not None:
                run = self.run
            else:
                run, edges = None, [tuple(e[:3]) for e in self.edges]      # the response is computed in the background
                graphs.check(edges, self.types)
                graphs.common_step([e[2] for e in edges])
        except graphs.GraphError as error:
            hint = ("\n\nAdd or delete edges, or change the type below the list of the vertices." if self.wrong or self.unfinished else "")
            messagebox.showerror("Reconstruct", str(error) + hint)
            return
        order, first = "valence" if self.small_first.get() else "layers", 2
        if order == "valence":
            text = self.start_valence.get().strip()
            if not text.isdecimal() or int(text) < 2:
                messagebox.showerror("Reconstruct", "Small valences first: the search has to begin with a whole number, 2 or more"
                                     + (f", not “{text}”." if text else "."))
                return
            first = int(text)
        self._stop_playing()
        self.stop_flag = threading.Event()
        flag, results, limit = self.stop_flag, self.queue, TIME_LIMITS[self.time_limit.get()]
        method = next(key for key, name in METHODS.items() if name == self.method.get())
        if run is not None:                                      # the window goes on showing the old one
            run = replace(run, solutions=[], status="", complete=False, method=method, order=order, start=first)
        end = None if limit is None else time.time() + limit
        found = [0]

        def progress(message):
            count = f"{found[0]} graph{'s' if found[0] != 1 else ''} found. " if wanted is None else ""
            results.put(("progress", flag, count + message))

        control = Control(lambda: flag.is_set() or (end is not None and time.time() > end), progress)

        def work():
            def on_solution(_solution):
                found[0] += 1
                if wanted is None:                               # the graphs are shown while the search is running
                    results.put(("found", flag, data))

            try:
                data = run
                if data is None:
                    progress("The response of the graph…")
                    data = from_graph(edges, control.check)
                    data.method, data.order, data.start = method, order, first
                reconstruct(data, control, wanted=wanted, on_solution=on_solution)
                results.put(("done", flag, (data, wanted is None)))
            except Cancelled:                                    # stopped while the response was being computed
                results.put(("stopped", flag, None))
            except Exception as error:                       # shown to the user, the window stays usable
                results.put(("error", flag, f"{type(error).__name__}: {error}"))

        self.thread = threading.Thread(target=work, daemon=True)
        self.run_button.configure(state=tk.DISABLED)
        self.more_button.configure(state=tk.DISABLED)
        self.stop_button.configure(state=tk.NORMAL)
        self.all_more.configure(state=tk.DISABLED)
        self.all_stop.configure(state=tk.NORMAL)
        self.progress.configure(text="Computing…")
        self.thread.start()

    def stop(self):
        self.stop_flag.set()

    def _poll(self):
        last = live = None
        try:
            while True:
                kind, flag, value = self.queue.get_nowait()
                if kind == "found":
                    live = value if flag is self.stop_flag and not flag.is_set() else live
                    continue
                if kind == "progress":
                    last = value if flag is self.stop_flag and not flag.is_set() else last
                    continue
                self.thread = None
                self.run_button.configure(state=tk.NORMAL)
                self.more_button.configure(state=tk.NORMAL)
                self.stop_button.configure(state=tk.DISABLED)
                self.all_more.configure(state=tk.NORMAL)
                self.all_stop.configure(state=tk.DISABLED)
                if kind == "stopped":
                    self.progress.configure(text="Stopped before the response was computed.")
                elif kind == "error":
                    self.progress.configure(text="")
                    messagebox.showerror("Reconstruct", value)
                else:
                    self._finished(*value, stopped=flag.is_set())
                last = live = None
        except queue.Empty:
            pass
        if live is not None:
            self._live(live)
        if last:
            self.progress.configure(text=last)
        self.root.after(80, self._poll)

    def _belongs(self, run):
        """Is this the run of the graph in the window? It may have been changed meanwhile."""
        if self.given_response is not None:
            return self.given_response.pulses is run.pulses
        return run.edges is not None and [e[:2] for e in run.edges] == [tuple(e[:2]) for e in self.edges]

    def _show_run(self, run):
        """The window shows this run from now on."""
        self.run, self._reduced = run, {}
        self.found_positions = _Positions(self)
        self.source_box.configure(values=run.boundary)
        if self.source.get() not in run.boundary:
            self.source.set(run.boundary[0])

    def _live(self, run):
        """Graphs were found, and the search goes on."""
        if not self._belongs(run):
            return
        if self.run is not run:
            self._show_run(run)
            self._list_solutions()
            self._choose(0)
            self.tabs.select(self.all_tab)
            return
        self._list_solutions()
        if self._grid() != self._drawn_grid:
            self.draw_all()
        else:
            self._all_extent()
            self._all_texts()
            self._draw_visible()

    def _list_solutions(self):
        number = len(self.run.solutions)
        self.solution_box.configure(values=[f"{k + 1} of {number}" for k in range(min(number, 500))])
        if number:
            self.solution_var.set(f"{self.solution + 1} of {number}")

    def _finished(self, run, everything, stopped):
        if not self._belongs(run):
            return
        known, number = self.run is run, len(run.solutions)      # known: the graphs were already shown during the search
        if not known:
            self._show_run(run)
        self._set_report(report(run) if number <= 20 else report_short(run))
        self._list_solutions()
        spent = f"{max(run.seconds, 0.1):.1f} s"
        if number and not known:
            self._choose(0)
            self.tabs.select(self.all_tab if everything else self.steps_tab)
        if everything or not number:
            text = f"{search_text(run, short=True)} {spent}."
            if everything and number and not run.complete:
                text = f"Found: {number}. " + text
        else:
            text = f"Found in {spent}." + (" It is the only graph." if run.complete else "")
        self.progress.configure(text=text)
        self._refresh()
        if self.tabs.select() == str(self.details_tab):
            self._fill_tree()

    def _positions_of(self, solution):
        """The graph found is drawn over the given one when they are isometric."""
        edges = solution.found.edges
        if solution.isometry:
            return {v: self.positions[w] for v, w in solution.isometry.items()}
        ends = {v: p for v, p in self.positions.items() if v in self.run.boundary} if len(self.run.boundary) > 1 else {}
        return layout(edges, fixed=ends)

    # ------------------------------------------------------------------ steps
    @property
    def current(self):
        if self.run is None or not self.run.solutions:
            return None
        return self.run.solutions[self.solution]

    def _choose(self, number):
        self.solution = number
        solution = self.current
        if solution is None:
            return
        self._stop_playing()
        self._list_solutions()
        last = len(solution.found.steps) - 1
        self.slider.configure(to=max(last, 1))
        self.step = 0
        self.slider.set(0)
        self._show_step()
        self.draw_response()
        self.draw_result()
        self._mark_chosen()

    def _slider(self, value):
        solution = self.current
        if solution is None:
            return
        step = max(0, min(len(solution.found.steps) - 1, int(round(float(value)))))
        if step != self.step:
            self.step = step
            self._show_step()

    def move(self, change):
        solution = self.current
        if solution is None:
            return
        self.step = max(0, min(len(solution.found.steps) - 1, self.step + change))
        self.slider.set(self.step)
        self._show_step()

    def play(self):
        if self._playing is not None:
            self._stop_playing()
            return
        if self.current is None:
            return
        if self.step >= len(self.current.found.steps) - 1:
            self.step = -1
        self.play_button.configure(text="Pause")
        self._tick()

    def _tick(self):
        solution = self.current
        if solution is None or self.step >= len(solution.found.steps) - 1:
            self._stop_playing()
            return
        self.move(1)
        self._playing = self.root.after(1600, self._tick)

    def _stop_playing(self):
        if self._playing is not None:
            self.root.after_cancel(self._playing)
        self._playing = None
        self.play_button.configure(text="Play")

    def _refresh(self):
        self.draw_given()
        self._show_step()
        self.draw_response()
        self.draw_result()
        self.draw_all()

    def _show_step(self):
        self.draw_flow()
        self.draw_step()
        self.draw_distances()
        self._fill_explanation()

    def _fill_explanation(self):
        text, solution = self.explain, self.current
        text.configure(state=tk.NORMAL)
        text.delete("1.0", tk.END)
        self.table.delete(*self.table.get_children())
        self.used.delete("all")
        self.step_label.configure(text="")
        if solution is None:
            text.insert(tk.END, "The steps appear here after the reconstruction (F5).\n", "muted")
            text.configure(state=tk.DISABLED)
            return
        found = solution.found
        step = found.steps[self.step]
        self.step_label.configure(text=f"{step_name(step)}   ({self.step + 1} of {len(found.steps)})")
        x = 2
        for label, on in (("Amplitudes: response", step.amplitudes), ("Times: eikonals" if self.run.method == "space" else "Times: arrivals", step.times)):
            width = 8 * len(label) + 14
            self.used.create_rectangle(x, 3, x + width, 24, fill="#e0f2f1" if on else "#f2f4f7", outline="")
            self.used.create_text(x + width / 2, 13, text=label, font=SMALL, fill=FOUND if on else LINE)
            x += width + 8
        text.insert(tk.END, step.title + "\n", "title")
        if self.detailed.get():
            for item in details_of(self.run).of_step(solution, self.step):
                text.insert(tk.END, item.title + (f"  –  {item.result}" if item.result else "") + "\n", "item")
                self._write_parts(text, item)
            text.configure(state=tk.DISABLED)
            self._fill_table(solution)
            return
        for line in step.lines:
            text.insert(tk.END, line + "\n")
        if step.table:
            last = step.first + max(len(v) for v in step.table.values()) - 1
            text.insert(tk.END, f"Pulses F(k) through the unknown part, k = {step.first} … {last} (connections of length "
                                "(k+2)h):\n", "muted")
            for (a, b), values in list(step.table.items())[:21]:
                text.insert(tk.END, f"F({a},{b}): {', '.join(values)}\n", "table")
        if self.step == len(found.steps) - 1:
            passed = all(c.passed for c in solution.checks)
            text.insert(tk.END, "\nThe graph is complete. " + ("Its response is the given one (see the Result tab)."
                                                              if passed else "A CHECK FAILED, see the Result tab.") + "\n")
        text.configure(state=tk.DISABLED)
        self._fill_table(solution)

    def _fill_table(self, solution):
        """The vertices found up to the present step."""
        found = solution.found
        opened = found.open[self.step]
        rows = [v for v in found.birth if v in found.distance and found.birth[v] <= self.step]
        for v in sorted(rows, key=graphs._natural):
            distances = "  ".join(f"{g}: {self.run.measure(t)}" for g, t in zip(self.run.boundary, found.distance[v]))
            self.table.insert("", tk.END, values=(v, found.valence[v], opened.get(v, 0), distances),
                              tags=("new",) if found.birth[v] == self.step else ())

    # ------------------------------------------------------------------ pictures
    def _boundary_radius(self):
        return 4.5

    def _polyline(self, canvas, points, frame, **options):
        flat = [c for p in points for c in frame(p)]
        if len(flat) >= 4:
            canvas.create_line(*flat, **options)

    def _label(self, canvas, line, frame, text, color=INK, away=11):
        x, y = label_point([frame(p) for p in line], away)
        canvas.create_text(x, y, text=text, font=SMALL, fill=color)

    def _name(self, canvas, v, positions, lines, frame, text, color=INK, font=BOLD):
        """The name is put into the widest gap between the edges at the vertex."""
        x, y = frame(positions[v])
        angles = []
        for (a, b, _), line in lines:
            points = [frame(p) for p in line]
            if a == v:
                q = part(points, 0, 0.12)[-1]
                angles.append(math.atan2(q[1] - y, q[0] - x))
            if b == v:
                q = part(points, 0.88, 1)[0]
                angles.append(math.atan2(q[1] - y, q[0] - x))
        angles.sort()
        gaps = [((angles[(k + 1) % len(angles)] - a) % (2 * math.pi) or 2 * math.pi, a) for k, a in enumerate(angles)]
        width, start = max(gaps) if gaps else (2 * math.pi, 0)
        angle = start + width / 2
        distance = 15 + 2.5 * len(text) * abs(math.cos(angle))
        canvas.create_text(x + distance * math.cos(angle), y + distance * math.sin(angle), text=text, font=font, fill=color)

    def draw_given(self):
        canvas = self.graph_canvas
        canvas.delete("all")
        width, height = canvas.winfo_width(), canvas.winfo_height()
        if width < 50:
            return
        if self.given_response is not None:
            canvas.create_text(width / 2, height / 2, text="Only the response is given.\nPress Reconstruct (F5).", font=TITLE,
                               fill=MUTED, justify="center")
            return
        if not self.positions:
            canvas.create_text(width / 2, height / 2, text="Add vertices and edges in the Setup panel or choose an example.", font=FONT, fill=MUTED)
            return
        edges = self._integer_edges()
        lines = curves(edges, self.positions)
        frame = self._transform
        if frame is None or self._drag is None:
            frame = self._frame = Frame2D([p for line in lines for p in line] + list(self.positions.values()), (0, 0, width, height), 70)
        chosen = set(self.edge_list.curselection())
        try:
            hidden = set(graphs.hidden_vertices(edges))
        except (ValueError, KeyError):
            hidden = set()
        marked = {self._listed[i] for i in self.vertex_list.curselection()} | set(self._picked)
        for i, ((a, b, _), line) in enumerate(zip(edges, lines)):
            self._polyline(canvas, line, frame, fill="#1d4ed8" if i in chosen else BOUNDARY, width=3 if i in chosen else 2)
            self._label(canvas, line, frame, self.edges[i][3])
        for v in self._listed:
            x, y = frame(self.positions[v])
            outer = self.kinds[v] == graphs.BOUNDARY
            r = self._boundary_radius() if outer else 6.5
            color = "white" if outer else NEW if v in hidden else FOUND
            canvas.create_oval(x - r, y - r, x + r, y + r, fill=color, outline=BAD if v in self.wrong else BOUNDARY if outer else color, width=2)
            if v in self.wrong or v in self.unfinished:
                canvas.create_oval(x - 10, y - 10, x + 10, y + 10, outline=BAD if v in self.wrong else UNFINISHED,
                                   width=2 if v in self.wrong else 1, dash=() if v in self.wrong else (3, 3))
            if v in marked:
                canvas.create_oval(x - 13, y - 13, x + 13, y + 13, outline="#1d4ed8", width=2)
            self._name(canvas, v, self.positions, list(zip(edges, lines)), frame, v, BAD if v in self.wrong else INK)
        legend = [("white", BOUNDARY, "boundary vertex"), (FOUND, FOUND, "interior vertex"), (NEW, NEW, "hidden vertex (nothing attached)")]
        if self.unfinished:
            legend.append(("white", UNFINISHED, "needs more edges"))
        if self.wrong:
            legend.append(("white", BAD, "too many edges for a boundary vertex"))
        self._legend(canvas, 14, height - 16, legend)

    @staticmethod
    def _legend(canvas, x, y, items):
        for fill, outline, text in items:
            canvas.create_oval(x, y - 4, x + 8, y + 4, fill=fill, outline=outline, width=2)
            item = canvas.create_text(x + 14, y, text=text, anchor="w", font=SMALL, fill=MUTED)
            x = canvas.bbox(item)[2] + 18

    def _vertex_at(self, event):
        if self.given_response is not None or not self.positions:
            return None
        best = None
        for v, p in self.positions.items():
            x, y = self._frame(p)
            d = math.hypot(x - event.x, y - event.y)
            if d < 14 and (best is None or d < best[0]):
                best = (d, v)
        return best[1] if best else None

    def _press(self, event):
        self._drag = self._vertex_at(event)
        self._moved = False
        self._transform = getattr(self, "_frame", None)

    def _move_vertex(self, event):
        if self._drag is not None:
            self._moved = True
            self.positions[self._drag] = self._transform.back(event.x, event.y)
            self._loose.discard(self._drag)
            self.draw_given()

    def _release(self, _event):
        v, self._drag, self._transform = self._drag, None, None
        if v is not None and not self._moved:
            self._pick(v)
        elif v is None:
            self._picked = []
        if v is not None and self._moved and self.run is not None:
            self.found_positions, self._reduced = _Positions(self), {}
            self.draw_step()
            self.draw_result()
            self.draw_all()
        self.draw_given()
        if len(self._picked) == 2:
            self._picked = []

    def _pick(self, v):
        """Puts a vertex into the fields 'from' and 'to'."""
        self._picked = (self._picked + [v])[-2:]
        if len(self._picked) == 1:
            self.a_var.set(v)
            self.b_var.set("")
        else:
            self.b_var.set(v)
            self.a_var.set(self._picked[0])

    def draw_flow(self):
        canvas, solution = self.flow, self.current
        canvas.delete("all")
        width = canvas.winfo_width()
        if width < 50:
            return
        kinds = [s.kind for s in solution.found.steps] if solution else []
        now = kinds[self.step] if kinds else None
        before = set(kinds[:self.step]) if kinds else set()
        gap = 16
        flow = PEELING_FLOW if solution and self.run.method == "peeling" else FLOW
        size = (width - 20 - gap * (len(flow) - 1)) / len(flow)
        self._flow_boxes = []
        for k, (kind, text) in enumerate(flow):
            x = 10 + k * (size + gap)
            fill, ink, line = ("#fef3e2", "#92400e", NEW) if kind == now else (
                ("#e0f2f1", FOUND, "#99d5cf") if kind in before else ("#f9fafb", LINE if solution else MUTED, FAINT))
            canvas.create_rectangle(x, 8, x + size, 58, fill=fill, outline=line, width=2 if kind == now else 1)
            canvas.create_text(x + size / 2, 33, text=text, font=SMALL, fill=ink, justify="center")
            if k:
                canvas.create_line(x - gap + 2, 33, x - 2, 33, fill=LINE, arrow=tk.LAST, arrowshape=(6, 7, 3))
            self._flow_boxes.append((x, x + size, kind))

    def _flow_hover(self, event):
        kind = next((k for a, b, k in getattr(self, "_flow_boxes", []) if a <= event.x <= b), None)
        self._flow_tip(kind)

    def _flow_tip(self, kind):
        if kind == getattr(self, "_tip_kind", None):
            return
        self._tip_kind = kind
        window = getattr(self, "_tip", None)
        if window is not None:
            window.destroy()
            self._tip = None
        if kind is not None:
            x = next(a for a, _, k in self._flow_boxes if k == kind)
            self._tip = tk.Toplevel(self.flow)
            self._tip.wm_overrideredirect(True)
            self._tip.wm_geometry(f"+{int(self.flow.winfo_rootx() + x)}+{self.flow.winfo_rooty() + 64}")
            tk.Label(self._tip, text=FLOW_TIPS[kind], background="#fffbe6", relief="solid", borderwidth=1, justify="left",
                     wraplength=340, padx=6, pady=3).pack()

    def draw_step(self):
        canvas, solution = self.step_canvas, self.current
        canvas.delete("all")
        width, height = canvas.winfo_width(), canvas.winfo_height()
        if width < 50:
            return
        if solution is None:
            text = ("Press Reconstruct (F5)." if self.run is None else
                    "The search was stopped." if self.run.status == "stopped" else "There is no such graph.")
            canvas.create_text(width / 2, height / 2, text=text, font=FONT, fill=MUTED)
            return
        found, now, positions = solution.found, self.step, self.found_positions[self.solution]
        lines = curves(found.edges, positions)
        stopped = found.limit is not None and now >= found.limit      # leaf peeling has come to its end
        frame = Frame2D([p for line in lines for p in line], (0, 24, width, height - (64 if stopped else 44)), 64)
        shade = lambda birth: NEW if birth == now else REST if found.after_limit(birth) else FOUND
        known = 0
        for (a, b, n), line, births, inner in zip(found.edges, lines, found.pieces, found.points):
            screen = [frame(p) for p in line]
            for k, birth in enumerate(births):
                if birth <= now:
                    known += 1
                    points = part(screen, k / n, (k + 1) / n)
                    canvas.create_line(*[c for p in points for c in p], fill=shade(birth),
                                       width=4 if birth == now else 3, capstyle=tk.ROUND)
            for k, birth in enumerate(births):                      # open edges of the found vertices
                ends = [(k / n, 1) if (k == 0 and found.birth[a] <= now) or (k > 0 and inner[k - 1] <= now) else None,
                        ((k + 1) / n, -1) if (k == n - 1 and found.birth[b] <= now) or (k < n - 1 and inner[k] <= now) else None]
                if birth <= now:
                    continue
                total = sum(math.dist(p, q) for p, q in zip(screen, screen[1:])) or 1
                reach = min(34 / total, 0.42 if n > 1 else 0.3)
                for end in ends:
                    if end:
                        t, side = end
                        points = part(screen, t, t + reach) if side > 0 else part(screen, t - reach, t)
                        canvas.create_line(*[c for p in points for c in p], fill=OPEN, width=2, dash=(4, 4))
            if all(birth <= now for birth in births):
                last = max(births)
                self._label(canvas, line, frame, self.run.measure(n), NEW if last == now else INK, 13)
            for k, birth in enumerate(inner):
                if birth <= now:
                    x, y = part(screen, (k + 1) / n, (k + 1) / n)[0]
                    canvas.create_oval(x - 2.5, y - 2.5, x + 2.5, y + 2.5, fill="white", outline=shade(birth))
        if stopped:
            self._draw_limit(canvas, found, lines, frame)
        step = found.steps[now]
        everything = list(zip(found.edges, lines))
        for v, birth in found.birth.items():
            if birth > now:
                continue
            x, y = frame(positions[v])
            if v in self.run.boundary:
                canvas.create_oval(x - 4.5, y - 4.5, x + 4.5, y + 4.5, fill="white", outline=BOUNDARY, width=2)
                self._name(canvas, v, positions, everything, frame, v, BOUNDARY, FONT)
                continue
            color = shade(birth)
            canvas.create_oval(x - 7, y - 7, x + 7, y + 7, fill=color, outline="white", width=1)
            self._name(canvas, v, positions, everything, frame, v, color)
        if step.contact:
            state = found.state
            a, b, length = step.contact
            a, b = state.names[a], state.names[b]
            if a in positions and b in positions and a != b:
                p, q = frame(positions[a]), frame(positions[b])
                mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
                nx, ny = -(q[1] - p[1]), q[0] - p[0]
                norm = math.hypot(nx, ny) or 1
                mx, my = mx + 26 * nx / norm, my + 26 * ny / norm
                canvas.create_line(*p, mx, my, *q, smooth=True, fill=NEW, width=2, dash=(6, 5))
                canvas.create_oval(mx - 11, my - 11, mx + 11, my + 11, fill="white", outline=NEW, width=2, dash=(3, 3))
                canvas.create_text(mx, my, text="?", font=BOLD, fill=NEW)
        total = sum(e[2] for e in found.edges)
        canvas.create_text(14, 18, anchor="w", font=BOLD, fill=INK, text="Graph found so far")
        canvas.create_text(width - 14, 18, anchor="e", font=SMALL, fill=MUTED,
                           text=f"length found: {self.run.measure(known)} of {self.run.measure(total)}")
        canvas.create_rectangle(14, 32, width - 14, 36, fill=FAINT, outline="")
        canvas.create_rectangle(14, 32, 14 + (width - 28) * known / total, 36, fill=FOUND, outline="")
        before = ((FOUND, FOUND, "found before"),)
        if stopped:
            before = ((FOUND, FOUND, "by leaf peeling"), (REST, REST, "after it"))
            whole = 14 + (width - 28) * self._peeled_length(found) / total
            canvas.create_rectangle(whole, 32, 14 + (width - 28) * known / total, 36, fill=REST, outline="")
            canvas.create_line(whole, 28, whole, 40, fill=LIMIT, width=3)
            self._limit_legend(canvas, 14, height - 36, f"leaf peeling stops here; found by it: {self.run.measure(self._peeled_length(found))} "
                                                        f"of {self.run.measure(total)}")
        self._legend(canvas, 14, height - 16, ((NEW, NEW, "found in this step"),) + before + (("white", BOUNDARY, "boundary"),))
        x, y = (width - 110, height - 36) if stopped else (width - 150, height - 16)
        if width > 500:
            canvas.create_line(x, y, x + 26, y, fill=OPEN, width=2, dash=(4, 4))
            canvas.create_text(x + 32, y, text="open edge", anchor="w", font=SMALL, fill=MUTED)

    @staticmethod
    def _peeled_length(found):
        return sum(n for (_, _, n), births in zip(found.edges, found.pieces) if not found.after_limit(max(births)))

    @staticmethod
    def _draw_limit(canvas, found, lines, frame, away=20, half=6, width=4):
        """Bars across the edges at the places where the leaf peeling stops: next to the vertices reached, on the edges of the core."""
        for (a, b, _), line, births in zip(found.edges, lines, found.pieces):
            if not found.after_limit(max(births)):
                continue
            screen = [frame(p) for p in line]
            total = sum(math.dist(p, q) for p, q in zip(screen, screen[1:])) or 1
            t = min(away / total, 0.3)
            for v, place in ((a, t), (b, 1 - t)):
                if v in found.contact:
                    points = part(screen, max(place - 0.02, 0), min(place + 0.02, 1))
                    (x0, y0), (x1, y1) = points[0], points[-1]
                    x, y = part(screen, place, place)[0]
                    norm = math.hypot(x1 - x0, y1 - y0) or 1
                    nx, ny = -(y1 - y0) / norm * half, (x1 - x0) / norm * half
                    canvas.create_line(x - nx, y - ny, x + nx, y + ny, fill=LIMIT, width=width)

    @staticmethod
    def _limit_legend(canvas, x, y, text):
        canvas.create_line(x + 4, y - 7, x + 4, y + 7, fill=LIMIT, width=4)
        canvas.create_text(x + 14, y, text=text, anchor="w", font=SMALL, fill=LIMIT)

    def draw_response(self):
        canvas = self.response_canvas
        canvas.delete("all")
        run = self.run or self.given_response
        width, height = canvas.winfo_width(), canvas.winfo_height()
        if width < 50:
            return
        if run is None:
            self.response_note.configure(text="")
            canvas.create_text(width / 2, height / 2, text="The response is computed when the reconstruction starts (F5).",
                               font=FONT, fill=MUTED)
            return
        if self.source.get() not in run.boundary:
            self.source_box.configure(values=run.boundary)
            self.source.set(run.boundary[0])
        source, names = self.source.get(), run.boundary
        self.response_note.configure(text=f"{len(run.pulses)} pulses per pair determine the vertex space; bars: given response"
                                          + (", rings: graph found" if self.current else ""))
        again = None
        if self.current is not None:
            again = graphs.pulses(self.current.found.edges, names, len(run.pulses))
        rows = len(names)
        top, bottom, x0, x1 = 16, 40, 70, width - 24
        size = (height - top - bottom) / rows
        largest = max((abs(float(row[g, source])) for row in run.pulses for g in names), default=1) or 1
        count = len(run.pulses)
        place = lambda j: x0 + (x1 - x0) * (j + 0.5) / count
        for r, g in enumerate(names):
            middle = top + size * (r + 0.5)
            scale = 0.4 * size / largest
            canvas.create_text(12, middle, text=f"{source} → {g}", anchor="w", font=BOLD, fill=INK)
            canvas.create_line(x0, middle, x1, middle, fill=LINE)
            for j, row in enumerate(run.pulses):
                value = row[g, source]
                x = place(j)
                if value:
                    y = middle - float(value) * scale
                    canvas.create_line(x, middle, x, y, fill="#1d4ed8", width=max(2, min(6, (x1 - x0) / count * 0.35)))
                if again is not None:
                    other = again[j][g, source]
                    if value or other:
                        y = middle - float(other) * scale
                        ok = other == value
                        canvas.create_oval(x - 4, y - 4, x + 4, y + 4, outline=FOUND if ok else BAD, width=2)
                if value and (x1 - x0) / count > 34 and size > 70:
                    y = middle - float(value) * scale
                    canvas.create_text(x, y + (-12 if value > 0 else 12), text=str(value), font=("TkDefaultFont", 8), fill=MUTED)
        every = max(1, math.ceil(count * 34 / (x1 - x0)))
        for j in range(0, count, every):
            canvas.create_text(place(j), height - 26, text=run.measure(j + 1), font=SMALL, fill=MUTED)
        canvas.create_text(x1, height - 10, text="time", anchor="e", font=SMALL, fill=MUTED)

    def draw_distances(self):
        canvas, solution = self.distance_canvas, self.current
        canvas.delete("all")
        width, height = canvas.winfo_width(), canvas.winfo_height()
        if width < 50:
            return
        if solution is None:
            canvas.create_text(width / 2, height / 2, text="The distances appear here after the reconstruction (F5).", font=FONT, fill=MUTED)
            return
        found, run = solution.found, self.run
        names = run.boundary
        largest = max(max(t) for _, _, _, t in found.everything)
        canvas.create_text(16, 20, anchor="w", font=BOLD, fill=INK,
                           text=f"Eikonal coordinates of the vertices found up to step {self.step + 1}")
        canvas.create_text(16, 40, anchor="w", font=SMALL, fill=MUTED, text="On every axis: the time at which the wave from "
                           "this boundary vertex first reaches the vertex, i.e. its distance. Small dots: points of the edges.")
        x0, x1, top = 90, width - 40, 76
        size = min(150, (height - top - 40) / len(names))
        place = lambda t: x0 + (x1 - x0) * t / (largest + 0.5)
        points = [point for point in found.everything if point[0] <= self.step]
        for k, g in enumerate(names):
            y = top + size * (k + 0.7)
            canvas.create_text(16, y, text=g, anchor="w", font=BOLD, fill=BOUNDARY)
            canvas.create_line(x0, y, x1, y, fill=LINE, arrow=tk.LAST)
            for t in range(0, largest + 1, max(1, largest // 20 + 1)):
                canvas.create_line(place(t), y - 3, place(t), y + 3, fill=LINE)
                canvas.create_text(place(t), y + 14, text=run.measure(t) if t else "0", font=SMALL, fill=MUTED)
            stacks = {}
            for birth, valence, name, t in points:
                color = NEW if birth == self.step else FOUND
                x = place(t[k])
                if valence == 2:
                    canvas.create_oval(x - 2.5, y - 2.5, x + 2.5, y + 2.5, fill="white", outline=color)
                    continue
                level = stacks.get(t[k], 0)
                stacks[t[k]] = level + 1
                h = y - 12 - 15 * level
                canvas.create_oval(x - 5, h - 5, x + 5, h + 5, fill=color, outline="")
                canvas.create_text(x + 9, h, text=name, anchor="w", font=SMALL, fill=color)

    def draw_result(self):
        canvas, run, solution = self.result_canvas, self.run, self.current
        canvas.delete("all")
        width, height = canvas.winfo_width(), canvas.winfo_height()
        text = self.result_text
        text.configure(state=tk.NORMAL)
        text.delete("1.0", tk.END)
        if run is None or width < 50:
            if width >= 50:
                canvas.create_text(width / 2, height / 2, text="The comparison appears here after the reconstruction (F5).",
                                   font=FONT, fill=MUTED)
            text.configure(state=tk.DISABLED)
            return
        half = width / 2
        any_groups = any(p is not None and p.groups for p in (run.picture, solution.picture if solution else None))
        self.glue_box.configure(state=tk.NORMAL if any_groups else tk.DISABLED)
        glued = self.glued.get() and any_groups
        canvas.create_line(half, 16, half, height - 16, fill=FAINT)
        if run.edges is not None:
            canvas.create_text(16, 18, anchor="w", font=BOLD, fill=INK, text="Given graph" + (", glued" if glued else ""))
            self._draw_compared(canvas, run.edges, self.positions, run.picture, (0, 24, half, height - 8), glued=glued)
        else:
            canvas.create_text(half / 2, height / 2, font=FONT, fill=MUTED, text="Only the response was given.")
        if solution is not None:
            number = f" {self.solution + 1} of {len(run.solutions)}" if len(run.solutions) > 1 else ""
            canvas.create_text(half + 16, 18, anchor="w", font=BOLD, fill=INK, text="Graph found" + number + (", glued" if glued else ""))
            names = {v: f"{v} = {w}" for v, w in (solution.isometry or {}).items() if v not in run.boundary and v != w}
            self._draw_compared(canvas, solution.found.edges, self.found_positions[self.solution], solution.picture,
                                (half, 24, width, height - 8), names, glued, found=solution.found)
            text.insert(tk.END, RELATION[solution.relation] + "\n", "head")
            for check in solution.checks:
                text.insert(tk.END, "✓ " if check.passed else "✗ ", "good" if check.passed else "bad")
                text.insert(tk.END, check.text + ".\n")
        else:
            canvas.create_text(half * 1.5, height / 2, font=FONT, fill=MUTED,
                               text="Stopped." if run.status == "stopped" else "There is no such graph.")
        text.insert(tk.END, search_text(run) + "\n", "head")
        text.insert(tk.END, theorem_text(run) + "\n")
        p, S = run.picture, run.space
        if p is not None and S is not None:
            text.insert(tk.END, f"Vertex space{' (for the comparison)' if run.method != 'space' else ''}: dimension {S.N}. The given graph has {p.size} vertices after the division into "
                                f"pieces of length {number_text(run.h)}, with {p.distinct} different vectors.\n", "muted")
        s = run.stats
        text.insert(tk.END, method_text(run) + "\n", "muted")
        text.insert(tk.END, f"Search{order_text(run)}: partial graphs in Step 4: {s.partial}, contradictions: {s.rejected}, "
                            f"repetitions skipped: {s.repeated}; time {run.seconds:.1f} s.\n", "muted")
        text.configure(state=tk.DISABLED)

    def _draw_compared(self, canvas, edges, positions, picture, box, names=None, glued=False, margin=60, note=True, found=None):
        """``found``: the graph found, if its picture has to show how far the leaf peeling went."""
        if glued:                                             # the reduced graph; its new vertices are q1, q2, ...
            fresh, rename = {}, lambda v: fresh.setdefault(v, f"q{len(fresh) + 1}") if isinstance(v, tuple) else v
            edges = [(rename(a), rename(b), n) for a, b, n in picture.reduced]
            if id(picture) not in self._reduced:
                ends = {v: p for v, p in positions.items() if v in self.run.boundary} if len(self.run.boundary) > 1 else {}
                self._reduced[id(picture)] = layout(edges, fixed=ends, previous=positions)
            positions, picture, found = self._reduced[id(picture)], None, None
        lines = curves(edges, positions)
        frame = Frame2D([p for line in lines for p in line], box, margin)
        count = graphs.valences(edges)
        peeled = found is not None and found.peeled
        for i, ((a, b, n), line) in enumerate(zip(edges, lines)):
            color = BOUNDARY if not peeled else REST if found.after_limit(max(found.pieces[i])) else FOUND
            self._polyline(canvas, line, frame, fill=color, width=3 if peeled and note else 2)
            self._label(canvas, line, frame, self.run.measure(n))
        if peeled and found.limit is not None:
            self._draw_limit(canvas, found, lines, frame, *(() if box[3] - box[1] > 320 else (13, 4.5, 3)))
        for v in count:
            x, y = frame(positions[v])
            r = 4.5 if count[v] == 1 else 6.5
            color = REST if peeled and found.after_limit(found.birth[v]) else FOUND
            canvas.create_oval(x - r, y - r, x + r, y + r, fill="white" if count[v] == 1 else color,
                               outline=BOUNDARY if count[v] == 1 else color, width=2)
            self._name(canvas, v, positions, list(zip(edges, lines)), frame, (names or {}).get(v, v))
        for k, group in enumerate(picture.groups if picture else ()):
            color = GROUPS[k % len(GROUPS)]
            for v in group:
                if isinstance(v, tuple):
                    i, j = v
                    x, y = frame(part(lines[i], j / edges[i][2], j / edges[i][2])[0])
                else:
                    x, y = frame(positions[v])
                r = 9 if note else 5.5
                canvas.create_oval(x - r, y - r, x + r, y + r, outline=color, width=2 if note else 1.5)
        if picture and picture.groups and note:
            canvas.create_text(box[0] + 16, box[3] - 8, anchor="w", font=SMALL, fill=MUTED,
                               text="Rings of one colour: points with equal waves, which can be glued.")
        if peeled and note:
            y = box[3] - (28 if picture and picture.groups else 8)
            if found.limit is None:
                self._legend(canvas, box[0] + 16, y, ((FOUND, FOUND, "found by leaf peeling: the whole graph"),))
            else:
                self._legend(canvas, box[0] + 16, y, ((FOUND, FOUND, "found by leaf peeling"), (REST, REST, "found by Steps 3 and 4")))
                self._limit_legend(canvas, box[0] + 16, y - 20, "leaf peeling stops here")

    # ------------------------------------------------------------------ help
    def show_guide(self):
        window = tk.Toplevel(self.root)
        window.title("Guide and the procedure")
        window.geometry("860x700")
        text = tk.Text(window, wrap="word", font=FONT, padx=14, pady=10)
        scroll = ttk.Scrollbar(window, orient=tk.VERTICAL, command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        text.pack(fill=tk.BOTH, expand=True)
        text.insert("1.0", GUIDE)
        text.configure(state=tk.DISABLED)

    def show_about(self):
        window = tk.Toplevel(self.root)
        window.title(f"About {version.APP_NAME}")
        window.resizable(False, False)
        window.transient(self.root)
        frame = ttk.Frame(window, padding=16)
        frame.pack()
        ttk.Label(frame, text=version.APP_NAME, font=TITLE).pack(anchor="w")
        ttk.Label(frame, text=f"Version {version.__version__}. The inner loop of Step 4: {native.text()}.", wraplength=420).pack(anchor="w", pady=(0, 8))
        ttk.Label(frame, text=version.DESCRIPTION, wraplength=420).pack(anchor="w")
        ttk.Label(frame, text="Method: " + version.ARTICLE, wraplength=420).pack(anchor="w", pady=(4, 10))
        ttk.Label(frame, text=version.CREDITS).pack(anchor="w")
        link = tk.Label(frame, text=version.AUTHOR_LINK_TEXT, fg="#1d4ed8", cursor="hand2", font=("TkDefaultFont", 10, "underline"))
        link.pack(anchor="w")
        link.bind("<Button-1>", lambda _e: webbrowser.open(version.AUTHOR_URL))
        ttk.Button(frame, text="Close", command=window.destroy).pack(anchor="e", pady=(12, 0))


def launch():
    sys.setswitchinterval(0.0005)                               # the window gets its turn quickly during a search
    root = tk.Tk()
    ReconstructionGUI(root)
    root.mainloop()
