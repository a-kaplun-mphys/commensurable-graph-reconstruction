"""The random graphs of Section 8.

    python article/random_graphs.py            all the series
    python article/random_graphs.py hidden     the table (graphs with hidden vertices)
    python article/random_graphs.py open       graphs with a boundary edge at every interior vertex (no hidden vertices)
    python article/random_graphs.py large      graphs with 30 interior vertices, only the first graph is looked for
    python article/random_graphs.py simple     graphs without loops and parallel edges

The seeds are fixed. A search is given up after BUDGET elementary steps, so everything except the times is reproducible.
"""
import sys
import time
from collections import Counter

from common import Budget, generator, is_simple, random_kirchhoff_graph

from commensurable import native
from commensurable.procedure import reconstruct
from commensurable.solver import Control
from commensurable.tests import data_of

native.enabled = False           # the compiled code has other elementary steps; with it the searches would be given up at other places
SEED = 2026
BUDGET = 128_000
# interior vertices, cycles, boundary vertices, longest edge; number of graphs
HIDDEN = (((5, 4, 4, 4), 100), ((5, 3, 3, 4), 100), ((5, 3, 1, 4), 100), ((8, 5, 3, 4), 50), ((10, 5, 4, 4), 30),
          ((15, 7, 6, 3), 20), ((20, 9, 8, 3), 10))
OPEN = (((5, 4, 5, 5), 150), ((8, 6, 8, 6), 50))
LARGE = ((30, 20, 18, 3), 10)
SIMPLE = (((5, 4, 3, 4), 100), ((6, 4, 3, 4), 100), ((6, 4, 2, 2), 100), ((6, 4, 1, 4), 100), ((8, 5, 3, 4), 50))


def median(values):
    values = sorted(values)
    return values[len(values) // 2] if values else float("nan")


def run(edges, wanted=None):
    """Reconstruction from the response with all the checks of every graph. Second result: the time until the first graph is found, with the
    computation of the given pulses and the checks, and the time of the procedure alone (from the pulses to the graph)."""
    started, first = time.time(), []

    def on_solution(solution):
        first.append(time.time() - started)
        assert all(check.passed for check in solution.checks)

    data = data_of(edges)
    reconstruct(data, Control(Budget(data, BUDGET)), wanted=wanted, on_solution=on_solution)
    if data.complete:
        assert any(s.relation == "isometric" for s in data.solutions), edges
    return data, (first[0], data.solutions[0].seconds) if first else None


def hidden():
    print("Graphs with hidden vertices")
    print("interior  hidden  cycles  |G|  length<=  graphs  not visible  found  median, max. time (s)  the procedure alone  completed  unique  N up to")
    for numbers, count in HIDDEN:
        source, times = generator(SEED), []
        invisible = found = completed = unique = largest = 0
        for _ in range(count):
            data, first = run(random_kirchhoff_graph(source, *numbers))
            invisible += not data.picture.visible_after_gluing
            largest = max(largest, data.space.N)
            if first is not None:
                found += 1
                times.append(first)
            completed += data.complete
            unique += data.complete and len(data.solutions) == 1
        interior, cycles, boundary, longest = numbers
        whole, alone = zip(*times)
        print(f"{interior:8}{interior - boundary:8}{cycles:8}{boundary:5}{longest:10}{count:8}{invisible:13}{found:7}"
              f"{median(whole):13.2f},{max(whole):6.1f}{median(alone):16.2f},{max(alone):6.1f}{completed:11}{unique:8}{largest:9}", flush=True)


def without_hidden():
    print("Graphs with a boundary edge at every interior vertex (Steps 1-3 only)")
    for numbers, count in OPEN:
        source, times, invisible, largest = generator(SEED), [], 0, 0
        for _ in range(count):
            data, first = run(random_kirchhoff_graph(source, *numbers), wanted=1)
            assert data.solutions[0].relation == "isometric" and data.stats.partial == 0
            times.append(first)
            invisible += not data.picture.visible_after_gluing
            largest = max(largest, data.space.N)
        whole, alone = zip(*times)
        print(f"  interior, cycles, boundary, longest = {numbers}: {count} graphs, all found and isometric to the given ones; "
              f"not visible (after gluing) {invisible}; N up to {largest}; time at most {max(whole):.1f} s, the procedure alone {max(alone):.1f} s", flush=True)


def large():
    numbers, count = LARGE
    print(f"Large graphs: interior, cycles, boundary, longest = {numbers}; the search for the first graph")
    source, times, lost = generator(SEED), [], []
    for _ in range(count):
        started = time.time()
        _, first = run(random_kirchhoff_graph(source, *numbers), wanted=1)
        (lost if first is None else times).append(time.time() - started if first is None else first)
    whole, alone = zip(*times)
    print(f"  {count} graphs; found within the bound {len(times)}, median time {median(whole):.1f} s, at most {max(whole):.1f} s, the procedure alone "
          f"{median(alone):.1f} s, at most {max(alone):.1f} s; given up {len(lost)}" + (f", after {min(lost):.0f} to {max(lost):.0f} s" if lost else ""), flush=True)


def simple():
    print("Graphs without loops and parallel edges")
    total = Counter()
    for numbers, count in SIMPLE:
        source, row = generator(1), Counter()
        while row["graphs"] < count:
            edges = random_kirchhoff_graph(source, *numbers)
            if not is_simple(edges):
                continue
            data, _ = run(edges)
            row["graphs"] += 1
            if not data.complete:
                continue
            row["completed"] += 1
            row["unique"] += len(data.solutions) == 1
            others = [s for s in data.solutions if s.relation != "isometric"]
            row["the others only by gluing"] += bool(others) and all(s.relation == "gluing" for s in others)
            row["another simple graph"] += any(is_simple(s.found.edges) for s in others)
        total += row
        print(f"  interior, cycles, boundary, longest = {numbers}: {dict(row)}", flush=True)
    print(f"  together: {dict(total)}; other simple graphs with the same response: {total['another simple graph']}")


if __name__ == "__main__":
    series = {"hidden": hidden, "open": without_hidden, "large": large, "simple": simple}
    for name in sys.argv[1:] or series:
        series[name]()
        print()
