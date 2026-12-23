"""The vertex space H_Gamma, computed from the pulses of the response only (Section 4 of the article).

Vectors are columns of rational numbers in a basis of vectors A^j c_gamma; the inner product is given by the
Gram matrix. All the arithmetic is exact (python-flint).
"""
from fractions import Fraction
from math import isqrt

from flint import fmpq, fmpq_mat

Q = fmpq
_PRIME = (1 << 61) - 1


def to_flint(x):
    x = Fraction(x)
    return fmpq(x.numerator, x.denominator)


def text(x):
    """Short text of a rational number: 2, -1/3."""
    return str(int(x.p)) if x.q == 1 else f"{int(x.p)}/{int(x.q)}"


def zero(rows, columns=1):
    return fmpq_mat(rows, columns)


def is_zero(matrix):
    return all(e == 0 for e in matrix.entries())


def rational_root(a):
    if a < 0:
        return None
    p, q = int(a.p), int(a.q)
    u, v = isqrt(p), isqrt(q)
    return fmpq(u, v) if u * u == p and v * v == q else None


class VertexSpace:
    """H_Gamma with the operator A, the vectors c_gamma, the vector u of the function 1, and the total length.

    ``pulses[j][g2, g]`` is the pulse at the receiver g2 at the time (j+1)h from the source g.
    """

    def __init__(self, pulses, boundary, check=lambda: None):
        """``check`` is called from time to time; it may raise an exception to stop the computation."""
        self.boundary, self.check = list(boundary), check
        self.moments = self._moments(pulses)
        self._basis()
        total = self.c[0]
        for x in self.c[1:]:
            total = total + x
        self.u = (self.I - self.A).solve(total)
        self.uu = self.ip(self.u, self.u)
        self.steps = (self.uu + len(self.boundary)) / 2       # total length in units of h
        self._cheb = {-1: zero(self.N, self.N), 0: self.I}
        self._inverse = {}
        self._rows = None

    # -- data -----------------------------------------------------------------
    def _moments(self, pulses):
        """mu[j][a][b] = <A^j c_b, c_a> from 2<p_{j-1}(A)c, c'> = M_j - M_{j-2} + delta (formula (4.4))."""
        names, m, count = self.boundary, len(self.boundary), len(pulses) - 1
        chebyshev = []                                         # row n - 1: 2<p_{n-1}(A)c_b, c_a> for all pairs a, b
        for n in range(1, count + 1):
            chebyshev += [to_flint(pulses[n][a, b] - (pulses[n - 2][a, b] if n >= 2 else 0) + (n == 1 and a == b))
                          for a in names for b in names]
        powers, row = [], [1] + [0] * (count - 1)              # (2x)^j as a combination of p_i
        for _ in range(count):
            powers += row
            row = [(row[i - 1] if i else 0) + (row[i + 1] if i + 1 < count else 0) for i in range(count)]
        self.check()
        product = (fmpq_mat(count, count, powers) * fmpq_mat(count, m * m, chebyshev)).entries()
        self.check()
        return [[[product[(j * m + a) * m + b] / (1 << (j + 1)) for b in range(m)] for a in range(m)] for j in range(count)]

    def _gram(self, rows, columns, shift=0):
        return fmpq_mat(len(rows), len(columns),
                        [self.moments[i[0] + j[0] + shift][i[1]][j[1]] for i in rows for j in columns])

    def _basis(self):
        """Independent vectors A^j c_gamma, chosen level by level."""
        index, level, active = [], 0, list(range(len(self.boundary)))
        residues, rows = {}, []                                # rows of the triangular form of the Gram matrix modulo a prime

        def residue(i, j):
            key = (i[0] + j[0], i[1], j[1])
            if key not in residues:
                e = self.moments[key[0]][key[1]][key[2]]
                residues[key] = int(e.p) * pow(int(e.q), -1, _PRIME) % _PRIME
            return residues[key]

        def independent(new):
            """Is the vector independent of the chosen ones? The Gram matrix is eliminated modulo a prime."""
            line = [residue(new, i) for i in index]
            pivot, factors = residue(new, new), []
            for k, (diagonal, lower) in enumerate(rows):       # G = L D L^T
                value = (line[k] - sum(f * x for f, x in zip(factors, lower))) % _PRIME
                factors.append(value)                          # L_new,k * D_k
            unit = [f * pow(d, -1, _PRIME) % _PRIME for f, (d, _) in zip(factors, rows)]
            pivot = (pivot - sum(f * u for f, u in zip(factors, unit))) % _PRIME
            if pivot:                                          # nonzero modulo a prime: independent
                rows.append((pivot, unit))
                return True
            chosen = index + [new]
            if self._gram(chosen, chosen).rank() < len(chosen):
                return False
            raise ArithmeticError("unlucky prime")             # probability about 1e-18

        while active:
            self.check()
            if 2 * level >= len(self.moments):
                raise ValueError("The response is given on a too short time interval: "
                                 "more pulses are needed to determine the vertex space.")
            kept = []
            for g in active:
                if independent((level, g)):
                    index.append((level, g))
                    kept.append(g)
            active, level = kept, level + 1
        self.index, self.N = index, len(index)
        self.G = self._gram(index, index)
        self.check()
        self.A = self.G.solve(self._gram(index, index, 1))
        self.check()
        self.c = [self.G.solve(self._gram(index, [(0, g)])) for g in range(len(self.boundary))]
        self.I = fmpq_mat(self.N, self.N, [int(i == j) for i in range(self.N) for j in range(self.N)])

    # -- operations -------------------------------------------------------------
    def ip(self, x, y):
        return (x.transpose() * self.G * y)[0, 0]

    def dual(self, y):
        """G y: then <x, y> is (x.transpose() * dual)[0, 0]; saves time if one of the vectors is used many times."""
        return self.G * y

    def cheb(self, n):
        """p_n(A), Chebyshev polynomials of the second kind."""
        if n not in self._cheb:
            self._cheb[n] = 2 * self.A * self.cheb(n - 1) - self.cheb(n - 2)
        return self._cheb[n]

    def cheb_inverse(self, n):
        if n not in self._inverse:
            matrix = self.cheb(n)
            self._inverse[n] = None if matrix.det() == 0 else matrix.inv()
        return self._inverse[n]

    def coordinates(self, x):
        """Eikonal coordinates tau_gamma(x): for a vertex vector, the distances to the boundary vertices."""
        if self._rows is None:
            every = []
            for c in self.c:
                rows = []
                for _ in range(self.N):
                    rows.append(c.transpose() * self.G)
                    c = self.A * c
                every.append(rows)
            self._rows = every
        return tuple(next((k + 1 for k, w in enumerate(rows) if (w * x)[0, 0] != 0), None) for rows in self._rows)

    def vectors_of(self, unit_edges):
        """Vectors a_v = P alpha_v of the vertices of a graph with the same response (unit edges (a, b)).

        <A^j c_gamma, alpha_v> is computed on the graph by averaging over the neighbours.
        """
        neighbours = {}
        for a, b in unit_edges:
            neighbours.setdefault(a, []).append(b)
            neighbours.setdefault(b, []).append(a)
        inner = [v for v in neighbours if v not in self.boundary]
        values = []
        for g in self.boundary:
            near = neighbours[g][0]
            row = {v: Q(0) for v in neighbours}
            row[near] = Q(1, len(neighbours[near]))
            levels = [row]
            for _ in range(max(j for j, _ in self.index)):
                new = {v: sum((row[w] for w in neighbours[v]), Q(0)) / len(neighbours[v]) for v in inner}
                for b in self.boundary:
                    new[b] = Q(0)
                levels.append(new)
                row = new
            values.append(levels)
        inverse = self.G.inv()
        return {v: inverse * fmpq_mat(self.N, 1, [values[g][j][v] for j, g in self.index]) for v in inner}
