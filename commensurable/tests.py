"""Tests: the examples of the article and its complete enumerations of small graphs (Section 8).

    python -m commensurable.tests            examples, random graphs, the enumeration |Gamma| = 1, p = 2
    python -m commensurable.tests --full     all the five enumerations of the article (several minutes)
"""
import itertools
import random
import sys
import time
from fractions import Fraction

from flint import fmpq

from . import graphs, native
from .details import Details, details_of, details_text
from .drawing import layout
from .examples import EXAMPLES, impossible, random_graph
from .procedure import Run, from_graph, from_response, load_edges, reconstruct, response_to_dict
from .solver import Control
from .layers import LayerSearch

# |Gamma|, p: graphs, visible after gluing, not visible, found by Steps 1-3 only; all of them are found
TABLE = {(1, 2): (1005, 939, 66, 391), (2, 2): (2422, 2380, 42, 1966), (3, 2): (4388, 4376, 12, 4182),
         (2, 3): (22990, 22678, 312, 14362), (3, 3): (32558, 32498, 60, 28902)}


def enumeration(boundary, interior, longest=3, total=9, parallel=2):
    """Connected graphs with all interior valences >= 3, at most two parallel edges, with their labellings."""
    for p in range(1, interior + 1):
        pairs = [(i, j) for i in range(p) for j in range(i, p)]

        def inner(k, used, chosen):
            if k == len(pairs):
                yield chosen
                return
            for count in range(parallel + 1):
                for lengths in itertools.combinations_with_replacement(range(1, longest + 1), count):
                    if used + sum(lengths) <= total:
                        yield from inner(k + 1, used + sum(lengths), chosen + [(pairs[k], n) for n in lengths])

        for core in inner(0, 0, []):
            for places in itertools.product(range(p), repeat=boundary):
                valence = [0] * p
                for (i, j), _ in core:
                    valence[i] += 1
                    valence[j] += 1
                for v in places:
                    valence[v] += 1
                if min(valence) < 3:
                    continue
                group = list(range(p))
                for (i, j), _ in core:
                    a, b = group[i], group[j]
                    group = [a if g == b else g for g in group]
                if len(set(group)) > 1:
                    continue
                for lengths in itertools.product(range(1, longest + 1), repeat=boundary):
                    if sum(n for _, n in core) + sum(lengths) <= total:
                        yield ([(f"v{i}", f"v{j}", n) for (i, j), n in core]
                               + [(f"g{k + 1}", f"v{v}", n) for k, (v, n) in enumerate(zip(places, lengths))])


def data_of(edges):
    boundary = graphs.boundary_of(edges)
    count = graphs.pulse_count(sum(e[2] for e in edges))
    return Run(h=Fraction(1), boundary=boundary, edges=edges, pulses=graphs.pulses(edges, boundary, count))


def check_solutions(run):
    for solution in run.solutions:
        assert all(c.passed for c in solution.checks), (run.edges, [c.text for c in solution.checks if not c.passed])
        reduced = [(str(a), str(b), n) for a, b, n in solution.picture.reduced]
        assert graphs.pulses(reduced, run.boundary, len(run.pulses)) == run.pulses       # Proposition 8
        found = solution.found
        assert all(len(p) == e[2] and len(q) == e[2] - 1 for e, p, q in zip(found.edges, found.pieces, found.points))
        assert not any(found.open[-1].values())
    if run.picture is not None and run.picture.accessible:                                # Theorem 3
        first = run.solutions[0]
        assert first.relation == "isometric" and {s.kind for s in first.found.steps} <= {"R1", "P", "C"}, run.edges


def test_examples():
    numbers = {"triangle, no hidden vertices (Section 5.4)": 1, "main example of the article (Figure 1)": 1, "tree": 1}
    for name, data in EXAMPLES.items():
        run = reconstruct(from_graph(load_edges(data)), wanted=None)
        check_solutions(run)
        assert run.complete and any(s.relation == "isometric" for s in run.solutions), name
        assert len(run.solutions) == numbers.get(name, len(run.solutions)), (name, len(run.solutions))
        if "Section 5.6" in name:
            assert len(run.solutions) == 3
            assert {s.relation for s in run.solutions} == {"different", "gluing", "isometric"}


def check_details(run):
    """In the detailed record no check fails on the way to a graph, and every rejected choice has a check which fails."""
    count, ways, numbers = 0, set(), set()
    details = details_of(run, None)
    queue = details.items()
    for item in queue:
        parts = dict(item.parts())
        failed = [line for kind, line in parts.get("Checked", ()) if kind == "bad"]
        if item.node is None:
            assert not failed or item.status == "bad" or item.key == "C" and item.result == "hidden vertices", (item.title, failed)
        elif item.node.alive:
            assert not failed, (item.title, failed)
        elif item.status in ("bad", "same") and not item.has_children:
            assert failed, item.title
        if item.node is not None and item.node.status == "found":
            ways.add(item.node.same)
        if item.title.startswith("Layer") and item.node is not None and item.node.kind == "graph" and item.node.status != "repeated":
            parts = item.node.graph.history                                               # one number for every layer
            assert len(parts) == item.node.layer and item.title.startswith(f"Layer {len(parts)}, choice {item.node.graph.number}:")
            assert parts[:-1] == item.node.parent.parent.graph.history and item.node.graph.number not in numbers
            numbers.add(item.node.graph.number)
        count += 1
        queue.extend(item.children())
    hidden = {k for k, s in enumerate(run.solutions) if s.found.state.hidden is not None}
    assert hidden <= ways, (hidden, ways)
    for solution in run.solutions:                                                        # the steps of every graph
        for k in range(len(solution.found.steps)):
            items = details.of_step(solution, k)
            assert items and all(item.parts() for item in items)
    assert all(solution_title in details_text(run) for solution_title in (f"Graph {k + 1}" for k in range(len(run.solutions))))
    return count


def test_details():
    count = sum(check_details(reconstruct(from_graph(load_edges(data)), wanted=None)) for data in EXAMPLES.values())
    for seed in range(8):
        count += check_details(reconstruct(from_graph(load_edges(random_graph(5, 2, 4, 3, seed)))))
        count += check_details(reconstruct(from_graph(load_edges(random_graph(4, 1, 5, 2, seed))), wanted=None))
    main = reconstruct(from_graph(load_edges(EXAMPLES["main example of the article (Figure 1)"])), wanted=None)
    numbered, _, _ = Details._entries(main.record.search.root)
    assert [leaf.graph.number for _, leaf in numbered] == [str(k) for k in range(1, 11)]     # the ten choices of Section 5.5
    return f"{count} entries"


def test_hidden():
    """Random graphs with hidden vertices, found again without knowing them."""
    for seed in range(12):
        run = reconstruct(from_graph(load_edges(random_graph(5, 2, 4, 4, seed))))
        assert run.solutions and run.picture.hidden
        check_solutions(run)


def test_completeness():
    """All the enumerated graphs with one response are found from this response (brute force)."""
    classes = {}
    for edges in enumeration(1, 2, total=8):
        run = data_of(edges)
        key = (sum(e[2] for e in edges), str([sorted(row.items()) for row in run.pulses]))
        classes.setdefault(key, []).append(edges)
    for members in classes.values():
        run = reconstruct(data_of(members[0]), wanted=None)
        check_solutions(run)
        assert run.complete
        for edges in members:
            assert any(graphs.isometry(edges, s.found.edges) is not None for s in run.solutions), edges


def test_response_only():
    run = from_graph(load_edges(EXAMPLES["main example of the article (Figure 1)"]))
    again = reconstruct(from_response(response_to_dict(run)))
    check_solutions(again)
    assert graphs.isometry(again.solutions[0].found.edges, run.edges) is not None


def test_random_generator():
    """Random graphs have the numbers asked for; large numbers are possible; impossible ones are refused."""
    for seed, (interior, boundary, cycles) in enumerate(((1, 1, 1), (1, 3, 0), (4, 6, 0), (5, 1, 3), (7, 9, 0), (12, 2, 9), (30, 40, 25),
                                                         (3000, 700, 1200))):
        edges = [(e["a"], e["b"], int(e["length"])) for e in random_graph(interior, boundary, cycles, 50, seed)["edges"]]
        graphs.check(edges)
        count = graphs.valences(edges)
        assert len(graphs.boundary_of(edges)) == boundary and len(count) == interior + boundary
        assert len(edges) - len(count) + 1 == cycles and all(n == 1 or n >= 3 for n in count.values())
    try:
        random_graph(5, 2, 2, 3)
    except ValueError:
        return
    raise AssertionError("an impossible random graph was made")


def test_random_simple():
    """Without loops, without multiple edges, without both: a graph is made whenever there is one."""
    small = [(n, b, c) for n in range(1, 8) for b in range(1, 5) for c in range(9)]
    for loops, multiple in ((False, False), (False, True), (True, False)):
        for seed, numbers in enumerate(small * 3 + [(400, 90, 170), (60, 3, 1700)]):
            if impossible(*numbers, loops, multiple):
                continue
            edges = [(e["a"], e["b"], 1) for e in random_graph(*numbers, 3, seed, loops, multiple)["edges"]]
            graphs.check(edges)
            count, (interior, boundary, cycles) = graphs.valences(edges), numbers
            assert len(graphs.boundary_of(edges)) == boundary and len(count) == interior + boundary
            assert len(edges) - len(count) + 1 == cycles and all(n == 1 or n >= 3 for n in count.values())
            assert loops or all(a != b for a, b, _ in edges), numbers
            joined = [frozenset((a, b)) for a, b, _ in edges if a != b]
            assert multiple or len(set(joined)) == len(joined), numbers
    assert impossible(1, 5, 1, loops=False) and not impossible(1, 5, 1, multiple=False)
    assert impossible(4, 3, 4, False, False) and not impossible(4, 3, 3, False, False)       # K_4 has three cycles


def test_peeling():
    """Leaf peeling and the method of the article give the same graphs and the same numbers Phi for the core."""
    data = [(name, load_edges(edges)) for name, edges in EXAMPLES.items()]
    for seed in range(7):
        data += [((n, seed), load_edges(random_graph(*n, seed))) for n in ((5, 2, 4, 3), (6, 8, 0, 5), (5, 5, 3, 4), (4, 1, 5, 2), (7, 6, 2, 3))]
    equal = entries = 0
    for name, edges in data:
        first, second = from_graph(edges), from_graph(edges)
        second.method = "peeling"
        reconstruct(first, wanted=None)
        reconstruct(second, wanted=None)
        assert first.complete and second.complete and len(first.solutions) == len(second.solutions), name
        assert all(any(graphs.isometry(a.found.edges, b.found.edges) for b in second.solutions) for a in first.solutions), name
        assert all(c.passed for s in second.solutions for c in s.checks), name
        assert sorted(s.relation for s in first.solutions) == sorted(s.relation for s in second.solutions), name
        core = second.record.peeling.core
        for solution in second.solutions:                                                 # the peeling stops exactly at the core
            found = solution.found
            rest = [e for e, births in zip(found.edges, found.pieces) if found.after_limit(max(births))]
            assert all(found.after_limit(birth) == found.after_limit(max(births)) for births in found.pieces for birth in births), name
            inner = graphs.core(found.edges)
            assert sorted(rest) == sorted(inner), name
            total, inside = graphs.valences(found.edges), graphs.valences(inner)
            assert set(found.contact) == {v for v in inside if total[v] > inside[v]}, name
            if core is not None:
                assert core["whole"] - core["found"] == sum(e[2] for e in inner), name
        cycles = len(second.edges) - len(graphs.valences(second.edges)) + 1
        assert (core is None) == (cycles == 0), name                                      # a tree is peeled completely
        assert cycles or second.space is None and {s.kind for s in second.solutions[0].found.steps} <= {"S", "Q"}, name
        if core is not None and first.record.pulses is not None and second.record.pulses is not None:
            a, b = first.record, second.record
            if [a.state.S.coordinates(a.state.v[x]) for x in a.active] == [_distances(second, x) for x in b.active]:
                assert all(p == q for p, q in zip(a.pulses.values, b.pulses.values)), name
                equal += 1
        entries += check_details(second)
    assert equal > 10, equal
    run = from_graph(load_edges(EXAMPLES["tree"]))                                        # a wrong response is noticed
    run.method = "peeling"
    run.pulses[3][run.boundary[0], run.boundary[0]] += Fraction(1, 7)
    try:
        reconstruct(run)
    except ValueError:
        return f"{len(data)} graphs, {equal} times the same numbers Phi compared, {entries} entries"
    raise AssertionError("a wrong response was accepted")


def test_orders():
    """Both orders of Step 4 give the same graphs and the same number of partial graphs. In the second one the bound of the valences
    increases, from any number at which it begins."""
    data = [(name, load_edges(edges)) for name, edges in EXAMPLES.items()]
    for seed in range(5):
        data += [((n, seed), load_edges(random_graph(*n, seed))) for n in ((5, 2, 4, 3), (4, 1, 5, 2), (6, 3, 5, 2), (3, 1, 6, 3))]
    entries = stopped = 0
    for k, (name, edges) in enumerate(data):
        first, second, start = from_graph(edges), from_graph(edges), (2, 3, 4, 6, 9, 12, 500)[k % 7]
        second.order, second.start = "valence", start
        reconstruct(first, wanted=None)
        reconstruct(second, wanted=None)
        assert first.complete and second.complete and len(first.solutions) == len(second.solutions), name
        assert all(any(graphs.isometry(a.found.edges, b.found.edges) for b in second.solutions) for a in first.solutions), name
        assert first.stats.partial == second.stats.partial, name
        largest = [max(start, *s.found.state.hidden.nu) for s in second.solutions if s.found.state.hidden is not None]
        assert largest == sorted(largest), (name, largest)
        entries += check_details(second)
        search = second.record.search
        if search is not None:
            assert search.root.done and _all_done(search.root), name
            third = from_graph(edges)                                                     # stopped at the first graph
            third.order, third.start = "valence", start
            reconstruct(third)
            known = third.record.search
            assert known is None or known.finished == 1 or known.finished >= start, name
            if known is not None and not third.complete:
                few = [n for n in largest if n <= known.finished]
                assert len(few) <= sum(s.found.state.hidden is not None for s in third.solutions), name
                stopped += 1
    return f"{len(data)} graphs, {stopped} searches stopped, {entries} entries"


def test_native():
    """The compiled code for the vertices of a layer gives the same lists in the same order as both routines in Python, and it can be stopped."""
    if not native.available():
        return "not available: " + native.text()
    source, calls, results = random.Random(5), 0, 0
    for _ in range(400):
        p, size = source.choice((1, 1, 2, 3)), source.randint(1, 4)
        left = [source.randint(1, 2) for _ in range(size)]
        rows = [tuple(fmpq(source.choice((0, 1, 1, 2, 3)), source.choice((1, 2, 3, 4))) for _ in range(p)) for _ in range(size)]
        if not all(map(any, rows)):
            continue
        ends = [i for i in range(size) for _ in range(left[i])]                           # a true choice, so that there is something to find
        source.shuffle(ends)
        groups = [[] for _ in range(source.randint(1, len(ends)))]
        for k, i in enumerate(ends):
            groups[k if k < len(groups) else source.randrange(len(groups))].append(i)
        nu = [max(2, len(group)) + source.randint(0, 3) for group in groups]
        sums = [[sum((rows[i][v] for i in group), fmpq(0)) for v in range(p)] for group in groups]
        search = LayerSearch({(v, w): None for v in range(p) for w in range(v, p)}, [1] * p, 0, 0)
        rest = [sum((s[v] * s[w] / n for s, n in zip(sums, nu)), fmpq(0)) for v, w in search.pairs]
        budget = sum(nu) + source.randint(0, 3)
        for cap in (None, max(nu), max(2, max(nu) - 1)):
            python = list(search._block(left, rows, rest, budget) if cap is None else search._bounded_block(left, rows, rest, budget, cap))
            bound = budget if cap is None else min(cap, budget)
            numbers = search._integers(left, rows, rest, bound)
            compiled = [] if numbers is None else list(search._native_block(left, budget, bound, numbers))
            assert python == compiled and (python or cap is not None and cap < max(nu)), (left, rows, rest, budget, cap)
            calls += 1
            results += len(python)
    edges = load_edges(random_graph(6, 1, 7, 3, 0))                                       # one long list, stopped inside of it
    end = time.time() + 0.3

    def stop():
        return time.time() > end

    run = reconstruct(from_graph(edges), Control(stop), wanted=None)
    assert run.status in ("found", "stopped") and not run.complete and time.time() < end + 1.5
    for order in ("layers", "valence"):
        numbers = []
        for native.enabled in (False, True):
            run = from_graph(load_edges(random_graph(5, 2, 4, 3, 1)))
            run.order = order
            reconstruct(run, wanted=None)
            numbers.append((run.stats.partial, run.stats.rejected, run.stats.repeated, [s.found.edges for s in run.solutions]))
        assert numbers[0] == numbers[1], order
    return f"{calls} lists with {results} choices"


def _all_done(node):
    return node.done and all(_all_done(child) for child in node.children)


def _distances(run, x):
    """The distances of a vertex found by leaf peeling to the boundary, in the graph found."""
    found = run.solutions[0].found
    return found.distance.get(found.state.names[x])


def test_random_accessible():
    for seed in range(12):
        run = reconstruct(from_graph(load_edges(random_graph(5, 5, 3, 4, seed))))
        assert run.picture.accessible
        check_solutions(run)


def test_lengths():
    h, n = graphs.common_step([graphs.parse_length(x) for x in ("0.4", "3/5", "1")])
    assert (h, n) == (Fraction(1, 5), [2, 3, 5])
    h, n = graphs.common_step([graphs.parse_length(x) for x in ("sqrt(2)", "3√2/2")])
    assert n == [2, 3]
    try:
        graphs.common_step([graphs.parse_length("1"), graphs.parse_length("sqrt(2)")])
    except graphs.GraphError:
        return
    raise AssertionError("incommensurable lengths were accepted")


def test_types():
    """The types of the vertices are compared with the valences."""
    edges = [("g1", "v1", 1), ("v1", "v1", 2), ("v1", "g2", 1)]
    good = {"g1": "boundary", "g2": "boundary", "v1": "interior"}
    graphs.check(edges, good)
    graphs.check(edges, {"g1": "boundary"})                                               # the others follow from the valence
    graphs.check(edges)
    for types, wrong in (({**good, "g2": "interior"}, ["g2"]), ({**good, "v1": "boundary"}, ["v1"]), ({**good, "v2": "interior"}, ["v2"]),
                         ({**good, "g3": "boundary", "g1": "interior"}, ["g1", "g3"])):
        assert sorted(graphs.type_errors(edges, types)) == wrong, types
        try:
            graphs.check(edges, types)
        except graphs.GraphError as error:
            assert all(v in str(error) for v in wrong)
        else:
            raise AssertionError(f"wrong types were accepted: {types}")
    places = layout([("g1", "a", 1), ("b", "c", 2), ("d", "d", 1)])                       # separate parts of an unfinished graph
    assert all(abs(x) < 100 for p in places.values() for x in p) and len(set(places.values())) == 5


def test_enumeration(boundary, interior):
    row = [0] * 4
    for edges in enumeration(boundary, interior):
        run = reconstruct(data_of(edges))
        assert run.solutions, edges
        check_solutions(run)
        row[0] += 1
        row[2 - run.picture.visible_after_gluing] += 1
        row[3] += run.stats.partial == 0
    assert tuple(row) == TABLE.get((boundary, interior), tuple(row)), (row, TABLE[boundary, interior])
    return row


def main():
    full = "--full" in sys.argv[1:]
    tests = [(test_lengths, ()), (test_types, ()), (test_random_generator, ()), (test_random_simple, ()), (test_examples, ()), (test_response_only, ()), (test_random_accessible, ()),
             (test_hidden, ()), (test_completeness, ()), (test_details, ()), (test_peeling, ()), (test_orders, ()), (test_native, ())]
    tests += [(test_enumeration, key) for key in TABLE if full or key == (1, 2)]
    for test, arguments in tests:
        started = time.time()
        result = test(*arguments)
        print(f"ok   {test.__name__}{arguments if arguments else ''}  {time.time() - started:.1f} s  {result or ''}", flush=True)


if __name__ == "__main__":
    main()
