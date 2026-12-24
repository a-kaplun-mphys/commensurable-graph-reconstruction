"""The two examples of Section 5: all the numbers of the article, and the complete search in Step 4.

    python article/examples.py
"""
import pathlib
import sys

from flint import fmpq

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from commensurable import graphs, notation                                                  # noqa: E402
from commensurable.examples import EXAMPLES                                                 # noqa: E402
from commensurable.layers import LayerSearch                                                # noqa: E402
from commensurable.procedure import edges_text, from_graph, load_edges, reconstruct         # noqa: E402
from commensurable.solver import Statistics, _Pulses, _pass, _start                         # noqa: E402
from commensurable.space import VertexSpace, text                                           # noqa: E402

SHOWN = 9
notation.console()


class Trace(LayerSearch):
    """The search in layers which prints every partial graph."""
    count = 0                                                   # complete graphs met so far

    def describe(self, g):
        out = []
        for x in range(len(g.nu)):
            ends = [f"x{v + 1}" + (f" ({m} edges)" if m > 1 else "") for v, m in enumerate(g.roots[x]) if m]
            ends += [(f"y{y + 1}" + (f" ({m} edges)" if m > 1 else "")) if y != x else f"loops: {m // 2}" for y, m in g.near[x].items()]
            out.append(f"y{x + 1} [layer {g.layer[x]}, valence {g.nu[x]}]: {', '.join(ends)}")
        return "; ".join(out)

    def _layer(self, g, j, node):
        if j > 1:
            print(f"  layer{'s 1' + chr(8211) + str(j - 1) if j > 2 else ' 1'} chosen: {self.describe(g)}; open edges: "
                  + ", ".join(f"{m} at y{x + 1}" for x, m in zip(g.front, g.ends)))
        before = self.count
        yield from super()._layer(g, j, node)
        if self.count == before:
            print(f"    no layer {j} agrees with Phi({2 * j - 2}), Phi({2 * j - 1}) and the total length")

    def _final(self, g):
        self.count += 1
        good = super()._final(g)
        print(f"  complete graph: {self.describe(g)}")
        print("    all the pulses agree" if good else f"    rejected: {self.first_difference(g)}")
        return good

    def first_difference(self, g):
        psi = first = [tuple(fmpq(m, g.nu[x]) for m in g.roots[x]) for x in range(len(g.nu))]
        for k in range(self.last + 1):
            for v, w in self.pairs:
                value = sum((g.nu[x] * psi[x][v] * first[x][w] for x in range(len(g.nu))), fmpq(0))
                if value != self.phi[v, w](k):
                    return f"Phi({k}) = {text(value)} instead of {text(self.phi[v, w](k))}"
            psi = self._advance(g, psi)
        return ""


def show(name, title):
    print("=" * 100, title, "", sep="\n")
    run = from_graph(load_edges(EXAMPLES[name]))
    print("graph:", edges_text(run, run.edges))
    names = run.boundary
    print("\npulses M_j(receiver, source), the time is j + 1")
    print("  j        " + "".join(f"{j:>13}" for j in range(1, SHOWN)))
    for i, a in enumerate(names):
        for b in names[:i + 1]:
            print(f"  {a}, {b}   " + "".join(f"{str(run.pulses[j][a, b]):>13}" for j in range(1, SHOWN)))
    space = VertexSpace(run.pulses, names)
    print(f"\nStep 1: N = {space.N}, basis A^j c_gamma with (j, gamma) = "
          + ", ".join(f"({j}, {names[g]})" for j, g in space.index))
    print(f"  |1|^2 = {text(space.uu)}, total length {text(space.steps)}")
    state, _ = _start(space, str)
    for i, v in enumerate(state.v):
        print(f"  {state.names[i]}: valence {text(state.nu[i])}, open edges {text(state.op[i])}, "
              f"eikonal coordinates {space.coordinates(v)}")
    while any(o == 1 for o in state.op):
        _pass(state, Statistics())
        print(f"Step 2: {state.steps[-1].title}")
    active = [i for i, o in enumerate(state.op) if o > 0]
    pulses = _Pulses(state, active)
    size = range(len(active))
    pairs = [(a, b) for a in size for b in size if a <= b]
    print("\nPhi_vw(k) and F_vw(k) = 2^(k+1) Phi_vw(k)")
    print("  k      " + "".join(f"{k:>13}" for k in range(8)))
    for a, b in pairs:
        phi = pulses.between(a, b)
        print(f"  Phi {a + 1}{b + 1} " + "".join(f"{text(phi(k)):>13}" for k in range(8)))
        print(f"  F   {a + 1}{b + 1} " + "".join(f"{text(phi(k) * 2 ** (k + 1)):>13}" for k in range(8)))
    left = int(state.left.p)
    print(f"\nStep 4, the complete search; the sum of the valences of the unknown part is {left}")
    search = Trace({(a, b): pulses.between(a, b) for a, b in pairs}, [int(state.op[x].p) for x in active], left,
                   2 * (space.N - len(state.v)))                                            # Lemma 6.2
    found = sum(1 for _ in search.run())
    print(f"partial graphs considered: {search.partial_graphs}; graphs found: {found}")
    run = reconstruct(from_graph(load_edges(EXAMPLES[name])), wanted=None)
    assert run.complete and len(run.solutions) == found
    for k, solution in enumerate(run.solutions, 1):
        assert all(check.passed for check in solution.checks)
        assert graphs.pulses(solution.found.edges, names, len(run.pulses)) == run.pulses
        print(f"  graph {k} ({solution.relation}): {edges_text(run, solution.found.edges)}")
    print()


if __name__ == "__main__":
    show("main", "main example of the article (Figure 1)")
    show("three", "three graphs with one response (Section 5.6)")
