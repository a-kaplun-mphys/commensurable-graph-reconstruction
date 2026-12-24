"""Common parts of the scripts for the article."""
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from commensurable import notation  # noqa: E402

notation.console()


def random_kirchhoff_graph(source, interior, cycles, boundary, longest):
    """The random graphs of Section 8 (configuration model).

    The ends of the edges are distributed among the interior vertices, at least three to each, and joined at random; the boundary
    edges are attached to different vertices; not connected graphs are drawn again. The lengths are uniform in 1..longest.
    """
    total = 2 * (interior - 1 + cycles) + boundary
    assert total >= 3 * interior and boundary <= interior
    while True:
        valence = [3] * interior
        for _ in range(total - 3 * interior):
            valence[source.randrange(interior)] += 1
        places = source.sample(range(interior), boundary)
        for v in places:
            valence[v] -= 1
        ends = [v for v in range(interior) for _ in range(valence[v])]
        source.shuffle(ends)
        pairs = list(zip(ends[::2], ends[1::2]))
        group = list(range(interior))
        for a, b in pairs:
            x, y = group[a], group[b]
            group = [x if t == y else t for t in group]
        if len(set(group)) == 1:
            return ([(f"v{a}", f"v{b}", source.randint(1, longest)) for a, b in pairs]
                    + [(f"g{k}", f"v{a}", source.randint(1, longest)) for k, a in enumerate(places)])


def is_simple(edges):
    """No loops and no parallel edges."""
    return all(a != b for a, b, _ in edges) and len({frozenset(e[:2]) for e in edges}) == len(edges)


class Budget:
    """Stops the search of Step 4 after a given number of elementary steps, so that the results do not depend on the computer.

    An elementary step is the choice of one edge inside a layer or of one group of edges which end at the same new vertex (``LayerSearch.ticks``).
    """

    def __init__(self, run, steps):
        self.run, self.steps = run, steps

    def __call__(self):
        search = self.run.record.search
        return search is not None and search.ticks >= self.steps


def generator(seed):
    return random.Random(seed)
