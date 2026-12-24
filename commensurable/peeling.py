"""Leaf peeling (S. Avdonin, P. Kurasov, Inverse problems for quantum trees, 2008) for edges which are multiples of h.

The second method of the program; the vertex space is not used. The response is a matrix of power series in z, where z is the
delay by the time h:

    B(z) = sum_j M_j z^(j+1),        S(z) = B (I - B)^(-1).

B contains the reflections at the boundary (Dirichlet conditions), S is the scattering matrix: the waves which come back if they
leave the graph freely at its boundary vertices.

Leaves.  The first return S_gg = (2/nu - 1) z^(2l) + ... gives the length l of the boundary edge at g and the valence nu of its
    end. The boundary edges at g and g' have a common end if and only if S_gg' = (2/nu) z^(l+l') + ...
Peeling. A sheaf is a vertex x all of whose edges except one are boundary edges. Let l be the length of one of them,
    u = 1 + z^(-2l) S_gg the wave at x, c_o = z^(-l) S_go for the other boundary vertices o, q = nu/2 - 1 and D = 1/(1 - q u). The
    graph without the sheaf has the boundary vertex x instead of the vertices of the sheaf, and its scattering matrix is

        S_xx = ((q + 1) u - 1) D,      S_xo = c_o D,      S_oo' + q c_o c_o' D.

Core.    A tree is found completely. If there are cycles, the peeling stops at the core: every vertex reached has at least two edges
    which are not found. Let W be the matrix of the waves at these vertices, W_vw = delta_vw + z^(-l_v - l_w) S. Then
    T = z^(-1)(1 - z^2)(diag(nu/2) - W^(-1)) + z diag(o) describes the pulses through the part which is not found: T(0) are
    the numbers of the edges of length h between the vertices reached, and the rest is sum_k F_vw(k) (z/(1 + z^2))^(k+1), with the numbers
    F of the article. So Steps 3 and 4 of the article can go on from here.
"""
import time
from dataclasses import dataclass, field
from math import comb

from flint import fmpq_mat, fmpq_poly, nmod_mat

from .solver import State, continue_from
from .space import _PRIME, Q, text, to_flint

ONE = fmpq_poly([1])
SHORT = "The response is given on a too short time interval: more pulses are needed."


# ---------------------------------------------------------------------- power series
def inverse(p, order):
    """1/p modulo z^order."""
    out, known = fmpq_poly([1 / p[0]]), 1
    while known < order:
        known = min(2 * known, order)
        out = (out * (2 - (p.truncate(known) * out).truncate(known))).truncate(known)
    return out


def inverse_matrix(matrix, order, check=lambda: None):
    """The inverse of a symmetric matrix of power series modulo z^order; at z = 0 it is diagonal and invertible.

    Every row and column is swept once; only one half of the matrix is computed.
    """
    size = range(len(matrix))
    a = [list(row) for row in matrix]
    for k in size:
        check()
        pivot = inverse(a[k][k], order)
        line = [a[min(i, k)][max(i, k)] for i in size]
        moved = [e.mul_low(pivot, order) if i != k and e != 0 else fmpq_poly([0]) for i, e in enumerate(line)]
        for i in size:
            if i != k and line[i] != 0:
                for j in range(i, len(a)):
                    if j != k and line[j] != 0:
                        a[i][j] = a[i][j] - moved[i].mul_low(line[j], order)
        for i in size:
            a[min(i, k)][max(i, k)] = moved[i]
        a[k][k] = -pivot
    return [[-a[min(i, j)][max(i, j)] for j in size] for i in size]


def first_term(p):
    """(power, coefficient) of the first term which is not zero, or None."""
    return next(((k, e) for k, e in enumerate(p.coeffs()) if e != 0), None)


def shift(p, power, order):
    """z^(-power) p modulo z^order."""
    return p.right_shift(power).truncate(order)


# ---------------------------------------------------------------------- what is found
@dataclass(eq=False)
class Leaf:
    """A boundary edge of the present graph: of the given one, or the edge left from a sheaf which was peeled off."""
    name: str
    origin: int = None        # the number of the vertex where it begins; None: a boundary vertex of the given graph
    place: int = None         # then: its number in the boundary
    length: int = 0
    vertex: int = None        # the number of the vertex where it ends


@dataclass
class Peeling:
    """The record of the method."""
    order: int = 0            # S is known modulo z^order
    first: dict = field(default_factory=dict)       # the scattering matrix of the given graph
    leaves: list = field(default_factory=list)      # the boundary edges of the given graph
    sheaves: list = field(default_factory=list)     # the sheaves which were peeled off, one after another
    core: dict = None         # the last recalculation, for the core
    seconds: float = 0.0      # the time of the peeling


@dataclass
class Sheaf:
    """One peeling."""
    vertex: int
    leaves: list              # the leaves removed
    wave: object              # u
    factor: object            # D
    leaf: Leaf                # the new leaf
    others: list
    row: dict                 # the row of the new scattering matrix for the new leaf
    order: int                # its precision
    equal: bool               # do all the leaves of the sheaf give the same wave u?


class Frame:
    """What the state needs instead of the vertex space."""

    def __init__(self, boundary):
        self.boundary, self.c, self.N, self.uu = list(boundary), [None] * len(boundary), 0, Q(0)


class PeelState(State):
    """Found vertices; their numbers are used instead of vectors."""

    def vertex(self, nu):
        """A new vertex of the valence nu, all of its edges being open."""
        i = len(self.v)
        self.v.append(i)
        self.nu.append(Q(nu))
        self.op.append(Q(nu))
        self.z.append(None)
        self.came.append(None)
        branching = sum(1 for n in self.nu[:-1] if n > 2)
        self.names.append(f"x{branching + 1}" if nu > 2 else f"p{len(self.v) - branching}")
        self.S.uu += nu
        return i

    def join(self, i, j, count=1):
        """``count`` edges of length h between two vertices (for a loop: its two ends)."""
        self.links.append((i, j, count))
        self.op[i] -= count
        if i != j:
            self.op[j] -= count

    def draw(self, leaf, new):
        """The points of a leaf; ``new``: the valence of its end if this is a new vertex, otherwise None."""
        here = leaf.origin
        for k in range(leaf.length):
            last = k == leaf.length - 1
            if last and new is None:
                there = leaf.vertex
            else:
                there = self.vertex(new if last else 2)
            if here is None:                                    # the boundary vertex itself is not in the list
                self.S.c[leaf.place] = there
                self.op[there] -= 1
            else:
                self.join(here, there)
            here = there
        leaf.vertex = here


class Passage:
    """The numbers Phi of the core; the same interface as ``solver._Pulses``."""

    def __init__(self, active, values):
        self.active, self.values = active, values

    def matrix(self, k):
        return self.values[k]

    def between(self, a, b):
        return lambda k: self.values[k][a][b]

    def passage_numbers(self, count):
        size = range(len(self.active))
        return {(self.active[a], self.active[b]): [self.values[k][a][b] * 2 ** (k + 1) for k in range(count)]
                for a in size for b in size if a <= b}


# ---------------------------------------------------------------------- the method
def scattering_matrix(pulses, boundary, check=lambda: None):
    """S modulo z^order as a dictionary (i, j) -> power series, and the order."""
    order, size = len(pulses) + 1, range(len(boundary))
    B = [[fmpq_poly([Q(0)] + [to_flint(row[a, b]) for row in pulses]) for b in boundary] for a in boundary]
    inverted = inverse_matrix([[(ONE if i == j else 0) - B[i][j] for j in size] for i in size], order, check)
    return {(i, j): inverted[i][j] - (1 if i == j else 0) for i in size for j in size}, order      # (I - B)^(-1) - I


def _read(S, leaf, leaves):
    """Length of a leaf, the valence of its end, and the leaves which end at the same vertex."""
    term = first_term(S[leaf, leaf])
    if term is None:
        raise ValueError(SHORT)
    power, value = term
    nu = 2 / (1 + value) if value != -1 else Q(0)
    if power % 2 or nu.q != 1 or nu < 3:
        raise ValueError(f"The first return at {leaf.name}, {text(value)} at the time {power}h, is not that of a vertex of a Kirchhoff graph.")
    leaf.length = power // 2
    same = []
    for other in leaves:
        if other is not leaf and other.length and S[leaf, other][leaf.length + other.length] != 0:
            if S[leaf, other][leaf.length + other.length] != 2 / nu:
                raise ValueError(f"The first arrivals at {leaf.name} and {other.name} contradict each other.")
            same.append(other)
    return int(nu.p), same


def peel(run_pulses, boundary, measure=str, control=None, stats=None, record=None):
    """Generator of the graphs with the given response, as ``solver.solve``; the first part is the leaf peeling."""
    started = time.time()
    log = record.peeling = Peeling()
    control.check("Leaf peeling: the scattering matrix")
    first, order = scattering_matrix(run_pulses, boundary, control.check)
    leaves = [Leaf(g, place=k) for k, g in enumerate(boundary)]
    S = {(leaves[i], leaves[j]): e for (i, j), e in first.items()}
    log.first, log.order, log.leaves = first, order, leaves[:]
    state = PeelState(Frame(boundary), measure)
    lines = ["The response with the reflections at the boundary taken out is the scattering matrix S. Its first terms show the boundary edges."]
    for leaf in leaves:
        nu, same = _read(S, leaf, leaves)
        if same:
            leaf.vertex = same[0].vertex
            if int(state.nu[leaf.vertex].p) != nu:
                raise ValueError(f"The first returns at {leaf.name} and {same[0].name} give different valences of one vertex.")
        state.draw(leaf, None if same else nu)
        lines.append(f"{leaf.name}: the first return {text(S[leaf, leaf][2 * leaf.length])} at the time {measure(2 * leaf.length)}. So the edge "
                     f"has the length {measure(leaf.length)}, and its end {state.names[leaf.vertex]} the valence {nu}.")
    for x in range(len(state.v)):
        at = [leaf.name for leaf in leaves if leaf.vertex == x]
        if len(at) > 1:
            lines.append(f"{', '.join(at)} have the common end {state.names[x]}: the first pulses between them have the amplitude 2/ν = "
                         f"{text(2 / state.nu[x])}.")
    record.state = state
    state.record("S", "The boundary edges", lines, times=True)
    while True:
        control.check()
        if any(o < 0 for o in state.op):
            raise ValueError("More boundary edges at a vertex than its valence allows: the data are not those of a Kirchhoff graph.")
        x = next((x for x, o in enumerate(state.op) if o == 1), None)
        if x is None:
            break
        control.check(f"Leaf peeling: {len(log.sheaves) + 1}. sheaf")
        S, order, leaves = _peel_sheaf(state, S, order, leaves, x, log, control)
        stats.peeled += 1
    if not any(state.op):                                      # everything is found
        if any(state.S.c[k] is None for k in range(len(boundary))):
            raise ValueError("The data are not those of a connected graph.")
        log.seconds = time.time() - started
        yield state
        return
    yield from _core(state, S, order, leaves, log, control, stats, record, started)


def _peel_sheaf(state, S, order, leaves, x, log, control):
    """Removes the sheaf at x; the data are recalculated for the smaller graph."""
    nu, measure = state.nu[x], state.measure
    removed = [leaf for leaf in leaves if leaf.vertex == x]
    others = [leaf for leaf in leaves if leaf.vertex != x]
    leaf = min(removed, key=lambda e: e.length)
    new_order = order - 2 * leaf.length
    wave = 1 + shift(S[leaf, leaf], 2 * leaf.length, new_order)
    equal = all((1 + shift(S[e, e], 2 * e.length, order - 2 * e.length)
                 - wave).truncate(max(0, order - 2 * e.length)) == 0 for e in removed)
    if not equal:
        raise ValueError(f"The leaves at {state.names[x]} give different waves: the data are not those of a Kirchhoff graph.")
    q = nu / 2 - 1
    factor = inverse(ONE - q * wave, new_order)
    fresh = Leaf(state.names[x], origin=x)
    new = {(fresh, fresh): (nu / 2 * wave - 1).mul_low(factor, new_order)}
    row = {e: shift(S[leaf, e], leaf.length, new_order) for e in others}
    for e in others:
        new[fresh, e] = new[e, fresh] = row[e].mul_low(factor, new_order)
    for k, a in enumerate(others):
        control.check()
        for b in others[k:]:
            new[a, b] = new[b, a] = (S[a, b].truncate(new_order) + q * new[fresh, a].mul_low(row[b], new_order)).truncate(new_order)
    leaves = others + [fresh]
    valence, same = _read(new, fresh, leaves)
    if same:
        fresh.vertex = same[0].vertex
        if state.nu[fresh.vertex] != valence:
            raise ValueError(f"The data at {state.names[fresh.vertex]} contradict each other.")
    state.draw(fresh, None if same else valence)
    end = state.names[fresh.vertex]
    lines = [f"The sheaf at {state.names[x]}: all its {text(nu)} edges except one are known ({', '.join(e.name for e in removed)}). They are removed, "
             f"and {state.names[x]} becomes a boundary vertex of the smaller graph.",
             "The scattering matrix is recalculated for the smaller graph.",
             f"Its first return at {fresh.name} is {text(new[fresh, fresh][2 * fresh.length])} at the time {measure(2 * fresh.length)}: the edge has "
             f"the length {measure(fresh.length)} and ends at a vertex of valence {valence}."]
    if same:
        lines.append(f"The first pulses between {fresh.name} and {', '.join(e.name for e in same)} have the amplitude 2/ν: the edge ends at {end}, "
                     "a vertex found before.")
    log.sheaves.append(Sheaf(x, removed, wave, factor, fresh, others, {e: new[fresh, e] for e in leaves}, new_order, equal))
    state.record("Q", f"Peeling the sheaf at {state.names[x]}: edge {state.names[x]} – {end} of length {measure(fresh.length)}", lines, times=True)
    return new, new_order, leaves


def _passage_series(T, count):
    """F(k), k < count, from the series sum_k F(k) (z/(1+z^2))^(k+1): [y^m] z^n = n/m C(m, (m-n)/2) for y = z/(1+z^2)."""
    table = fmpq_mat(count, count, [Q(n * comb(m, (m - n) // 2), m) if n <= m and (m - n) % 2 == 0 else Q(0)
                                    for m in range(1, count + 1) for n in range(1, count + 1)])
    rows = fmpq_mat(count, len(T), [p[n] for n in range(1, count + 1) for p in T])
    return (table * rows).tolist()


def _sum_of_valences(values):
    """The sum of the valences of the vertices which are not found: ||1_X||^2 = <(I - A_X)^(-2) z, z>, z = sum of z_v.

    t(k) = <A_X^k z, z> = sum_vw Phi_vw(k); the operator is considered in the basis z, A_X z, A_X^2 z, ...
    """
    t = [sum((e for row in matrix for e in row), Q(0)) for matrix in values]
    size = len(t) // 2
    residues = [int(e.p) * pow(int(e.q), -1, _PRIME) % _PRIME for e in t]
    rank = nmod_mat(size, size, [residues[i + j] for i in range(size) for j in range(size)], _PRIME).rank()
    gram = fmpq_mat(rank, rank, [t[i + j] for i in range(rank) for j in range(rank)])
    moved = fmpq_mat(rank, rank, [t[i + j + 1] for i in range(rank) for j in range(rank)])
    # (G - G_1) x = G e_0, then ||x||^2
    x = (gram - moved).solve(fmpq_mat(rank, 1, [gram[i, 0] for i in range(rank)]))
    return (x.transpose() * gram * x)[0, 0], rank


def _core(state, S, order, leaves, log, control, stats, record, started):
    """The recalculation for the core, and the rest of the procedure."""
    names, measure = state.names, state.measure
    contact = [x for x, o in enumerate(state.op) if o > 0]
    control.check(f"The core: {len(contact)} vertices with open edges")
    chosen = [min((leaf for leaf in leaves if leaf.vertex == x), key=lambda e: e.length) for x in contact]
    size = range(len(contact))
    order -= 2 * max(leaf.length for leaf in chosen)
    W = [[(ONE if a == b else 0) + shift(S[chosen[a], chosen[b]], chosen[a].length + chosen[b].length, order) for b in size] for a in size]
    inverted = inverse_matrix(W, order, control.check)
    before = [state.op[x] for x in contact]
    z = fmpq_poly([0, 1])
    T = [[((1 - z * z) * ((state.nu[contact[a]] / 2 if a == b else 0) - inverted[a][b])).right_shift(1).truncate(order - 1)
          + (before[a] * z if a == b else 0) for b in size] for a in size]
    direct = {}
    for a in size:
        for b in size:
            m = T[a][b][0]
            if m.q != 1 or m < 0 or (a == b and int(m.p) % 2):
                raise ValueError(f"The number of the edges between {names[contact[a]]} and {names[contact[b]]} would be {text(m)}: the data are "
                                 "not those of a Kirchhoff graph.")
            if m and a <= b:
                direct[contact[a], contact[b]] = int(m.p)
    for (x, y), m in direct.items():
        state.join(x, y, m)
    if any(o < 0 for o in state.op):
        raise ValueError("More edges at a vertex than its valence allows: the data are not those of a Kirchhoff graph.")
    active = [x for x in contact if state.op[x] > 0]
    count = order - 2
    numbers = _passage_series([p for row in T for p in row], count)
    place = [contact.index(x) for x in active]
    values = [[[numbers[k][a * len(contact) + b] / 2 ** (k + 1) for b in place] for a in place] for k in range(count)]
    state.contact = contact[:]
    lines = ["Leaf peeling ends here: every vertex reached has at least two edges which are not found. What is left is the core with the "
             "cycles.", "Vertices reached, with the numbers of their open edges: " + ", ".join(f"{names[x]}: {text(o)}" for x, o in zip(contact, before)) + ".",
             "The recalculated data give the pulses between them through the core."]
    if direct:
        lines.append(f"Edges of length {measure(1)} between them: " + ", ".join(
            (f"loop at {names[x]}" if x == y else f"{names[x]}–{names[y]}") + (f" ({n} times)" if n > 1 else "")
            for (x, y), m in direct.items() for n in (m // 2 if x == y else m,)) + ".")
    log.core = {"contact": contact, "leaves": chosen, "order": order, "waves": W, "T": T, "direct": direct, "open": before, "rank": 0, "left": Q(0)}

    def lengths(left):
        """The sentence about the part which is found: every edge of length h not found has two ends in the core."""
        rest, whole = int(((left + sum(before, Q(0))) / 2).p), int(((state.S.uu + len(state.S.boundary)) / 2).p)
        log.core["found"], log.core["whole"] = whole - rest, whole
        return f"Found by leaf peeling: the length {measure(whole - rest)} of {measure(whole)}."

    if not active:
        lines += ["There are no other edges.", lengths(Q(0))]
        state.record("K", "The core", lines, times=True)
        log.seconds = time.time() - started
        yield state
        return
    left, rank = _sum_of_valences(values)
    if left.q != 1 or left < 0 or len(values) < left:
        raise ValueError(SHORT)
    log.core["left"], log.core["rank"] = left, rank
    state.S.uu += left                                         # now the sum of all the valences
    state.S.N = rank
    lines.append(f"The sum of the valences of the points in the core which are not found is {text(left)}. This gives the total length.")
    lines.append(lengths(left))
    lines.append("From here on Steps 3 and 4 of the article are used.")
    state.record("K", "The core", lines, times=True)
    pulses = Passage(active, values)
    log.seconds = time.time() - started
    # Lemma 6.2 cannot be used, because the dimension N is not known here. But the valences are at least 2, so two different unknown parts have
    # together at most ``left`` vertices; the difference of their numbers Phi satisfies a recurrence of this order, and the first ``left`` numbers are enough
    yield from continue_from(state, active, pulses, int(left.p) - 1, control, stats, record)
