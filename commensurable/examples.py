"""Ready-made graphs of the program and a generator of random ones."""
import heapq
import random


def _graph(edges, note):
    return {"edges": [{"a": a, "b": b, "length": length} for a, b, length in edges], "description": note}


EXAMPLES = {
    "triangle, no hidden vertices (Section 5.4)": _graph(
        [("g1", "x1", "1"), ("g2", "x2", "1"), ("g3", "x3", "1"), ("x1", "x2", "2"), ("x2", "x3", "2"), ("x1", "x3", "3")],
        "Step 3 finds all the edges at once."),
    "main example of the article (Figure 1)": _graph(
        [("g1", "x1", "1"), ("g2", "x2", "1"), ("g3", "x3", "1"), ("x1", "x2", "2"), ("x2", "x3", "3"), ("x1", "x3", "5"),
         ("b", "x1", "1"), ("b", "x2", "2"), ("b", "x3", "2")],
        "The vertex b has no boundary edge. It is found by the search in layers (Step 4)."),
    "three graphs with one response (Section 5.6)": _graph(
        [("g1", "x", "1"), ("x", "y", "1"), ("x", "y", "2"), ("y", "y", "1"), ("y", "y", "3")],
        "Three graphs have this response, two of them not related by gluing (Proposition 9). Use 'Find all graphs'."),
    "loop and its folding (Proposition 8)": _graph(
        [("g1", "z", "1"), ("z", "z", "4")],
        "The points of the loop at equal distances from z carry equal waves and can be glued (see the Result tab)."),
    "tree": _graph(
        [("g1", "a", "2"), ("g2", "a", "3"), ("a", "b", "2"), ("b", "g3", "1"), ("b", "c", "3"), ("c", "g4", "2"), ("c", "g5", "1")],
        "Only Step 2 is used. A tree is always determined by its response (Corollary 2)."),
    "decimal lengths, two cycles": _graph(
        [("g1", "a", "0.4"), ("g2", "b", "0.6"), ("g3", "c", "0.4"), ("g4", "d", "0.2"), ("a", "b", "1"), ("b", "c", "0.8"),
         ("c", "d", "1.2"), ("d", "a", "0.6"), ("a", "c", "1.4")],
        "Step h = 0.2. Every vertex has a boundary edge."),
    "two hidden vertices joined to each other": _graph(
        [("g1", "a", "3"), ("g2", "b", "1"), ("a", "u", "2"), ("b", "u", "1"), ("b", "w", "3"), ("a", "w", "1"), ("u", "w", "2")],
        "The hidden vertices u, w are joined to each other."),
    "one boundary vertex": _graph(
        [("g1", "a", "1"), ("a", "b", "1"), ("a", "b", "2"), ("a", "c", "2"), ("b", "c", "1"), ("b", "c", "3")],
        "All the data come from one vertex."),
    "not visible from the boundary": _graph(
        [("g1", "a", "1"), ("a", "b", "1"), ("b", "c", "3"), ("c", "b", "3"), ("c", "c", "3"), ("a", "c", "2")],
        "Some functions on the cycles vanish at all the points reached by the waves. The search does not need visibility."),
    "cube with five hidden vertices": _graph(
        [("g1", "a", "1"), ("g2", "c", "2"), ("g3", "h", "1"), ("a", "b", "2"), ("b", "c", "1"), ("c", "d", "3"), ("d", "a", "2"),
         ("e", "f", "1"), ("f", "k", "2"), ("k", "h", "2"), ("h", "e", "3"), ("a", "e", "1"), ("b", "f", "3"), ("c", "k", "2"),
         ("d", "h", "1")],
        "Eight vertices, only three of them with a boundary edge."),
}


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
    names = [f"v{k + 1}" for k in vertices]
    edges = [(names[a], names[b]) for a, b in pairs]
    places = [v for v in vertices for _ in range(at[v])]
    source.shuffle(places)
    edges += [(f"g{k + 1}", names[v]) for k, v in enumerate(places)]
    return _graph([(a, b, str(source.randint(1, longest))) for a, b in edges], "Random graph.")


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
        for a in source.sample(poor.items, len(poor)):          # a vertex with d < 3 has at most two neighbours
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
