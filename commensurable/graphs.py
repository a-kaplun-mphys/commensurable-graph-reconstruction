"""Metric graphs with commensurable lengths, the discrete model and the response (direct problem).

A graph is a list of edges ``(a, b, n)`` with integer lengths n >= 1 (in units of the step h). Loops and
parallel edges are allowed. The boundary vertices are the vertices of valence one.
"""
from fractions import Fraction
from math import gcd

from flint import fmpq

from .exact import QNumber, parse_number


class GraphError(ValueError):
    pass


# ---------------------------------------------------------------------- lengths
def parse_length(text):
    """Exact positive length: 2, 3.3, 57/10, sqrt(2), 3√5/2."""
    try:
        value = parse_number(str(text).strip().replace(",", "."))
    except (ValueError, ZeroDivisionError, TypeError, SyntaxError):
        raise GraphError(f"'{text}' is not an exact number such as 2, 3.3, 57/10 or 3*sqrt(2).")
    if value <= 0:
        raise GraphError("Lengths must be positive.")
    return value


def common_step(lengths):
    """The largest h with all lengths in h*N, and the integers length/h."""
    first = lengths[0]
    ratios = []
    for length in lengths:
        ratio = length / first
        if isinstance(ratio, QNumber):
            raise GraphError("The lengths are not commensurable: the ratio of two of them is irrational. "
                             "For such lengths use the program Metric Graph Propagation.")
        ratios.append(Fraction(ratio))
    num, den = 0, 1
    for ratio in ratios:
        den = den * ratio.denominator // gcd(den, ratio.denominator)
    for ratio in ratios:
        num = gcd(num, int(ratio * den))
    unit = Fraction(num, den)
    return first * unit, [int(ratio / unit) for ratio in ratios]


# ---------------------------------------------------------------------- combinatorics
def valences(edges):
    count = {}
    for a, b, _ in edges:
        count[a] = count.get(a, 0) + 1
        count[b] = count.get(b, 0) + 1
    return count


def boundary_of(edges):
    """Vertices of valence one in the order of their appearance (natural order of the names)."""
    count = valences(edges)
    return sorted((v for v in count if count[v] == 1), key=_natural)


def _natural(name):
    digits = "".join(ch for ch in str(name) if ch.isdigit())
    return (str(name).rstrip("0123456789"), int(digits) if digits else -1, str(name))


BOUNDARY, INTERIOR = "boundary", "interior"


def type_errors(edges, types):
    """The vertices whose given type does not agree with the valence: {name: explanation}. ``types``: {name: type}."""
    count, out = valences(edges), {}
    for v, kind in types.items():
        n = count.get(v, 0)
        if n == 0:
            out[v] = f"{v} is {'a boundary' if kind == BOUNDARY else 'an interior'} vertex, but it has no edges."
        elif kind == BOUNDARY and n != 1:
            out[v] = f"{v} is a boundary vertex and must have exactly one edge, but its valence is {n}."
        elif kind == INTERIOR and n == 1:
            out[v] = f"{v} is an interior vertex, but it has only one edge: a vertex of valence 1 is a boundary vertex."
    return out


def check(edges, types=None):
    """Raises GraphError if the graph does not belong to the class of the article, or if a vertex has not the type given in ``types``."""
    wrong = list(type_errors(edges, types or {}).values())
    if wrong:
        raise GraphError("\n".join(wrong[:8] + ([f"… and {len(wrong) - 8} more."] if len(wrong) > 8 else [])))
    if not edges:
        raise GraphError("The graph has no edges.")
    neighbours = {}
    for a, b, _ in edges:
        neighbours.setdefault(a, set()).add(b)
        neighbours.setdefault(b, set()).add(a)
    start = next(iter(neighbours))
    seen, stack = {start}, [start]
    while stack:
        for w in neighbours[stack.pop()] - seen:
            seen.add(w)
            stack.append(w)
    if len(seen) != len(neighbours):
        raise GraphError("The graph is not connected.")
    count = valences(edges)
    if 1 not in count.values():
        raise GraphError("The graph has no boundary vertices (vertices of valence one).")
    if max(count.values()) < 3:
        raise GraphError("The graph is a single edge. At least one vertex of valence three or more is needed.")


def erase_valence_two(edges):
    """The same metric graph without vertices of valence two (they are transparent for Kirchhoff conditions)."""
    edges = [tuple(e) for e in edges]
    while True:
        count = valences(edges)
        for v in count:
            if count[v] != 2:
                continue
            at = [e for e in edges if v in e[:2]]
            if len(at) != 2:            # a loop with nothing else: cannot happen for connected graphs with a boundary
                continue
            for e in at:
                edges.remove(e)
            ends = [e[1] if e[0] == v else e[0] for e in at]
            edges.append((ends[0], ends[1], at[0][2] + at[1][2]))
            break
        else:
            return edges


def subdivide(edges):
    """Unit edges (a, b); the inner point number j of the edge i is the tuple (i, j)."""
    unit = []
    for i, (a, b, n) in enumerate(edges):
        points = [a] + [(i, j) for j in range(1, n)] + [b]
        unit += list(zip(points, points[1:]))
    return unit


def core(edges):
    """Edges of the largest subgraph with all valences >= 2 (empty for a tree)."""
    edges = list(edges)
    while True:
        count = valences(edges)
        rest = [e for e in edges if count[e[0]] > 1 and count[e[1]] > 1]
        if len(rest) == len(edges):
            return rest
        edges = rest


def hidden_vertices(edges):
    """Branching vertices of the core without an edge outside the core. Empty list: the graph is accessible."""
    edges = erase_valence_two(edges)
    inner = core(edges)
    total, inside = valences(edges), valences(inner)
    return sorted((v for v in inside if total[v] >= 3 and total[v] == inside[v]), key=_natural)


def signature(edges):
    """Equal for isometric graphs; only graphs with equal signatures have to be compared by ``isometry``."""
    edges = erase_valence_two(edges)
    count = valences(edges)
    return tuple(sorted((n, a == b, *sorted((count[a], count[b]))) for a, b, n in edges))


def isometry(first, second):
    """An isometry fixing the boundary: dictionary vertex -> vertex, or None. Valence-two vertices are erased."""
    first, second = erase_valence_two(first), erase_valence_two(second)
    if len(first) != len(second) or sorted(e[2] for e in first) != sorted(e[2] for e in second):
        return None
    if set(boundary_of(first)) != set(boundary_of(second)):
        return None

    def table(edges):
        out = {}
        for a, b, n in edges:
            for x, y in {(a, b), (b, a)}:
                out.setdefault(x, {}).setdefault(y, []).append(n)
        for row in out.values():
            for lengths in row.values():
                lengths.sort()
        return out

    one, two = table(first), table(second)
    if len(one) != len(two):
        return None
    signature = lambda t, v: sorted((w == v, tuple(x)) for w, x in t[v].items())
    order, mapping = [], {}
    for v in boundary_of(first):
        mapping[v] = v
    if any(signature(one, v) != signature(two, v) for v in mapping):
        return None
    queue = list(mapping)
    seen = set(queue)
    for v in queue:
        for w in one[v]:
            if w not in seen:
                seen.add(w)
                queue.append(w)
                order.append(w)

    def consistent(v, image):
        if one[v].get(v, []) != two[image].get(image, []):
            return False
        for w, x in mapping.items():
            if one[v].get(w, []) != two[image].get(x, []):
                return False
        return True

    def extend(k):
        if k == len(order):
            return True
        v = order[k]
        for image in two:
            if image in mapping.values() or signature(one, v) != signature(two, image):
                continue
            if consistent(v, image):
                mapping[v] = image
                if extend(k + 1):
                    return True
                del mapping[v]
        return False

    if not all(one[v].get(w, []) == two[v].get(w, []) for v in mapping for w in mapping):
        return None
    return dict(mapping) if extend(0) else None


# ---------------------------------------------------------------------- response
def pulses(edges, boundary, count, check=lambda: None):
    """Response pulses M[j][g2, g] (source g, receiver g2) for j < count; the pulse j comes at the time (j+1)h.

    Kirchhoff conditions: reflection 2/valence - 1, transmission 2/valence; Dirichlet conditions on the
    boundary: reflection -1. Exact rational numbers. ``check`` is called at every step; it may raise an exception.
    """
    directed = []
    for a, b in subdivide(edges):
        directed += [(a, b), (b, a)]
    leaving = {}
    for j, (a, _) in enumerate(directed):
        leaving.setdefault(a, []).append(j)
    state = {g: {leaving[g][0]: fmpq(1)} for g in boundary}
    zero = fmpq(0)
    ends = set(boundary)
    out = []
    for _ in range(count):
        check()
        row = {}
        for g in boundary:
            now = state[g]
            for g2 in boundary:
                x = now.get(leaving[g2][0] ^ 1, zero)
                row[g2, g] = Fraction(int(x.p), int(x.q))
            total, incoming = {}, {}
            for j, x in now.items():
                v = directed[j][1]
                total[v] = total.get(v, zero) + x
                incoming.setdefault(v, []).append((j ^ 1, x))
            new = {}
            for v, s in total.items():
                if v in ends:
                    for j, x in incoming[v]:
                        new[j] = -x
                    continue
                if s:
                    t = 2 * s / len(leaving[v])
                    for j in leaving[v]:
                        new[j] = t
                for j, x in incoming[v]:
                    new[j] = new.get(j, zero) - x
            state[g] = {j: x for j, x in new.items() if x}
        out.append(row)
    return out


def pulse_count(steps):
    """Number of pulses with times in (0, 2|Omega| + h]: they determine the vertex space."""
    return 2 * steps + 1
