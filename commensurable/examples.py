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


def random_graph(interior, boundary, cycles, longest, seed=None):
    """Random connected graph with the given numbers of interior vertices, boundary edges and independent cycles.

    All the interior vertices have valence three or more; the lengths are random integers from 1 to ``longest``. The boundary
    edges are attached to different vertices as far as possible. There are no limits on the numbers; such graphs exist
    if and only if boundary + 2*cycles >= interior + 2. The graph is built directly, without trials: a random tree with prescribed
    valences (Pruefer code) and random pairs of the remaining ends.
    """
    if interior < 1 or boundary < 1 or cycles < 0 or longest < 1:
        raise ValueError("At least one interior vertex, one boundary vertex and the length 1 are needed.")
    if boundary + 2 * cycles < interior + 2:
        raise ValueError(f"There is no such graph with all valences at least three: {interior} interior vertices need "
                         f"(boundary vertices) + 2·(cycles) ≥ {interior + 2}, and here it is {boundary + 2 * cycles}.")
    source = random.Random(seed)
    vertices = range(interior)
    # ends[v]: number of the ends of inner edges at v; at[v]: number of the boundary edges at v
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
    at = [max(0, 3 - n) for n in ends]
    rest = boundary - sum(at)
    empty = [v for v in vertices if at[v] == 0]
    for v in source.sample(empty, min(rest, len(empty))):
        at[v] += 1
        rest -= 1
    for _ in range(rest):
        at[source.randrange(interior)] += 1
    stubs = [v for v in vertices for _ in range(ends[v] - (interior > 1))]
    source.shuffle(stubs)
    code, stubs = stubs[:max(0, interior - 2)], stubs[max(0, interior - 2):]
    pairs = _tree(code, interior) + list(zip(stubs[::2], stubs[1::2]))
    names = [f"v{k + 1}" for k in vertices]
    edges = [(names[a], names[b]) for a, b in pairs]
    places = [v for v in vertices for _ in range(at[v])]
    source.shuffle(places)
    edges += [(f"g{k + 1}", names[v]) for k, v in enumerate(places)]
    return _graph([(a, b, str(source.randint(1, longest))) for a, b in edges], "Random graph.")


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
