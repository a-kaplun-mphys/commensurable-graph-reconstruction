"""Tests: the examples, the statements of the article which can be checked, random graphs, both methods, reports, pictures, documentation, the window.

    python -m commensurable.tests            one to two minutes
    python -m commensurable.tests --full     also the large examples and all the five enumerations of the article (several minutes)
    python -m commensurable.tests window     only the tests with this word in their names
"""
import contextlib
import io
import itertools
import json
import os
import random
import re
import sys
import tempfile
import time
import xml.etree.ElementTree
from collections import Counter
from fractions import Fraction

from flint import fmpq

from . import graphs, licenses, manual, native, notation, painting, random_graphs, report, version
from .details import Details, details_of, details_text
from .drawing import layout
from .examples import BY_KEY, EXAMPLES, LIBRARY
from .layers import LayerSearch
from .procedure import Run, from_graph, from_response, load_edges, main as command_line, reconstruct, response_to_dict
from .random_graphs import KINDS, NoGraph, Options, impossible, random_graph
from .solver import Control

SMALL = [e for e in LIBRARY if not e.slow and e.graphs <= 30 and sum(1 for _ in e.edges) <= 40]         # for the tests which run every example several times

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


def is_simple(edges):
    """No loops and no parallel edges."""
    return all(a != b for a, b, _ in edges) and len({frozenset(e[:2]) for e in edges}) == len(edges)


def test_examples(full=False):
    """The number of the graphs with the response of every example, and of those without loops and parallel edges for some of them."""
    simple = {"wheel": ["gluing"], "pair": ["different"], "fano": ["different"] * 29, "corners": ["gluing"], "utilities": ["gluing"]}
    assert len(BY_KEY) == len(LIBRARY) == len({e.title for e in LIBRARY})
    count = 0
    for e in LIBRARY:
        if e.slow and not full:
            continue
        run = reconstruct(from_graph(load_edges(e.data()), finer=e.finer), wanted=None)
        check_solutions(run)
        assert run.complete and any(s.relation == "isometric" for s in run.solutions), e.key
        assert (len(run.solutions), len(run.families)) == (e.graphs, e.families), (e.key, len(run.solutions), len(run.families))
        if e.key == "three":
            assert {s.relation for s in run.solutions} == {"different", "gluing", "isometric"}
        if e.key in simple:
            found = [s.relation for s in run.solutions if is_simple(graphs.erase_valence_two([tuple(x) for x in s.found.edges]))]
            assert sorted(found) == sorted(simple[e.key] + ["isometric"]), (e.key, found)
        vertices = {v for x in e.edges for v in x[:2]}
        assert set(e.places) == vertices or not e.places and (e.secret or e.group == "Large graphs"), (e.key, vertices ^ set(e.places))
        count += 1
    return f"{count} of {len(LIBRARY)} examples"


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
    count = sum(check_details(reconstruct(from_graph(load_edges(e.data()), finer=e.finer), wanted=None)) for e in SMALL)
    for seed in range(8):
        count += check_details(reconstruct(from_graph(load_edges(random_graph(5, 2, 4, 3, seed)))))
        count += check_details(reconstruct(from_graph(load_edges(random_graph(4, 1, 5, 2, seed))), wanted=None))
    main = reconstruct(from_graph(load_edges(EXAMPLES["main"])), wanted=None)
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
    run = from_graph(load_edges(EXAMPLES["main"]))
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


def test_random_kinds():
    """Random graphs of every kind have the properties asked for, and the same seed gives the same graph."""
    source, made = random.Random(3), Counter()
    for k in range(3000):
        kind = source.choice([key for key in KINDS if key != "present"])
        o = Options(kind=kind, interior=source.randint(1, 9), boundary=source.randint(1, 9), cycles=source.randint(0, 7), hidden=source.choice((-1, -1, 0, 1, 2, 3)),
                    valence=source.choice((0, 0, 3, 4, 5)), loops=source.random() < 0.5, multiple=source.random() < 0.5, place=source.choice(list(random_graphs.PLACES)),
                    rows=source.randint(1, 4), columns=source.randint(1, 4), shortest=1, longest=source.choice((1, 3, 60)), lengths=source.choice(list(random_graphs.LENGTHS)),
                    leaves=source.random() < 0.3, step=source.choice(("1", "0.5", "sqrt(2)", "1/3")), seed=k)
        if random_graphs.problem(o):
            continue
        try:
            data = random_graphs.make(o)
        except NoGraph:
            continue
        assert random_graphs.make(o) == data
        edges, o = load_edges(data), random_graphs.clean(o)
        graphs.check(edges)
        count, boundary = graphs.valences(edges), graphs.boundary_of(edges)
        inside = [(a, b) for a, b, _ in edges if count[a] > 1 and count[b] > 1]
        assert all(n == 1 or n >= 3 for n in count.values()), o
        if kind not in ("square", "hexagons"):
            cycles = len(edges) - len(count) + 1
            assert (len(count) - len(boundary), len(boundary)) == (o.interior, o.boundary) and (kind in ("tree", "regular") or cycles == o.cycles), o
            assert o.hidden < 0 or not cycles or len(graphs.hidden_vertices(edges)) == o.hidden, o
            assert not o.valence or max(count.values()) <= o.valence, o
            assert kind != "regular" or set(count.values()) == {1, o.valence}, o
            assert o.loops and kind != "bipartite" or all(a != b for a, b in inside), o
            assert o.multiple or len({frozenset(e) for e in inside if e[0] != e[1]}) == sum(a != b for a, b in inside), o
        if kind == "bipartite":
            color, queue = {inside[0][0]: 0} if inside else {}, [inside[0][0]] if inside else []
            for v in queue:
                for a, b in inside:
                    if v in (a, b):
                        w = b if a == v else a
                        assert color.setdefault(w, 1 - color[v]) != color[v], o
                        queue += [w] if w not in queue else []
        if kind == "cactus":                                      # every edge lies on at most one cycle: an inner edge less, and its other cycles are bridges
            assert _is_cactus(inside), o
        lengths = [e[2] / graphs.parse_length(o.step) for e in edges]
        assert all(1 <= int(n) <= o.longest for n in lengths) and (o.lengths != "different" or o.leaves or len({str(n) for n in lengths}) == len(lengths)), o
        made[kind] += 1
    assert len(made) == len(KINDS) - 1 and min(made.values()) >= 12, made
    data, trials = random_graphs.find(Options(interior=5, boundary=3, cycles=4, seed=1), "several")
    assert len(reconstruct(from_graph(load_edges(data)), wanted=None).solutions) > 1 and trials >= 1
    rows = [random_graphs.one_of_series(Options(interior=4, boundary=3, cycles=3, seed=k), k, 5) for k in range(1, 6)]
    table = random_graphs.csv_text(rows).splitlines()
    assert len(table) == 6 and dict(random_graphs.statistics(rows))["a graph was found for"] == "5"
    return ", ".join(f"{kind} {n}" for kind, n in sorted(made.items()))


def _is_cactus(edges):
    """Every edge lies on at most one cycle: the numbers of independent cycles of the parts connected without bridges are at most one per block."""
    def bridges(edges):
        out = []
        for k in range(len(edges)):
            a, b = edges[k]
            seen, queue = {a}, [a]
            for v in queue:
                for j, (x, y) in enumerate(edges):
                    if j != k and v in (x, y):
                        w = y if x == v else x
                        if w not in seen:
                            seen.add(w)
                            queue.append(w)
            if b not in seen:
                out.append(k)
        return out
    rest = [e for k, e in enumerate(edges) if k not in set(bridges(edges))]
    if not rest:
        return True
    for k, (a, b) in enumerate(rest):                             # without this edge all the other edges of its cycle are bridges: a cycle has as many edges as it loses
        others = rest[:k] + rest[k + 1:]
        lost = bridges(others)
        ends = Counter(v for j in lost for v in others[j]) + Counter((a, b))
        if any(n != 2 for n in ends.values()):
            return False
    return True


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
    data = [(e.key, load_edges(e.data())) for e in SMALL]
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
    data = [(e.key, load_edges(e.data())) for e in SMALL]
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


def test_step():
    """The number of the graphs with a finer step (Section 9.2, question 4)."""
    edges = load_edges({"edges": [{"a": "g1", "b": "x", "length": "2"}, {"a": "x", "b": "x", "length": "4"}]})
    numbers = [len(reconstruct(from_graph(edges, finer=n), wanted=None).solutions) for n in (1, 2, 4)]
    assert numbers == [1, 2, 8], numbers


# ---------------------------------------------------------------------- texts, reports, pictures, documentation
def test_notation():
    """Names and formulas in the texts."""
    assert notation.names("g1 – x12, Theorem 2, graph 3, v1") == "γ₁ – x₁₂, Theorem 2, graph 3, v₁"
    assert notation.names("return at x3 is -1/3, Steps 1-3") == "return at x₃ is −1/3, Steps 1-3"
    assert notation.pieces("M_j(γ',γ) and Φ_vw(2j−2)")[:2] == [("var", "M"), ("sub", "j")]
    assert notation.html("F(k) = 2^(k+1)Φ(k)") == "<i>F</i>(<i>k</i>) = 2<sup>k+1</sup>Φ(<i>k</i>)"
    assert "|Ω|</span> = 8" in notation.html("it is |Ω| = 8") and r"\nobreakdash" in notation.latex("x1–x2: 3")                       # not broken at the end of a line
    for text, variables in (("graphs with lengths in hℕ at the time (j+1)h", "hjh"), ("(b) The edges of a graph, 0.01 s, C₁₀H₈, e.g. a tree. A star", ""), ("S. Avdonin and P. Kurasov", ""),
                            ("the vectors c(γ), then A c(γ), A² c(γ); A is symmetric", "cAcAcA"), ("the matrix S. Its terms; x → a, y → b; K₃,₃", "SxaybK"), ("the graph's edges, h = 20 m", "h")):
        assert "".join(piece for style, piece in notation.pieces(text) if style == "var") == variables, text
    assert notation.latex("‖α_v‖² = 1/ν_v & 5%") == r"$\|\alpha_{v}\|^{2}$ = 1/$\nu_{v}$ \& 5\%"
    assert "(V1)" in "".join(piece for _, piece in notation.pieces("condition (V1) of Theorem 4"))
    texts = 0
    for key in ("main", "three", "tree", "fano"):
        run = reconstruct(from_graph(load_edges(EXAMPLES[key])), wanted=None)
        for method in ("space", "peeling"):
            other = from_graph(load_edges(EXAMPLES[key]))
            other.method = method
            for line in details_text(reconstruct(other, wanted=None) if method != run.method else run).splitlines():
                tex = notation.latex(line)
                assert "?" not in tex or "?" in line, line                                 # every sign is known
                assert tex.count("$") % 2 == 0 and re.sub(r"\\[{}]", "", tex).count("{") == re.sub(r"\\[{}]", "", tex).count("}"), line
                assert re.sub(r"<[^>]*>", "", notation.html(line)).strip() != "" or not line.strip()
                texts += 1
    return f"{texts} lines"


def _parsed(text):
    """The parts of a web page, read by a strict parser of XML."""
    text = re.sub(r"<(meta|br|link|col)([^>]*?)/?>", r"<\1\2/>", re.sub(r"<!DOCTYPE[^>]*>", "", text, flags=re.I)).replace("&nbsp;", " ")
    return xml.etree.ElementTree.fromstring(text)


def test_reports():
    """Every report can be written in all forms, and the forms are correct documents."""
    sizes = 0
    for key, method in (("main", "space"), ("three", "space"), ("three", "peeling"), ("folding", "space"), ("tree", "peeling"), ("fano", "space"), ("unknown-2", "space")):
        e = BY_KEY[key]
        run = from_graph(load_edges(e.data()), finer=e.finer)
        if e.secret:
            run = from_response(response_to_dict(run))
        run.method = method
        reconstruct(run, wanted=None)
        for level in report.LEVELS:
            document = report.build(run, level, e.title, places=None if e.secret else e.places)
            page, tex, text = report.to_html(document), report.to_latex(document), report.to_text(document)
            root = _parsed(page)
            pictures = [x for x in root.iter() if x.tag.endswith("svg")]
            assert pictures and "http" not in re.sub(r'xmlns(:\w+)?="[^"]*"|<a [^>]*>[^<]*</a>', "", page), key      # one file, nothing is loaded from the net
            assert tex.count(r"\begin{") == tex.count(r"\end{") and tex.count(r"\begin{tikzpicture}") >= len(e.places) // 99 + 1, key
            assert e.title in text and str(e.graphs) in text and version.__version__ in text, key
            sizes += len(page)
    run = from_graph(load_edges(EXAMPLES["petersen-one"]))
    reconstruct(run, Control(lambda: len(run.solutions) >= 40), wanted=None)                 # stopped, many graphs
    assert not run.complete and "not" in report.to_text(report.build(run, "short"))
    return f"{sizes // 1000} kB of web pages"


def test_pictures():
    """All pictures of all small examples as SVG and TikZ."""
    count = 0
    for e in SMALL:
        if e.secret:                                             # there is no picture of the graph
            continue
        run = reconstruct(from_graph(load_edges(e.data()), finer=e.finer), wanted=None)
        places = report.Places(run, e.places)
        kinds = {v: graphs.BOUNDARY if n == 1 else graphs.INTERIOR for v, n in graphs.valences(run.edges).items()}
        solution = run.solutions[-1]
        functions = [lambda s: painting.paint_given(s, run.edges, e.places, [run.measure(x[2]) for x in run.edges], kinds, graphs.hidden_vertices(run.edges), points=True),
                     lambda s: painting.paint_compared(s, run, solution.found.edges, places[len(run.solutions) - 1], solution.picture, (0, 0, s.width, s.height)),
                     lambda s: painting.paint_response(s, run, run.boundary[0]), lambda s: painting.paint_distances(s, run, solution),
                     lambda s: painting.paint_scheme(s, "space", [x.kind for x in solution.found.steps], 0), lambda s: painting.paint_logo(s, 64)]
        functions += [lambda s, k=k: painting.paint_step(s, run, solution, k, places[len(run.solutions) - 1]) for k in range(len(solution.found.steps))]
        node = solution.found.state.node
        while node is not None and node.graph.nu:
            functions.append(lambda s, node=node: painting.paint_layers(s, run, node))
            node = node.parent
        for paint in functions:
            for width, height in ((700, 420), (300, 220)):
                sheet = painting.Sheet(width, height)
                paint(sheet)
                x0, y0, x1, y1 = part = sheet.extent()
                assert x0 < x1 and y0 < y1 and "viewBox" in xml.etree.ElementTree.fromstring(sheet.svg(part=part)).attrib, e.key
                xml.etree.ElementTree.fromstring(sheet.svg())
                tikz = sheet.tikz()
                assert tikz.count("{") == tikz.count("}") and "nan" not in tikz, e.key
                count += 1
    return f"{count} pictures"


def test_documentation():
    """Links, pictures, examples and files in the documentation."""
    root = manual.FOLDER.parent
    assert manual.available() and not manual.problems(), manual.problems()
    assert {p.name for p in manual.FOLDER.glob("*.md")} == set(manual.FILES)
    assert (manual.FOLDER / "4-examples.md").read_text(encoding="utf-8") == manual.examples_page(), "run build_docs.py --text"
    pictures = {b[2].split("/")[-1] for name in manual.FILES for b in manual.load(name) if b[0] == "picture"}
    assert {p.name for p in (manual.FOLDER / "images").iterdir()} == pictures | {"window.png"}
    assert licenses.texts()[0][1].startswith(version.LICENSE) and version.AUTHOR in licenses.texts()[0][1]
    for file, words in (("CHANGELOG.md", f"## [{version.__version__}]"), ("CITATION.cff", f"version: {version.__version__}\n"), ("CITATION.cff", 'license: MIT\n')):
        assert words in (root / file).read_text(encoding="utf-8"), (file, words)
    files = manual.load("6-reports-and-files.md")
    given = [b[1] for b in files if b[0] == "code" and b[1].startswith("{")]
    for text in given:
        data = json.loads(text)
        run = from_response(data) if "response" in data else from_graph(load_edges(data))
        assert reconstruct(run, wanted=None).complete and run.solutions, text
    shown = io.StringIO()
    with contextlib.redirect_stdout(shown), contextlib.suppress(SystemExit):
        command_line(["--help"])
    for option in re.findall(r"`(--[a-z-]+)", (manual.FOLDER / "7-command-line-and-python.md").read_text(encoding="utf-8")):
        assert option in shown.getvalue() + " --full --help", option
    before, space = os.getcwd(), {}
    with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()):       # the examples in Python work, in this order
        os.chdir(folder)
        try:
            for block in manual.load("7-command-line-and-python.md"):
                if block[0] == "code" and "import" in block[1]:
                    exec(block[1], space)                        # noqa: S102
            assert {"three.html", "three.tex"} <= set(os.listdir(folder)) and space["trials"] >= 1
        finally:
            os.chdir(before)
    for name, text in (("CITATION.cff", f"version: {version.__version__}\n"), ("CHANGELOG.md", f"## [{version.__version__}]"), ("README.md", "docs/README.md")):
        path = root / name
        assert not path.exists() or text in path.read_text(encoding="utf-8"), name                # the executable contains only some of these files
    return f"{len(manual.FILES)} pages, {len(pictures)} pictures"


def test_window():
    """Opens the window, if there is a display, and uses its pages and buttons."""
    try:
        import tkinter
        from tkinter import filedialog, messagebox
        root = tkinter.Tk()
    except Exception as error:
        return f"skipped: {error}"
    from .window import Window
    from .window.help import LicenseWindow
    problems, messages, kept, asking = [], [], {name: getattr(messagebox, name) for name in ("showerror", "showinfo")}, filedialog.asksaveasfilename
    for name in kept:                                            # nobody is here to press OK
        setattr(messagebox, name, lambda title, text="", **_options: messages.append(f"{title}: {text}"))
    root.report_callback_exception = lambda kind, value, trace: problems.append(value)
    w = Window(root)

    def wait(seconds=0.05):
        end = time.time() + seconds
        while time.time() < end or w.worker.busy:
            root.update()
            time.sleep(0.002)
            assert time.time() < end + 60 and not problems, problems

    try:
        wait(0.3)
        for start in (w.find_one, w.find_all):
            start()
            wait()
            for page in w.pages.tabs:
                w.pages.select(page)
                wait()
        assert w.run.complete and len(w.run.solutions) == 1
        texts = LicenseWindow(w)
        wait()
        assert version.AUTHOR in texts.text.get("1.0", "end")
        texts.destroy()
        w.graph_page.pick("x1")                                   # a click on a vertex, then on another one
        w.graph_page.pick("b")
        assert (w.editor.a_var.get(), w.editor.b_var.get()) == ("x1", "b")
        run, places = w.run, dict(w.model.positions)              # another picture, and back: the results stay
        w.graph_page.arrange()
        assert w.run is run and w.model.positions != places
        w.undo()
        assert w.run is run and w.model.positions == places
        w.pages.select(w.details_page)
        w.details_page.show_way()
        wait()
        assert root.focus_lastfor() is w.details_page.tree        # it has the keyboard now, and not a list at the left side
        with tempfile.TemporaryDirectory() as folder:             # everything which can be saved, and opened again
            name = [""]
            filedialog.asksaveasfilename = lambda **_options: name[0]
            for file, save in (("graph.json", w.save_graph), ("response.json", w.save_response), ("record.txt", w.details_page.save), ("report.html", w.report_page.save),
                               ("report.tex", w.report_page.save), ("report.txt", w.report_page.save), ("found.json", w.all_page.save), ("graph.svg", w.graph_page.board.save),
                               ("graph.tex", w.graph_page.board.save), ("step.svg", w.steps_page.board.save), ("search.svg", w.details_page.board.save)):
                name[0] = os.path.join(folder, file)
                save()
                assert os.path.getsize(name[0]) > 100, file
            assert "<svg" in open(os.path.join(folder, "report.html"), encoding="utf-8").read()
            w.graph_page.board.copy_tikz()
            assert "tikzpicture" in root.clipboard_get()
            board, sheet = w.graph_page.board, w.graph_page.board.sheet()
            whole = painting.Sheet(board.width, board.height)
            board.paint(whole)
            assert len(sheet.items) == len(whole.items) and sheet.height < whole.height and sheet.width <= whole.width, (sheet.height, whole.height)
            w.report_page.copy()
            for file in ("graph.json", "found.json", "response.json"):
                w.read_file(os.path.join(folder, file))
                assert bool(w.model.edges) == (file != "response.json"), file
                w.find_all()
                wait()
                assert w.run.complete and len(w.run.solutions) == 1, file
            open(os.path.join(folder, "wrong.json"), "w").write('{"edges": [{"a": "g1", "b": "x", "length": "one"}]}')
            w.read_file(os.path.join(folder, "wrong.json"))
            assert len(messages) == 1 and w.model.response is not None, messages
            messages.clear()
        w.left.select(w.examples)
        wait(0.2)
        for key in ("unknown-1", "three"):                        # the list of the examples follows
            w.open_example(key)
            wait()
            assert w.examples.tree.bbox(key), key
        w.find_all()
        wait()
        assert len(w.run.solutions) == 3
        for k in range(3):
            w.choose(k)
            w.move(1)
        w.glued.set(True)
        w.glue_changed()
        w.pages.select(w.report_page)
        for level in report.LEVELS.values():
            w.report_page.level.set(level)
            w.report_page.build()
            wait()
        w.pages.select(w.all_page)
        w.all_page.take()                                         # the graph chosen as the given one, then back
        wait()
        assert w.model.edges and w.run is None
        w.undo()
        for name in manual.FILES:
            w.manual(name)
            wait()
        w.manual_page.wanted.set("gluing")
        w.manual_page.search()
        w.manual_page.follow("program:example/main")
        assert w.example == "main"
        w.random.vars["seed"].set("5")
        for kind in KINDS.values():
            w.random.kind.set(kind.title)
            w.new_random()
            wait()
            assert not messages and w.model.edges, (kind.title, messages)
        assert w.random.vars["valence"].get() == ""
        w.clear()
        for a, b, n in (("g1", "x", "1"), ("x", "y", "2"), ("x", "y", "2"), ("y", "y", "1")):     # the graph of the page First steps
            w.editor.a_var.set(a)
            w.editor.b_var.set(b)
            w.editor.length_var.set(n)
            w.editor.add_edge()
        w.find_all()
        wait()
        assert len(w.run.solutions) == 4
        w.make_glued()
        w.attach_all()
        w.open_example("unknown-1")
        assert w.model.response is not None and not w.model.edges
        w.find_all()
        wait()
        assert len(w.run.solutions) == 1
        w.larger(1)
        w.larger(0)
        wait()
        assert not problems and not messages, (problems, messages)
        w.make_partner()                                          # there is no graph: it is said, and nothing happens
        w.editor.add_edge()
        assert len(messages) == 2 and w.model.response is not None, messages
        return f"Tk {root.tk.call('info', 'patchlevel')}, scale {w.look.scale}"
    finally:
        for name, function in kept.items():
            setattr(messagebox, name, function)
        filedialog.asksaveasfilename = asking
        w.worker.close()
        root.destroy()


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
    notation.console()
    arguments = sys.argv[1:]
    full, words = "--full" in arguments, [a for a in arguments if not a.startswith("-")]
    tests = [(test_lengths, ()), (test_types, ()), (test_random_generator, ()), (test_random_simple, ()), (test_random_kinds, ()), (test_examples, (True,) if full else ()), (test_step, ()),
             (test_response_only, ()), (test_random_accessible, ()), (test_hidden, ()), (test_completeness, ()), (test_details, ()), (test_peeling, ()), (test_orders, ()), (test_native, ()),
             (test_notation, ()), (test_reports, ()), (test_pictures, ()), (test_documentation, ()), (test_window, ())]
    tests += [(test_enumeration, key) for key in TABLE if full or key == (1, 2)]
    for test, given in tests:
        if words and not any(word in test.__name__ for word in words):
            continue
        started = time.time()
        result = test(*given)
        print(f"ok   {test.__name__}{given if given else ''}  {time.time() - started:.1f} s  {result or ''}", flush=True)


if __name__ == "__main__":
    main()
