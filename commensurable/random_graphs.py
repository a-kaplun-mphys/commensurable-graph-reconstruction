"""Random graphs: many kinds with many options, graphs with a desired property, and series of graphs with statistics.

    python -m commensurable.random_graphs --interior 6 --boundary 3 --cycles 4 --seed 7                 one graph as JSON
    python -m commensurable.random_graphs --kind planar --interior 8 --boundary 4 --cycles 5 --series 50 --csv planar.csv

``make(Options(...))`` gives a graph in the format of the graph files. Equal options and equal seeds give equal graphs. In all kinds
the interior vertices have valence three or more. If there is no graph with the given numbers, ``NoGraph`` says why.
"""
import heapq
import math
import random
import time
from dataclasses import dataclass, replace

from . import graphs
from .procedure import from_graph, load_edges, number_text, prepare, reconstruct
from .solver import Cancelled, Control


class NoGraph(ValueError):
    """There is no such graph, or none was found."""


@dataclass(frozen=True)
class Kind:
    title: str
    text: str
    uses: tuple                    # the options which this kind uses, besides those of the lengths


NUMBERS = ("interior", "boundary", "cycles")
KINDS = {
    "any": Kind("any graph", "A connected graph with the given numbers of vertices and independent cycles.",
                NUMBERS + ("hidden", "valence", "loops", "multiple", "place")),
    "tree": Kind("tree", "No cycles. A tree is always determined by its response (Corollary 2).", ("interior", "boundary", "valence", "place")),
    "regular": Kind("regular graph", "All interior vertices have the same valence. The number of cycles follows from it.",
                    ("interior", "boundary", "hidden", "valence", "loops", "multiple", "place")),
    "planar": Kind("planar graph", "It can be drawn without crossings.", NUMBERS + ("hidden", "valence", "loops", "multiple", "place")),
    "bipartite": Kind("bipartite graph", "The interior vertices are of two sorts, and every edge joins vertices of different sorts: all cycles have an "
                                         "even number of edges.", NUMBERS + ("hidden", "valence", "multiple", "place")),
    "cactus": Kind("cactus", "Every two cycles have at most one vertex in common.", NUMBERS + ("hidden", "valence", "loops", "multiple", "place")),
    "square": Kind("square lattice", "Rows and columns of interior vertices. The corners get a boundary edge first, then the rim, then the inner "
                                     "vertices.", ("rows", "columns", "boundary", "place")),
    "hexagons": Kind("hexagonal lattice", "Rows and columns of hexagons, like the carbon atoms in graphene. Every vertex with only two neighbors gets "
                                          "a boundary edge.", ("rows", "columns")),
    "present": Kind("the present graph with new lengths", "The vertices and edges of the graph in the window; only the lengths are drawn again.", ()),
}
PLACES = {"spread": "at different vertices", "anywhere": "anywhere", "one": "at one vertex"}
LENGTHS = {"uniform": "all equally often", "short": "short ones more often", "different": "all different"}
WISHES = {"any": "any graph", "search": "Step 4 is needed", "unique": "only one graph has the response", "several": "several graphs have the response",
          "unrelated": "graphs not related by gluing", "invisible": "not visible, even after gluing"}
TRIALS = 400
NOT_FOUND = ("There seems to be no such graph: with these numbers some interior vertices would have valence one or two. Take more boundary vertices or "
             "cycles, put the boundary edges at different vertices, or leave out a condition.")


@dataclass(frozen=True)
class Options:
    kind: str = "any"
    interior: int = 4
    boundary: int = 3
    cycles: int = 3
    hidden: int = -1               # exactly so many hidden vertices; -1: any number
    valence: int = 0               # regular graphs: the valence; others: the largest valence, 0: no bound
    loops: bool = True
    multiple: bool = True
    place: str = "spread"          # the ends of the boundary edges, see PLACES
    rows: int = 3
    columns: int = 3
    shortest: int = 1              # the lengths, in steps
    longest: int = 3
    lengths: str = "uniform"       # see LENGTHS
    leaves: bool = False           # all boundary edges have the length of one step
    step: str = "1"
    seed: int = None               # None: another graph every time


def clean(o):
    """The options which the kind does not use get their standard values."""
    kept = KINDS[o.kind].uses + ("kind", "shortest", "longest", "lengths", "leaves", "step", "seed")
    return replace(o, **{name: getattr(Options, name) for name in Options.__dataclass_fields__ if name not in kept})


# ---------------------------------------------------------------------- is there such a graph
def problem(o, given=None):
    """Why there is no graph with these options, or "" (some impossible cases are noticed only by ``make``)."""
    o = clean(o)
    if o.shortest < 1 or o.longest < o.shortest:
        return "The lengths must go from 1 or more to a number which is not smaller."
    try:
        graphs.parse_length(o.step)
    except graphs.GraphError as error:
        return "The step: " + str(error)
    if o.kind == "present":
        return "" if given else "There is no graph in the window."
    if o.kind in ("square", "hexagons"):
        if min(o.rows, o.columns) < (2 if o.kind == "square" else 1):
            return "At least two rows and two columns are needed." if o.kind == "square" else "At least one row and one column are needed."
        if o.kind == "square" and o.boundary < 4:
            return "At least four boundary vertices are needed, one for every corner."
        return ""
    n, b = o.interior, o.boundary
    if min(n, b) < 1 or o.cycles < 0:
        return "At least one interior vertex and one boundary vertex are needed."
    if o.kind == "regular" and o.valence < 3:
        return "The valence must be at least 3."
    cycles = _cycles(o)
    if cycles is None:
        return f"All valences {o.valence} are not possible: {n}·{o.valence} − {b} must be an even number, not smaller than {2 * (n - 1)}."
    loops, multiple = o.loops and o.kind != "bipartite", o.multiple
    reason = impossible(n, b, cycles, loops, multiple)
    if reason:
        return reason
    if o.kind == "bipartite" and cycles and (n < 2 or not multiple and cycles > (n // 2 - 1) * ((n + 1) // 2 - 1)):
        return "There is no such graph: there are not enough pairs of vertices of different sorts."
    if o.kind == "cactus" and n - 1 < cycles * ((1 if loops else 2 if multiple else 3) - 1):
        return f"There is no such graph: {cycles} cycles which have no common edges need more vertices" + (" if there are no loops." if not loops else ".")
    if o.valence and o.kind != "regular":
        if o.valence < 3:
            return "The largest valence must be at least 3."
        if n * o.valence < 2 * (n - 1 + cycles) + b:
            return f"There is no such graph: with valences up to {o.valence} there is no room for so many edges."
    if o.hidden > 0 and not cycles:
        return "A tree has no hidden vertices."
    if o.hidden >= n:
        return "At least one interior vertex is not hidden, since the boundary edges end somewhere."
    if o.hidden >= 0 and cycles and b < n - o.hidden:
        return f"At least {n - o.hidden} boundary vertices are needed: a vertex without a boundary edge or a tree is hidden."
    if o.hidden >= 0 and cycles and 3 * o.hidden + n - o.hidden > 2 * (n - 1 + cycles):
        return f"There is no such graph: {o.hidden} hidden vertices of valence three or more need more cycles."
    return ""


def _cycles(o):
    """The number of independent cycles; None if it is not a whole number."""
    if o.kind == "tree":
        return 0
    if o.kind != "regular":
        return o.cycles
    twice = o.interior * o.valence - o.boundary - 2 * (o.interior - 1)
    return None if twice < 0 or twice % 2 else twice // 2


def describe(o):
    """The options in words."""
    o = clean(o)
    if o.kind == "square":
        text = f"square lattice {o.rows} × {o.columns}, {o.boundary} boundary vertices"
    elif o.kind == "hexagons":
        text = f"hexagonal lattice, {o.rows} × {o.columns} hexagon{'s' if o.rows * o.columns > 1 else ''}"
    elif o.kind == "present":
        text = "new lengths"
    else:
        words = [f"{o.interior} interior and {o.boundary} boundary vert{'ices' if o.boundary != 1 else 'ex'}"]
        if o.kind not in ("tree", "regular"):
            words.append(f"{o.cycles} cycle{'s' if o.cycles != 1 else ''}")
        if o.hidden >= 0 and "hidden" in KINDS[o.kind].uses:
            words.append(f"{o.hidden} hidden")
        if o.kind == "regular":
            words.append(f"all interior valences {o.valence}")
        elif o.valence:
            words.append(f"valences up to {o.valence}")
        text = ("" if o.kind == "any" else f"{KINDS[o.kind].title}, ") + ", ".join(words)
    span = str(o.shortest) if o.shortest == o.longest else f"{o.shortest}–{o.longest}"
    return text + f"; lengths {span}" + ("" if o.step.strip() == "1" else f" in units of {o.step.strip()}")


def expected(o, given=None):
    """(total length in steps, number of the hidden vertices at least): what to expect."""
    o = clean(o)
    mean = (o.shortest + o.longest) / 2 if o.lengths != "short" else (
        (o.longest - o.shortest + 1) / sum(1 / k for k in range(o.shortest, o.longest + 1)) if o.longest - o.shortest < 10 ** 5 else o.longest / 10)
    if o.kind == "present":
        inner, outer, hidden = len(given or ()), 0, 0
    elif o.kind == "square":
        inner, outer = o.rows * (o.columns - 1) + o.columns * (o.rows - 1), o.boundary
        hidden = max(0, o.rows * o.columns - o.boundary)
    elif o.kind == "hexagons":
        pairs, at, _ = _hexagons(o, None) if o.rows * o.columns <= 400 else ([], [], None)
        inner, outer, hidden = len(pairs), sum(at), at.count(0)
    else:
        inner, outer = o.interior - 1 + (_cycles(o) or 0), o.boundary
        hidden = o.hidden if o.hidden >= 0 else max(0, o.interior - o.boundary) if _cycles(o) else 0
    return mean * inner + (1 if o.leaves else mean) * outer, hidden


# ---------------------------------------------------------------------- making a graph
def make(o, given=None):
    """A random graph: {"edges", "description", "seed"} and, for some kinds, "positions" or "hint" (a good start for the picture).

    ``given``: [(a, b)], the edges of the present graph for the kind "present".
    """
    o, reason = clean(o), problem(o, given)
    if reason:
        raise NoGraph(reason)
    seed = random.SystemRandom().randint(1, 999_999) if o.seed is None else o.seed
    source, out = random.Random(seed), {}
    if o.kind == "present":
        count = graphs.valences([(a, b, 1) for a, b in given])
        ends = [(a, b) for a, b in given]
        outer = [count[a] == 1 or count[b] == 1 for a, b in given]
    else:
        maker = {"square": _square, "hexagons": _hexagons, "planar": _grown, "bipartite": _grown, "cactus": _cactus}.get(o.kind, _general)
        pairs, at, place = maker(o, source)
        names = [f"v{k + 1}" for k in range(len(at))]
        places = at if place == "listed" else [v for v, k in enumerate(at) for _ in range(k)]
        if place == "listed":                                   # the plain generator gives the ends of the boundary edges themselves
            names, place = [f"v{k + 1}" for k in range(o.interior)], None
        elif o.kind not in ("square", "hexagons"):
            source.shuffle(places)
        ends = [(names[a], names[b]) for a, b in pairs] + [(f"g{k + 1}", names[v]) for k, v in enumerate(places)]
        outer = [False] * len(pairs) + [True] * len(places)
        if place:
            out["positions" if o.kind in ("square", "hexagons") else "hint"] = {names[v]: p for v, p in place.items()}
    numbers = _lengths(o, outer, source)
    step = graphs.parse_length(o.step)
    out["edges"] = [{"a": a, "b": b, "length": str(k) if step == 1 else number_text(step * k)} for (a, b), k in zip(ends, numbers)]
    out["description"] = f"Random graph: {describe(o)}. Seed {seed}."
    out["seed"] = seed
    return out


def _lengths(o, outer, source):
    """The lengths in steps. ``outer[k]``: is the edge k a boundary edge."""
    free = [k for k, out in enumerate(outer) if not (out and o.leaves)]
    values = range(o.shortest, o.longest + 1)
    if o.lengths == "different":
        if len(values) < len(free):
            raise NoGraph(f"The graph has {len(free)} edges, but there are only {len(values)} different lengths from {o.shortest} to {o.longest}.")
        drawn = source.sample(values, len(free))
    elif o.lengths == "short":
        drawn = source.choices(values, [1 / k for k in values], k=len(free))
    else:
        drawn = [source.randint(o.shortest, o.longest) for _ in free]
    numbers = [1] * len(outer)
    for k, n in zip(free, drawn):
        numbers[k] = n
    return numbers


def _places(o, source):
    """How many boundary edges every interior vertex gets."""
    n, b = o.interior, o.boundary
    chosen = list(range(n)) if o.hidden < 0 else source.sample(range(n), n - o.hidden)
    at, rest = [0] * n, b
    if o.hidden >= 0:                                           # all vertices except the hidden ones
        for v in chosen:
            at[v] += 1
        rest -= len(chosen)
    if o.place == "one" and chosen:
        at[source.choice(chosen)] += rest
    elif o.place == "anywhere" and chosen:
        for _ in range(rest):
            at[source.choice(chosen)] += 1
    elif chosen:
        while rest > 0:
            some = source.sample(chosen, min(rest, len(chosen)))
            for v in some:
                at[v] += 1
            rest -= len(some)
    return at


def _hidden(pairs, at):
    """The number of the hidden vertices."""
    edges = [(a, b, 1) for a, b in pairs] + [(f"g{v}.{k}", v, 1) for v, n in enumerate(at) for k in range(n)]
    return len(graphs.hidden_vertices(edges))


def _frame(o, source):
    """Trials: (boundary edges at the vertices, inner ends needed, inner ends allowed, all inner ends)."""
    n, total = o.interior, 2 * (o.interior - 1 + _cycles(o))
    for _ in range(TRIALS):
        at = _places(o, source)
        need = [max(1 if n > 1 else 0, 3 - k) for k in at]
        most = [o.valence - k if o.valence else total for k in at]
        if all(a <= b for a, b in zip(need, most)) and sum(need) <= total <= sum(most):
            yield at, most if o.kind == "regular" else need, most, total
    raise NoGraph(NOT_FOUND)


def _share(need, most, total, source):
    """The numbers of the inner ends: at least ``need``, at most ``most``, in all ``total``."""
    ends, room = need[:], [v for v in range(len(need)) if need[v] < most[v]]
    for _ in range(total - sum(need)):
        v = source.choice(room)
        ends[v] += 1
        if ends[v] == most[v]:
            room.remove(v)
    return ends


def _general(o, source):
    """Any graph, trees and regular graphs: valences first, then a random tree and random pairs of the other ends."""
    if o.kind != "regular" and o.hidden < 0 and not o.valence and o.place == "spread":
        pairs, places = _plain(o.interior, o.boundary, _cycles(o), source, o.loops, o.multiple)      # without conditions there is no need for trials
        return pairs, places, "listed"
    n = o.interior
    for at, need, most, total in _frame(o, source):
        stubs = [v for v, k in enumerate(_share(need, most, total, source)) for _ in range(k - (n > 1))]
        source.shuffle(stubs)
        code, stubs = stubs[:max(0, n - 2)], stubs[max(0, n - 2):]
        tree = _tree(code, n)
        more = _match(stubs, tree, o.loops, o.multiple, source)
        if more is not None and (o.hidden < 0 or _hidden(tree + more, at) == o.hidden):
            return tree + more, at, None


def _match(stubs, tree, loops, multiple, source):
    """Random pairs of the ends; forbidden pairs are exchanged with others. None: it did not succeed."""
    pairs = list(zip(stubs[::2], stubs[1::2]))
    if loops and multiple or not pairs:
        return pairs
    count = {}
    key = lambda p: (min(p), max(p))
    for p in tree + pairs:
        count[key(p)] = count.get(key(p), 0) + 1
    wrong = lambda p: p[0] == p[1] and not loops or p[0] != p[1] and not multiple and count[key(p)] > 1
    for _ in range(40 * len(pairs) + 40):
        bad = [k for k, p in enumerate(pairs) if wrong(p)]
        if not bad:
            return pairs
        k, m = source.choice(bad), source.randrange(len(pairs))
        if k == m:
            continue
        (a, b), (c, d) = pairs[k], pairs[m]
        for p, step in ((pairs[k], -1), (pairs[m], -1), ((a, d), 1), ((c, b), 1)):
            count[key(p)] = count.get(key(p), 0) + step
        pairs[k], pairs[m] = (a, d), (c, b)
    return None


def _grown(o, source):
    """Planar and bipartite graphs: a random tree, then edges one by one which keep the property."""
    n, cycles = o.interior, o.cycles
    for trial, (at, need, most, total) in enumerate(_frame(o, source)):
        careful = n > 25 or trial > 8                           # first the vertices which need more edges
        ends = _share(need, most, total, source)
        stubs = [v for v, k in enumerate(ends) for _ in range(k - (n > 1))]
        code = source.sample(stubs, max(0, n - 2))
        pairs = _tree(code, n)
        ends = [0] * n
        for a, b in pairs:
            ends[a] += 1
            ends[b] += 1
        spare = total - sum(need) - sum(max(0, d - k) for d, k in zip(ends, need))
        plane = _Plane(n, pairs, source) if o.kind == "planar" else None
        color = _two_colors(n, pairs) if o.kind == "bipartite" else None
        joined = {frozenset(p) for p in pairs}

        def price(a, b):
            """How many ends are more than needed after this edge; None: it is not allowed."""
            if a == b and not o.loops or a != b and not o.multiple and frozenset((a, b)) in joined:
                return None
            more = ((a, 2),) if a == b else ((a, 1), (b, 1))
            if any(ends[v] + k > most[v] for v, k in more):
                return None
            cost = sum(max(0, ends[v] + k - need[v]) - max(0, ends[v] - need[v]) for v, k in more)
            return cost if cost <= spare else None

        for _ in range(cycles):
            choices = plane.choices() if plane else ((a, b) for a in range(n) for b in range(a) if color[a] != color[b])
            place = _pick(choices, price, source, careful)
            if place is None:
                break
            a, b = (place[0][0], place[1][0]) if plane else place
            spare -= price(a, b)
            for v in (a, b):
                ends[v] += 1
            joined.add(frozenset((a, b)))
            pairs.append((a, b))
            if plane:
                plane.add(*place)
        else:
            if o.hidden < 0 or _hidden(pairs, at) == o.hidden:
                return pairs, at, plane.picture() if plane else None


def _pick(choices, price, source, careful):
    """A random element of ``choices`` with an allowed price; ``careful``: with the smallest one."""
    good, known = [], {}
    for c in choices:
        key = (c[0][0], c[1][0]) if isinstance(c[0], tuple) else c
        if key not in known:
            known[key] = price(*key)
        if known[key] is not None:
            good.append((known[key], c))
    if careful and good:
        least = min(cost for cost, _ in good)
        good = [e for e in good if e[0] == least]
    return source.choice(good)[1] if good else None


def _two_colors(n, pairs):
    near, color = [[] for _ in range(n)], {0: 0}
    for a, b in pairs:
        near[a].append(b)
        near[b].append(a)
    queue = [0]
    for v in queue:
        for w in near[v]:
            if w not in color:
                color[w] = 1 - color[v]
                queue.append(w)
    return color


class _Plane:
    """A connected graph drawn in the plane: the ends of the edges around every vertex in cyclic order. The ends 2e, 2e+1 belong to one edge."""

    def __init__(self, n, pairs, source):
        self.around, self.at = [[] for _ in range(n)], []
        for a, b in pairs:
            for v in (a, b):
                self.around[v].insert(source.randint(0, len(self.around[v])), len(self.at))
                self.at.append(v)

    def faces(self):
        """Every face as the list of its corners (vertex, place in the cyclic order)."""
        if not self.at:
            return [[(0, 0)]]
        index = {d: k for row in self.around for k, d in enumerate(row)}
        seen, out = set(), []
        for start in range(len(self.at)):
            if start in seen:
                continue
            face, d = [], start
            while d not in seen:
                seen.add(d)
                back = d ^ 1
                v, k = self.at[back], index[back]
                face.append((v, k + 1))
                d = self.around[v][(k + 1) % len(self.around[v])]
            out.append(face)
        return out

    def choices(self):
        """The pairs of corners of one face; a corner with itself gives a loop."""
        for face in self.faces():
            for i, c in enumerate(face):
                for d in face[:i + 1]:
                    yield d, c

    def add(self, c, d):
        """A new edge between two corners of one face."""
        e = len(self.at)
        self.at += [c[0], d[0]]
        for (v, k), end in sorted(((c, e), (d, e + 1)), key=lambda t: (t[0][0], -t[0][1], -t[1])):
            self.around[v].insert(k, end)

    def picture(self):
        """Every vertex in the middle of its neighbors (Tutte), the largest face outside: a start for the picture with few crossings."""
        n = len(self.around)
        rim = list(dict.fromkeys(v for v, _ in max(self.faces(), key=lambda f: len({v for v, _ in f}))))
        if n < 4 or len(rim) < 3:
            return None
        place = {v: (math.cos(2 * math.pi * k / len(rim)), math.sin(2 * math.pi * k / len(rim))) for k, v in enumerate(rim)}
        inner = [v for v in range(n) if v not in place]
        place.update((v, (0.01 * k, 0.013 * k)) for k, v in enumerate(inner))
        near = [[self.at[d ^ 1] for d in row if self.at[d ^ 1] != v] for v, row in enumerate(self.around)]
        for _ in range(200):
            for v in inner:
                place[v] = tuple(sum(place[w][k] for w in near[v]) / len(near[v]) for k in (0, 1))
        size = 0.75 * math.sqrt(n)
        return {v: (size * x, size * y) for v, (x, y) in place.items()}


def _cactus(o, source):
    """Cycles and single edges are hung on each other one by one."""
    n, cycles, total = o.interior, o.cycles, 2 * (o.interior - 1 + o.cycles)
    smallest = 1 if o.loops else 2 if o.multiple else 3
    later = o.hidden < 0 and o.place == "spread"                # then the boundary edges are attached at the end, where they are needed
    frames = ((None, [3] * n, [o.valence or total + o.boundary] * n, total) for _ in range(TRIALS)) if later else _frame(o, source)
    for trial, (at, need, most, total) in enumerate(frames):
        careful = trial > 10                                    # first the vertices which need more edges
        sizes = [smallest] * cycles + [0]                       # the last number: single edges
        for _ in range(n - 1 - cycles * (smallest - 1)):
            sizes[source.randrange(cycles + 1)] += 1
        if not o.multiple and 2 in sizes[:-1]:
            continue
        blocks = [("cycle", k) for k in sizes[:-1]] + [("edge", 2)] * sizes[-1]
        source.shuffle(blocks)
        order = source.sample(range(n), n)
        ends, used, pairs, spare = [0] * n, [order.pop()], [], total - sum(need) + (o.boundary if later else 0)
        for kind, size in blocks:
            step = 2 if kind == "cycle" else 1
            cost = lambda v: max(0, ends[v] + step - need[v]) - max(0, ends[v] - need[v])
            new = [order.pop() for _ in range(size - 1)]
            fresh = sum(map(cost, new))
            places = [v for v in used if cost(v) + fresh <= spare and ends[v] + step <= most[v]]
            if not places or any(step > most[v] for v in new):
                break
            if careful:
                least = min(map(cost, places))
                places = [v for v in places if cost(v) == least]
            v = source.choice(places)
            spare -= cost(v) + fresh
            ring = [v] + new
            pairs += list(zip(ring, new + [v])) if kind == "cycle" else [(v, new[0])]
            for w in ring:
                ends[w] += step
            used += new
        else:
            at = _attach(o, ends, source) if later else at
            if at is not None and (o.hidden < 0 or _hidden(pairs, at) == o.hidden):
                return pairs, at, None
    raise NoGraph(NOT_FOUND)


def _attach(o, ends, source):
    """The boundary edges where the valences are too small, the others at different vertices; None: it is not possible."""
    at = [max(0, 3 - k) for k in ends]
    rest = o.boundary - sum(at)
    while rest > 0:
        free = [v for v in range(len(ends)) if not o.valence or ends[v] + at[v] < o.valence]
        few = min((at[v] for v in free), default=None)
        if few is None:
            return None
        free = [v for v in free if at[v] == few]
        for v in source.sample(free, min(rest, len(free))):
            at[v] += 1
            rest -= 1
    return at if rest == 0 else None


def _square(o, source):
    r, c = o.rows, o.columns
    number = lambda i, j: i * c + j
    pairs = [(number(i, j), number(i, j + 1)) for i in range(r) for j in range(c - 1)] + [(number(i, j), number(i + 1, j)) for i in range(r - 1)
                                                                                        for j in range(c)]
    corners = [number(i, j) for i in (0, r - 1) for j in (0, c - 1)]
    rim = [number(i, j) for i in range(r) for j in range(c) if (i in (0, r - 1) or j in (0, c - 1)) and number(i, j) not in corners]
    inner = [v for v in range(r * c) if v not in corners and v not in rim]
    at, rest = [0] * (r * c), o.boundary - 4
    for v in corners:
        at[v] = 1
    if o.place == "one":
        at[source.randrange(r * c)] += rest
    elif o.place == "anywhere":
        for _ in range(rest):
            at[source.randrange(r * c)] += 1
    else:
        source.shuffle(rim)
        source.shuffle(inner)
        order = rim + inner + corners
        for k in range(rest):
            at[order[k % len(order)]] += 1
    return pairs, at, {number(i, j): (float(j), float(i)) for i in range(r) for j in range(c)}


def _hexagons(o, _source):
    places, number, pairs = [], {}, set()
    for i in range(o.rows):
        for j in range(o.columns):
            x, y, ring = math.sqrt(3) * (j + (i % 2) / 2), 1.5 * i, []
            for k in range(6):
                angle = math.radians(60 * k + 30)
                p = (x + math.cos(angle), y + math.sin(angle))
                key = (round(p[0] * 20), round(p[1] * 20))
                if key not in number:
                    number[key] = len(places)
                    places.append(p)
                ring.append(number[key])
            pairs |= {(min(a, b), max(a, b)) for a, b in zip(ring, ring[1:] + ring[:1])}
    ends = [0] * len(places)
    for p in pairs:
        for v in p:
            ends[v] += 1
    return sorted(pairs), [3 - k for k in ends], dict(enumerate(places))


# ---------------------------------------------------------------------- graphs with a desired property
def fulfills(run, wish, control):
    """Has the graph of this run the property? None: the search was stopped before this was known."""
    if wish == "any":
        return True
    if wish == "invisible":
        return not prepare(run, control).picture.visible_after_gluing
    if wish == "search":
        reconstruct(run, control, wanted=1)
        return run.stats.partial > 0 if run.solutions else None
    if wish in ("several", "unrelated"):                         # it may be known before the search is complete
        enough = (lambda: len(run.solutions) > 1) if wish == "several" else (lambda: len(run.families) > 1)
        reconstruct(run, Control(lambda: enough() or control.stop is not None and control.stop()), wanted=None)
        return True if enough() else False if run.complete else None
    reconstruct(run, control, wanted=None)
    return len(run.solutions) == 1 if run.complete else False if len(run.solutions) > 1 else None


def find(o, wish, control=None, given=None, tries=1000, seconds=2.0):
    """A random graph with the property: (graph, number of the trials). The search for the other graphs with its response gets ``seconds`` seconds."""
    control = control or Control()
    first = random.SystemRandom().randint(1, 900_000) if o.seed is None else o.seed
    for k in range(tries):
        control.check(f"Random graphs: {k} tried")
        data = make(replace(o, seed=first + k), given)
        if wish == "any":
            return data, 1
        end = time.time() + seconds
        try:
            good = fulfills(from_graph(load_edges(data)), wish, Control(lambda: time.time() > end or control.stop is not None and control.stop()))
        except Cancelled:
            good = None
        if good:
            return data, k + 1
    raise NoGraph(f"None of {tries} random graphs has this property ({WISHES[wish]}).")


# ---------------------------------------------------------------------- series
COLUMNS = (("number", "no."), ("seed", "seed"), ("interior", "interior"), ("boundary", "|Γ|"), ("cycles", "cycles"), ("hidden", "hidden"), ("length", "|Ω|/h"),
           ("size", "N"), ("visible", "visible"), ("graphs", "graphs"), ("families", "families"), ("complete", "search"), ("first", "first graph (s)"),
           ("whole", "all graphs (s)"), ("partial", "partial graphs"))


def one_of_series(o, number, seconds, everything=True, stop=None, given=None):
    """One graph of a series: a dictionary with the keys of COLUMNS, and "data", the graph. The times are those of the procedure alone."""
    data = make(o, given)
    run = from_graph(load_edges(data))
    started, first = time.time(), []
    end = started + seconds
    reconstruct(run, Control(lambda: time.time() > end or stop is not None and stop()), wanted=None if everything else 1,
                on_solution=lambda _s: first.append(time.time() - started))
    p = run.picture
    return {"number": number, "seed": data["seed"], "interior": len(graphs.valences(run.edges)) - len(run.boundary), "boundary": len(run.boundary),
            "cycles": len(run.edges) - len(graphs.valences(run.edges)) + 1, "hidden": len(graphs.hidden_vertices(run.edges)),
            "length": sum(e[2] for e in run.edges), "size": run.space.N if run.space else None,
            "visible": None if p is None else "yes" if p.visible else "after gluing" if p.visible_after_gluing else "no",
            "graphs": len(run.solutions), "families": len(run.families), "complete": "complete" if run.complete else "stopped",
            "first": first[0] if first else None, "whole": run.seconds, "partial": run.stats.partial, "data": data}


def statistics(rows):
    """[(what, value)]: the summary of a series, as in Table 3 of the article."""
    if not rows:
        return []
    found, done = [r for r in rows if r["graphs"]], [r for r in rows if r["complete"] == "complete"]
    times = sorted(r["first"] for r in found if r["first"] is not None)
    middle = (times[(len(times) - 1) // 2] + times[len(times) // 2]) / 2 if times else None
    return [("graphs", str(len(rows))), ("a graph was found for", str(len(found))),
            ("time until the first graph: median, maximum", f"{middle:.2f} s, {times[-1]:.2f} s" if times else "–"),
            ("search completed for", str(len(done))), ("of them with only one graph", str(sum(r["graphs"] == 1 for r in done))),
            ("of them with one graph after gluing", str(sum(r["families"] == 1 for r in done))),
            ("most graphs with the same response", str(max(r["graphs"] for r in rows))),
            ("not visible after gluing", str(sum(r["visible"] == "no" for r in rows)))]


def csv_text(rows):
    """The series as a table for a spreadsheet; the last column contains the edges."""
    quote = lambda x: "" if x is None else f"{x:.4f}" if isinstance(x, float) else f'"{x}"' if "," in str(x) or " " in str(x) else str(x)
    lines = [",".join([key for key, _ in COLUMNS] + ["edges"])]
    for r in rows:
        edges = "; ".join(f"{e['a']}-{e['b']}:{e['length']}" for e in r["data"]["edges"])
        lines.append(",".join([quote(r[key]) for key, _ in COLUMNS] + [f'"{edges}"']))
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------- the generator without trials, for graphs of any size
def impossible(interior, boundary, cycles, loops=True, multiple=True):
    """Why there is no graph with these numbers and all interior valences >= 3, or "" if there is one (exact conditions)."""
    if interior < 1 or boundary < 1 or cycles < 0:
        return "At least one interior vertex and one boundary vertex are needed."
    if boundary + 2 * cycles < interior + 2:
        return (f"There is no such graph with all valences at least three: {interior} interior vertices need "
                f"(boundary vertices) + 2·(cycles) ≥ {interior + 2}, and here it is {boundary + 2 * cycles}.")
    if not loops:
        if interior == 1 and cycles:
            return "There is no such graph: with one interior vertex every cycle is a loop."
        most = (interior - 1) * (interior - 2) // 2
        if not multiple and cycles > most:
            return (f"There is no such graph: without loops and multiple edges {interior} interior vertices have at most "
                    f"{most} independent cycle{'s' if most != 1 else ''}.")
    return ""


def random_graph(interior, boundary, cycles, longest, seed=None, loops=True, multiple=True):
    """Random connected graph with the given numbers of interior vertices, boundary edges and independent cycles.

    All the interior vertices have valence three or more; the lengths are random integers from 1 to ``longest``. The boundary
    edges are attached to different vertices as far as possible. ``loops``: are edges from a vertex to itself allowed;
    ``multiple``: are several edges between the same two different vertices allowed. There are no limits on the numbers; if
    such graphs exist (see ``impossible``), one is built directly, without trials: a random tree with prescribed valences (Pruefer code)
    and random pairs of the remaining ends or, if something is not allowed, random edges between suitable vertices.
    """
    reason = impossible(interior, boundary, cycles, loops, multiple)
    if longest < 1:
        reason = "The longest edge must have at least one step."
    if reason:
        raise ValueError(reason)
    source = random.Random(seed)
    pairs, places = _plain(interior, boundary, cycles, source, loops, multiple)
    names = [f"v{k + 1}" for k in range(interior)]
    edges = [(names[a], names[b]) for a, b in pairs] + [(f"g{k + 1}", names[v]) for k, v in enumerate(places)]
    return {"edges": [{"a": a, "b": b, "length": str(source.randint(1, longest))} for a, b in edges], "description": "Random graph."}


def _plain(interior, boundary, cycles, source, loops, multiple):
    """The edges between the interior vertices and the ends of the boundary edges, without any other conditions."""
    if loops and multiple:
        pairs, ends = _inner_any(interior, boundary, cycles, source)
    else:
        pairs, ends = _inner_restricted(interior, boundary, cycles, source, loops, multiple)
    vertices = range(interior)
    at = [max(0, 3 - n) for n in ends]                          # at[v]: number of the boundary edges at v
    rest = boundary - sum(at)
    empty = [v for v in vertices if at[v] == 0]
    for v in source.sample(empty, min(rest, len(empty))):
        at[v] += 1
        rest -= 1
    for _ in range(rest):
        at[source.randrange(interior)] += 1
    if loops and multiple:
        pairs = pairs()
    places = [v for v in vertices for _ in range(at[v])]
    source.shuffle(places)
    return pairs, places


def _inner_any(interior, boundary, cycles, source):
    """The edges between the interior vertices (a function which makes them) and the numbers of their ends; everything is allowed."""
    vertices = range(interior)
    # ends[v]: number of the ends of inner edges at v
    ends = [1] * interior if interior > 1 else [0]
    free = 2 * (interior - 1 + cycles) - sum(ends)
    if interior > 1 and free >= interior and boundary <= interior:
        ends = [2] * interior                                   # one boundary edge at a vertex is enough then
        free -= interior
        for v in source.sample(vertices, interior - boundary):
            ends[v] += 1
            free -= 1
    for _ in range(free):
        ends[source.randrange(interior)] += 1
    lacking = sum(max(0, 3 - n) for n in ends)
    if lacking > boundary:                                      # move ends to the vertices with too few of them
        rich = [v for v in vertices for _ in range(ends[v] - 3)]
        source.shuffle(rich)
        poor = [v for v in vertices for _ in range(3 - ends[v])]
        source.shuffle(poor)
        for v, w in zip(rich[:lacking - boundary], poor):
            ends[v] -= 1
            ends[w] += 1

    def pairs():
        stubs = [v for v in vertices for _ in range(ends[v] - (interior > 1))]
        source.shuffle(stubs)
        code, stubs = stubs[:max(0, interior - 2)], stubs[max(0, interior - 2):]
        return _tree(code, interior) + list(zip(stubs[::2], stubs[1::2]))

    return pairs, ends


class _Pool:
    """A set with a quick random choice."""

    def __init__(self, items):
        self.items = list(items)
        self.place = {x: k for k, x in enumerate(self.items)}

    def __len__(self):
        return len(self.items)

    def discard(self, x):
        k = self.place.pop(x, None)
        if k is not None:
            last = self.items.pop()
            if last != x:
                self.items[k] = last
                self.place[last] = k


def _inner_restricted(interior, boundary, cycles, source, loops, multiple):
    """The edges between the interior vertices and the numbers of their ends, without loops or without multiple edges.

    Let d_v be the number of the ends at v, lack = sum (3 - d_v)^+ and excess = sum (d_v - 3)^+. The boundary edges can fill
    up the valences if lack <= boundary, and this means excess <= boundary + 2*cycles - interior - 2 =: allowed. The graph begins with
    a random tree, then the edges are added one by one. With k edges still to be added, an edge which gives the excess q
    is possible if q <= max(allowed - excess, 2k - lack). If q = 0 is needed and all the vertices with d_v < 3 are joined to
    each other already, one older edge is replaced.
    """
    n, allowed = interior, boundary + 2 * cycles - interior - 2
    code = [source.randrange(n) for _ in range(max(0, n - 2))]
    count = [0] * n                                             # v occurs (valence - 1) times in the code of the tree
    over = []
    for k, v in enumerate(code):
        count[v] += 1
        if count[v] > 2:
            over.append(k)
    if len(over) > allowed:                                     # too many edges at some vertices of the tree
        room = [v for v in range(n) for _ in range(2 - count[v])]
        source.shuffle(over)
        for k, v in zip(over[allowed:], source.sample(room, len(over) - allowed)):
            count[code[k]] -= 1
            count[v] += 1
            code[k] = v
    pairs = _tree(code, n)
    near = [set() for _ in range(n)]
    ends = [0] * n
    for a, b in pairs:
        near[a].add(b)
        near[b].add(a)
        ends[a] += 1
        ends[b] += 1
    poor, single = _Pool(v for v in range(n) if ends[v] < 3), _Pool(v for v in range(n) if ends[v] == 1)
    lack, excess = sum(max(0, 3 - d) for d in ends), sum(max(0, d - 3) for d in ends)
    everything, shuffled = range(n), None

    def price(a, b):
        """The excess given by an edge."""
        return (ends[a] >= 3) + (ends[b] >= 3) if a != b else max(0, ends[a] + 2 - 3) - max(0, ends[a] - 3)

    def possible(a, b, most):
        return (loops if a == b else multiple or b not in near[a]) and price(a, b) <= most

    def add(a, b):
        nonlocal lack, excess
        pairs.append((a, b))
        near[a].add(b)
        near[b].add(a)
        for v in (a, b):
            lack -= ends[v] < 3
            excess += ends[v] >= 3
            ends[v] += 1
            if ends[v] >= 3:
                poor.discard(v)
            single.discard(v)

    def remove(k):
        """Takes out the edge number k; its ends get other edges at once."""
        nonlocal lack, excess
        a, b = pairs[k]
        pairs[k] = pairs[-1]
        pairs.pop()
        near[a].discard(b)
        near[b].discard(a)
        for v in (a, b):
            ends[v] -= 1
            lack += ends[v] < 3
            excess -= ends[v] >= 3
        return a, b

    def find(most):
        """A random edge of the price at most ``most``, or None."""
        nonlocal shuffled
        first = everything if most >= 2 else poor.items
        second = everything if most >= 1 else poor.items
        if single.items and boundary <= interior:               # then one boundary edge at a vertex should be enough
            first = single.items
            if len(single) > left:
                second = single.items
        for _ in range(40):
            a, b = source.choice(first), source.choice(second)
            if possible(a, b, most):
                return a, b
        if most >= 2:
            if loops:
                a = source.randrange(n)
                return a, a
            if shuffled is None:                                # a dense graph: all the edges which are still possible
                shuffled = [(a, b) for a in everything for b in range(a) if b not in near[a]]
                source.shuffle(shuffled)
            while shuffled:
                a, b = shuffled.pop()
                if b not in near[a]:
                    return a, b
        for a in source.sample(poor.items, len(poor)):          # a vertex with d < 3 has at most two neighbors
            for b in source.sample(poor.items, len(poor)) if most == 0 else source.sample(everything, n):
                if possible(a, b, most):
                    return a, b
        return None

    for left in range(cycles, 0, -1):
        edge = find(max(allowed - excess, 2 * left - lack))
        if edge is not None:
            add(*edge)
        elif loops:                                             # a triangle: one of its edges is replaced by two loops
            a, b = remove(source.randrange(len(pairs)))
            add(a, a)
            add(b, b)
        else:                                                   # an edge a-b is replaced by a-v-b, where v has one edge only
            v = source.choice(single.items)
            a, b = remove(source.choice([k for k, (a, b) in enumerate(pairs) if v not in (a, b) and a not in near[v] and b not in near[v]]))
            add(a, v)
            add(v, b)
    return pairs, ends


def _tree(code, n):
    """The tree on 0, ..., n-1 with the given Pruefer code: every v occurs in the code (valence - 1) times."""
    if n < 2:
        return []
    count = [1] * n
    for v in code:
        count[v] += 1
    leaves = [v for v in range(n) if count[v] == 1]
    heapq.heapify(leaves)
    edges = []
    for v in code:
        edges.append((heapq.heappop(leaves), v))
        count[v] -= 1
        if count[v] == 1:
            heapq.heappush(leaves, v)
    edges.append((heapq.heappop(leaves), heapq.heappop(leaves)))
    return edges


# ---------------------------------------------------------------------- command line
def main(arguments=None):
    import argparse
    import json
    from . import notation
    notation.console()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], epilog="Kinds: " + "; ".join(f"{k}: {e.title}" for k, e in KINDS.items() if k != "present"))
    parser.add_argument("--kind", choices=[k for k in KINDS if k != "present"], default="any")
    for name, text in (("interior", "interior vertices"), ("boundary", "boundary vertices"), ("cycles", "independent cycles"),
                       ("hidden", "exact number of the hidden vertices"), ("valence", "largest valence; for regular graphs the valence"),
                       ("rows", "rows of a lattice"), ("columns", "columns of a lattice"), ("shortest", "shortest length in steps"),
                       ("longest", "longest length in steps"), ("seed", "the same seed gives the same graph")):
        parser.add_argument(f"--{name}", type=int, default=getattr(Options, name), help=text)
    parser.add_argument("--no-loops", dest="loops", action="store_false")
    parser.add_argument("--no-multiple", dest="multiple", action="store_false", help="no two edges between the same vertices")
    parser.add_argument("--place", choices=list(PLACES), default="spread", help="the ends of the boundary edges")
    parser.add_argument("--lengths", choices=list(LENGTHS), default="uniform")
    parser.add_argument("--leaves", action="store_true", help="all boundary edges have the length of one step")
    parser.add_argument("--step", default="1", help="the step h, e.g. 0.5 or sqrt(2)")
    parser.add_argument("--wish", choices=list(WISHES), default="any", help="look for a graph with this property")
    parser.add_argument("--series", type=int, metavar="N", help="reconstruct N random graphs and print statistics")
    parser.add_argument("--seconds", type=float, default=10.0, help="series: time for one graph")
    parser.add_argument("--first", action="store_true", help="series: stop at the first graph with the given response")
    parser.add_argument("--csv", metavar="FILE", help="series: write the table to this file")
    given = vars(parser.parse_args(arguments))
    wish, number, seconds, first, file = (given.pop(k) for k in ("wish", "series", "seconds", "first", "csv"))
    o = Options(**given)
    try:
        if number is None:
            data, _ = find(o, wish)
            print(json.dumps({"edges": data["edges"], "description": data["description"]}, indent=1, ensure_ascii=False))
            return
        seed, rows = random.SystemRandom().randint(1, 900_000) if o.seed is None else o.seed, []
        for k in range(number):
            rows.append(one_of_series(replace(o, seed=seed + k), k + 1, seconds, not first))
            r = rows[-1]
            print(f"{r['number']:4d}  seed {r['seed']}  |Ω| = {r['length']}h  hidden {r['hidden']}  graphs {r['graphs']} ({r['complete']})  {r['whole']:.2f} s", flush=True)
    except NoGraph as error:
        parser.error(str(error))
    print("\n" + describe(o))
    for what, value in statistics(rows):
        print(f"  {what}: {value}")
    if file:
        with open(file, "w", encoding="utf-8") as handle:
            handle.write(csv_text(rows))


if __name__ == "__main__":
    main()
