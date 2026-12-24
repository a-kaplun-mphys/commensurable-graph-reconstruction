"""The library of examples: every graph shows something, and the text says what to look at.

``LIBRARY`` is the list of the examples in groups, ``EXAMPLES`` the same graphs by their short names, in the format of the graph files. The number
``graphs`` of the graphs with the given response was found by the complete search; ``python -m commensurable.tests`` computes it again.
"""
import itertools
import math
from dataclasses import dataclass, field

from .random_graphs import Options, impossible, make, random_graph  # noqa: F401  (random_graph and impossible: for the scripts of the article)


@dataclass(frozen=True)
class Example:
    key: str                       # the short name, for the command line
    title: str
    group: str
    edges: tuple                   # (a, b, length as a text)
    text: str
    graphs: int                    # number of the graphs with this response
    families: int = 1              # number of the graphs after gluing
    place: str = ""                # where it is in the article
    places: dict = field(default_factory=dict, hash=False)      # positions in the picture, y downwards
    finer: int = 1                 # the lengths are taken as multiples of h/finer
    secret: bool = False           # only the response is shown
    slow: bool = False             # the complete search takes more than a second

    def data(self):
        """The graph in the format of the graph files."""
        out = {"edges": [{"a": a, "b": b, "length": n} for a, b, n in self.edges], "description": self.text}
        if self.places:
            out["positions"] = self.places
        if self.finer > 1:
            out["finer"] = self.finer
        return out

    @property
    def result(self):
        """The number of the graphs in words."""
        if self.graphs == 1:
            return "One graph has this response."
        glued = " All of them are related by gluing." if self.families == 1 else f" After gluing they are {self.families} different graphs."
        return f"{self.graphs} graphs have this response." + glued


def edges_of(text, unit="1"):
    """'g1-x x-y:2': edges with their lengths; without a number the length is ``unit``."""
    out = []
    for part in text.split():
        ends, _, n = part.partition(":")
        a, b = ends.split("-")
        out.append((a, b, n or unit))
    return tuple(out)


def places_of(text):
    """'x1 0 -1, x2 1 0': positions of the vertices."""
    return {name: (float(x), float(y)) for name, x, y in (part.split() for part in text.split(","))}


def ring(names, radius=1.0, start=-90.0, center=(0.0, 0.0)):
    """Places on a circle, clockwise; the first one at the angle ``start``."""
    names = names.split() if isinstance(names, str) else list(names)
    turn = 2 * math.pi / len(names)
    first = math.radians(start)
    return {v: (center[0] + radius * math.cos(first + k * turn), center[1] + radius * math.sin(first + k * turn)) for k, v in enumerate(names)}


def outside(edges, places, length=0.6, center=(0.0, 0.0)):
    """Adds the boundary vertices: every one behind its neighbor, seen from the center."""
    places = dict(places)
    for a, b, _ in edges:
        for g, v in ((a, b), (b, a)):
            if g not in places and v in places:
                x, y = places[v][0] - center[0], places[v][1] - center[1]
                far = math.hypot(x, y) or 1.0
                places[g] = (places[v][0] + length * x / far, places[v][1] + length * y / far)
    return places


def cycle(names):
    names = names.split()
    return " ".join(f"{a}-{b}" for a, b in zip(names, names[1:] + names[:1]))


def _lattice(rows, columns, ends):
    """A square lattice with unit lengths; ``ends``: the vertices with a boundary edge."""
    text = [f"v{i}{j}-v{i}{j + 1}" for i in range(1, rows + 1) for j in range(1, columns)]
    text += [f"v{i}{j}-v{i + 1}{j}" for i in range(1, rows) for j in range(1, columns + 1)]
    edges = edges_of(" ".join([f"g{k}-{v}" for k, v in enumerate(ends, 1)] + text))
    middle = ((columns + 1) / 2, (rows + 1) / 2)
    places = {f"v{i}{j}": (float(j), float(i)) for i in range(1, rows + 1) for j in range(1, columns + 1)}
    out = dict(places)
    for k, v in enumerate(ends, 1):                              # straight outwards, at the corners along the diagonal
        x, y = places[v]
        dx = -1 if x == 1 else 1 if x == columns else 0
        dy = -1 if y == 1 else 1 if y == rows else 0
        far = math.hypot(dx, dy) or 1.0
        out[f"g{k}"] = (x + 0.6 * dx / far, y + 0.6 * dy / far)
    return edges, out, middle


def _carbon(cells):
    """The carbon atoms of a molecule of hexagons; a boundary edge (a hydrogen atom) at every one with only two neighbors."""
    places, pairs = {}, []
    for column, row in cells:
        x, y, around = math.sqrt(3) * (column + row / 2), 1.5 * row, []
        for k in range(6):
            angle = math.radians(60 * k + 30)
            p = (x + math.cos(angle), y + math.sin(angle))
            v = next((v for v, q in places.items() if math.dist(p, q) < 0.1), None)
            if v is None:
                v = f"c{len(places) + 1}"
                places[v] = p
            around.append(v)
        pairs += [p for p in zip(around, around[1:] + around[:1]) if p not in pairs and p[::-1] not in pairs]
    near = {v: [b if a == v else a for a, b in pairs if v in (a, b)] for v in places}
    ends = [v for v in places if len(near[v]) == 2]
    out = dict(places)
    for k, v in enumerate(ends, 1):                              # opposite to the two neighbors
        (x, y), (p, q) = places[v], (places[w] for w in near[v])
        dx, dy = 2 * x - p[0] - q[0], 2 * y - p[1] - q[1]
        far = math.hypot(dx, dy)
        out[f"g{k}"] = (x + 0.62 * dx / far, y + 0.62 * dy / far)
    return edges_of(" ".join([f"g{k}-{v}" for k, v in enumerate(ends, 1)] + [f"{a}-{b}" for a, b in pairs])), out


def _sierpinski():
    """The graph of the second step of the Sierpinski gasket, with a boundary edge at every corner."""
    triangles = [((0, 0), (4, 0), (0, 4))]
    for _ in range(2):
        middle = lambda p, q: ((p[0] + q[0]) // 2, (p[1] + q[1]) // 2)
        triangles = [t for a, b, c in triangles for t in ((a, middle(a, b), middle(a, c)), (middle(a, b), b, middle(b, c)), (middle(a, c), middle(b, c), c))]
    points = sorted({p for t in triangles for p in t}, key=lambda p: (-p[1], p[0]))
    name = {p: f"v{k}" for k, p in enumerate(points, 1)}
    inner = [f"{name[p]}-{name[q]}" for t in triangles for p, q in itertools.combinations(t, 2)]
    corners = ((0, 4), (0, 0), (4, 0))
    edges = edges_of(" ".join([f"g{k}-{name[p]}" for k, p in enumerate(corners, 1)] + inner))
    places = {name[p]: (p[0] + p[1] / 2, -p[1] * math.sqrt(3) / 2) for p in points}
    return edges, outside(edges, places, 0.7, (2.0, -2 / math.sqrt(3)))


def _library():
    out = []

    def add(group, key, title, edges, graphs, text, families=1, **more):
        out.append(Example(key, title, group, edges_of(edges) if isinstance(edges, str) else edges, " ".join(text.split()), graphs, families, **more))

    # ------------------------------------------------------------------ the article
    group = "From the article"
    add(group, "main", "Main example", "g1-x1 g2-x2 g3-x3 x1-x2:2 x2-x3:3 x1-x3:5 b-x1 b-x2:2 b-x3:2", 1, """
        The vertex b is hidden: neither a boundary edge nor a tree is attached to it. Step 1 finds x1, x2, x3; Step 2 has nothing to do; Step 3 shows that
        there must be a hidden vertex; Step 4 finds it in two layers. Of the ten choices of the first layer only one leads to a graph.""",
        place="Figure 1, Sections 5.1–5.5", places=places_of("g1 0 -1.75, g2 -2.5 1.4, g3 2.5 1.4, x1 0 -1.05, x2 -1.75 1.05, x3 1.75 1.05, b 0 0.1"))
    add(group, "triangle", "Triangle without hidden vertices", "g1-x1 g2-x2 g3-x3 x1-x2:2 x2-x3:2 x1-x3:3", 1, """
        There is a boundary edge at every vertex, so nothing is hidden. Step 3 reads the three sides off the numbers F: the first nonzero number of every pair
        gives the length of the edge between them.""", place="Section 5.4", places=places_of("g1 0 -1.6, g2 -1.5 1, g3 1.5 1, x1 0 -0.95, x2 -0.95 0.65, x3 0.95 0.65"))
    add(group, "three", "Three graphs with the same response", "g1-x x-y x-y:2 y-y y-y:3", 3, """
        A small example whose whole search can be done by hand; Details → Step 4 shows it as a tree, as in Figure 8. Two of the three graphs are related by
        gluing, the third one is not (Proposition 9).""", 2, place="Section 5.6, Figures 7 and 8", places=places_of("g1 -1.6 0, x -0.8 0, y 0.7 0"))
    add(group, "partner", "The same eikonal algebra as a star", " ".join(f"g{k}-a{k} a{k}-b{k}:2 a{k}-b{k}:2 b{k}-x" for k in (1, 2, 3)), 8, """
        Theorem 2 for a star with three edges of length 4 and p = 2: the middle half of every edge is replaced by two parallel edges. The eikonal algebra is
        that of the star, but the response is different, so the algebra alone does not determine the graph. The menu Edit → Constructions does the same with
        any graph.""", place="Theorem 2, Figure 4", places=outside(edges_of("g1-a1 g2-a2 g3-a3"), {
            "x": (0.0, 0.0), **ring("b1 b2 b3", 0.7), **ring("a1 a2 a3", 1.9)}, 0.7))
    add(group, "invisible", "A graph which is not visible", "g1-a a-b b-c:3 c-b:3 c-c:3 a-c:2", 8, """
        The lengths of the edges on two cycles are divisible by 3. The function sin(2πs/3), where s is the length along such
        a cycle, vanishes at the branching vertices, so it is never produced from the boundary, and the dimension N is smaller than the number of
        the vertices. The procedure does not need visibility.""",
        place="Section 7.1", places=places_of("g1 -1.9 0, a -1.1 0, b 0 0.75, c 0.7 -0.6"))
    add(group, "gluing", "Gluing two parallel edges", "g1-u u-w:2 u-w:2 w-g2", 2, """
        The midpoints of the two parallel edges carry equal waves, so they can be glued without changing the response (Proposition 8). The page Result marks
        such points with rings.""", place="Figure 9, left", places=places_of("g1 -1.7 0, u -0.9 0, w 0.9 0, g2 1.7 0"))
    add(group, "folding", "Folding a loop, with a finer step", "g1-z:2 z-z:4", 2, """
        Two points of the loop at the same distance from z carry equal waves, so the loop can be folded. All lengths are even, and with the largest step h = 2
        there is only one graph. This example takes the lengths as multiples of h/2 (the option “step h/n”); then the folded loop is found, too. With h/4
        there are 8 graphs. How the list depends on the step is an open question (Section 9.2).""", place="Figure 9, right", finer=2,
        places=places_of("g1 -1.5 0, z -0.3 0"))
    add(group, "switching", "Switching inside another graph", "g1-x g2-x:2 x-y x-y:2 y-y y-y:3", 3, """
        The part of the graph (1) of Figure 7 to the right of x, attached to a vertex with two boundary edges. It can be replaced by the part of the graph (3),
        and nothing changes for an observer at the boundary.""", 2, place="Proposition 9", places=places_of("g1 -1.6 -0.6, g2 -1.6 0.6, x -0.8 0, y 0.7 0"))
    add(group, "equal", "Equal waves without a symmetry", "g1-x x-y x-y:2 y-y y-y:3 x-u x-u u-u u-w u-w:2 w-w", 92, """
        The parts of the graphs (1) and (3) of Figure 7 hang on the same vertex x. The inner points of the loop of length 3 carry the same waves as the vertex w,
        although no symmetry exchanges them (see the rings on the page Result).""", 4, place="Section 7.3",
        places=places_of("g1 -1.2 0, x -0.5 0, y 0.5 -0.9, u 0.5 0.7, w 1.7 1.0"))
    add(group, "wheel", "Wheel: gluing in a simple graph", "g1-c c-r1 c-r2 c-r3 c-r4 r1-r2:2 r2-r3 r3-r4:2 r4-r1", 21, """
        The graph has no loops and no parallel edges. The rotation by 180° preserves it, so the midpoints of the two long edges of the rim carry equal waves.
        After gluing them the graph is still simple. The complete search gives 21 graphs, but only these two are simple.""", 2, place="Section 7.3",
        places=places_of("c 0 0, r1 -1.3 -0.9, r2 1.3 -0.9, r3 1.3 0.9, r4 -1.3 0.9, g1 0.02 -0.5"))
    corner = lambda radius, angle: (radius * math.cos(math.radians(angle)), -radius * math.sin(math.radians(angle)))
    dark = {f"x{n}": corner(1.22, a) for n, a in ((14, 90), (12, 150), (24, 210), (23, 270), (34, 330), (13, 30))}
    light = {"y1": corner(2.44, 90), "y2": corner(2.44, 210), "y3": corner(2.44, 330), "y4": (0.0, 0.0)}
    far = {f"g{n}": (dark[f"x{n}"][0] + corner(0.7, a)[0], dark[f"x{n}"][1] + corner(0.7, a)[1])
           for n, a in ((12, 150), (13, 30), (23, 270), (14, 325), (24, 85), (34, 205))}
    add(group, "pair", "Two simple graphs with the same response", """
        g12-x12 g13-x13 g14-x14 g23-x23:2 g24-x24:2 g34-x34:2 y1-x12 y1-x13 y1-x14 y2-x12 y2-x23 y2-x24 y3-x13 y3-x23 y3-x34 y4-x14 y4-x24 y4-x34""", 2, """
        Exactly two graphs have this response. Both are visible and simple (without loops and parallel edges), so they are not related by gluing. The switching
        of Godsil and McKay leads from one to the other.""", 2, place="Proposition 10, Figure 10", places={**dark, **light, **far})
    lines = ("123", "145", "167", "246", "257", "347", "356")
    around = ring("x1 y1 x2 y4 x4 y2 x5 y7 x6 y3 x7 y6 x3".split() + ["y5"], 1.7)
    fano = edges_of(" ".join([f"g{k}-x{k}" for k in range(1, 8)] + [f"y{k}-x{p}" for k, line in enumerate(lines, 1) for p in line]))
    add(group, "fano", "Fano plane: 30 simple graphs", fano, 30, """
        The seven vertices y are the lines of a Fano plane: every two of the seven points x lie on exactly one common line. The response is the same for all
        planes with these points, and there are 30 of them. The complete search finds exactly these 30 graphs, all of them simple.""", 30,
        place="Proposition 11", places=outside(fano, around, 0.55))
    add(group, "nineteen", "Nineteen graphs with one response", "g1-x x-y x-y y-y:3 y-y:3", 19, """
        Among the 482 responses in the first row of Table 2 this is the one with the most graphs. All of them are related by gluing: the two parallel edges and the
        two equal loops can be glued in many ways.""", place="Section 8, Table 2", places=places_of("g1 -1.6 0, x -0.8 0, y 0.6 0"))

    # ------------------------------------------------------------------ step by step
    group = "Step by step"
    add(group, "star", "Star: Steps 1 and 2", "g1-x:2 g2-x:3 g3-x:4 g4-x", 1, """
        The simplest graph. Step 1 finds the points next to the boundary, Step 2 follows the edges point by point to the vertex x. Its valence is 1/‖α‖².""",
        places=outside(edges_of("g1-x"), {"x": (0.0, 0.0), "g1": (-1.1, 0.5), "g2": (0.4, 1.4), "g3": (1.7, -0.6), "g4": (-0.4, -0.7)}))
    add(group, "tree", "Tree: only Step 2", "g1-a:2 g2-a:3 a-b:2 b-g3 b-c:3 c-g4:2 c-g5", 1, """
        In a tree there is always a found vertex with exactly one open edge, so Step 2 finds everything. A tree is determined by its response among all graphs, not
        only among trees (Corollary 2). Try also the second method, leaf peeling.""", place="Corollary 2",
        places=places_of("g1 -2.2 -0.8, g2 -2.4 0.9, a -1.2 0, b 0 0, g3 0 -0.8, c 1.4 0, g4 2.3 0.9, g5 2.1 -0.6"))
    five = edges_of("g1-a g2-b:2 g3-c g4-d:2 g5-e a-b:2 b-c:3 c-d d-e:4 e-a:2")
    add(group, "ring", "Ring: Step 3 closes it", five, 1, """
        Every vertex of the ring has a boundary edge. After Step 1 the open edges are left, and Step 3 finds all of them at once from the numbers F.""",
        place="Theorem 3", places=outside(five, ring("a b c d e"), 0.6))
    middle = edges_of("g1-a g2-b g3-c a-b:4 b-c:4 c-a:4 a-o:2 b-o:2 c-o:2")
    add(group, "center", "One hidden vertex in the middle", middle, 1, """
        A star inside a triangle; its center o is hidden. Since many lengths are equal, several choices of the first layer pass the test and are rejected only
        in the next one. This is the picture to have in mind for Step 4.""", places=outside(middle, {**ring("a b c", 1.3), "o": (0.0, 0.0)}, 0.6))
    add(group, "two-hidden", "Two hidden vertices joined to each other", "g1-a:3 g2-b a-u:2 b-u b-w:3 a-w u-w:2", 1, """
        The edge u–w has both ends in the unknown part, so no found vertex is next to it. The layers find it all the same.""",
        places=places_of("g1 -2.1 0, a -1.1 0, b 1.1 0, g2 1.8 0, u 0.1 -0.8, w -0.1 0.8"))
    add(group, "one-source", "Everything from one boundary vertex", "g1-a a-b a-b:2 a-c:2 b-c b-c:3", 1, """
        All data come from one point: one sequence of numbers M₁, M₂, …. It is enough to find a graph with two hidden vertices, and it is the only one.""",
        places=places_of("g1 -1.8 0, a -1 0, b 0.6 -0.9, c 0.6 0.9"))
    add(group, "deep", "A deep hidden part", "g1-a g2-b a-c:3 b-c:4 a-d:5 b-d:2 c-e:4 d-e:3 c-f:2 d-f:6 e-f:5", 1, """
        Four hidden vertices and long edges: the unknown part has many layers, and hundreds of partial graphs are tested. The pulses from the deep layers come
        back late, therefore wrong choices are noticed late as well.""", places=places_of("g1 -2.3 -0.8, g2 -2.3 0.8, a -1.5 -0.6, b -1.5 0.6, c 0 -1, d 0 1, e 0.6 0, f 1.8 0"))
    add(group, "box", "Box with five hidden vertices", "g1-a g2-c:2 g3-h a-b:2 b-c c-d:3 d-a:2 e-f f-k:2 k-h:2 h-e:3 a-e b-f:3 c-k:2 d-h", 1, """
        The graph of a cube with different lengths. Three boundary edges are enough, although five of the eight vertices are hidden.""",
        places=places_of("a -1.3 -1.3, b 1.3 -1.3, c 1.3 1.3, d -1.3 1.3, e -0.55 -0.55, f 0.55 -0.55, k 0.55 0.55, h -0.55 0.55, g1 -1.85 -1.75, g2 2 1.9, g3 -0.05 0.1"))

    # ------------------------------------------------------------------ well-known graphs
    group = "Well-known graphs"
    four = edges_of("g1-a a-b a-c:2 a-d:3 b-c:4 b-d:5 c-d:6")
    add(group, "tetrahedron", "Tetrahedron from one corner", four, 1, """
        The complete graph with four vertices and the lengths 1, 2, …, 6. Three vertices are hidden, there is only one boundary vertex, and still there is no other
        graph with this response. The search tests about 4000 partial graphs.""", places=outside(four, {**ring("a b c", 1.4), "d": (0.0, 0.0)}, 0.6))
    add(group, "utilities", "Three houses and three utilities", "g1-a1 " + " ".join(f"a{i}-b{j}" for i in (1, 2, 3) for j in (1, 2, 3)), 20, """
        The graph K₃,₃, which cannot be drawn without crossings, seen from one house. All lengths are equal and the graph has many symmetries, so many points can be
        glued: 20 graphs have this response, two of them are simple.""", places=places_of("a1 -1.3 -0.8, a2 0 -0.8, a3 1.3 -0.8, b1 -1.3 0.8, b2 0 0.8, b3 1.3 0.8, g1 -1.9 -1.2"))
    star = " ".join(f"b{k}-b{(k + 1) % 5 + 1}" for k in range(1, 6))
    petersen = cycle("a1 a2 a3 a4 a5") + " " + " ".join(f"a{k}-b{k}" for k in range(1, 6)) + " " + star
    round_ = {**ring("a1 a2 a3 a4 a5", 1.6), **ring("b1 b2 b3 b4 b5", 0.8)}
    whole = edges_of(" ".join(f"g{k}-a{k}" for k in range(1, 6)) + " " + petersen)
    add(group, "petersen", "Petersen graph with five boundary edges", whole, 1, """
        Five vertices are hidden, but no search is needed: every found vertex has only one open edge, so Step 2 finds the hidden vertices one after another. A hidden
        vertex is not always a difficulty.""", places=outside(whole, round_, 0.55))
    whole = edges_of("g1-a1 " + petersen)
    add(group, "petersen-one", "Petersen graph from one vertex", whole, 795, """
        The same graph with one boundary edge. The space of the vertices has only the dimension N = 3: the waves see only the distance from the source. So
        795 graphs have this response, all of them related by gluing; nine of them are simple.""", places=outside(whole, round_, 0.55), slow=True)
    cube = cycle("a1 a2 a3 a4") + " " + cycle("b1 b2 b3 b4") + " " + " ".join(f"a{k}-b{k}" for k in range(1, 5))
    corners = {**ring("a1 a2 a3 a4", 1.7, -135), **ring("b1 b2 b3 b4", 0.8, -135)}
    whole = edges_of("g1-a1 " + cube)
    add(group, "cube", "Cube from one corner", whole, 18, """
        All edges have length 1. The 18 graphs with this response are three different graphs after gluing: so there are graphs which are not related
        by gluing even for a graph as regular as the cube.""", 3, places=outside(whole, corners, 0.6))
    solid = edges_of("g1-v1 g2-v4 " + " ".join(f"v{i}-v{j}" for i, j in itertools.combinations(range(1, 7), 2) if j - i != 3))
    add(group, "octahedron", "Octahedron from two opposite corners", solid, 16, """
        The four vertices in the middle carry equal waves and can be glued in several ways.""",
        places=places_of("v1 -1.7 0, v4 1.7 0, v2 0 -1.5, v5 0 1.5, v3 -0.5 0.25, v6 0.5 -0.25, g1 -2.4 0, g2 2.4 0"))
    band = edges_of("g1-v1 g2-v3 " + cycle("v1 v2 v3 v4 v5 v6 v7 v8") + " v1-v5 v2-v6 v3-v7 v4-v8")
    add(group, "ladder", "Möbius ladder", band, 1, """
        A ladder closed with a twist. Six of the eight vertices are hidden, the graph is not visible from the boundary, even after gluing, and still it
        is the only one with its response.""", places=outside(band, ring("v1 v2 v3 v4 v5 v6 v7 v8", 1.5), 0.55))
    rim = [f"v{i}{j}" for i in range(1, 6) for j in range(1, 6) if i in (1, 5) or j in (1, 5)]
    edges, places, _ = _lattice(5, 5, rim)
    add(group, "lattice", "Square lattice", edges, 1, """
        A lattice of 5 × 5 vertices with a boundary edge at every vertex of the rim. The nine inner vertices are hidden, and Step 2 finds all of them,
        from the outside to the inside.""", places=places)
    edges, places, _ = _lattice(3, 3, ["v11", "v13", "v31", "v33"])
    add(group, "corners", "Small lattice from its corners", edges, 2, """
        Only the four corners have boundary edges. The second graph with this response is simple as well: it is obtained by gluing.""", places=places)
    edges, places = _sierpinski()
    add(group, "sierpinski", "Sierpiński graph", edges, 1, """
        The second step of the Sierpiński gasket with a boundary edge at each corner. Twelve vertices are hidden and the graph is not visible, but the complete
        search gives only this graph.""", places=places)

    # ------------------------------------------------------------------ networks and molecules
    group = "Networks and molecules"
    add(group, "cables", "Network of cables", "t1-a:40 t2-b:60 t3-c:20 a-b:120 b-c:80 c-a:160 a-m:60 b-m:100 c-m:80", 1, """
        Equal cables with lengths in meters and three accessible ends t1, t2, t3. A short pulse is sent into the network and the echoes are recorded, as
        in time-domain reflectometry; at a joint of ν cables the pulse is reflected with the amplitude 2/ν − 1. The joint m has no accessible end.
        The step is h = 20 m.""", places=places_of("a -1.5 0.9, b 0.2 -1.3, c 1.7 0.8, m 0.2 0.2, t1 -2.2 1.3, t2 0.2 -2.0, t3 2.3 1.1"), slow=True)
    for key, title, cells, text in (
            ("naphthalene", "Naphthalene, C₁₀H₈", ((0, 0), (1, 0)), """Quantum graphs are a simple model of the electrons in such molecules. The carbon atoms are the
             interior vertices, the bonds to the hydrogen atoms are the boundary edges. The two atoms between the rings have no hydrogen: they are hidden."""),
            ("anthracene", "Anthracene, C₁₄H₁₀", ((0, 0), (1, 0), (2, 0)), """Three rings in a row. Phenanthrene, the next example, has the same formula: the same
             numbers of atoms and bonds. The response distinguishes the two molecules, and each of them is the only graph with its response."""),
            ("phenanthrene", "Phenanthrene, C₁₄H₁₀", ((0, 0), (1, 0), (1, 1)), """The isomer of anthracene: three rings with a bend. Compare the numbers M_j on the page
             Response with those of anthracene."""),
            ("coronene", "Coronene, C₂₄H₁₂", ((0, 0), (1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1)), """A small piece of graphene. Half of the 24 vertices are hidden,
             and the inner ring is far from the boundary, but Step 2 finds everything without any search.""")):
        edges, places = _carbon(cells)
        add(group, key, title, edges, 1, text, places=places)

    # ------------------------------------------------------------------ lengths
    group = "Lengths and steps"
    sides = tuple((a, b, n) for a, b, n in (("g1", "a", "0.4"), ("g2", "b", "0.6"), ("g3", "c", "0.4"), ("g4", "d", "0.2"), ("a", "b", "1"), ("b", "c", "0.8"),
                                            ("c", "d", "1.2"), ("d", "a", "0.6"), ("a", "c", "1.4")))
    add(group, "decimals", "Decimal lengths", sides, 1, """
        The step h = 0.2 is found by itself: it is the largest number such that all lengths are its multiples.""", places=outside(sides, ring("a b c d", 1.3, -135), 0.6))
    roots = tuple((a, b, n) for a, b, n in (("g1", "a", "sqrt(2)"), ("g2", "b", "3*sqrt(2)/2"), ("a", "b", "2*sqrt(2)"), ("a", "b", "5*sqrt(2)/2"), ("a", "c", "sqrt(2)"),
                                            ("b", "c", "3*sqrt(2)/2"), ("c", "c", "2*sqrt(2)")))
    add(group, "roots", "Irrational lengths", roots, 2, """
        Only the ratios of the lengths have to be rational. Here all lengths are multiples of √2/2, and the program computes with this number exactly.""",
        places=places_of("g1 -2.4 -0.4, a -1.5 -0.2, b 1.5 -0.2, g2 2.4 -0.4, c 0 1.1"))
    thirds = tuple((a, b, n) for a, b, n in (("g1", "a", "1"), ("g2", "b", "1/2"), ("a", "b", "1/3"), ("a", "c", "1/2"), ("a", "c", "1"), ("b", "c", "1/3"), ("b", "c", "5/6")))
    add(group, "thirds", "A small step", thirds, 1, """
        The lengths 1, 1/2, 1/3 and 5/6 look simple, but the step is 1/6, and the subdivided graph has 27 edges.""",
        places=places_of("g1 -2.1 -0.6, a -1.2 -0.5, b 1.2 -0.5, g2 2 -0.6, c 0 1.4"))

    # ------------------------------------------------------------------ only the response
    group = "Only the response is given"
    add(group, "unknown-1", "Unknown graph, three boundary vertices", "g1-a:2 g2-b g3-c:3 a-d:2 a-e b-d:3 b-f:2 c-e:2 c-f d-e:2 e-f:3 d-f", 1, """
        The program shows only the pulses, as in a real experiment. Press Reconstruct: what is inside?""", secret=True)
    add(group, "unknown-2", "Unknown graph, one boundary vertex", "g1-a a-b a-c:2 b-c:2 b-d c-d:3 d-d:2", 2, """
        One sequence of numbers. Two different graphs fit it, and they are not related by gluing: with these data nobody can decide between them.""", 2, secret=True)
    cycles = "g1-a:2 g2-b a-c:2 a-d:3 b-d b-e:2 c-d c-f:2 e-f e-d:2 f-f:4"
    add(group, "unknown-3", "Unknown graph with a loop", cycles, 2, """
        Two boundary vertices, and somewhere inside there is a loop. How many vertices are hidden, and is the answer unique?""", secret=True)

    # ------------------------------------------------------------------ large graphs
    group = "Large graphs"
    for key, title, options, graphs, text in (
            ("large-tree", "Tree with 36 boundary vertices", Options("tree", 25, 36, longest=2, seed=1), 1, """
             No search, but large matrices: the response has 36 · 36 entries at every moment. Compare the times of the two methods."""),
            ("large-hidden", "Twelve hidden vertices", Options("any", 20, 8, 9, hidden=12, longest=3, seed=5), 1, """
             Twenty interior vertices and nine cycles, as in the last row of Table 3; the total length is 73. The search tests about 900 partial graphs."""),
            ("large-flake", "Flake of graphene", Options("hexagons", rows=3, columns=4, longest=1, seed=1), 1, """
             Twelve hexagons, 38 vertices, 22 of them hidden. All of them are found by Step 2.""")):
        data = make(options)
        places = data.get("positions", {})
        edges = tuple((e["a"], e["b"], e["length"]) for e in data["edges"])
        if places:
            near = {v: [b if a == v else a for a, b, _ in edges if v in (a, b)] for v in places}
            for a, b, _ in edges:
                if a[0] == "g":                                  # opposite to the other neighbors
                    others = [places[w] for w in near[b] if w in places and w[0] != "g"]
                    dx, dy = (sum(places[b][k] - q[k] for q in others) for k in (0, 1))
                    far = math.hypot(dx, dy) or 1.0
                    places[a] = (places[b][0] + 0.62 * dx / far, places[b][1] + 0.62 * dy / far)
        add(group, key, title, edges, graphs, text, places=places, slow=key != "large-flake", place="Section 8, Table 3" if key == "large-hidden" else "")
    return out


LIBRARY = _library()
GROUPS = tuple(dict.fromkeys(e.group for e in LIBRARY))
BY_KEY = {e.key: e for e in LIBRARY}
EXAMPLES = {e.key: e.data() for e in LIBRARY}
