"""One run of the program: response -> space of the vertices -> procedure -> checks (also from the command line).

    python -m commensurable.procedure graph.json
    python -m commensurable.procedure --example main --all --html report.html
"""
import gc
import json
import time
from dataclasses import dataclass, field
from fractions import Fraction

from .exact import text_of

from . import graphs, native
from .peeling import peel
from .solver import Cancelled, Control, Record, Statistics, solve
from .space import VertexSpace


def number_text(x):
    """Short text of a length: decimals where they are finite, otherwise the exact form."""
    if isinstance(x, Fraction):
        d = x.denominator
        for p in (2, 5):
            while d % p == 0:
                d //= p
        if d == 1:
            return f"{float(x):.10g}"
    return text_of(x)


def names_text(names, most=12):
    """A list of vertices; long lists are shortened."""
    names = [str(v) for v in names]
    if len(names) <= most:
        return ", ".join(names)
    return f"{', '.join(names[:4])}, … ({len(names)} vertices)"


# ---------------------------------------------------------------------- the graph found
class FoundGraph:
    """The Kirchhoff graph of a state, with the history needed for drawing the steps.

    ``edges``: (a, b, n) with the names of the branching and boundary vertices; ``pieces[i]`` are the birth steps of the
    n unit pieces of the edge i, ``points[i]`` those of its inner points; ``birth[v]`` of the vertices;
    ``open[k][v]`` the number of the open edges of v after the step k; ``distance[v]`` the distances to the boundary;
    ``everything``: (birth, valence, name or "", distances) of all the points.

    If the leaves were peeled off: ``limit`` is the number of the step at which this ended (None: the whole graph was found by it), and
    ``contact`` are the vertices where it stopped. Everything with a birth step before ``limit`` was found by leaf peeling.
    """

    def __init__(self, state):
        self.state, self.steps = state, state.steps
        boundary = state.S.boundary
        vertex_birth, link_birth, layer_birth = {}, {}, {}
        for k, step in enumerate(state.steps):
            for i in range(step.vertices):
                vertex_birth.setdefault(i, k)
            for i in range(step.links):
                link_birth.setdefault(i, k)
            for i in range(step.layer + 1):
                layer_birth.setdefault(i, k)
        last = len(state.steps) - 1
        self.peeled = state.steps[0].kind == "S"
        self.limit = next((k for k, step in enumerate(state.steps) if step.kind == "K"), None)
        units = []                                               # (node, node, birth)
        births = dict(vertex_birth)
        for g, c in zip(boundary, state.S.c):
            i = next(j for j, v in enumerate(state.v) if v == c)
            units.append((("g", g), i, 0))
            births["g", g] = 0
        for number, (i, j, count) in enumerate(state.links):
            for _ in range(count if i != j else count // 2):
                units.append((i, j, link_birth[number]))
        for number, (i, j, length, count) in enumerate(state.closing):
            for copy in range(count):
                points = [i] + [("c", number, copy, k) for k in range(1, length)] + [j]
                for a, b in zip(points, points[1:]):
                    units.append((a, b, last))
                for q in points[1:-1]:
                    births[q] = last
        layers = state.hidden
        if layers is not None:
            for x in range(len(layers.nu)):
                birth = layer_birth[layers.layer[x]]
                births["h", x] = birth
                for v, m in zip(state.active, layers.roots[x]):
                    units += [(v, ("h", x), birth)] * m
                for y, m in layers.near[x].items():
                    if y <= x:
                        units += [(("h", y), ("h", x), birth)] * (m // 2 if x == y else m)
        at = {}
        for number, (a, b, _) in enumerate(units):
            at.setdefault(a, []).append(number)
            at.setdefault(b, []).append(number)
        names, taken = {("g", g): g for g in boundary}, set(boundary)
        for node in at:
            if isinstance(node, tuple) and node[0] == "g" or len(at[node]) == 2:
                continue
            name = state.names[node] if isinstance(node, int) else state.hidden_names[node[1]]
            names[node] = name + "'" if name in taken else name    # no clash with the names of the boundary
        self.contact = [names[x] for x in state.contact]
        self.edges, self.pieces, self.points = [], [], []
        used = set()
        for node in names:
            for number in at[node]:
                if number in used:
                    continue
                pieces, points, here, current = [], [], node, number
                while True:
                    used.add(current)
                    a, b, birth = units[current]
                    pieces.append(birth)
                    here = b if here == a else a
                    if here in names:
                        break
                    points.append(births[here])
                    current = next(n for n in at[here] if n != current)
                self.edges.append((names[node], names[here], len(pieces)))
                self.pieces.append(pieces)
                self.points.append(points)
        self.birth = {names[node]: births[node] for node in names}
        self.open = [{name: sum((units[number][0] == node) + (units[number][1] == node) for number in set(at[node])
                                if units[number][2] > k)
                      for node, name in names.items() if not (isinstance(node, tuple) and node[0] == "g")}
                     for k in range(len(state.steps))]
        self.valence = graphs.valences(self.edges)
        away = {node: [] for node in at}
        ends = {("g", g) for g in boundary}
        for g in boundary:                                       # distances from g; waves stop at the boundary
            reached, wave = {("g", g): 0}, [("g", g)]
            for node in wave:
                for number in at[node] if node not in ends or node == ("g", g) else ():
                    a, b, _ = units[number]
                    other = b if a == node else a
                    if other not in reached:
                        reached[other] = reached[node] + 1
                        wave.append(other)
            for node in at:
                away[node].append(reached[node])
        self.distance = {name: tuple(away[node]) for node, name in names.items() if node not in ends}
        self.everything = sorted(((births[node], len(at[node]), names.get(node, ""), tuple(away[node]))
                                  for node in at if node not in ends), key=lambda t: (t[0], graphs._natural(t[2])))


    def after_limit(self, birth):
        """Was this part found after the leaf peeling had stopped?"""
        return self.peeled and self.limit is not None and birth >= self.limit


# ---------------------------------------------------------------------- comparison with the given graph
class Picture:
    """What the waves see of a graph with the given response: vectors a_v, equal points, visibility."""

    def __init__(self, edges, space):
        unit = graphs.subdivide(edges)
        self.vectors = space.vectors_of(unit)
        self.size = len(self.vectors)                              # |V|, the vertices of the subdivided graph
        groups = []
        for v, a in self.vectors.items():
            for group in groups:
                if self.vectors[group[0]] == a:
                    group.append(v)
                    break
            else:
                groups.append([v])
        self.groups = [g for g in groups if len(g) > 1]            # points which can be glued
        self.distinct = len(groups)
        self.visible = self.size == space.N
        self.visible_after_gluing = self.distinct == space.N
        self.hidden = graphs.hidden_vertices(edges)
        self.accessible = not self.hidden
        representative = {v: g[0] for g in groups for v in g}
        ends = set(space.boundary)
        glued = [(a if a in ends else representative[a], b if b in ends else representative[b], 1) for a, b in unit]
        self.reduced = graphs.erase_valence_two(glued)


@dataclass
class Check:
    text: str
    passed: bool = None            # None: information only


@dataclass
class Solution:
    found: FoundGraph
    checks: list
    relation: str                  # isometric, gluing, different, unknown
    seconds: float
    picture: Picture
    isometry: dict = None
    family: int = 0                # graphs of one family are related by gluing (equal reduced graphs)


METHODS = {"space": "vertex space (Kaplun, Belishev)", "peeling": "leaf peeling (Avdonin, Kurasov)"}


@dataclass
class Run:
    h: object                      # the step
    boundary: list
    pulses: list
    edges: list = None             # integer edges of the given graph, None if only the response is given
    finer: int = 1                 # h is the largest possible step divided by this number
    method: str = "space"          # how the first part of the graph is found, see METHODS
    order: str = "layers"          # the order of the search in Step 4: "layers" or "valence" (small valences first)
    start: int = 2                 # order "valence": the first bound of the valences, then it grows by one
    space: VertexSpace = None      # with the leaf peeling it is computed only if it is needed for the comparison of the graphs
    space_seconds: float = 0.0
    picture: Picture = None
    solutions: list = field(default_factory=list)
    families: list = field(default_factory=list)       # the reduced graphs of the families
    known: dict = field(default_factory=dict)          # signature -> numbers of the solutions or of the families
    stats: Statistics = field(default_factory=Statistics)
    record: Record = field(default_factory=Record)     # what was done, see details.py
    status: str = ""               # found, not found, stopped, running
    complete: bool = False         # the search came to its end: all the graphs with this response are found
    seconds: float = 0.0

    def measure(self, n):
        return number_text(self.h * n)


def from_graph(edges, check=lambda: None, finer=1):
    """Data of the inverse problem for a graph with edges (a, b, exact length). ``check`` may raise an exception to stop.

    The step h is the largest one for which all lengths are its multiples, divided by ``finer``: in the class with a smaller step there may be more
    graphs with the same response.
    """
    graphs.check(edges)
    h, numbers = graphs.common_step([e[2] for e in edges])
    whole = [(a, b, n) for (a, b, _), n in zip(edges, numbers)]
    boundary = graphs.boundary_of(whole)
    steps = sum(numbers)
    run = Run(h=h, boundary=boundary, edges=whole, pulses=graphs.pulses(whole, boundary, graphs.pulse_count(steps), check))
    return with_finer_step(run, finer)


def with_finer_step(run, n):
    """The same data for the step h/n: the pulses arrive at every n-th moment, between them there is nothing."""
    if n < 1:
        raise graphs.GraphError("The step h can only be divided by 1, 2, 3, …")
    if n == 1:
        return run
    nothing = dict.fromkeys(run.pulses[0], Fraction(0))
    rows = [run.pulses[t // n - 1] if t % n == 0 else nothing for t in range(1, len(run.pulses) * n + 1)]
    edges = None if run.edges is None else [(a, b, k * n) for a, b, k in run.edges]
    if edges is not None:
        rows = rows[:graphs.pulse_count(sum(e[2] for e in edges))]
    return Run(h=run.h / n, boundary=run.boundary, pulses=rows, edges=edges, finer=run.finer * n)


def response_to_dict(run):
    return {"response": {"step": str(run.h), "boundary": run.boundary,
                         "pulses": [[[str(row[a, b]) for b in run.boundary] for a in run.boundary] for row in run.pulses]}}


def from_response(data, finer=1):
    """Only the response: {"response": {"step": h, "boundary": [...], "pulses": [matrix at the time h, 2h, ...]}}."""
    data = data["response"]
    names = [str(x) for x in data["boundary"]]
    rows = []
    for matrix in data["pulses"]:
        rows.append({(a, b): Fraction(str(matrix[i][j])) for i, a in enumerate(names) for j, b in enumerate(names)})
    return with_finer_step(Run(h=graphs.parse_length(data["step"]), boundary=names, pulses=rows), finer)


def _number(run, kind, edges, others):
    """The number of an isometric graph among ``others``, or None; the graph is remembered in the second case."""
    numbers = run.known.setdefault((kind, graphs.signature(edges)), [])
    same = next((k for k in numbers if graphs.isometry(edges, others(k)) is not None), None)
    if same is None:
        numbers.append(len(run.solutions) if kind == "graph" else len(run.families))
    return same


def _solution(run, found, seconds, control):
    """The graph found with its checks and its relation to the given one."""
    edges = found.edges
    solution = Solution(found, [], "unknown", seconds, None)
    again = graphs.pulses(edges, run.boundary, len(run.pulses))
    solution.checks.append(Check(f"Response of the graph found: all {len(run.pulses)} pulses of every pair coincide with the given ones",
                                 again == run.pulses))
    if run.edges is not None:
        solution.isometry = graphs.isometry(edges, run.edges)
        solution.relation = "different" if solution.isometry is None else "isometric"
    if run.space is None and (found.state.hidden is not None or solution.relation == "different"):
        prepare(run, control)                                  # leaf peeling: the vectors are needed for the comparison
        for earlier in run.solutions:
            _compare(run, earlier)
    core = run.record.peeling.core if run.record.peeling is not None else None
    steps = run.space.steps if run.space is not None else (found.state.S.uu + len(run.boundary)) / 2 if core and core["left"] else None
    if steps is not None:
        length = sum(e[2] for e in edges)
        solution.checks.append(Check(f"Total length {run.measure(length)}, the value determined by the response", length == steps))
    if run.space is not None:
        _compare(run, solution)
    return solution


def _compare(run, solution):
    """What the vectors in the vertex space say about the graph found."""
    edges, space = solution.found.edges, run.space
    picture = solution.picture = Picture(edges, space)
    # (V3) of Theorem 4 for the basis vectors: sum_v nu_v <x, a_v><y, a_v> = <x, y>
    unit = graphs.valences([(a, b, 1) for a, b in graphs.subdivide(edges)])
    total = space.G * 0
    for v, a in picture.vectors.items():
        row = space.G * a
        total = total + unit[v] * (row * row.transpose())
    solution.checks.append(Check("The vectors of the vertices satisfy the conditions (V1)–(V3) of Theorem 4",
                                 total == space.G and _equations(edges, picture, space)))
    if solution.relation == "different" and graphs.isometry(picture.reduced, run.picture.reduced) is not None:
        solution.relation = "gluing"
    family = _number(run, "family", picture.reduced, lambda k: run.families[k])
    if family is None:
        family = len(run.families)
        run.families.append(picture.reduced)
    solution.family = family


def _equations(edges, picture, space):
    """(V1), (V2): nu_v A a_v = sum m_vw a_w, c_gamma = a_v(gamma)."""
    near = {}
    for a, b in graphs.subdivide(edges):
        near.setdefault(a, []).append(b)
        near.setdefault(b, []).append(a)
    ends = set(space.boundary)
    for v, a in picture.vectors.items():
        total = a * 0
        for w in near[v]:
            if w not in ends:
                total = total + picture.vectors[w]
        if len(near[v]) * (space.A * a) != total:
            return False
    return all(picture.vectors[near[g][0]] == c for g, c in zip(space.boundary, space.c))


RELATION = {
    "isometric": "The graph found is the given graph (an isometry fixing the boundary).",
    "gluing": "The graph found is not the given graph, but the two are related by gluing: after gluing the points which "
              "the waves do not distinguish they coincide (Proposition 8).",
    "different": "The graph found has the same response, but the two graphs are not related by gluing (see Propositions 9–11).",
    "unknown": "Only the response is given, so there is no graph to compare with.",
}


SHORT_RELATION = {"isometric": "the given graph", "gluing": "related by gluing", "different": "not related by gluing",
                  "unknown": "nothing to compare with"}


def prepare(run, control=None):
    """Step 1: the vertex space and what is seen of the given graph."""
    control, started = control or Control(), time.time()
    name = "Step 1" if run.method == "space" else "Comparison of the graphs"
    control.check(f"{name}: the vertex space")
    space = VertexSpace(run.pulses, run.boundary, control.check)
    if run.edges is not None:
        control.check(f"{name}: comparison data")
        run.picture = Picture(run.edges, space)
    run.space, run.space_seconds = space, time.time() - started
    return run


def reconstruct(run, control=None, wanted=1, on_solution=None):
    """Runs the procedure until ``wanted`` pairwise not isometric graphs are found; None: until its end."""
    before = gc.get_threshold()                                 # the record of a search is large and has no garbage in it:
    gc.set_threshold(max(100_000, before[0]), 50, 1000)         # it need not be looked through again and again
    try:
        return _reconstruct(run, control, wanted, on_solution)
    finally:
        gc.set_threshold(*before)


def _reconstruct(run, control, wanted, on_solution):
    control = control or Control()
    started = time.time()
    run.stats, run.status, run.complete, run.record, run.families, run.known = Statistics(), "running", False, Record(order=run.order, start=run.start), [], {}
    try:
        if run.method == "peeling":
            states = peel(run.pulses, run.boundary, run.measure, control, run.stats, run.record)
        else:
            if run.space is None:
                prepare(run, control)
            states = solve(run.space, run.measure, control, run.stats, run.record)
        for state in states:
            found = FoundGraph(state)
            same = _number(run, "graph", found.edges, lambda k: run.solutions[k].found.edges)
            if state.node is not None:
                state.node.same = len(run.solutions) if same is None else same
            if same is not None:
                continue
            solution = _solution(run, found, time.time() - started, control)
            run.solutions.append(solution)
            if on_solution is not None:
                on_solution(solution)
            if wanted is not None and len(run.solutions) >= wanted:
                run.complete = run.record.pulses is None        # no open edges before Step 3: there is no other graph
                break
        else:
            run.complete = True
        run.status = "found" if run.solutions else "not found"
    except Cancelled:
        run.status = "found" if run.solutions else "stopped"
    except Exception:
        run.status = "stopped"
        raise
    finally:
        run.seconds = time.time() - started
    return run


# ---------------------------------------------------------------------- report
def theorem_text(run):
    """What is guaranteed for the given graph."""
    text = ("Every graph found has the given response, and if the search comes to its end, all graphs with lengths in hℕ "
            "and with this response are found (Theorem 1).")
    if run.edges is None:
        return text
    hidden, p = graphs.hidden_vertices(run.edges), run.picture
    if not hidden:
        return ("There are no hidden vertices: a boundary edge or a tree is attached to every interior vertex of the core"
                + (", or the graph is a tree" if not graphs.core(run.edges) else "") + ". Steps 1–3 find the graph without any search, and it is the only graph "
                "without hidden vertices which has this response (Theorem 3); graphs with hidden vertices may have the same response. " + text)
    seen = "" if p is None else " The graph is " + (
        "visible" if p.visible else "visible after gluing" if p.visible_after_gluing else "not visible, even after gluing") + "; the procedure does not need visibility."
    return f"Hidden vertices: {names_text(hidden)}.{seen} " + text


def method_text(run):
    """The method, how far it went and its time."""
    log = run.record.peeling
    if run.method != "peeling" or log is None:
        return f"Method: the space of the vertices, computed in {run.space_seconds:.2f} s; points found in Step 2: {run.stats.passed}."
    text = f"Method: leaf peeling, sheaves removed: {run.stats.peeled}, time {log.seconds:.2f} s."
    if log.core is None:
        return text + (" The whole graph is found by it: a tree." if run.solutions else "")
    names = [run.record.state.names[x] for x in log.core["contact"]]
    return (text + f" It finds the length {run.measure(log.core['found'])} of {run.measure(log.core['whole'])} and stops at the "
            f"vert{'ex' if len(names) == 1 else 'ices'} {names_text(names)} of the core (red bars in the pictures). The rest is found by Steps 3 and 4 of the "
            "article from the recalculated data.")


def order_text(run):
    """The order of Step 4 if it is not the usual one."""
    return f" (small valences first: ≤ {run.start}, then one more each time)" if run.order == "valence" else ""


def search_text(run, short=False):
    """Was the search complete?  short: for the narrow panel of the window."""
    n = len(run.solutions)
    if run.status == "running":
        return f"The search is running: {n} graph{'s' if n != 1 else ''} found so far."
    if run.complete:
        if n == 0:
            return "The search is complete: no Kirchhoff graph with this step has the given response."
        many = "exactly one Kirchhoff graph" if n == 1 else f"exactly {n} Kirchhoff graphs"
        return f"The search is complete: there {'is' if n == 1 else 'are'} {many} with lengths in hℕ, h = {number_text(run.h)}, and this response."
    search, known = run.record.search, ""
    if search is not None and search.order == "valence" and search.finished >= 2:
        known = f" But it is complete up to the valence {search.finished}{'.' if short else ': '}"
        known += "" if short else (f"there is no other graph in which all the vertices found in Step 4 have valences ≤ {search.finished}." if n else
                  f"there is no graph in which all the vertices found in Step 4 have valences ≤ {search.finished}.")
    if n == 0:
        return "The search was stopped before a graph was found." + known
    return "The search was not continued to its end: there may be other graphs with this response." + known


def edges_text(run, edges):
    return ", ".join(f"{a}–{b}: {run.measure(n)}" for a, b, n in edges)


STEP_NAMES = {"R1": "Step 1", "P": "Step 2", "C?": "Step 3", "C": "Step 3", "L": "Step 4",
              "S": "Leaves", "Q": "Peeling", "K": "Core"}


def found_as(solution):
    """The number of the choices in Step 4 which give the graph, one for every layer."""
    layers = solution.found.state.hidden
    return "" if layers is None else f" (choice {layers.number})"


def step_name(step):
    """E.g. "Step 2" or "Step 4, layer 3"."""
    return STEP_NAMES[step.kind] + (f", layer {step.layer}" if step.kind == "L" else "")


def load_edges(data):
    """Edges (a, b, exact length) of a graph file (docs/6-reports-and-files.md)."""
    return [(str(e["a"]), str(e["b"]), graphs.parse_length(e["length"])) for e in data["edges"]]


def load_places(data):
    """{name: (x, y)}: the positions of the vertices in the picture, if the file contains them."""
    places = data.get("positions") or {item["name"]: item["position"] for item in data.get("vertices", ()) if item.get("position")}
    return {str(v): (float(x), float(y)) for v, (x, y) in places.items()}


def load_types(data):
    """{name: type} of the vertices listed in a graph file; the list is optional."""
    types = {}
    for item in data.get("vertices", ()):
        name, kind = str(item["name"]), item.get("type")
        if kind not in (None, graphs.BOUNDARY, graphs.INTERIOR):
            raise graphs.GraphError(f"Unknown type of the vertex {name}: {kind}. It must be 'boundary' or 'interior'.")
        if name in types:
            raise graphs.GraphError(f"The vertex {name} is listed twice.")
        types[name] = kind
    return {name: kind for name, kind in types.items() if kind is not None}


def main(arguments=None):
    import argparse
    from . import notation, report
    from .examples import BY_KEY, EXAMPLES
    notation.console()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("file", nargs="?", help="graph file or response file (JSON)")
    parser.add_argument("--example", choices=list(EXAMPLES), metavar="NAME", help="an example of the library; --list shows the names")
    parser.add_argument("--list", action="store_true", help="show the names of all examples")
    parser.add_argument("--all", action="store_true", help="find all graphs with this response")
    parser.add_argument("--level", choices=list(report.LEVELS), default="steps", help="how much the report tells")
    parser.add_argument("--details", action="store_true", help="print the detailed record: what is used, computed, found and checked at every step")
    parser.add_argument("--html", metavar="FILE", help="write the report as a web page with pictures")
    parser.add_argument("--latex", metavar="FILE", help="write the report for LaTeX with TikZ pictures")
    parser.add_argument("--method", choices=list(METHODS), default="space",
                        help="space: space of the vertices (Kaplun, Belishev); peeling: leaf peeling (Avdonin, Kurasov), then Steps 3 and 4 if there are cycles")
    parser.add_argument("--finer", type=int, metavar="N", help="look for graphs with lengths which are multiples of h/N")
    parser.add_argument("--small-first", action="store_true", help="Step 4: partial graphs with small valences first; usually the first graph is found faster")
    parser.add_argument("--start-valence", type=int, metavar="N",
                        help="small valences first: begin with all valences up to N (usually 2), then increase the bound by one")
    parser.add_argument("--time-limit", type=float, metavar="SECONDS", help="stop the search after this time")
    parser.add_argument("--python-only", action="store_true", help="do not use the compiled code for the inner loop of Step 4")
    options = parser.parse_args(arguments)
    if options.list:
        for example in BY_KEY.values():
            print(f"{example.key:14s} {example.title}  [{example.group}{', ' + example.place if example.place else ''}]  {example.graphs} graph{'s' * (example.graphs > 1)}")
        return
    native.enabled = not options.python_only
    places, title = {}, ""
    try:
        if options.example:
            data, title = EXAMPLES[options.example], BY_KEY[options.example].title
        elif options.file:
            with open(options.file, encoding="utf-8") as handle:
                data = json.load(handle)
        else:
            parser.error("give a file or --example (see --list)")
        finer = options.finer or int(data.get("finer", 1))
        if "response" in data:
            run = from_response(data, finer)
        else:
            edges, places = load_edges(data), load_places(data)
            graphs.check(edges, load_types(data))
            run = from_graph(edges, finer=finer)
    except graphs.GraphError as error:
        parser.error(str(error))
    if options.start_valence is not None and options.start_valence < 2:
        parser.error("the valences of interior vertices are at least 2")
    run.method, run.start = options.method, options.start_valence or 2
    run.order = "valence" if options.small_first or options.start_valence else "layers"
    end = None if options.time_limit is None else time.time() + options.time_limit
    run = reconstruct(run, Control(None if end is None else lambda: time.time() > end), wanted=None if options.all else 1)
    document = report.build(run, options.level, title=title, places=places)
    for name, write in ((options.html, report.to_html), (options.latex, report.to_latex)):
        if name:
            with open(name, "w", encoding="utf-8") as handle:
                handle.write(write(document))
            print(f"The report was written to {name}")
    if options.details:
        from .details import details_text
        print(details_text(run) + "\n\n" + "=" * 110)
    if options.details or not (options.html or options.latex):
        print(report.to_text(document))


if __name__ == "__main__":
    main()
