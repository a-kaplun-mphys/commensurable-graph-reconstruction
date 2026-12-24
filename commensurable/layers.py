"""The search in layers (Step 4): the part of the graph which is not found is built outwards from the found vertices.

Let X be the set of the vertices which are not found, X_j those at the distance j from the found vertices with open
edges, and

    Phi_vw(k) = <A_X^k z_v, z_w>          (F_vw(k) = 2^(k+1) Phi_vw(k), the pulses through the unknown part).

For x in X put psi_v^k(x) = <A_X^k z_v, alpha_x>. Then nu_x psi^0_v(x) = m_vx, nu_x psi^(k+1)_v(x) = sum_y m_xy psi^k_v(y), and

    Phi_vw(2j-2) = sum_x nu_x psi_v(x) psi_w(x),     Phi_vw(2j-1) = sum_xy psi_v(x) m_xy psi_w(y),   psi = psi^(j-1),

where only the layers up to j contribute. So the pulses with k = 2j-2 determine which sets of vertices X_j (their valences
and their edges to X_(j-1)) are possible, and those with k = 2j-1 the edges inside X_j. All the terms are nonnegative, which
excludes most of the choices at once. Partial graphs which differ only by a relabeling of the new vertices are considered once.

The search is complete: it gives all the graphs with the given numbers Phi and the given sum of the valences.

The order of the search. "layers": every choice is followed to its end before the next one is considered. "valence": the partial graphs are
considered in the order of increasing largest valence of their vertices; first all those with valences <= ``start`` (2 or more), then the bound grows
by one each time. Both orders give the same partial graphs. The number of the ways to divide the edges between new vertices grows quickly with the
valences which are allowed, so in the second order the expensive part comes last, and a graph with small valences is usually found soon. If such
a search is stopped, all the graphs up to a certain valence have been found (``LayerSearch.finished``).

Numbering, the same in the whole program: a partial graph with the layers 1..j has the number c_1.c_2. ... .c_j, where c_i is the number of
the choice made in the layer i after the choices c_1, ..., c_(i-1). So 3.1 is the first way to add the second layer to the partial graph 3.
The vertices of the layer j are y j.1, y j.2, ...
"""
from dataclasses import dataclass, field
from math import gcd, lcm

from flint import fmpq

from . import native

ZERO = fmpq(0)
LISTED = 8    # order "valence": up to this valence the choices of a layer are listed anew for every bound; for larger ones all at once (much faster)


@dataclass
class Partial:
    """A partial graph: valences, edges between the unknown vertices, edges to the open found vertices."""
    nu: list = field(default_factory=list)
    near: list = field(default_factory=list)          # near[x] = {y: m_xy}, m_xx is even
    roots: list = field(default_factory=list)         # roots[x] = (m_vx for the open vertices v)
    layer: list = field(default_factory=list)
    psi: list = field(default_factory=list)           # psi^(j-1) on the layers <= j, tuples over v
    front: list = field(default_factory=list)         # the vertices of the last layer with open ends
    ends: list = field(default_factory=list)          # and the numbers of the open ends
    history: tuple = ()                               # for every layer: which of the admissible choices it was

    @property
    def number(self):
        """The number of the partial graph: one number for every layer, e.g. 3.1."""
        return ".".join(map(str, self.history))

    def name(self, x):
        """The name of the vertex x: y, its layer, its number in the layer."""
        return f"y{self.layer[x]}.{x - self.layer.index(self.layer[x]) + 1}"

    def copy(self):
        return Partial(self.nu[:], [dict(d) for d in self.near], self.roots[:], self.layer[:], self.psi[:], self.front[:],
                       self.ends[:], self.history)


class Node:
    """The record of the search (shown by ``details.py``). Two kinds of nodes alternate in the tree:

    graph       a partial graph whose layers 1..``layer`` are chosen; the root has no layers. ``edges`` are the edges inside its
                last layer, ``ends`` the open ends there. ``old``, ``rest``, ``inside``, ``budget``: the numbers for the next layer.
    vertices    a choice of the vertices of the next layer: ``columns``; ``target``: what the edges inside have to give.

    ``status``: "" (continued), "rejected" (``why``), "repeated", "found". ``done``: all the continuations were considered.
    ``alive``: a graph was found below. ``missing``: the number of the children which are not recorded. ``same``: for "repeated"
    the node considered before; for "found" the number of the graph.
    """
    __slots__ = ("holds", "count", "kind", "parent", "children", "graph", "layer", "columns", "edges", "ends", "old", "rest", "inside", "budget",
                 "target", "status", "why", "done", "alive", "missing", "same")

    def __init__(self, kind, parent, graph, layer, **data):
        self.kind, self.parent, self.graph, self.layer = kind, parent, graph, layer
        self.children, self.status, self.why, self.done, self.alive, self.missing, self.same = [], "", (), False, False, 0, None
        self.holds = self.count = 0                       # what is still to be done below (order "valence"); choices numbered so far
        self.columns = self.edges = self.ends = self.old = self.rest = self.inside = self.budget = self.target = None
        for key, value in data.items():
            setattr(self, key, value)


class _Cached:
    """A generator which can be run through many times."""

    def __init__(self, source):
        self.source, self.items = source, []

    def __iter__(self):
        k = 0
        while True:
            if k == len(self.items):
                try:
                    self.items.append(next(self.source))
                except StopIteration:
                    return
            yield self.items[k]
            k += 1


class _Place:
    """A partial graph with open edges in the order "valence": the choices of its next layer are listed up to the valence ``cap``."""
    __slots__ = ("graph", "layer", "node", "data", "cap")

    def __init__(self, graph, layer, node, data):
        self.graph, self.layer, self.node, self.data, self.cap = graph, layer, node, data, 0


class LayerSearch:
    """``phi[v, w]`` (v <= w) is a function k -> Phi_vw(k); ``opened`` the numbers of the open edges of the found vertices;
    ``left`` the sum of the valences of the unknown vertices; ``last`` the largest k needed for the final test; ``order``: "layers" or
    "valence"; in the second case ``start`` is the first bound of the valences."""

    def __init__(self, phi, opened, left, last, check=None, order="layers", start=2):
        self.phi, self.opened, self.left, self.last = phi, list(opened), left, last
        self.p = len(self.opened)
        self.pairs = [(v, w) for v in range(self.p) for w in range(v, self.p)]
        self.check = check or (lambda message=None: None)
        self.partial_graphs = self.rejected = self.repeated = self.ticks = 0
        self.seen = {}
        self.recorded, self.limit = 0, 4000               # nodes of the record; paths to the graphs found are always kept
        self.root = Node("graph", None, Partial(ends=self.opened[:]), 0, ends=self.opened[:])
        self.found = None                                 # the node of the last graph found
        self.difference = None                            # (k, v, w, value) where the last final test failed
        self.order, self.start, self.level, self.agenda = order, max(2, start), 0, {}
        self.finished = 1                                 # order "valence": all the graphs with valences <= finished are found

    def run(self):
        if self.order == "valence":
            yield from self._by_valence()
        else:
            yield from self._layer(self.root.graph, 1, self.root)

    # -- the order of increasing valences ----------------------------------------
    def _by_valence(self):
        """``agenda[n]``: what has to be done when the valence n is allowed: a choice which is known already, or (None) to list new ones."""
        self.level = self.start
        yield from self._open(self.root.graph, 1, self.root)
        self.finished = self.start
        while self.agenda:
            self.level = min(self.agenda)
            self.finished = self.level - 1
            for place, columns in self.agenda.pop(self.level):          # new entries belong to higher levels
                if columns is None:
                    yield from self._list(place)
                else:
                    yield from self._follow(place, columns)
                    self._release(place.node)
            self.finished = self.level
        self.finished = self.left

    def _open(self, g, j, node):
        """A partial graph with open edges; its valences are not larger than the level."""
        data = self._prepare(g, j, node)
        if data is None:
            self._release(node.parent)
            return
        node.holds = 1
        yield from self._list(_Place(g, j, node, data))

    def _list(self, place):
        """Lists the choices of the next layer with larger valences than before; those which are not allowed yet are kept for later."""
        ends, (budget, sources, _, rest, _) = place.graph.ends, place.data
        before = place.cap
        few = sum(ends) <= 3                              # there are few choices: all of them are listed at once
        cap = budget if few or self.level > max(LISTED, self.start) else min(self.level, budget)
        place.cap = cap
        for columns in self._vertices(ends, sources, rest, budget, cap):
            top = max(nu for _, nu, _ in columns)
            if top <= before:
                continue
            if top <= self.level:
                yield from self._follow(place, columns)
            else:
                place.node.holds += 1
                self.agenda.setdefault(top, []).append((place, columns))
        if cap < budget:
            self.agenda.setdefault(cap + 1, []).append((place, None))
        else:
            self._release(place.node)

    def _follow(self, place, columns):
        for graph, leaf in self._leaves(place.graph, place.layer, place.node, columns, place.data):
            if graph.front:
                leaf.parent.holds += 1
                yield from self._open(graph, place.layer + 1, leaf)
            elif self._complete(graph, leaf):
                yield graph

    @staticmethod
    def _release(node):
        """One of the things to be done below a node is finished."""
        while node is not None:
            node.holds -= 1
            if node.holds > 0:
                return
            node.done, node = True, node.parent

    def _node(self, kind, parent, graph, layer, **data):
        node = Node(kind, parent, graph, layer, **data)
        if self.recorded < self.limit:
            self.recorded += 1
            parent.children.append(node)
        else:
            parent.missing += 1
        return node

    @staticmethod
    def _keep(node):
        """The path to a graph found is recorded in any case."""
        while node is not None:
            node.alive = True
            above = node.parent
            if above is not None and not any(child is node for child in above.children):
                above.children.append(node)
                above.missing -= 1
            node = above

    @staticmethod
    def _reject(node, *why):
        node.status, node.why, node.done = "rejected", why, True

    def _tick(self):
        self.ticks += 1
        if self.ticks % 256 == 0:
            self.check()

    # -- numbers ---------------------------------------------------------------
    def _advance(self, g, psi):
        out = []
        for x in range(len(g.nu)):
            row = [ZERO] * self.p
            for y, m in g.near[x].items():
                for v in range(self.p):
                    if psi[y][v]:
                        row[v] += m * psi[y][v]
            out.append(tuple(e / g.nu[x] for e in row))
        return out

    # -- one layer -------------------------------------------------------------
    def _layer(self, g, j, node):
        """Adds the layer j to a graph whose layers < j are complete; yields complete graphs. ``node`` is its record."""
        data = self._prepare(g, j, node)
        if data is None:
            return
        budget, sources, _, rest, _ = data
        for columns in self._vertices(g.ends, sources, rest, budget):
            for graph, leaf in self._leaves(g, j, node, columns, data):
                if graph.front:
                    yield from self._layer(graph, j + 1, leaf)
                elif self._complete(graph, leaf):
                    yield graph
        node.done = True

    def _prepare(self, g, j, node):
        """The numbers for the layer j: (budget, sources, old, rest, inside), or None if there is no such layer."""
        self.partial_graphs += 1
        self.check(f"Step 4, layer {j}: {self.partial_graphs} partial graphs, {self.repeated} repetitions"
                   + (f"; valences up to {self.level}" if self.order == "valence" else ""))
        budget = node.budget = self.left - sum(g.nu)
        if sum(g.ends) > budget:
            self.rejected += 1
            self._reject(node, "length", sum(g.ends), budget)
            return None
        if j == 1:
            sources = [tuple(fmpq(int(v == w)) for w in range(self.p)) for v in range(self.p)]     # s_v(x) = m_vx
            old, rest = [], [self.phi[pair](0) for pair in self.pairs]
        else:
            sources = [g.psi[x] for x in g.front]
            old = self._advance(g, g.psi)
            rest = []
            for v, w in self.pairs:
                total = self.phi[v, w](2 * j - 2)
                for x, row in enumerate(old):
                    if row[v] and row[w]:
                        total -= g.nu[x] * row[v] * row[w]
                rest.append(total)
        node.old, node.rest = old, rest
        if any(e < 0 for e in rest):
            self.rejected += 1
            self._reject(node, "vertices")
            return None
        inside = []                                       # Phi(2j-1) without the edges at the new layer
        for v, w in self.pairs:
            total = self.phi[v, w](2 * j - 1)
            for x, row in enumerate(old):
                if row[v]:
                    for y, m in g.near[x].items():
                        if old[y][w]:
                            total -= m * row[v] * old[y][w]
            inside.append(total)
        node.inside = inside
        if any(e < 0 for e in inside):
            self.rejected += 1
            self._reject(node, "edges")
            return None
        return budget, sources, old, rest, inside

    def _leaves(self, g, j, node, columns, data):
        """All the ways to add the vertices ``columns`` with edges between them: (partial graph, its record)."""
        _, _, old, _, inside = data
        new = g.copy()
        n = len(g.nu)
        new.psi = list(old)
        target = list(inside)
        for c, (column, nu, s) in enumerate(columns):
            y = n + c
            new.nu.append(nu)
            new.near.append({})
            new.layer.append(j)
            new.psi.append(tuple(e / nu for e in s))
            new.roots.append(tuple(column) if j == 1 else (0,) * self.p)
            if j == 1:
                continue
            back = [ZERO] * self.p                        # sum over the edges to the previous layer of psi^(j-1)
            for x, m in zip(g.front, column):
                if m:
                    new.near[x][y] = new.near[y][x] = m
                    for v in range(self.p):
                        back[v] += m * old[x][v]
            for q, (v, w) in enumerate(self.pairs):
                target[q] -= back[v] * new.psi[y][w] + new.psi[y][v] * back[w]
        free = [nu - sum(column) for column, nu, _ in columns]
        chosen = self._node("vertices", node, new, j, columns=columns, ends=free, target=target)
        if any(e < 0 for e in target):
            self.rejected += 1
            self._reject(chosen, "edges")
            return
        if self._repeated(new, n, free, (j, 0), chosen):
            chosen.status, chosen.done = "repeated", True
            return
        ordered = self.order == "valence"
        if ordered:
            node.holds += 1
            chosen.holds = 1
        for edges, ends in self._edges(new, n, free, target):
            graph = new.copy()
            for a, b, m in edges:
                x, y = n + a, n + b
                if a == b:
                    graph.near[x][x] = 2 * m
                else:
                    graph.near[x][y] = graph.near[y][x] = m
            leaf = self._node("graph", chosen, graph, j, edges=edges, ends=ends)
            if edges and self._repeated(graph, n, ends, (j, 1), leaf):
                leaf.status, leaf.done = "repeated", True
                continue
            node.count += 1
            graph.front = [n + a for a, r in enumerate(ends) if r]
            graph.ends = [r for r in ends if r]
            graph.history = g.history + (node.count,)
            yield graph, leaf
        if ordered:
            self._release(chosen)
        else:
            chosen.done = True

    def _complete(self, graph, leaf):
        """Is a partial graph without open edges a graph with the given numbers?"""
        if sum(graph.nu) != self.left:
            self._reject(leaf, "sum", sum(graph.nu))
        elif self._final(graph):
            leaf.status, leaf.done, self.found = "found", True, leaf
            self._keep(leaf)
            return True
        else:
            self._reject(leaf, "pulse", *self.difference)
        self.rejected += 1
        return False

    def _vertices(self, ends, sources, rest, budget, cap=None):
        """All the sets of new vertices (edges to the ends, valence, s) with sum s_v s_w / nu = rest and with valences <= ``cap``.

        The ends fall into blocks which cannot share a new vertex: rest_vw = 0 if the waves from v and w do not meet in
        this layer. Every block is solved once; the results are combined.
        """
        size, p = len(ends), self.p
        block = list(range(p))
        for q, (v, w) in enumerate(self.pairs):
            if v != w and rest[q]:
                a, b = block[v], block[w]
                block = [a if c == b else c for c in block]
        members = {}
        for i in range(size):
            touched = {block[v] for v in range(p) if sources[i][v]}
            if len(touched) != 1:                          # an end reached from v and w, but rest_vw = 0
                return
            members.setdefault(touched.pop(), []).append(i)
        if any(rest[q] and block[v] not in members for q, (v, w) in enumerate(self.pairs)):
            return
        parts = []
        for name, inside in members.items():
            others = sum(ends[i] for i in range(size) if i not in inside)
            left = [ends[i] if i in inside else 0 for i in range(size)]
            part = [r if block[v] == name else ZERO for r, (v, w) in zip(rest, self.pairs)]
            parts.append(_Cached(self._list_block(left, sources, part, budget - others, cap)))

        def combine(k, budget):
            if k == len(parts):
                yield []
                return
            reserve = sum(sum(ends[i] for i in inside) for inside in list(members.values())[k + 1:])
            for chosen in parts[k]:
                used = sum(nu for _, nu, _ in chosen)
                if used + reserve <= budget:
                    for more in combine(k + 1, budget - used):
                        yield chosen + more

        yield from combine(0, budget)

    def _list_block(self, left, sources, rest, budget, cap=None):
        """The choices for one block of the ends: with the library in C if it can be used, otherwise in Python. The results are the same."""
        if native.available():
            bound = budget if cap is None else min(cap, budget)
            if bound <= native.VALENCE:
                numbers = self._integers(left, sources, rest, bound)
                if numbers is None:
                    return iter(())
                units, used, pairs, multiple, goal, steps = numbers
                if native.fits(len(left), len(used), len(pairs), sum(left), max(map(max, steps)), max(goal), multiple, bound, budget):
                    return self._native_block(left, budget, bound, numbers)
        return self._block(left, sources, rest, budget) if cap is None else self._bounded_block(left, sources, rest, budget, cap)

    def _native_block(self, left, budget, cap, numbers):
        units, used, pairs, multiple, goal, steps = numbers
        known = {}                                         # the fractions s for the integers
        for chosen in native.listing(left, steps, pairs, goal, multiple, cap, budget, self.check):
            if chosen[0] == "ticks":
                self.ticks += chosen[1]
                continue
            result = []
            for column, nu, numerators in chosen:
                s = known.get(numerators)
                if s is None:
                    s = [ZERO] * self.p
                    for v, a in zip(used, numerators):
                        s[v] = a * units[v]
                    known[numerators] = s
                result.append((column, nu, s))
            yield result

    def _integers(self, left, sources, rest, cap):
        """The numbers of ``_bounded_block``: (units g_v, the v with g_v > 0, their pairs, L, the right-hand sides, s_v / g_v); None if there is
        no solution."""
        units = [_common([row[v] for row, n in zip(sources, left) if n]) for v in range(self.p)]
        multiple = lcm(*range(1, cap + 1)) if cap > 1 else 1
        goal, pairs = [], []
        for (v, w), e in zip(self.pairs, rest):
            if not (units[v] and units[w]):
                if e:
                    return None
                continue
            value = e * multiple / (units[v] * units[w])
            if value.q != 1:
                return None
            goal.append(int(value.p))
            pairs.append((v, w))
        used = [v for v in range(self.p) if units[v]]
        place = {v: k for k, v in enumerate(used)}
        pairs = [(place[v], place[w]) for v, w in pairs]
        steps = [[int((row[v] / units[v]).p) if n else 0 for v in used] for row, n in zip(sources, left)]
        return units, used, pairs, multiple, goal, steps

    def _block(self, left, sources, rest, budget):
        size, pairs = len(left), self.pairs
        diagonal = [(q, v) for q, (v, w) in enumerate(pairs) if v == w and rest[q]]
        squares = [[a * a for a in row] for row in sources]

        def largest(left, v):
            """An upper bound of sum s_v^2 / nu, nu >= 2 and nu >= the number of the ends at the vertex."""
            total, once, ends = ZERO, ZERO, 0
            for i in range(size):
                if left[i] and sources[i][v]:
                    ends += left[i]
                    total += left[i] * squares[i][v]
                    once += left[i] * sources[i][v]
            return once * once / 2 if ends <= 2 else total

        def extend(left, rest, chosen, budget):
            self._tick()
            first = next((i for i in range(size) if left[i]), None)
            if first is None:
                if not any(rest):
                    yield chosen
                return
            count = sum(left)
            if count > budget:
                return
            for q, v in diagonal:                          # (sum s)^2 / budget <= sum s^2 / nu <= largest
                total = ZERO
                for i in range(size):
                    if left[i] and sources[i][v]:
                        total += left[i] * sources[i][v]
                if total * total > rest[q] * budget or rest[q] > largest(left, v):
                    return
            for column, s in self._columns(left, first, sources, rest, budget):
                here = sum(column)
                products = [s[v] * s[w] if r else ZERO for r, (v, w) in zip(rest, pairs)]
                lowest, exact = max(2, here), None
                for e, r in zip(products, rest):
                    if e:
                        ratio = e / r
                        exact = ratio
                        if ratio > lowest:
                            lowest = -int((-ratio).floor())
                others = [a - b for a, b in zip(left, column)]
                highest = budget - sum(others)
                if not any(others):                        # the last vertex: its valence is determined
                    if exact is None or exact.q != 1 or not lowest <= exact <= highest:
                        continue
                    values = (int(exact.p),)
                else:
                    for q, v in diagonal:                  # the other ends must be able to give what is left
                        need = rest[q] - largest(others, v)
                        if need > 0:
                            highest = min(highest, int((products[q] / need).floor()))
                    values = range(lowest, highest + 1)
                for nu in values:
                    if chosen:                             # the order of the vertices does not matter
                        before = chosen[-1]
                        if next(i for i in range(size) if before[0][i]) == first and (column, nu) > (before[0], before[1]):
                            continue
                    yield from extend(others, [r - e / nu if e else r for r, e in zip(rest, products)],
                                      chosen + [(column, nu, s)], budget - nu)

        yield from extend(left, rest, [], budget)

    def _bounded_block(self, left, sources, rest, budget, cap):
        """The same as ``_block`` with valences <= ``cap``, in integers.

        Let the numbers s_v be multiples of g_v, and let L be the least common multiple of 1, ..., cap. Then sum s_v s_w / nu = rest_vw
        becomes sum (s_v / g_v)(s_w / g_w)(L / nu) = L rest_vw / (g_v g_w), an equation in integers. In particular the right-hand side has to be
        an integer, which excludes many layers at once. The states without a solution are remembered. ``native/listing.c`` does the same in C.
        """
        size, cap, count = len(left), min(cap, budget), sum(left)
        numbers = self._integers(left, sources, rest, cap)
        if numbers is None:
            return
        units, used, pairs, multiple, goal, steps = numbers
        place = {v: k for k, v in enumerate(used)}
        squares = [[a * a for a in row] for row in steps]
        diagonal = [(q, v) for q, (v, w) in enumerate(pairs) if v == w]
        span, width = range(size), range(len(used))
        radix = [1]                                        # a number for every list of the ends which are left
        for n in left:
            radix.append(radix[-1] * (n + 1))
        parts = [0] + [multiple // nu for nu in range(1, cap + 1)]
        failed = {}

        def largest(ends, v):
            """An upper bound of sum s_v^2 / nu, nu >= 2 and nu >= the number of the ends at the vertex (times 2)."""
            total = once = number = 0
            for i in span:
                n, a = ends[i], steps[i][v]
                if n and a:
                    number += n
                    total += n * squares[i][v]
                    once += n * a
            return once * once if number <= 2 else 2 * total

        def columns(i, first, ends, column, s, bounds):
            """Numbers of the ends joined to one new vertex, at least one of them from the end number ``first``, and s."""
            if i == size:
                yield tuple(column), s
                return
            if i != first:
                yield from columns(i + 1, first, ends, column + [0], s, bounds)
            row = steps[i]
            for m in range(1, ends[i] + 1):
                s = [a + b for a, b in zip(s, row)]
                for (v, w), bound in zip(pairs, bounds):
                    if s[v] * s[w] > bound:
                        return
                yield from columns(i + 1, first, ends, column + [m], s, bounds)

        def extend(ends, code, count, goal, chosen, budget):
            """Yields the choices; returns whether there was one."""
            self._tick()
            if not count:
                if any(goal):
                    return False
                yield chosen
                return True
            if count > budget:
                return False
            first = next(i for i in span if ends[i])
            before = chosen[-1] if chosen and chosen[-1][3] == first else None      # the order of the vertices does not matter
            key = (code, tuple(goal), before and before[:2])
            if failed.get(key, -1) >= budget:
                return False
            good, most = False, min(budget, count * cap)
            for q, v in diagonal:                          # (sum s)^2 / sum nu <= sum s^2 / nu <= largest, sum s^2 / nu >= sum s^2 / cap
                once = total = number = 0
                for i in span:
                    n = ends[i]
                    if n:
                        a = steps[i][v]
                        if a:
                            number += n
                            once += n * a
                            total += n * squares[i][v]
                e = goal[q]
                if (once * once * multiple > e * most or total * multiple > e * cap
                        or 2 * e > (once * once if number <= 2 else 2 * total) * multiple):
                    break
            else:
                scale = min(budget, cap)
                for column, s in columns(first, first, ends, [0] * first, [0] * len(width), [e * scale // multiple for e in goal]):
                    here = sum(column)
                    products = [s[v] * s[w] for v, w in pairs]
                    others, number = [a - b for a, b in zip(ends, column)], count - here
                    low, high = max(2, here), min(cap, budget - number)
                    for e, a in zip(goal, products):
                        if a:
                            low = max(low, -(-a * multiple // e))
                    if number:
                        for q, v in diagonal:              # the other ends must be able to give what is left
                            need = 2 * goal[q] - largest(others, v) * multiple
                            if need > 0:
                                high = min(high, 2 * products[q] * multiple // need)
                    rest_code = code - sum(m * r for m, r in zip(column, radix) if m)
                    for nu in range(low, high + 1):
                        if before is not None and (column, nu) > before[:2]:
                            break
                        part = parts[nu]
                        after = [e - a * part for e, a in zip(goal, products)]
                        if not number and any(after):
                            continue
                        found = yield from extend(others, rest_code, number, after, chosen + [(column, nu, s, first)], budget - nu)
                        good = good or found
            if not good and len(failed) < 300_000:
                failed[key] = budget
            return good

        whole = {v: units[v] for v in used}
        for chosen in extend(left, sum(n * r for n, r in zip(left, radix)), count, goal, [], budget):
            yield [(column, nu, [s[place[v]] * whole[v] if v in place else ZERO for v in range(self.p)]) for column, nu, s, _ in chosen]

    def _columns(self, left, first, sources, rest, budget):
        """Numbers of the ends joined to one new vertex, at least one of them from the end number ``first``, and s.

        Its valence is at most ``budget``, so s_v s_w <= rest_vw * budget; this is tested after every end.
        """
        size, p = len(left), self.p
        bounds = [(v, w, rest[q] * budget) for q, (v, w) in enumerate(self.pairs)]

        def extend(i, column, s):
            if i == size:
                yield tuple(column), s
                return
            if i != first:
                yield from extend(i + 1, column + [0], s)
            source = sources[i]
            for m in range(1, left[i] + 1):
                s = [a + b if b else a for a, b in zip(s, source)]
                for v, w, bound in bounds:
                    if (source[v] or source[w]) and s[v] * s[w] > bound:
                        return
                yield from extend(i + 1, column + [m], s)

        yield from extend(first, [0] * first, [ZERO] * p)

    def _edges(self, g, n, free, target):
        """All the sets of edges inside the new layer (loops included) with the given sum of psi m psi."""
        count, places, terms = len(free), [], []
        for a in range(count):
            for b in range(a, count):
                if not (free[a] and free[b]) or (a == b and free[a] < 2):
                    continue
                x, y = g.psi[n + a], g.psi[n + b]
                term = [2 * x[v] * x[w] if a == b else x[v] * y[w] + y[v] * x[w] for v, w in self.pairs]
                if all(e <= t for e, t in zip(term, target)):
                    places.append((a, b))
                    terms.append(term)
        units = [lcm(int(t.q), *(int(term[q].q) for term in terms)) for q, t in enumerate(target)]        # integers instead of fractions
        kept = [q for q, t in enumerate(target) if t]      # if t = 0, all the terms are 0, too
        terms = [[int((term[q] * units[q]).p) for q in kept] for term in terms]
        target = [int((target[q] * units[q]).p) for q in kept]
        reach = [[0] * len(target)]                     # the largest sum of the terms from the place c on
        for (a, b), term in zip(reversed(places), reversed(terms)):
            most = free[a] // 2 if a == b else min(free[a], free[b])
            reach.append([t + most * e for t, e in zip(reach[-1], term)])
        reach.reverse()

        def extend(c, free, target, chosen):
            self._tick()
            if not any(target):                            # all the terms are positive: no more edges
                yield chosen, free
                return
            for t, e in zip(target, reach[c]):
                if t > e:
                    return
            a, b = places[c]
            yield from extend(c + 1, free, target, chosen)
            most = free[a] // 2 if a == b else min(free[a], free[b])
            for m in range(1, most + 1):
                target = [t - e for t, e in zip(target, terms[c])]
                if min(target) < 0:
                    return
                free = free[:]
                free[a] -= 1
                free[b] -= 1
                yield from extend(c + 1, free, target, chosen + [(a, b, m)])

        yield from extend(0, free, target, [])

    def _final(self, g):
        """Phi_vw(k) for all k up to ``last``."""
        first = [tuple(fmpq(m, g.nu[x]) for m in g.roots[x]) for x in range(len(g.nu))]
        psi = first
        for k in range(self.last + 1):
            for v, w in self.pairs:
                total = ZERO
                for x, row in enumerate(psi):
                    if row[v] and first[x][w]:
                        total += g.nu[x] * row[v] * first[x][w]
                if total != self.phi[v, w](k):
                    self.difference = (k, v, w, total)
                    return False
            psi = self._advance(g, psi)
        return True

    # -- repetitions -------------------------------------------------------------
    def _repeated(self, g, n, ends, stage, node):
        """Was a partial graph isomorphic to this one (the found vertices being fixed) considered before? ``node`` is its record."""
        size = len(g.nu)
        ends = [0] * n + list(ends)
        color = [hash((g.nu[x], g.roots[x], g.layer[x], ends[x])) for x in range(size)]
        kinds = len(set(color))
        while True:
            color = [hash((color[x], tuple(sorted((color[y], m, x == y) for y, m in g.near[x].items())))) for x in range(size)]
            now = len(set(color))
            if now == kinds:
                break
            kinds = now
        key = (stage, tuple(sorted(color)))
        bucket = self.seen.setdefault(key, [])
        record = (color, g.near, (g.nu, g.roots, g.layer, ends))
        node.same = next((before for other, before in bucket if _isomorphic(record, other)), None)
        if node.same is not None:
            self.repeated += 1
            return True
        bucket.append((record, node))
        return False


def _common(numbers):
    """The largest rational number of which all the given ones are multiples (0 if all of them are 0)."""
    top, bottom = 0, 1
    for e in numbers:
        p, q = int(e.p), int(e.q)
        top, bottom = gcd(top * q, p * bottom), bottom * q
        shorter = gcd(top, bottom) or 1
        top, bottom = top // shorter, bottom // shorter
    return fmpq(top, bottom)


def _isomorphic(first, second):
    """Isomorphism of two colored graphs with equal multisets of colors (an exact test, by backtracking)."""
    color1, near1, data1 = first
    color2, near2, data2 = second
    size = len(color1)
    same = {}
    for y in range(size):
        same.setdefault(color2[y], []).append(y)
    order, placed = [], set()
    for start in sorted(range(size), key=lambda x: len(same.get(color1[x], ()))):      # neighbors after neighbors
        stack = [start]
        while stack:
            x = stack.pop()
            if x not in placed:
                placed.add(x)
                order.append(x)
                stack.extend(y for y in near1[x] if y not in placed)
    image, used = {}, set()

    def fits(x, y):
        if any(d1[x] != d2[y] for d1, d2 in zip(data1, data2)) or len(near1[x]) != len(near2[y]):
            return False
        if near1[x].get(x, 0) != near2[y].get(y, 0):
            return False
        return all(near2[y].get(image[z], 0) == m for z, m in near1[x].items() if z in image)

    position = 0
    options = [iter(same.get(color1[order[0]], ()))] if size else []
    while options:
        x = order[position]
        if x in image:
            used.discard(image.pop(x))
        y = next((y for y in options[-1] if y not in used and fits(x, y)), None)
        if y is None:
            options.pop()
            position -= 1
            continue
        image[x] = y
        used.add(y)
        if position == size - 1:
            return True
        position += 1
        options.append(iter(same.get(color1[order[position]], ())))
    return size == 0
