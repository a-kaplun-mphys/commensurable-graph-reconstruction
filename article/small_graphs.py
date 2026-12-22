"""All small graphs: the first table of Section 8.

    python article/small_graphs.py             all five rows (several minutes)
    python article/small_graphs.py 1 2         the row with |Gamma| = 1 boundary vertex and at most p = 2 interior vertices

First every graph is reconstructed (the search stops at the first graph found). Then for every response which occurs all the
graphs with this response are found, and it is tested that all the enumerated graphs with this response are among them.
"""
import sys
import time

import common  # noqa: F401  (the path of the package)

from commensurable import graphs
from commensurable.procedure import reconstruct
from commensurable.tests import TABLE, data_of, enumeration, test_enumeration

ROWS = ((1, 2), (2, 2), (3, 2), (2, 3), (3, 3))


def row(boundary, interior):
    started = time.time()
    count, visible, invisible, simple_steps = test_enumeration(boundary, interior)          # all the checks are inside
    accessible = 0                                                                         # graphs without hidden vertices
    classes = {}
    for edges in enumeration(boundary, interior):
        accessible += not graphs.hidden_vertices(edges)
        run = data_of(edges)
        key = (sum(e[2] for e in edges), tuple(tuple(line[k] for k in sorted(line)) for line in run.pulses))
        classes.setdefault(key, []).append(edges)
    unique = one_reduced = most = 0
    slowest = 0.0
    for members in classes.values():
        run = reconstruct(data_of(members[0]), wanted=None)
        assert run.complete and all(check.passed for s in run.solutions for check in s.checks)
        for edges in members:
            assert any(graphs.isometry(edges, s.found.edges) is not None for s in run.solutions), edges
        reduced = []
        for solution in run.solutions:
            if all(graphs.isometry(solution.picture.reduced, other) is None for other in reduced):
                reduced.append(solution.picture.reduced)
        unique += len(run.solutions) == 1
        one_reduced += len(reduced) == 1
        most, slowest = max(most, len(run.solutions)), max(slowest, run.seconds)
    print(f"{boundary:5}{interior:3}{count:8}{count:8}{accessible:12}{simple_steps:12}{invisible:13}{len(classes):11}{unique:11}{one_reduced:13}{most:6}"
          f"     slowest search {slowest:.2f} s, together {time.time() - started:.0f} s", flush=True)


if __name__ == "__main__":
    print("  |G|  p  graphs   found   no hidden   Steps 1-3  not visible  responses  one graph  one reduced  most graphs")
    chosen = [tuple(map(int, sys.argv[1:3]))] if len(sys.argv) > 2 else ROWS
    assert set(chosen) <= set(TABLE) | set(ROWS)
    for key in chosen:
        row(*key)
