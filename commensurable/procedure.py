"""One run of the program: response -> vertex space -> procedure -> checks (also from the command line).

    python -m commensurable.procedure graph.json
    python -m commensurable.procedure --example "main example of the article (Figure 1)" --all --details
"""
import json
import time
from dataclasses import dataclass, field
from fractions import Fraction

from .exact import text_of

from . import graphs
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
@dataclass
class Piece:
    """Unit piece of an edge with the number of the step at which it was found."""
    birth: int


class FoundGraph:
    """The Kirchhoff graph of a state, with the history needed for drawing the steps.

    ``edges``: (a, b, n) with the names of the branching and boundary vertices; ``pieces[i]`` are the birth steps of the
    n unit pieces of the edge i, ``points[i]`` those of its inner points; ``birth[v]`` of the vertices;
    ``open[k][v]`` the number of the open edges of v after the step k; ``distance[v]`` the distances to the boundary;
    ``everything``: (birth, valence, name or "", distances) of all the points.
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


@dataclass
class Run:
    h: object                      # the step
    boundary: list
    pulses: list
    edges: list = None             # integer edges of the given graph, None if only the response is given
    space: VertexSpace = None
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


def from_graph(edges, check=lambda: None):
    """Data of the inverse problem for a graph with edges (a, b, exact length). ``check`` may raise an exception to stop."""
    graphs.check(edges)
    h, numbers = graphs.common_step([e[2] for e in edges])
    whole = [(a, b, n) for (a, b, _), n in zip(edges, numbers)]
    boundary = graphs.boundary_of(whole)
    steps = sum(numbers)
    return Run(h=h, boundary=boundary, edges=whole, pulses=graphs.pulses(whole, boundary, graphs.pulse_count(steps), check))


def response_to_dict(run):
    return {"response": {"step": str(run.h), "boundary": run.boundary,
                         "pulses": [[[str(row[a, b]) for b in run.boundary] for a in run.boundary] for row in run.pulses]}}


def from_response(data):
    """Only the response: {"response": {"step": h, "boundary": [...], "pulses": [matrix at the time h, 2h, ...]}}."""
    data = data["response"]
    names = [str(x) for x in data["boundary"]]
    rows = []
    for matrix in data["pulses"]:
        rows.append({(a, b): Fraction(str(matrix[i][j])) for i, a in enumerate(names) for j, b in enumerate(names)})
    return Run(h=graphs.parse_length(data["step"]), boundary=names, pulses=rows)


def _number(run, kind, edges, others):
    """The number of an isometric graph among ``others``, or None; the graph is remembered in the second case."""
    numbers = run.known.setdefault((kind, graphs.signature(edges)), [])
    same = next((k for k in numbers if graphs.isometry(edges, others(k)) is not None), None)
    if same is None:
        numbers.append(len(run.solutions) if kind == "graph" else len(run.families))
    return same


def _solution(run, found, seconds):
    edges, space = found.edges, run.space
    checks = []
    again = graphs.pulses(edges, run.boundary, len(run.pulses))
    checks.append(Check(f"Response of the graph found: all {len(run.pulses)} pulses of every pair coincide with the given ones",
                        again == run.pulses))
    length = sum(e[2] for e in edges)
    checks.append(Check(f"Total length {run.measure(length)}, the value determined by the response",
                        length == space.steps))
    picture = Picture(edges, space)
    # (V3) of Theorem 4 for the basis vectors: sum_v nu_v <x, a_v><y, a_v> = <x, y>
    unit = graphs.valences([(a, b, 1) for a, b in graphs.subdivide(edges)])
    total = space.G * 0
    for v, a in picture.vectors.items():
        row = space.G * a
        total = total + unit[v] * (row * row.transpose())
    checks.append(Check("Conditions (V1)–(V3) of Theorem 4: the vectors of the vertices form a vertex system",
                        total == space.G and _equations(edges, picture, space)))
    relation, mapping = "unknown", None
    if run.edges is not None:
        mapping = graphs.isometry(edges, run.edges)
        if mapping is not None:
            relation = "isometric"
        elif graphs.isometry(picture.reduced, run.picture.reduced) is not None:
            relation = "gluing"
        else:
            relation = "different"
    family = _number(run, "family", picture.reduced, lambda k: run.families[k])
    if family is None:
        family = len(run.families)
        run.families.append(picture.reduced)
    return Solution(found, checks, relation, seconds, picture, mapping, family)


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
    "different": "The graph found has the same response, but the two graphs are not related by gluing (Proposition 9 gives "
                 "such pairs).",
    "unknown": "Only the response is given, so there is no graph to compare with.",
}


SHORT_RELATION = {"isometric": "the given graph", "gluing": "related by gluing", "different": "not related by gluing",
                  "unknown": "nothing to compare with"}


def prepare(run, control=None):
    """Step 1: the vertex space and what is seen of the given graph."""
    control = control or Control()
    control.check("Step 1: the vertex space")
    run.space = VertexSpace(run.pulses, run.boundary, control.check)
    if run.edges is not None:
        control.check("Step 1: comparison data")
        run.picture = Picture(run.edges, run.space)
    return run


def reconstruct(run, control=None, wanted=1, on_solution=None):
    """Runs the procedure until ``wanted`` pairwise not isometric graphs are found; None: until its end."""
    control = control or Control()
    started = time.time()
    run.stats, run.status, run.complete, run.record, run.families, run.known = Statistics(), "running", False, Record(), [], {}
    try:
        if run.space is None:
            prepare(run, control)
        for state in solve(run.space, run.measure, control, run.stats, run.record):
            found = FoundGraph(state)
            same = _number(run, "graph", found.edges, lambda k: run.solutions[k].found.edges)
            if state.node is not None:
                state.node.same = len(run.solutions) if same is None else same
            if same is not None:
                continue
            solution = _solution(run, found, time.time() - started)
            run.solutions.append(solution)
            if on_solution is not None:
                on_solution(solution)
            if wanted is not None and len(run.solutions) >= wanted:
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
    """What the article guarantees for the given graph."""
    text = ("Every graph found has the given response, and if the search comes to its end, all the Kirchhoff graphs with "
            "lengths that are multiples of h and with this response are found (Theorem 1).")
    p = run.picture
    if p is None:
        return text
    if p.accessible:
        return ("There are no hidden vertices: every branching vertex of the cyclic part carries a tree or a boundary "
                "edge, or the graph is a tree. Steps 1–3 find it, and it is the only graph without hidden vertices which has this response "
                "(Theorem 3); graphs with hidden vertices may have the same response. " + text)
    seen = ("visible from the boundary" if p.visible else "visible from the boundary after gluing" if p.visible_after_gluing
            else "not visible from the boundary")
    return f"Hidden vertices: {names_text(p.hidden)}. The graph is {seen}; the method does not need visibility. " + text


def search_text(run):
    """Was the search complete?"""
    n = len(run.solutions)
    if run.status == "running":
        return f"The search is running: {n} graph{'s' if n != 1 else ''} found so far."
    if run.complete:
        if n == 0:
            return "The search is complete: no Kirchhoff graph with this step has the given response."
        many = "exactly one Kirchhoff graph" if n == 1 else f"exactly {n} Kirchhoff graphs"
        return f"The search is complete: there {'is' if n == 1 else 'are'} {many} with lengths in hN, h = {number_text(run.h)}, and this response."
    if n == 0:
        return "The search was stopped before a graph was found."
    return "The search was not continued to its end: there may be other graphs with this response."


def edges_text(run, edges):
    return ", ".join(f"{a}–{b}: {run.measure(n)}" for a, b, n in edges)


STEP_NAMES = {"R1": "Step 1", "P": "Step 2", "C?": "Step 3", "C": "Step 3", "L": "Step 4"}


def found_as(solution):
    """The number of the choices in Step 4 which give the graph, one for every layer."""
    layers = solution.found.state.hidden
    return "" if layers is None else f" (choice {layers.number})"


def step_name(step):
    """E.g. "Step 2" or "Step 4, layer 3"."""
    return STEP_NAMES[step.kind] + (f", layer {step.layer}" if step.kind == "L" else "")


def report(run):
    L = run.measure
    lines = ["DATA"]
    if run.edges is not None:
        lines += [f"  given graph: {edges_text(run, run.edges)}"]
    lines += [f"  boundary: {', '.join(run.boundary)};  step h = {number_text(run.h)}",
              f"  response: {len(run.pulses)} pulses per pair, times {L(1)} … {L(len(run.pulses))}"]
    if run.space is None:
        return "\n".join(lines)
    S = run.space
    lines += ["", "SPACE OF THE VERTICES (Section 4)",
              f"  N = dim H = {S.N}",
              f"  total length from the response: |Ω| = {L(int(S.steps.p))}"]
    if run.picture is not None:
        p = run.picture
        lines += [f"  vertices of the given graph with the step h: {p.size}, distinct vectors: {p.distinct}",
                  f"  visible: {'yes' if p.visible else 'after gluing' if p.visible_after_gluing else 'no'};  "
                  f"hidden vertices: {', '.join(map(str, p.hidden)) or 'none'}"]
    lines += ["", "WHAT IS GUARANTEED", "  " + theorem_text(run)]
    s = run.stats
    for number, solution in enumerate(run.solutions, 1):
        head = "RECONSTRUCTION" if len(run.solutions) == 1 else f"RECONSTRUCTION, graph {number}"
        lines += ["", f"{head} ({solution.seconds:.1f} s)"]
        for k, step in enumerate(solution.found.steps, 1):
            lines.append(f"  {k}. [{STEP_NAMES[step.kind]}] {step.title}")
            lines += [f"       {line}" for line in step.lines]
            for (a, b), values in list(step.table.items())[:12]:
                lines.append(f"       F({a}, {b}): " + ", ".join(f"F({k + step.first}) = {v}" for k, v in enumerate(values)))
        lines += ["", "  Result: " + edges_text(run, solution.found.edges), "  Checks:"]
        lines += [f"    {'ok  ' if c.passed else 'FAIL'} {c.text}" for c in solution.checks]
        lines += ["    " + RELATION[solution.relation]]
    lines += ["", "SEARCH", "  " + search_text(run),
              f"  Step 2: {s.passed} points; Step 4: partial graphs {s.partial}, contradictions: {s.rejected}, "
              f"repetitions skipped: {s.repeated}; {run.seconds:.1f} s"]
    return "\n".join(lines)


def report_short(run):
    """The first graph with all the steps, the others as lists of edges."""
    solutions = run.solutions
    run.solutions = solutions[:1]
    text = report(run)
    run.solutions = solutions
    text = text[:text.index("\nSEARCH")] + "\nALL THE GRAPHS FOUND\n"
    text += "\n".join(f"  {k}{found_as(s)}. [{s.relation}] {edges_text(run, s.found.edges)}" for k, s in enumerate(solutions, 1))
    return text + "\n\nSEARCH\n  " + search_text(run)


def load_edges(data):
    """Edges (a, b, exact length) of a graph file (the format of Metric Graph Propagation)."""
    return [(str(e["a"]), str(e["b"]), graphs.parse_length(e["length"])) for e in data["edges"]]


def main(arguments=None):
    import argparse
    from .examples import EXAMPLES
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("file", nargs="?", help="graph file or response file (JSON)")
    parser.add_argument("--example", choices=list(EXAMPLES))
    parser.add_argument("--all", action="store_true", help="find all the graphs with this response")
    parser.add_argument("--details", action="store_true",
                        help="the detailed record: what is used, computed, found and checked at every step")
    options = parser.parse_args(arguments)
    if options.example:
        run = from_graph(load_edges(EXAMPLES[options.example]))
    elif options.file:
        with open(options.file, encoding="utf-8") as handle:
            data = json.load(handle)
        run = from_response(data) if "response" in data else from_graph(load_edges(data))
    else:
        parser.error("give a file or --example")
    run = reconstruct(run, wanted=None if options.all else 1)
    if options.details:
        from .details import details_text
        print(details_text(run) + "\n\n" + "=" * 110 + "\n" + report_short(run))
    else:
        print(report(run))


if __name__ == "__main__":
    main()
