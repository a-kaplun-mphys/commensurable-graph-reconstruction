"""The procedure of the article (Section 5), Steps 1-4, with a record of every step.

Input: a VertexSpace, i.e., only the pulses of the response. ``solve`` yields the Kirchhoff graphs with the given response
(as states); ``state.steps`` tells how each of them was found. If ``solve`` runs to its end, all of them have been found.

Kinds of the records: R1 the space (Step 1), P passing along a single open edge (Step 2), C closing by edges between
found vertices (Step 3), C? closing is impossible, L the search in layers (Step 4) for
hidden vertices (``layers.py``). The records of the leaf peeling (``peeling.py``): S the boundary edges, Q a sheaf, K the core.
"""
from dataclasses import dataclass, field

from flint import fmpq_mat

from .layers import LayerSearch
from .space import Q, is_zero, text


class Cancelled(Exception):
    pass


class Control:
    """Cancelling and progress of a running search."""

    def __init__(self, stop=None, progress=None):
        self.stop, self.progress = stop, progress

    def check(self, message=None):
        if self.stop is not None and self.stop():
            raise Cancelled()
        if message and self.progress is not None:
            self.progress(message)


@dataclass
class Record:
    """What was done, for the detailed record (``details.py``)."""
    state: object = None      # the state after Steps 1 and 2
    failure: str = ""         # why the data are not those of a Kirchhoff graph
    active: list = field(default_factory=list)      # the found vertices with open edges
    pulses: object = None     # the numbers Phi
    closing: list = field(default_factory=list)     # what was done in Step 3: ("edge", x, y, length, n, rest), ...
    last: int = 0             # the numbers F(k), k <= last, are compared in Step 3 and in the final test of Step 4
    search: object = None     # LayerSearch; its ``root`` is the record of Step 4
    order: str = "layers"     # the order of Step 4, see layers.py
    start: int = 2            # order "valence": the first bound of the valences
    peeling: object = None    # peeling.Peeling, if the leaves are peeled off instead of Steps 1 and 2


@dataclass
class Statistics:
    passed: int = 0           # points found in Step 2
    peeled: int = 0           # sheaves peeled off
    partial: int = 0          # partial graphs continued in Step 4
    repeated: int = 0         # differs from a partial graph considered before only by a relabeling
    rejected: int = 0         # contradict the pulses


@dataclass
class Step:
    kind: str                 # R1, P, C?, C, L
    title: str
    lines: list
    vertices: int             # number of the found vertices (with known vectors) after the step
    links: int                # number of the entries of ``State.links`` after the step
    closing: bool = False     # the edges of Step 3 belong to the record
    layer: int = 0            # the last layer which belongs to the record
    open: tuple = ()          # open edges of every found vertex after the step
    amplitudes: bool = True
    times: bool = False
    table: dict = field(default_factory=dict)       # numbers F_vw(k): (name, name) -> list of texts
    first: int = 0            # the numbers of the table begin with F(first)
    contact: tuple = ()       # (i, j, length) of an unknown connection to show


class State:
    """Found vertices: vectors v, valences nu, open edges op, rests z; ``links`` are the unit edges (i, j, count)."""

    def __init__(self, space, measure):
        self.S, self.measure = space, measure
        self.v, self.nu, self.op, self.z = [], [], [], []
        self.links, self.closing, self.names, self.steps = [], [], [], []
        self.hidden = None                    # layers.Partial: the vertices found in Step 4
        self.hidden_names, self.active = {}, []
        self.node = None                      # the record of this graph in Step 4
        self.came = []                        # Step 2: from which vertex a vertex was reached; None in Step 1
        self.contact = []                     # leaf peeling: the vertices where it stops
        self.reason = ""

    def copy(self):
        new = type(self)(self.S, self.measure)
        for key in ("v", "nu", "op", "z", "links", "names", "steps", "came", "contact"):
            setattr(new, key, getattr(self, key)[:])
        return new

    @property
    def left(self):
        """Sum of the valences of the vertices which are not found yet (Proposition 5)."""
        return self.S.uu - sum(self.nu, Q(0))

    def fail(self, reason):
        self.reason = reason
        return False

    def add(self, a, boundary_edges=0):
        """Adds a vertex vector if it can be the vector of a vertex (formulas (4.2)); otherwise ``reason`` is set."""
        S = self.S
        dual = S.dual(a)
        product = lambda x: (x.transpose() * dual)[0, 0]          # <x, a>
        norm = product(a)
        if norm == 0:
            return self.fail("the vector is zero")
        nu = 1 / norm
        if nu.q != 1 or nu < 2:
            return self.fail(f"‖x‖² = {text(norm)} is not 1/ν with an integer ν ≥ 2")
        mean = product(S.u)
        if mean != 1:
            return self.fail(f"⟨1, x⟩ = {text(mean)}, not 1")
        for j, w in enumerate(self.v):
            if product(w) != 0:
                return self.fail(f"the vector is not orthogonal to that of {self.names[j]}")
        z, op, i, new = nu * (S.A * a), nu - boundary_edges, len(self.v), []
        for j in range(len(self.v)):
            m = nu * product(self.z[j])
            if m == 0:
                continue
            if m.q != 1 or m < 0 or m > self.op[j]:
                return self.fail(f"the number of edges to {self.names[j]} would be {text(m)}")
            new.append((j, m))
        loops = nu * product(z)
        if loops.q != 1 or loops < 0 or int(loops.p) % 2:
            return self.fail(f"the number of loop ends would be {text(loops)}")
        links = []
        for j, m in new:
            self.op[j] -= m
            self.z[j] = self.z[j] - m * a
            op -= m
            z = z - m * self.v[j]
            links.append((j, i, int(m.p)))
            if self.op[j] == 0 and not is_zero(self.z[j]):
                return self.fail(f"{self.names[j]} has no open edges, but its equation is not satisfied")
        op -= loops
        z = z - loops * a
        if loops != 0:
            links.append((i, i, int(loops.p)))
        if op < 0 or (op == 0 and not is_zero(z)):
            return self.fail("the equation ν A α = Σ m α cannot be satisfied")
        if len(self.v) >= S.N:
            return self.fail("there would be more vertices than the dimension of the space")
        self.v.append(a)
        self.nu.append(nu)
        self.op.append(op)
        self.z.append(z)
        self.came.append(None)
        self.links += links
        branching = sum(1 for n in self.nu[:-1] if n > 2)
        self.names.append(f"x{branching + 1}" if nu > 2 else f"p{len(self.v) - branching}")
        return True

    def record(self, kind, title, lines, **extra):
        self.steps = self.steps + [Step(kind, title, lines, len(self.v), len(self.links),
                                        open=tuple(int(o.p) for o in self.op), **extra)]

    # -- texts ------------------------------------------------------------------
    def distances(self, i):
        values = self.S.coordinates(self.v[i])
        return ", ".join(f"d({g}) = {self.measure(t)}" for g, t in zip(self.S.boundary, values))

    def describe(self, i):
        return (f"{self.names[i]}: ‖α‖² = 1/{text(self.nu[i])}, valence {text(self.nu[i])}, "
                f"open edges {text(self.op[i])}; {self.distances(i)}")


# ---------------------------------------------------------------------- numbers F and closing (Step 3)
_paths = {}


def _path_walks(length, count):
    """(T^k)_{11} and (T^k)_{1,l-1} for the path with l-1 points, k < count (length 0: the half-line)."""
    if (length, count) not in _paths:
        n = length - 1 if length else count + 2
        v = [0] * n
        v[0] = 1
        first, last = [], []
        for _ in range(count):
            first.append(v[0])
            last.append(v[-1] if length else 0)
            v = [(v[i - 1] if i else 0) + (v[i + 1] if i + 1 < n else 0) for i in range(n)]
        _paths[length, count] = (first, last)
    return _paths[length, count]


class _Pulses:
    """Phi_vw(k) = <A_X^k z_v, z_w> for the found vertices v, w with open edges (formula (5.2)); computed when it is needed."""

    def __init__(self, state, active, check=lambda: None):
        S, self.active, self.check = state.S, active, check
        columns = lambda vectors: fmpq_mat(len(vectors), S.N, [e for x in vectors for e in x.entries()]).transpose()
        found, self.z = columns(state.v), columns([state.z[x] for x in active])
        weighted = fmpq_mat(S.N, len(state.v), [e * nu for row in found.tolist() for e, nu in zip(row, state.nu)])
        self.step = S.A - weighted * (found.transpose() * S.G * S.A)          # P_X A on the vectors orthogonal to Y
        self.dual = self.z.transpose() * S.G
        self.values = []                                       # matrices Phi(k)

    def matrix(self, k):
        while len(self.values) <= k:
            self.check()
            self.values.append((self.dual * self.z).tolist())
            self.z = self.step * self.z
        return self.values[k]

    def between(self, a, b):
        """The function k -> Phi(k) for the vertices with the numbers a, b in ``active``."""
        return lambda k: self.matrix(k)[a][b]

    def passage_numbers(self, count):
        """F_vw(k) = 2^(k+1) Phi_vw(k) for k < count: pulses through the part which is not found."""
        size = range(len(self.active))
        return {(self.active[a], self.active[b]): [self.matrix(k)[a][b] * 2 ** (k + 1) for k in range(count)]
                for a in size for b in size if a <= b}


def close(state, active, F, log=None):
    """Explains all F by edges between found vertices: (list (x, y, length, count), "") or (None, reason, pair).

    ``log`` receives what is done: ("edge", x, y, length, n, rest of F_xy), ("echo", x, rest of F_xx, open ends),
    ("loop", x, length, n, rest of F_xx).
    """
    names, measure = state.names, state.measure
    note = (lambda *event: None) if log is None else (lambda *event: log.append(event))
    count = len(next(iter(F.values())))
    F = {pair: values[:] for pair, values in F.items()}
    found, free = [], {x: state.op[x] for x in active}
    for (x, y), f in F.items():
        if x == y:
            continue
        for k in range(count):
            if f[k] == 0:
                continue
            n, length = f[k], k + 2
            if n.q != 1 or n < 0:
                return None, (f"the first number F({names[x]},{names[y]}) which the edges found do not explain is {text(n)}, at k = {k}. An edge of length "
                              f"{measure(length)} would give a positive integer, so there is a hidden vertex between {names[x]} and {names[y]}"), (x, y, length)
            if n > min(free[x], free[y]):
                return None, (f"{text(n)} edges of length {measure(length)} between {names[x]} and {names[y]} would be needed, more than there are open edges, so "
                              f"there is a hidden vertex between them"), (x, y, length)
            walks = _path_walks(length, count)[1]
            for j in range(count):
                f[j] -= n * walks[j]
            found.append((x, y, length, int(n.p)))
            free[x] -= n
            free[y] -= n
            note("edge", x, y, length, int(n.p), f[:])
    for x in active:
        f = F[x, x]
        for a, b, length, n in found:
            if x in (a, b) and a != b:
                walks = _path_walks(length, count)[0]
                for j in range(count):
                    f[j] -= n * walks[j]
        ends = free[x]
        note("echo", x, f[:], ends)
        bad = (None, f"the numbers F({names[x]},{names[x]}), the pulses which return to {names[x]}, cannot be explained by edges between the found vertices", (x, x, 0))
        if ends < 0 or int(ends.p) % 2:
            return bad
        half, k = _path_walks(0, count)[0], 0
        while ends > 0 and k < count:
            difference = f[k] - ends * half[k]
            if difference == 0:
                k += 1
                continue
            n, length = difference / 2, k + 2
            if n.q != 1 or n <= 0 or 2 * n > ends:
                return bad
            walks = _path_walks(length, count)
            for j in range(count):
                f[j] -= 2 * n * (walks[0][j] + walks[1][j])
            found.append((x, x, length, int(n.p)))
            ends -= 2 * n
            note("loop", x, length, int(n.p), f[:])
        if ends != 0 or any(e != 0 for e in f):
            return bad
    if sum((n * (length - 1) * 2 for _, _, length, n in found), Q(0)) != state.left:
        return None, "the total length of the edges would be wrong", (0, 0, 0)
    return found, "", None


# ---------------------------------------------------------------------- the procedure
def _start(space, measure):
    """Step 1: the vertices adjacent to the boundary."""
    state, used = State(space, measure), set()
    lines = [f"The response gives the space ℋ_Γ of dimension N = {space.N} with the operator A (random walk).",
             f"The function 1 has ‖1‖² = {text(space.uu)} = 2|Ω|/h − |Γ|, so the total length is |Ω| = {measure(int(space.steps.p))}."]
    for g, name in enumerate(space.boundary):
        if g in used:
            continue
        same = [k for k in range(len(space.boundary)) if space.c[k] == space.c[g]]
        used |= set(same)
        if not state.add(space.c[g], len(same)):
            return None, f"the data at {name} are not those of a Kirchhoff graph: {state.reason}"
        i = len(state.v) - 1
        where = ", ".join(space.boundary[k] for k in same)
        kind = "a point inside the edge" if state.nu[i] == 2 else f"open edges {text(state.op[i])}"
        lines.append(f"{state.names[i]}, next to {where}: ‖c‖² = ½(1 + M₁({space.boundary[g]})) = 1/{text(state.nu[i])}, "
                     f"valence {text(state.nu[i])}, {kind}.")
    state.record("R1", "Vertices next to the boundary", lines)
    return state, ""


def _pass(state, stats):
    """One run of Step 2 along an edge; False if the vector found is not a vertex."""
    first = next(j for j, o in enumerate(state.op) if o == 1)
    current, length = first, 0
    while True:
        if not state.add(state.z[current]):
            return False
        state.came[-1] = current
        stats.passed += 1
        length += 1
        current = len(state.v) - 1
        if state.nu[current] != 2 or state.op[current] != 1:
            break
    name, start, L = state.names[current], state.names[first], state.measure
    source = start
    if state.nu[first] == 2:                       # a point of a boundary edge: count from the boundary vertex
        ends = [g for g, c in zip(state.S.boundary, state.S.c) if c == state.v[first]]
        if ends:
            source, length = ends[0], length + 1
    lines = [f"{start} has one open edge, so what is left of its equation is the vector of the next vertex: "
             f"α = ν A α({start}) − Σ m α."]
    joined = [state.names[a] for a, b, _ in state.links if b == current and a not in (current, current - 1, first)]
    if state.nu[current] == 2:
        ends = [state.names[a] for a, b, _ in state.links if b == current and (a != current - 1 or length == 1)]
        end = ends[-1] if ends else start
        title = f"Edge {source} – {end} of length {L(length + 1)}"
        lines.append(f"The edge is followed point by point and ends at {end}, a vertex found before.")
    else:
        title = f"New vertex {name}: edge from {source} of length {L(length)}"
        if length > 1:
            lines.append(f"The edge is followed through {length - 1} point{'s' if length > 2 else ''} of valence 2.")
        lines.append(state.describe(current))
        if joined:
            lines.append(f"{name} is also joined directly to {', '.join(joined)}.")
    state.record("P", title, lines)
    return True


def hidden_graphs(state, active, pulses, last, control, stats, record):
    """Step 4: all the ways to complete the graph; yields states with ``hidden``. ``last``: the largest k needed."""
    count = len(active)
    phi = {(a, b): pulses.between(a, b) for a in range(count) for b in range(a, count)}
    search = LayerSearch(phi, [int(state.op[x].p) for x in active], int(state.left.p), last, order=record.order, start=record.start)

    def check(message=None):
        stats.partial, stats.repeated, stats.rejected = search.partial_graphs, search.repeated, search.rejected
        control.check(message)

    search.check, record.search = check, search
    for graph in search.run():
        new = state.copy()
        new.hidden, new.active, new.node = graph, list(active), search.found
        _record_layers(new, phi)
        yield new
    check()


def _record_layers(state, phi):
    """One step for every layer."""
    g, names, L = state.hidden, state.names, state.measure
    number = sum(1 for nu in state.nu if nu > 2)
    label = {}
    for x in range(len(g.nu)):
        if g.nu[x] > 2:
            number += 1
            label[x] = f"x{number}"
    state.hidden_names = label
    last = max(g.layer)
    for j in range(1, last + 1):
        new = [x for x in range(len(g.nu)) if g.layer[x] == j]
        branching = [x for x in new if g.nu[x] > 2]
        inside = [(x, y, m) for x in new for y, m in g.near[x].items() if y >= x and g.layer[y] == j]
        ended = [x for x in new if g.nu[x] == 2 and (sum(g.roots[x]) if j == 1 else
                                                    sum(m for y, m in g.near[x].items() if g.layer[y] < j)) == 2]
        path, choice = ".".join(map(str, g.history[:j])), g.history[j - 1]
        lines = [f"Layer {j}: the points at the distance {L(j)} from the found vertices. They are tested by the pulses which go "
                 f"{j} step{'s' if j > 1 else ''} into the unknown part and back: F({2 * j - 2}) and F({2 * j - 1})."]
        lines.append(f"Partial graph {path}: " + ("" if j == 1 else f"the partial graph {'.'.join(map(str, g.history[:j - 1]))} is continued by ")
                     + f"the choice {choice} of the layer {j}."
                     + (f" The choice{'s' if choice > 2 else ''} {'1' if choice == 2 else f'1–{choice - 1}'} of this layer agree"
                        f"{'s' if choice == 2 else ''} with these pulses as well and {'was' if choice == 2 else 'were'} tried before."
                        if choice > 1 else ""))
        for x in branching:
            back = [f"{names[state.active[v]]}" for v, m in enumerate(g.roots[x]) for _ in range(m)] if j == 1 else \
                [_name(g, y, label) for y, m in g.near[x].items() if g.layer[y] < j for _ in range(m)]
            lines.append(f"{label[x]} = {g.name(x)}: valence {g.nu[x]}, reached by {len(back)} edge{'s' if len(back) != 1 else ''} "
                         f"from {', '.join(back)}.")
        plain = len(new) - len(branching) - len(ended)
        if plain:
            lines.append(f"Points of valence 2, where an edge only goes on: {plain}.")
        if ended:
            lines.append(f"Edges which meet in a point of this layer: {len(ended)}.")
        for x, y, m in inside:
            what = f"loop at {_name(g, x, label)}" if x == y else f"piece between {_name(g, x, label)} and {_name(g, y, label)}"
            count = m // 2 if x == y else m
            lines.append(f"Inside the layer: {what}, length {L(1)}" + (f" ({count} times)" if count > 1 else "") + ".")
        if j == last:
            lines.append("There are no open edges, the sum of the valences is the one given by the response, and all the "
                         "other pulses agree as well.")
        table = {}
        for (a, b), values in phi.items():
            table[names[state.active[a]], names[state.active[b]]] = [text(values(k) * 2 ** (k + 1)) for k in (2 * j - 2, 2 * j - 1)]
        title = (f"hidden {'vertex' if len(branching) == 1 else 'vertices'} {', '.join(label[x] for x in branching)}"
                 if branching else "the edges are closed" if j == last else "edges meet" if inside or ended else "the edges go on")
        state.record("L", f"Layer {j}: {title}", lines, times=True, layer=j, table=table)
        state.steps[-1].first = 2 * j - 2
    state.steps[-1].open = (0,) * len(state.v)


def _name(g, x, label):
    return label.get(x, g.name(x))


def solve(space, measure=str, control=None, stats=None, record=None):
    """Generator of the states which describe the Kirchhoff graphs with the given response (some may be isometric).

    If it runs to the end, every Kirchhoff graph with the lengths in h*N and this response was given (Theorem 1).
    """
    control, stats, record = control or Control(), stats or Statistics(), record or Record()
    state, reason = _start(space, measure)
    if state is None:
        record.failure = reason
        raise ValueError(reason)
    record.state = state
    while any(o == 1 for o in state.op):
        control.check()
        if not _pass(state, stats):
            record.failure = f"the vector found in Step 2 is not the vector of a vertex: {state.reason}"
            return
    active = [j for j in range(len(state.v)) if state.op[j] > 0]
    if not active:
        if len(state.v) == space.N:
            yield state
        else:
            record.failure = f"there are no open edges, but only {len(state.v)} vertices, and the dimension is {space.N}"
        return
    if state.left <= 0:
        record.failure = "there are open edges, but the sum of the valences of the found vertices is already the whole one"
        return
    control.check(f"Step 3: {len(state.v)} vertices found, {len(active)} with open edges")
    # the vectors A_X^k z_v span the space P_X H of the dimension N - |Y|, so the numbers with k <= 2(N - |Y|) are enough (Lemma 6.2)
    yield from continue_from(state, active, _Pulses(state, active, control.check), 2 * (space.N - len(state.v)), control, stats, record)


def continue_from(state, active, pulses, last, control, stats, record):
    """Steps 3 and 4. A graph has the given response if its numbers F(k), k <= ``last``, are equal to the given ones."""
    measure = state.measure
    record.active, record.pulses, record.last = active, pulses, last
    F = pulses.passage_numbers(last + 1)
    found, why, pair = close(state, active, F, record.closing)
    record.closing.append(("result", found, why))
    chosen = {pair: f for pair, f in F.items() if pair[0] != pair[1]} or F
    table = {(state.names[x], state.names[y]): [text(e) for e in f[:7]] for (x, y), f in chosen.items()}
    before = state
    if found is not None:
        state = state.copy()
        state.closing = found
        names = state.names
        lines = ["All the numbers F(k), the pulses through the unknown part, are explained by edges between the "
                 "found vertices."]
        for x, y, length, n in found:
            times = "" if n == 1 else f"{n} × "
            lines.append(f"{times}{'loop at ' + names[x] if x == y else names[x] + '–' + names[y]}, length {measure(length)}.")
        state.record("C", "Closing: the last edges", lines, closing=True, times=True, table=table)
        state.steps[-1].open = (0,) * len(state.v)
        yield state
    state = before.copy()
    if found is None:
        contact = pair if pair and pair[2] else ()
        state.record("C?", "Closing is impossible: there are hidden vertices", [f"{why[0].upper()}{why[1:]}."], times=True,
                     table=table, contact=contact)
    yield from hidden_graphs(state, active, pulses, last, control, stats, record)
