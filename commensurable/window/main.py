"""The main window: menu, left panel, pages, and the reconstruction in the background."""
import json
import sys
import time
import tkinter as tk
from dataclasses import replace
from tkinter import filedialog, messagebox, simpledialog, ttk

from .. import graphs, version
from ..examples import BY_KEY, GROUPS, LIBRARY
from ..painting import paint_compared
from ..procedure import METHODS, from_graph, reconstruct, response_to_dict, search_text, with_finer_step
from ..report import Places
from ..solver import Control
from .board import write_file
from .help import AboutPage, ManualPage
from .model import Model
from .pages import AllPage, DetailsPage, DistancesPage, GraphPage, ReportPage, ResponsePage, ResultPage, StepsPage
from .panels import TIME_LIMITS, EditorPanel, ExamplesPanel, RandomPanel, RunCard, facts_of
from .theme import BAD, INK, MUTED, Look, Pages, open_link, sharp
from .worker import Worker


class Window:
    """The window and its state: the given graph (``model``), the run shown, the graph chosen and its step."""

    LEFT = 388                             # the width of the left side

    def __init__(self, root, example="main"):
        self.root = root
        root.withdraw()
        root.title(f"{version.APP_NAME} {version.__version__}")
        self.look = Look(root)
        self.model = Model()
        self.run = None                    # the run shown
        self.solution = self.step = 0      # the graph chosen and its step
        self.places = {}                   # positions of the graphs found, see report.Places
        self.example = None                # the key of the example in the window
        self._reduced = {}                 # pictures of the reduced graphs
        self.detailed, self.glued, self.small_first = (tk.BooleanVar(master=root, value=False) for _ in range(3))
        self.method = tk.StringVar(master=root, value=METHODS["space"])
        self.start_valence, self.finer = tk.StringVar(master=root, value="2"), tk.StringVar(master=root, value="1")
        self.time_limit = tk.StringVar(master=root, value="none")
        self._build()
        self._menus()
        self.worker = Worker(root)
        root.bind("<Destroy>", lambda e: self.worker.close() if e.widget is root else None)
        px, wide, high = self.look.px, root.winfo_screenwidth(), root.winfo_screenheight()
        width, height = min(px(1480), wide - px(30)), min(px(900), high - px(90))
        root.minsize(min(px(1080), wide - px(30)), min(px(640), high - px(90)))
        root.geometry(f"{width}x{height}+{max(0, (wide - width) // 2)}+{max(0, (high - height) // 3)}")
        self._icon()
        root.deiconify()
        if example:
            self.open_example(example)
        else:
            self.changed()

    # ------------------------------------------------------------------ layout
    def _build(self):
        root, px = self.root, self.look.px
        status = tk.Frame(root, background="#e9edf1", padx=px(12), pady=px(4))
        status.pack(side=tk.BOTTOM, fill=tk.X)
        self.status = tk.Label(status, background="#e9edf1", foreground=INK, font=self.look.fonts["ui"], anchor="w")
        self.status.pack(side=tk.LEFT, fill=tk.X, expand=True)
        paned = self.paned = ttk.PanedWindow(root, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=px(8), pady=(px(8), px(4)))
        left, right = ttk.Frame(paned, width=px(self.LEFT)), ttk.Frame(paned)
        paned.add(left, weight=0)
        paned.add(right, weight=1)
        left.pack_propagate(False)
        self.pages = Pages(right, self.look)
        self.pages.pack(fill=tk.BOTH, expand=True)
        self.graph_page, self.steps_page, self.details_page, self.response_page, self.distances_page, self.result_page, self.all_page, self.report_page = (
            kind(self.pages, self) for kind in (GraphPage, StepsPage, DetailsPage, ResponsePage, DistancesPage, ResultPage, AllPage, ReportPage))
        self.manual_page, self.about_page = ManualPage(self.pages, self), AboutPage(self.pages, self)
        for page, text, tip in ((self.graph_page, "Graph", "The given graph"), (self.steps_page, "Procedure", "The reconstruction step by step"),
                                (self.details_page, "Details", "The whole record: what is used, computed, found and checked"), (self.response_page, "Response", "The pulses"),
                                (self.distances_page, "Distances", "The eikonal coordinates of the vertices"), (self.result_page, "Result", "Comparison and checks"),
                                (self.all_page, "All graphs", "All graphs with this response"), (self.report_page, "Report", "The result as a document, to read, print or save")):
            self.pages.add(page, text, tip=tip)
        self.pages.add(self.about_page, "About", side="right", tip="Version, author, links, citation")
        self.pages.add(self.manual_page, "Documentation", side="right", tip="F1")
        self.pages.bind("<<PageChanged>>", lambda _e: self._page_opened())
        self.card = RunCard(left, self)
        self.card.pack(side=tk.BOTTOM, fill=tk.X, padx=(0, px(8)), pady=(px(8), px(2)))
        self.left = ttk.Notebook(left)
        self.left.pack(fill=tk.BOTH, expand=True, padx=(0, px(8)))
        self.editor, self.examples, self.random = EditorPanel(self.left, self), ExamplesPanel(self.left, self), RandomPanel(self.left, self)
        for panel, text in ((self.editor, "Graph"), (self.examples, "Examples"), (self.random, "Random graphs")):
            self.left.add(panel, text=text)
        self.left.bind("<<NotebookTabChanged>>", lambda _e: self.random._explain())

    def _icon(self):
        """The sign of the program in the title bar."""
        try:
            from .icon import photo
            self._photo = photo(self.root)
            self.root.iconphoto(True, self._photo)
        except tk.TclError:
            pass

    def _menus(self):
        bar, root = tk.Menu(self.root), self.root

        def menu(title):
            entry = tk.Menu(bar, tearoff=0)
            bar.add_cascade(label=title, menu=entry)
            return entry

        file = menu("File")
        file.add_command(label="New graph", accelerator="Ctrl+N", command=self.clear)
        file.add_command(label="Open graph or response…", accelerator="Ctrl+O", command=self.open_file)
        examples = tk.Menu(file, tearoff=0)
        for group in GROUPS:
            sub = tk.Menu(examples, tearoff=0)
            for e in LIBRARY:
                if e.group == group:
                    sub.add_command(label=e.title, command=lambda k=e.key: self.open_example(k))
            examples.add_cascade(label=group, menu=sub)
        file.add_cascade(label="Examples", menu=examples)
        file.add_command(label="Random graph", accelerator="Ctrl+R", command=self.new_random)
        file.add_separator()
        file.add_command(label="Save graph…", accelerator="Ctrl+S", command=self.save_graph)
        file.add_command(label="Save response…", command=self.save_response)
        file.add_command(label="Save the detailed record…", command=lambda: self.details_page.save())
        file.add_separator()
        file.add_command(label="Save report as a web page…", accelerator="Ctrl+P", command=lambda: self.report_page.save("html"))
        file.add_command(label="Save report for LaTeX…", command=lambda: self.report_page.save("tex"))
        file.add_command(label="Save report as text…", command=lambda: self.report_page.save("txt"))
        file.add_separator()
        file.add_command(label="Exit", command=root.destroy)

        edit = menu("Edit")
        edit.add_command(label="Undo", accelerator="Ctrl+Z", command=self.undo)
        edit.add_command(label="Arrange the picture again", command=lambda: self.graph_page.arrange())
        edit.add_separator()
        build = tk.Menu(edit, tearoff=0)
        build.add_command(label="Another graph with the same eikonal algebra (Theorem 2)…", command=self.make_partner)
        build.add_command(label="Glue the points with equal waves (Proposition 8)", command=self.make_glued)
        build.add_command(label="Attach a boundary edge to every other interior vertex", command=self.attach_all)
        edit.add_cascade(label="Constructions", menu=build)

        compute = menu("Compute")
        compute.add_command(label="Reconstruct", accelerator="F5", command=self.find_one)
        compute.add_command(label="Find all graphs", accelerator="F6", command=self.find_all)
        compute.add_command(label="Stop", accelerator="Esc", command=self.stop)
        compute.add_separator()
        for name in METHODS.values():
            compute.add_radiobutton(label="Method: " + name, variable=self.method, value=name)
        compute.add_checkbutton(label="Step 4: small valences first", variable=self.small_first)
        compute.add_separator()
        compute.add_command(label="Series of random graphs…", command=lambda: self.random.series())

        view = menu("View")
        for page, (label, _) in self.pages.tabs.items():
            view.add_command(label=label.cget("text"), command=lambda p=page: self.pages.select(p, keyboard=True))
        view.add_separator()
        view.add_checkbutton(label="Every detail of the steps", variable=self.detailed, command=lambda: self.steps_page.refresh())
        view.add_separator()
        view.add_command(label="Larger text", accelerator="Ctrl++", command=lambda: self.larger(1))
        view.add_command(label="Smaller text", accelerator="Ctrl+-", command=lambda: self.larger(-1))
        view.add_command(label="Usual size", accelerator="Ctrl+0", command=lambda: self.larger(0))

        help_ = menu("Help")
        help_.add_command(label="Documentation", accelerator="F1", command=lambda: self.open_page("manual"))
        help_.add_command(label="First steps", command=lambda: self.manual("1-first-steps.md"))
        help_.add_command(label="The program and the article", command=lambda: self.manual("8-the-article.md"))
        help_.add_separator()
        help_.add_command(label="Program on GitHub", command=lambda: open_link(version.GITHUB_URL))
        help_.add_command(label="Website of the author", command=lambda: open_link(version.AUTHOR_URL))
        help_.add_command(label="About", command=lambda: self.open_page("about"))
        root.config(menu=bar)

        typing = ("TEntry", "Entry", "Text", "TCombobox", "TSpinbox", "Listbox", "Treeview", "TNotebook")
        free = lambda command: lambda e: None if e.widget.winfo_class() in typing[:2] + typing[3:5] else command()
        for key, command in (("<F1>", lambda: self.open_page("manual")), ("<F5>", self.find_one), ("<F6>", self.find_all), ("<Escape>", self.stop),
                             ("<Control-n>", self.clear), ("<Control-o>", self.open_file), ("<Control-s>", self.save_graph), ("<Control-r>", self.new_random),
                             ("<Control-p>", lambda: self.report_page.save("html")), ("<Control-plus>", lambda: self.larger(1)), ("<Control-equal>", lambda: self.larger(1)), ("<Control-KP_Add>", lambda: self.larger(1)), ("<Control-KP_Subtract>", lambda: self.larger(-1)),
                             ("<Control-minus>", lambda: self.larger(-1)), ("<Control-Key-0>", lambda: self.larger(0)), ("<Control-Tab>", lambda: self.pages.step(1)),
                             ("<Control-Next>", lambda: self.pages.step(1)), ("<Control-Prior>", lambda: self.pages.step(-1))):
            root.bind(key, lambda _e, c=command: c())
        root.bind("<Control-z>", free(self.undo))
        for key, change in (("<Left>", -1), ("<Right>", 1)):
            root.bind(key, lambda e, c=change: None if e.widget.winfo_class() in typing else self._arrow(c))

    def larger(self, step):
        """Larger or smaller texts; the left side gets wider or narrower with them."""
        before = self.look.fonts["ui"].cget("size")
        self.look.larger(step)
        self.paned.sashpos(0, round(self.paned.sashpos(0) * self.look.fonts["ui"].cget("size") / before))
        self.refresh()
        self.graph_page.draw()

    # ------------------------------------------------------------------ pages
    def open_page(self, name):
        """A page by its name in the documentation."""
        if name in ("random", "examples"):
            self.left.select(self.random if name == "random" else self.examples)
            return
        self.pages.select({"graph": self.graph_page, "steps": self.steps_page, "details": self.details_page, "response": self.response_page, "distances": self.distances_page,
                           "result": self.result_page, "all": self.all_page, "report": self.report_page, "manual": self.manual_page, "about": self.about_page}[name], keyboard=True)

    def manual(self, target):
        self.pages.select(self.manual_page, keyboard=True)
        self.manual_page.show(target)

    def _page_opened(self):
        page = self.pages.now
        if hasattr(self, "worker"):
            page.opened()

    def details_way(self):
        self.details_page.show_way()

    def say(self, text, status=""):
        """A message in the card at the left side."""
        self.card.message.configure(text=text, foreground=BAD if status == "bad" else "#0b5c56")

    # ------------------------------------------------------------------ the given graph
    def describe_given(self):
        return facts_of(self.model, self.finer_step())

    def load(self, data, title="", note="", place="", keep_places=False, example=None):
        """Shows another graph; a wrong file is refused with an explanation."""
        try:
            self.model.load(data, title, place, keep_places)
        except (KeyError, ValueError, TypeError, IndexError) as error:
            messagebox.showerror("Graph", f"This is not a correct graph: {error}" if isinstance(error, KeyError) else str(error))
            return False
        self.finer.set(str(self.model.finer))
        self.editor.pick("")                                     # the vertices chosen belong to the graph before
        self.changed(note, example)
        return True

    def open_example(self, key, mark=True):
        e = BY_KEY[key]
        if not self.load(e.data(), e.title, "", e.place, example=key):
            return
        if e.secret:
            self.model.hide()
            self.changed("Only the response is given.", key)
        if mark:
            self.examples.show(key)

    def changed(self, note="", example=None):
        """The graph was changed: old results are not valid any more."""
        self.stop()
        self.example = example
        self.run, self.solution, self.step, self.places, self._reduced = None, 0, 0, {}, {}
        self.steps_page.pause()
        self.model.classify() if self.model.positions else None
        self.model.arrange()
        self.editor.refresh()
        self.say(note)
        self.show_facts()
        self.graph_page.refresh()
        self.refresh()
        self.pages.select(self.graph_page)
        self.random._explain()

    def show_facts(self):
        text, status = self.describe_given()
        self.status.configure(text=text.replace("\n", "  "), foreground=BAD if status == "bad" else MUTED if status == "muted" else INK)

    def places_moved(self):
        """Vertices were moved in the picture; the results are still valid."""
        self.graph_page.draw()
        self.editor.undo_button.configure(state=tk.NORMAL if self.model.can_undo else tk.DISABLED)
        if self.run is not None:
            self.places, self._reduced = Places(self.run, self.model.positions if self.run.edges is not None else None), {}
            self.refresh()

    def undo(self):
        what = self.model.undo()
        if what == "places":
            self.places_moved()
        elif what:
            self.finer.set(str(self.model.finer))
            self.changed("The last change was taken back.")

    def clear(self):
        self.model.clear()
        self.finer.set("1")
        self.left.select(self.editor)
        self.changed("Add the first vertex or type the first edge.")

    def new_random(self):
        self.left.select(self.random)
        self.random.make()

    def finer_step(self):
        text = self.finer.get().strip()
        return int(text) if text.isdecimal() and int(text) > 0 else 1

    def step_changed(self):
        """Another class of graphs: the old results do not belong to it."""
        self.show_facts()
        self.editor.explain()
        if self.run is not None and self.run.finer != self.finer_step():
            self.stop()
            self.run, self.solution, self.step, self.places, self._reduced = None, 0, 0, {}, {}
            self.refresh()
            self.say("The step was changed: reconstruct again.")
        self.graph_page.draw()

    # -- constructions --------------------------------------------------------------------
    def _checked(self):
        """Is there a correct graph? If not, it is said why."""
        try:
            if self.model.response is not None:
                raise graphs.GraphError("Only the response is given, there is no graph.")
            graphs.check([tuple(e[:3]) for e in self.model.edges], self.model.types)
            graphs.common_step([e[2] for e in self.model.edges])
            return True
        except graphs.GraphError as error:
            messagebox.showerror("Graph", str(error))
            return False

    def make_partner(self):
        if self._checked():
            p = simpledialog.askinteger("Theorem 2", "In every edge of the subdivided graph the middle half is replaced by p parallel edges. The new graph has the same eikonal "
                                                     "algebra, but another response.\n\np =", parent=self.root, initialvalue=2, minvalue=2, maxvalue=9)
            if p:
                self.load(self.model.partner(p), f"{self.model.title or 'Graph'}, Theorem 2 with p = {p}",
                          "Compare the page Response with that of the graph before (Ctrl+Z brings it back).", "Theorem 2")

    def make_glued(self):
        if self.run is None or self.run.picture is None:
            messagebox.showinfo("Gluing", "Reconstruct the graph first (F5): the points with equal waves are found with the space ℋ.")
            return
        if not self.run.picture.groups:
            messagebox.showinfo("Gluing", "No two points of this graph carry equal waves.")
            return
        names, edges = {}, []
        for a, b, n in self.run.picture.reduced:
            edges.append(tuple(names.setdefault(v, f"q{len(names) + 1}") if isinstance(v, tuple) else str(v) for v in (a, b)) + (n,))
        from ..procedure import number_text
        data = {"edges": [{"a": a, "b": b, "length": number_text(self.run.h * n)} for a, b, n in edges], "finer": self.run.finer}
        self.load(data, f"{self.model.title or 'Graph'}, glued", "All points with equal waves are glued. The response is the same.", "Proposition 8")

    def attach_all(self):
        if self._checked():
            self.load(self.model.with_all_boundary_edges(), f"{self.model.title or 'Graph'} with more boundary edges", "Now there are no hidden vertices.", keep_places=True)

    # ------------------------------------------------------------------ files
    def open_file(self):
        self.read_file(filedialog.askopenfilename(filetypes=[("Graphs and responses", "*.json"), ("All files", "*.*")]))

    def read_file(self, name):
        """Opens a graph or a response."""
        if not name:
            return
        try:
            with open(name, encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError) as error:
            messagebox.showerror("Open", f"The file cannot be read: {error}")
            return
        title = name.replace("\\", "/").rsplit("/", 1)[-1].rsplit(".", 1)[0]
        if self.load(data, title, "Only the response is given." if "response" in data else ""):
            self.left.select(self.editor)

    def write_json(self, name, data):
        return write_file(self.root, name, json.dumps(data, indent=1, ensure_ascii=False))

    def save_graph(self):
        if not self.model.edges and not self.model.types:
            messagebox.showinfo("Save graph", "There is no given graph.")
            return
        name = filedialog.asksaveasfilename(defaultextension=".json", initialfile=(self.example or "graph") + ".json", filetypes=[("Graph files", "*.json")])
        if name and self.write_json(name, self.model.data()):
            self.say(f"The graph was saved: {name}")

    def save_response(self):
        try:
            run = self.run or self.model.response
            if run is None:
                edges = [tuple(e[:3]) for e in self.model.edges]
                graphs.check(edges, self.model.types)
                run = from_graph(edges)
        except graphs.GraphError as error:
            messagebox.showerror("Save response", str(error))
            return
        name = filedialog.asksaveasfilename(defaultextension=".json", initialfile="response.json", filetypes=[("Response files", "*.json")])
        if name and write_file(self.root, name, json.dumps(response_to_dict(run))):
            self.say(f"The response was saved: {name}")

    # ------------------------------------------------------------------ the reconstruction
    def method_key(self):
        return next(key for key, name in METHODS.items() if name == self.method.get())

    def find_one(self):
        self._launch(1)

    def find_all(self):
        self._launch(None)

    def work(self, function, done, title):
        """Another computation in the background, e.g. the search for a random graph."""
        if self.worker.busy:
            return
        self._busy(True)
        self.say("Computing…")

        def finished(value, stopped):
            self._busy(False)
            done(value, stopped)

        def failed(text):
            self._busy(False)
            self.say("")
            messagebox.showerror(title, text)

        self.worker.start(function, done=finished, failed=failed, progress=self.say)

    def _busy(self, on):
        self.card.busy(on)
        self.all_page.busy(on)

    def _launch(self, wanted):
        """Looks for one graph, or for all of them (``wanted`` is None)."""
        if self.worker.busy:
            return
        model, finer = self.model, self.finer_step()
        edges = [tuple(e[:3]) for e in model.edges]
        run = self.run if self.run is not None and self.run.finer == finer else None
        try:
            if run is None and model.response is not None:
                run = with_finer_step(replace(model.response), finer)
            elif run is None:
                graphs.check(edges, model.types)
                graphs.common_step([e[2] for e in edges])
        except graphs.GraphError as error:
            hint = "\n\nAdd or delete edges, or change the type below the list of the vertices." if model.wrong or model.unfinished else ""
            messagebox.showerror("Reconstruct", str(error) + hint)
            return
        order, first = "valence" if self.small_first.get() else "layers", 2
        if order == "valence":
            text = self.start_valence.get().strip()
            if not text.isdecimal() or int(text) < 2:
                messagebox.showerror("Reconstruct", "Small valences first: the search has to begin with a whole number, 2 or more" + (f", not “{text}”." if text else "."))
                return
            first = int(text)
        self.steps_page.pause()
        self.pages.focus_set()                                   # the arrow keys are for the steps now
        limit, method = TIME_LIMITS[self.time_limit.get()], self.method_key()
        if run is not None:                                      # the window goes on showing the old one
            run = replace(run, solutions=[], families=[], known={}, status="", complete=False, method=method, order=order, start=first)
        end, token = None if limit is None else time.time() + limit, (model.edges, model.response)

        def work(job):
            found = [0]

            def progress(message):
                job.progress((f"{found[0]} graph{'s' if found[0] != 1 else ''} found. " if wanted is None else "") + message)

            def on_solution(_solution):
                found[0] += 1
                if wanted is None:                               # the graphs are shown while the search is running
                    job.live((data, token))

            control = Control(lambda: job.stopped() or end is not None and time.time() > end, progress)
            data = run
            if data is None:
                progress("The response of the graph…")
                data = from_graph(edges, control.check, finer)
                data.method, data.order, data.start = method, order, first
            reconstruct(data, control, wanted=wanted, on_solution=on_solution)
            return data, token

        def done(value, stopped):
            self._busy(False)
            if value is None:
                self.say("Stopped before the response was computed." if stopped else "")
            else:
                self._finished(*value, everything=wanted is None)

        def failed(text):
            self._busy(False)
            self.say("")
            messagebox.showerror("Reconstruct", text)

        self._busy(True)
        self.say("Computing…")
        self.worker.start(work, done=done, failed=failed, progress=self.say, live=lambda value: self._live(*value))

    def stop(self):
        if hasattr(self, "worker"):
            self.worker.stop()

    def _belongs(self, token):
        """Is this the run of the graph in the window? It may have been changed meanwhile."""
        return token[0] is self.model.edges and token[1] is self.model.response

    def _show_run(self, run):
        """The window shows this run from now on."""
        self.run, self._reduced = run, {}
        self.places = Places(run, self.model.positions if run.edges is not None else None)

    def _live(self, run, token):
        """Graphs were found, and the search goes on."""
        if not self._belongs(token):
            return
        if self.run is not run:
            self._show_run(run)
            self.solution = self.step = 0
            self.refresh()
            self.pages.select(self.all_page)
        else:
            self.steps_page.list_graphs()
            self.all_page.more_found()

    def _finished(self, run, token, everything):
        if not self._belongs(token):
            return
        known, number = self.run is run, len(run.solutions)      # known: the graphs were already shown during the search
        if not known:
            self._show_run(run)
            self.solution = self.step = 0
        self.refresh()
        if number and not known:
            self.pages.select(self.all_page if everything and number > 1 else self.result_page if everything else self.steps_page)
        spent = f"{max(run.seconds, 0.01):.2f} s" if run.seconds < 10 else f"{run.seconds:.0f} s"
        if everything or not number:
            text = f"{search_text(run, short=True)} {spent}."
            if everything and number and not run.complete:
                text = f"Found: {number}. " + text
        else:
            text = f"A graph was found in {spent}." + (" It is the only one." if run.complete else " “Find all graphs” looks for others.")
        self.say(text)

    # ------------------------------------------------------------------ the graph chosen and its steps
    @property
    def current(self):
        if self.run is None or not self.run.solutions:
            return None
        return self.run.solutions[min(self.solution, len(self.run.solutions) - 1)]

    def choose(self, number):
        """Another graph found is shown on all pages."""
        if self.run is None or not 0 <= number < len(self.run.solutions):
            return
        self.steps_page.pause()
        self.solution, self.step = number, 0
        for page in (self.steps_page, self.response_page, self.distances_page, self.result_page, self.report_page):
            page.refresh()
        self.all_page.mark()

    def go(self, step, slide=True):
        """Another step of the graph chosen."""
        self.step = step
        self.steps_page.refresh(slide)

    def move(self, change):
        solution = self.current
        if solution is not None:
            self.go(max(0, min(len(solution.found.steps) - 1, self.step + change)))

    def _arrow(self, change):
        """Left and right: the next step; on the page with all graphs the next graph."""
        if self.pages.now is not self.all_page:
            self.move(change)
        elif self.current is not None and 0 <= self.solution + change < len(self.run.solutions):
            self.choose(self.solution + change)
            self.all_page.see(self.solution)

    def glue_changed(self):
        self.result_page.refresh()
        self.all_page.refresh()

    def refresh(self):
        for page in (self.steps_page, self.details_page, self.response_page, self.distances_page, self.result_page, self.all_page, self.report_page):
            page.refresh()

    def paint_graph(self, surface, edges, positions, picture, box, names=None, glued=False, margin=60, note=True, found=None):
        """A graph with this response, on wish its reduced graph; the new vertices are then called q1, q2, ..."""
        if glued and picture is not None:
            fresh, rename = {}, lambda v: fresh.setdefault(v, f"q{len(fresh) + 1}") if isinstance(v, tuple) else v
            edges = [(rename(a), rename(b), n) for a, b, n in picture.reduced]
            if id(picture) not in self._reduced:
                self._reduced[id(picture)] = self.places.arranged(edges, previous=positions)
            positions, picture, found, names = self._reduced[id(picture)], None, None, None
        paint_compared(surface, self.run, edges, positions, picture, box, names, margin, note, found)


def launch(example="main", file=None):
    """Opens the window, with an example or with a file."""
    sharp()
    sys.setswitchinterval(0.0005)                               # the window gets its turn quickly during a search
    root = tk.Tk()
    window = Window(root, example)
    if file:
        root.after(50, window.read_file, file)
    root.mainloop()


__all__ = ["Window", "launch"]
