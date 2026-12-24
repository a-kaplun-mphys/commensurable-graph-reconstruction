"""Numerical checks of the statements of the article on examples and on random graphs.

    python article/statements.py

Exact arithmetic where the statement is about the pulses; double precision (numpy) for the eikonals and for the waves with a
potential. Every function checks one statement and prints one line. These are checks and not proofs.
"""
from fractions import Fraction
from itertools import permutations, product

import numpy as np

from common import generator, is_simple, random_kirchhoff_graph

from commensurable import graphs
from commensurable.examples import EXAMPLES
from commensurable.random_graphs import random_graph
from commensurable.procedure import Run, from_graph, load_edges, reconstruct
from commensurable.space import VertexSpace

EPS = 1e-7


def whole(data):
    return [(a, b, int(n)) for a, b, n in load_edges(data)]


def sample():
    source = generator(3)
    examples = [whole(EXAMPLES[name]) for name in ("main", "three")]
    return examples + [random_kirchhoff_graph(source, *n) for n in ((3, 3, 2, 3), (4, 3, 2, 3), (4, 2, 4, 3), (4, 4, 1, 3), (5, 3, 3, 2), (5, 4, 2, 2))]


class Model:
    """Section 3.2: the directed edges, J, Q, U, the generators and the orthonormal vectors beta_{gamma, n}."""

    def __init__(self, edges):
        self.unit, self.boundary = graphs.subdivide(edges), graphs.boundary_of(edges)
        directed = [d for a, b in self.unit for d in ((a, b), (b, a))]
        self.size, self.leaving = len(directed), {}
        for i, (a, _) in enumerate(directed):
            self.leaving.setdefault(a, []).append(i)
        one = np.eye(self.size)
        self.J = np.zeros((self.size, self.size))
        self.Q = np.zeros((self.size, self.size))
        for i in range(self.size):
            self.J[i ^ 1, i] = 1
        for v, out in self.leaving.items():
            for i in out:
                for j in out:
                    self.Q[i, j] = -1 if v in self.boundary else 2 / len(out) - (i == j)
        self.U = self.Q @ self.J
        self.start = {g: one[self.leaving[g][0]] for g in self.boundary}
        self.inner = [v for v in self.leaving if v not in self.boundary]
        self.alpha = {v: sum(one[i] for i in self.leaving[v]) / len(self.leaving[v]) for v in self.inner}

    def generators(self, g, count):
        out, x = [], self.start[g]
        for _ in range(count):
            out += [x, self.J @ x]
            x = self.U @ x
        return out

    def basis(self, g):
        """beta_{g, 0}, beta_{g, 1}, ... up to signs: every next direction is given by J or Q applied to the last vector."""
        out, k = [self.start[g]], 0
        while True:
            y = (self.J if k % 2 == 0 else self.Q) @ out[-1]
            for _ in range(2):
                for z in out:
                    y = y - (y @ z) * z
            if np.linalg.norm(y) < EPS:
                return np.array(out)
            out.append(y / np.linalg.norm(y))
            k += 1


def span(vectors, size):
    if not len(vectors):
        return np.zeros((size, size))
    u, s, _ = np.linalg.svd(np.array(vectors).T, full_matrices=False)
    u = u[:, s > 1e-8 * s[0]]
    return u @ u.T


def distances(edges, g):
    near, boundary = {}, set(graphs.boundary_of(edges))
    for a, b in graphs.subdivide(edges):
        near.setdefault(a, []).append(b)
        near.setdefault(b, []).append(a)
    out, wave = {g: 0}, [g]
    for x in wave:
        for y in near[x] if x == g or x not in boundary else ():
            if y not in out:
                out[y] = out[x] + 1
                wave.append(y)
    return out


def proposition_2(edges):
    """The inner products of the generators are the pulses."""
    model, count = Model(edges), 8
    pulse = graphs.pulses(edges, model.boundary, 2 * count)
    for g in model.boundary:
        for f in model.boundary:
            w, z = model.generators(g, count), model.generators(f, count)
            for i in range(count):
                for k in range(count):
                    expected = float(g == f) if i == k else -float(pulse[abs(i - k) - 1][f, g])
                    assert abs(w[2 * i] @ z[2 * k] - expected) < EPS and abs(w[2 * i + 1] @ z[2 * k + 1] - expected) < EPS
                    assert abs(w[2 * i + 1] @ z[2 * k] - float(pulse[i + k][f, g])) < EPS


def proposition_4(edges):
    """At r = 0 the eikonals commute with Q; the part in Q_+ K is built from the spaces H_gamma(k); it gives the distances."""
    model = Model(edges)
    plus = (np.eye(model.size) + model.Q) / 2
    walk = plus @ model.J @ plus
    for g in model.boundary:
        beta, away = model.basis(g), distances(edges, g)
        krylov = [plus @ model.J @ model.start[g]]
        while len(krylov) < len(beta):
            x = walk @ krylov[-1]
            krylov.append(x / max(np.linalg.norm(x), 1e-300))
        for k in range(min(12, (len(beta) + 1) // 2)):
            projector = beta[:2 * k + 1].T @ beta[:2 * k + 1]                   # onto V_gamma(2k)
            assert np.abs(projector @ model.Q - model.Q @ projector).max() < EPS
            assert np.abs(plus @ projector - span(krylov[:k], model.size)).max() < 1e-5
        for v in model.inner:
            first = next(j for j, x in enumerate(krylov) if abs(model.alpha[v] @ x) > 1e-9)
            assert 1 + first == away[v]


def proposition_5(edges):
    """Total length and eikonal coordinates from the response (exact)."""
    boundary = graphs.boundary_of(edges)
    length = sum(e[2] for e in edges)
    space = VertexSpace(graphs.pulses(edges, boundary, graphs.pulse_count(length)), boundary)
    assert space.steps == length
    for v, a in space.vectors_of(graphs.subdivide(edges)).items():
        assert space.coordinates(a) == tuple(distances(edges, g)[v] for g in boundary) and space.ip(space.u, a) == 1


def theorem_2(edges, p=3):
    """Omega and Omega_p have the same eikonal algebra (the same vectors beta up to a unitary map) and different responses."""
    name = lambda v: v if isinstance(v, str) else f"point {v}"                   # subdivide() is used twice: no equal names
    fine = [(name(a), name(b), 4) for a, b in graphs.subdivide(edges)]           # the step h / 4
    parallel = []
    for i, (a, b, _) in enumerate(fine):
        parallel += [(a, ("m", i), 1), (("n", i), b, 1)] + [(("m", i), ("n", i), 2)] * p
    first, second = Model(fine), Model(parallel)
    assert first.boundary == second.boundary
    bases = [{g: model.basis(g) for g in model.boundary} for model in (first, second)]
    stacks = [np.vstack([basis[g] for g in first.boundary]) for basis in bases]
    assert stacks[0].shape[0] == stacks[1].shape[0]
    grams = [s @ s.T for s in stacks]
    assert np.abs(np.abs(grams[0]) - np.abs(grams[1])).max() < 1e-6              # the moduli of the angles
    sign, order = {0: 1.0}, [0]                                                  # and the signs up to those of the vectors
    n = len(grams[0])
    for start in range(n):
        if start not in sign:
            sign[start] = 1.0
            order.append(start)
        for i in order:
            for j in range(n):
                if j not in sign and abs(grams[0][i, j]) > 1e-6:
                    sign[j] = sign[i] * np.sign(grams[0][i, j] * grams[1][i, j])
                    order.append(j)
    s = np.array([sign[i] for i in range(n)])
    assert np.abs(grams[0] - s[:, None] * grams[1] * s[None, :]).max() < 1e-6
    one, two = (graphs.pulses(e, first.boundary, 4) for e in (fine, parallel))
    assert one != two


def lemma_6_2():
    """Every graph which passes the final test of Steps 3 and 4, i.e. has the given numbers for k <= 2(N - |Y|), has all the given pulses (complete searches
    for 40 random graphs, exact)."""
    accepted = rejected = 0
    for seed in range(40):
        run = reconstruct(from_graph(load_edges(random_graph(4, 1 + seed % 3, 4, 3, seed))), wanted=None)
        assert run.complete and run.solutions and all(check.passed for solution in run.solutions for check in solution.checks)
        if run.record.pulses is None:                                            # everything is found in Step 2
            continue
        assert run.record.last == 2 * (run.space.N - len(run.record.state.v))
        nodes = [run.record.search.root]
        for node in nodes:
            nodes.extend(node.children)
            accepted += node.status == "found"
            rejected += node.status == "rejected" and node.why[0] == "pulse"
    assert accepted > 40 and rejected > 40
    return f"{accepted} graphs accepted, {rejected} rejected"


def propositions_8_and_9():
    """Gluing and switching: the three graphs of Section 5.6, also inside of another graph; equal waves which no symmetry exchanges (exact)."""
    parts = {1: [("x", "y", 1), ("x", "y", 2), ("y", "y", 1), ("y", "y", 3)],
             2: [("x", "y", 1), ("x", "y", 2), ("y", "y", 1), ("y", "w", 1), ("y", "w", 1), ("w", "w", 1)],
             3: [("x", "y", 1), ("x", "y", 1), ("y", "y", 1), ("y", "w", 1), ("y", "w", 2), ("w", "w", 1)]}
    for rest in ([("g1", "x", 1)], [("g1", "a", 1), ("g2", "b", 2), ("a", "b", 1), ("a", "x", 2), ("b", "x", 1), ("x", "x", 3)]):
        boundary = graphs.boundary_of(rest + parts[1])
        answers = [graphs.pulses(rest + part, boundary, 80) for part in parts.values()]
        assert answers[0] == answers[1] == answers[2]
    folded = [("g1", "z", 1), ("z", "m", 1), ("z", "m", 1), ("m", "m", 2)]
    assert graphs.pulses([("g1", "z", 1), ("z", "z", 4)], ["g1"], 60) == graphs.pulses(folded, ["g1"], 60)
    # the parts of the graphs (1) and (3) at one vertex x: a point r of the loop of length 3 in the first part and the vertex w of the second one
    both = [("g1", "x", 1), ("x", "y", 1), ("x", "y", 2), ("y", "y", 1), ("y", "r", 1), ("r", "y", 2)]
    both += [tuple(v if v == "x" else v.upper() for v in (a, b)) + (n,) for a, b, n in parts[3]]
    glued = lambda v, w: graphs.pulses([tuple(v if z == w else z for z in (a, b)) + (n,) for a, b, n in both], ["g1"], 80)
    assert glued("r", "W") == graphs.pulses(both, ["g1"], 80) != glued("y", "Y")


def section_7_3():
    """Graphs without loops and parallel edges with the same response: the wheel (gluing) and Proposition 10 (switching), also inside of another graph;
    the complete search gives 21 and 2 graphs, two of them in each case without loops and parallel edges (exact)."""
    spokes = [("g1", "c", 1)] + [("c", f"r{k}", 1) for k in range(1, 5)]
    wheel = spokes + [("r1", "r2", 2), ("r2", "r3", 1), ("r3", "r4", 2), ("r4", "r1", 1)]
    glued = spokes + [("r2", "r3", 1), ("r4", "r1", 1)] + [(f"r{k}", "m", 1) for k in range(1, 5)]
    pairs = [(1, 2), (1, 3), (1, 4), (2, 3), (2, 4), (3, 4)]
    first = [(f"y{k}", f"x{i}{j}", 1) for i, j in pairs for k in (i, j)]
    second = [(f"y{k}", f"x{i}{j}", 1) for i, j in pairs for k in range(1, 5) if k not in (i, j)]
    ends = [(f"g{i}{j}", f"x{i}{j}", 1 if i == 1 else 2) for i, j in pairs]
    other = [("g1", "x12", 1), ("g2", "a", 2), ("a", "x13", 1), ("a", "x34", 2), ("x23", "x24", 1), ("x14", "x14", 3), ("a", "x24", 1)]
    for one, two, number in ((wheel, glued, 21), (ends + first, ends + second, 2), (other + first, other + second, None)):
        boundary = graphs.boundary_of(one)
        assert graphs.pulses(one, boundary, 80) == graphs.pulses(two, boundary, 80) and graphs.isometry(one, two) is None
        if number is not None:
            assert is_simple(one) and is_simple(two)
            run = reconstruct(Run(h=Fraction(1), boundary=boundary, edges=one,
                                  pulses=graphs.pulses(one, boundary, graphs.pulse_count(sum(e[2] for e in one)))), wanted=None)
            simple = [s for s in run.solutions if is_simple(graphs.erase_valence_two([tuple(e) for e in s.found.edges]))]
            assert run.complete and len(run.solutions) == number and len(simple) == 2


def proposition_11():
    """Blocks which cover every pair of vertices the same number of times give the same response: blocks of 3, 4 and 5 vertices with edges of length 1, 2 and 3 inside
    of random graphs, and the 30 Fano planes on seven given points; the complete search gives exactly these 30 graphs (exact)."""
    source = generator(11)
    for k in (3, 4, 5):                       # a block contains one vertex of each of k pairs; the number of the second vertices is even or odd
        choices = list(product((0, 1), repeat=k))
        even, odd = ([[2 * i + second for i, second in enumerate(c)] for c in choices if sum(c) % 2 == n] for n in (0, 1))
        for length in (1, 2, 3):
            for _ in range(4):
                rest = random_kirchhoff_graph(source, 2 * k, k, 2, 3)
                boundary = graphs.boundary_of(rest)
                one, two = (rest + [(f"z{i}", f"v{x}", length) for i, block in enumerate(blocks) for x in block] for blocks in (even, odd))
                assert graphs.pulses(one, boundary, 50) == graphs.pulses(two, boundary, 50)
    lines = ((0, 1, 2), (0, 3, 4), (0, 5, 6), (1, 3, 5), (1, 4, 6), (2, 3, 6), (2, 4, 5))
    planes = {frozenset(frozenset(p[x] for x in line) for line in lines) for p in permutations(range(7))}
    ends = [(f"g{x}", f"x{x}", 1) for x in range(7)]
    several = [ends + [(f"y{i}", f"x{x}", 1) for i, line in enumerate(plane) for x in line] for plane in planes]
    boundary = graphs.boundary_of(several[0])
    pulses = graphs.pulses(several[0], boundary, graphs.pulse_count(28))
    assert len(planes) == 30 and all(is_simple(e) and graphs.pulses(e, boundary, len(pulses)) == pulses for e in several)
    run = reconstruct(Run(h=Fraction(1), boundary=boundary, edges=several[0], pulses=pulses), wanted=None)
    assert run.complete and len(run.solutions) == 30
    assert all(sum(graphs.isometry(e, s.found.edges) is not None for s in run.solutions) == 1 for e in several)


def corollary_2():
    """A tree is the only graph in the class with its response: the complete search gives one graph (exact)."""
    for seed in range(20):
        data = random_graph(4, 6 + seed % 3, 0, 4, seed)
        run = reconstruct(from_graph(load_edges(data)), wanted=None)
        assert run.complete and len(run.solutions) == 1 and run.solutions[0].relation == "isometric" and run.stats.partial == 0


def proposition_7(edges, mesh, seed=1):
    """An unknown potential does not change the jumps of (f + int R f) / 2 (finite differences with the step 1 / mesh).

    Returns the largest difference between the jumps for a random potential and the pulses at the times 2, ..., 7.
    """
    source, number, pairs, potential = np.random.default_rng(seed), {}, [], []
    point = lambda v: number.setdefault(v, len(number))
    for i, (a, b, n) in enumerate(edges):
        points = [point(a)] + [point((i, k)) for k in range(1, n * mesh)] + [point(b)]
        pairs += zip(points, points[1:])
        c = source.uniform(-1, 1, 3)
        potential += [(v, c[0] + c[1] * np.sin(3 * x) + c[2] * np.cos(x)) for v, x in zip(points, np.linspace(0, n, len(points)))]
    q = np.zeros(len(number))
    for v, value in potential:
        q[v] = value
    pairs = np.array(pairs)
    degree = np.bincount(pairs.ravel(), minlength=len(q))
    mean = lambda u: (np.bincount(pairs[:, 0], u[pairs[:, 1]], len(q)) + np.bincount(pairs[:, 1], u[pairs[:, 0]], len(q))) / degree
    boundary = graphs.boundary_of(edges)
    ends = [number[g] for g in boundary]
    next_to = [next(int(a + b - e) for a, b in pairs if e in (a, b)) for e in ends]
    control = np.array([1.0] + [0.0] * (len(boundary) - 1))
    old, now = np.zeros(len(q)), np.zeros(len(q))
    now[ends] = control
    outgoing, incoming = [np.zeros(len(boundary)), control], [np.zeros(len(boundary))]
    for _ in range(7 * mesh + 3):
        k = now[next_to] - outgoing[-2]                                          # u(1/mesh, t) = g(t - 1/mesh) + k(t + 1/mesh)
        incoming.append(k)
        outgoing.append(control - k)
        old, now = now, 2 * mean(now) - old - q * now / mesh ** 2
        now[ends] = control
    pulse = graphs.pulses(edges, boundary, 7)
    return max(abs(incoming[(j + 1) * mesh + 2][i] - incoming[(j + 1) * mesh - 2][i] - float(pulse[j][g, boundary[0]]))
               for j in range(1, 7) for i, g in enumerate(boundary))


def main():
    several = sample()
    for check in (proposition_2, proposition_4, proposition_5):
        for edges in several:
            check(edges)
        print(f"ok  {check.__name__} on {len(several)} graphs: {check.__doc__.splitlines()[0]}")
    small = [several[0], several[1], [("g1", "a", 1), ("g2", "a", 2), ("g3", "a", 1)]]
    for edges in small:
        for p in (2, 3):
            theorem_2(edges, p)
    print(f"ok  theorem_2 on {len(small)} graphs, p = 2, 3: {theorem_2.__doc__.splitlines()[0]}")
    for check in (lemma_6_2, propositions_8_and_9, section_7_3, proposition_11, corollary_2):
        numbers = check()
        print(f"ok  {check.__name__}: {' '.join(check.__doc__.split())}" + (f" {numbers}" if numbers else ""))
    errors = [proposition_7(several[0], mesh) for mesh in (50, 100, 200, 400)]
    assert errors[0] > 1.8 * errors[1] > 3.2 * errors[2] > 5.7 * errors[3]
    print("ok  proposition_7, main example with a random potential: the differences between the jumps and the pulses tend to zero with "
          "the mesh:\n      " + ", ".join(f"1/{mesh}: {e:.4f}" for mesh, e in zip((50, 100, 200, 400), errors)))


if __name__ == "__main__":
    main()
