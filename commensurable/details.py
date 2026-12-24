"""The detailed record of a run: for every step what is used, what is computed, what is found and what is checked.

``details_of(run).items()`` is a tree of items. The texts and the children of an item are made only when they are asked for, so
the record costs nothing until it is looked at, and it can be opened while the search is still running. All the numbers are those
of the run; the lines marked as checks are evaluated when the item is shown.

    Data
    Step 1   the moments; the basis, the Gram matrix and A; the function 1 and the total length; the vertices next to the boundary
    Step 2   every vertex passed
    Step 3   the numbers Phi and F; every edge which is subtracted; the result
    Step 4   the tree of all the choices of the layers, with the reasons why they are rejected
    Results  the checks of every graph found

If the leaves are peeled off (``peeling.py``), Steps 1 and 2 are replaced by the boundary edges, the sheaves and the core.

The numbers of formulas and statements are those of the article.
"""
from . import graphs
from .solver import _path_walks
from .space import text as exact

USED, COMPUTED, FOUND, CHECKED = PARTS = ("Used", "Computed", "Found", "Checked")


def text(x):
    """Exact text of a rational number (of flint or a Fraction)."""
    return exact(x) if hasattr(x, "q") else str(x)


class Item:
    """One entry. ``status``: "" neutral, "good", "bad", "same" (repetition), "open" (not finished); ``result`` a short text."""

    def __init__(self, title, make=None, children=None, status="", result="", node=None, key=None, leads=False):
        self.title, self._make, self._children = title, make, children
        self.status, self.result, self.node, self.key = status, result, node, key
        self.leads = leads                                      # it belongs to the way to a graph found
        self._items = None

    @property
    def has_children(self):
        return self._children is not None

    def children(self):
        if self._items is None:
            self._items = list(self._children()) if self._children else []
        return self._items

    def parts(self):
        """[(part, [(kind, line)])]; kinds: "" text, "table" fixed width, "ok" and "bad" checks."""
        page = Page()
        if self._make is not None:
            self._make(page)
        return [(name, page.lines[name]) for name in PARTS if page.lines[name]]


class Page:
    """Collects the lines of an item."""

    def __init__(self):
        self.lines = {name: [] for name in PARTS}

    def used(self, *lines):
        self.lines[USED] += [("", line) for line in lines]

    def computed(self, *lines):
        self.lines[COMPUTED] += [("", line) for line in lines]

    def found(self, *lines):
        self.lines[FOUND] += [("", line) for line in lines]

    def table(self, name, rows):
        self.lines[name] += [("table", row) for row in rows]

    def check(self, passed, line):
        self.lines[CHECKED].append(("ok" if passed else "bad", line))
        return passed


def aligned(rows):
    """Rows of texts as lines with columns of equal width."""
    if not rows:
        return []
    widths = [max(len(row[k]) for row in rows if k < len(row)) for k in range(max(len(row) for row in rows))]
    return ["  ".join(e.ljust(widths[0]) if k == 0 else e.rjust(widths[k]) for k, e in enumerate(row)).rstrip() for row in rows]


def product_text(*factors):
    """A product; the factors 1 are left out."""
    factors = [text(f) if not isinstance(f, int) else str(f) for f in factors]
    kept = [f for f in factors if f != "1"]
    return "·".join(kept) or "1"


def count_text(n, one, many=None):
    return f"{n} {one if n == 1 else many or one + 's'}"


class Details:
    """``most``: how many terms, columns or matrix rows are written out; None: everything."""

    def __init__(self, run, most=12):
        self.run, self.most = run, most
        self._products = None

    # -- helpers ------------------------------------------------------------------
    def _cut(self, items, joiner=", ", what="more", most=None):
        items, most = list(items), most or self.most
        if most is None or len(items) <= most:
            return joiner.join(items)
        return joiner.join(items[:most]) + f"{joiner}… ({len(items) - most} {what})"

    def _series(self, page, part, head, columns, start, count):
        """A table: one row for every k, one column for every pair. ``columns``: [(name, function k -> number)]."""
        shown = columns if self.most is None else columns[:self.most]
        last = count if self.most is None else min(count, 2 * self.most)
        rows = [[head] + [name for name, _ in shown]]
        rows += [[str(k)] + [text(value(k)) for _, value in shown] for k in range(start, start + last)]
        page.table(part, aligned(rows))
        rest = []
        if len(columns) > len(shown):
            rest.append(f"{len(columns) - len(shown)} more pairs")
        if last < count:
            rest.append(f"{head} up to {start + count - 1}")
        if rest:
            page.table(part, ["… (" + ", ".join(rest) + "; all of them are in the saved record)"])

    def _matrix(self, page, part, name, matrix, labels):
        rows, size = matrix.tolist(), len(labels)
        shown = size if self.most is None else min(size, self.most)
        page.table(part, [f"{name} ="] + aligned([[""] + labels[:shown]] + [[labels[i]] + [text(e) for e in rows[i][:shown]]
                                                                           for i in range(shown)]))
        if shown < size:
            page.table(part, [f"… (the first {shown} of {size} rows and columns; the whole matrix is in the saved record)"])

    def _vector(self, x):
        """Coordinates in the basis A^j c_gamma."""
        terms = []
        for (j, g), e in zip(self.run.space.index, x.entries()):
            if e != 0:
                terms.append(("" if e == 1 else "-" if e == -1 else f"{text(e)}·") + self._basis_name(j, g))
        return self._cut(terms, " + ").replace("+ -", "− ") or "0"

    def _basis_name(self, j, g):
        name = self.run.space.boundary[g]
        return f"c({name})" if j == 0 else f"A c({name})" if j == 1 else f"A^{j} c({name})"

    # -- the tree -------------------------------------------------------------------
    def items(self):
        out = [Item("Data: the boundary response", self._data)]
        first, ready = self._first_items()
        return out + first + (self._later_items() if ready else [])

    def _failure(self):
        record = self.run.record
        return Item("The data are not those of a Kirchhoff graph", lambda page: page.check(False, record.failure), status="bad")

    def _first_items(self):
        """The first part of the method; is it finished?"""
        run, record, state, out = self.run, self.run.record, self.run.record.state, []
        if run.space is None:
            return out, False
        out.append(Item("Step 1: the space and the first vertices", self._step1, self._step1_items, key="R1"))
        if state is None:
            return out + ([self._failure()] if record.failure else []), False
        passed = [s for s in state.steps if s.kind == "P"]
        out.append(Item("Step 2: passing along the edges", self._step2, self._step2_items if passed else None, key="P",
                        result=f"{count_text(len(state.v) - state.steps[0].vertices, 'vertex', 'vertices')} found" if passed else
                        "nothing to do"))
        if record.failure:
            return out + [self._failure()], False
        return out, True

    def _later_items(self):
        """Steps 3 and 4 and the results."""
        run, record, out = self.run, self.run.record, []
        if record.pulses is not None:
            result = next((e for e in record.closing if e[0] == "result"), None)
            good = result is not None and result[1] is not None
            out.append(Item("Step 3: closing", self._step3, self._step3_items, key="C",
                            status="good" if good else "", leads=good,
                            result="" if result is None else "a graph is found" if good else "hidden vertices"))
        else:
            out.append(Item("Steps 3 and 4 are not needed", self._all_found, key="C", result="no open edges"))
        if record.search is not None:
            root = record.search.root
            if root.budget is not None or root.children:
                found = sum(1 for s in run.solutions if s.found.state.hidden is not None)
                out.append(Item("Step 4: the layers", lambda page: self._root(page),
                                lambda: self._choices(root), key="L", node=root, leads=root.alive,
                                status="good" if root.alive else "bad" if root.done else "open",
                                result=f"{count_text(found, 'graph')} found" if found else
                                "no other graph" if root.done and run.solutions else "no graph" if root.done else "not finished"))
            else:
                out.append(Item("Step 4: the layers", self._not_run, key="L", result="not started"))
        elif record.pulses is not None and record.closing:
            out.append(Item("Step 4: the layers", self._not_run, key="L", result="not started"))
        if run.solutions:
            out.append(Item("The graphs found and their checks", self._results, self._result_items, status="good" if all(
                c.passed for s in run.solutions for c in s.checks) else "bad", key="G",
                result=count_text(len(run.solutions), "graph")))
        return out

    # -- data -------------------------------------------------------------------------
    def _data(self, page):
        run = self.run
        if run.edges is not None:
            page.used("The given graph: " + self._cut((f"{a}–{b}: {run.measure(n)}" for a, b, n in run.edges), most=40) + ".",
                      "It is used here, to compute its response, and then only in the final comparison.")
        else:
            page.used("Only the response is given.")
        page.computed(f"The step h = {run.measure(1)}: all the lengths are multiples of h. The boundary: "
                      f"{self._cut(run.boundary)}.",
                      "The response to the δ-pulse sent from γ at the time 0 consists of the pulses M_j(γ', γ) received at γ' at the "
                      "times (j+1)h, see (2.4). At a vertex of valence ν a wave is transmitted with the amplitude 2/ν and reflected with 2/ν − 1.")
        names = run.boundary
        columns = [(f"M({a},{b})", lambda j, a=a, b=b: run.pulses[j][a, b]) for i, a in enumerate(names) for b in names[i:]]
        self._series(page, COMPUTED, "j", columns, 0, len(run.pulses))
        page.found(f"{len(run.pulses)} pulses for every pair, up to the time {run.measure(len(run.pulses))}. "
                   "From here on only these numbers are used.")
        page.check(all(row[a, b] == row[b, a] for row in run.pulses for a in names for b in names),
                   "Reciprocity: M_j(γ', γ) = M_j(γ, γ') for all the pairs.")

    # -- Step 1 -----------------------------------------------------------------------
    def _step1(self, page):
        S, run = self.run.space, self.run
        page.used("The pulses M_j.")
        page.computed("The moments μ_j, then the basis A^j c(γ), its Gram matrix and the matrix of A, the function 1, "
                      "and the numbers of the vertices next to the boundary. Open the entry to see each of them.")
        page.found(f"The space of the vertices ℋ_Γ has the dimension N = {S.N}, the total length is |Ω| = {run.measure(int(S.steps.p))}.")
        state = run.record.state
        if state is not None:
            first = state.steps[0].vertices
            page.found("Vertices next to the boundary: " + self._cut(
                f"{state.names[i]} (valence {text(state.nu[i])})" for i in range(first)) + ".")

    def _step1_items(self):
        yield Item("The moments", self._moments)
        yield Item("Basis, Gram matrix and operator A", self._basis)
        yield Item("Function 1 and total length", self._length)
        state = self.run.record.state
        if state is not None:
            for i in range(state.steps[0].vertices):
                yield Item(f"Vertex {state.names[i]}, next to {', '.join(self._beside(i))}", lambda page, i=i: self._vertex(page, i),
                           result=f"valence {text(state.nu[i])}")

    def _moments(self, page):
        S, names = self.run.space, self.run.space.boundary
        page.used("The pulses M_j and the formula (4.4): 2⟨p_{j−1}(A)c(γ), c(γ')⟩ = M_j(γ',γ) − M_{j−2}(γ',γ) + δ, where p_n are the "
                  "Chebyshev polynomials of the second kind and δ = 1 for j = 1, γ = γ'.")
        page.computed("The moments μ_j(γ',γ) = ⟨A^j c(γ), c(γ')⟩:")
        size = range(len(names))
        columns = [(f"μ({names[a]},{names[b]})", lambda j, a=a, b=b: S.moments[j][a][b]) for a in size for b in size if a <= b]
        self._series(page, COMPUTED, "j", columns, 0, len(S.moments))
        page.found("μ_0(γ,γ) = ‖c(γ)‖² = 1/(valence of the vertex next to γ): " + self._cut(
            f"{g}: {text(S.moments[0][k][k])}" for k, g in enumerate(names)) + ".")
        page.check(all(m[a][b] == m[b][a] for m in S.moments for a in size for b in size), "The matrices μ_j are symmetric.")

    def _basis(self, page):
        S = self.run.space
        labels = [f"{j},{S.boundary[g]}" for j, g in S.index]
        page.used("The moments: ⟨A^i c(γ), A^j c(γ')⟩ = μ_{i+j}(γ',γ).")
        page.computed("The vectors c(γ), then A c(γ), A² c(γ), … are taken in turn. A vector is kept if it is independent of those "
                      "kept before; if not, the higher powers for the same γ are not needed.")
        dropped = []
        for g, name in enumerate(S.boundary):
            dropped.append(self._basis_name(sum(1 for _, k in S.index if k == g), g))
        page.computed("Kept: " + self._cut((self._basis_name(j, g) for j, g in S.index), most=40) + ".",
                      "The first dependent ones: " + self._cut(dropped, most=40) + ".")
        self._matrix(page, COMPUTED, "Gram matrix G (row and column (j, γ) for A^j c(γ))", S.G, labels)
        self._matrix(page, COMPUTED, "Matrix of the operator A in this basis, A = G⁻¹ (μ_{i+j+1})", S.A, labels)
        page.found(f"N = dim ℋ_Γ = {S.N}.")
        page.check(S.G.rank() == S.N, "The Gram matrix is not degenerate: the vectors kept are independent.")
        B = S.G * S.A
        page.check(B == B.transpose(), "A is a symmetric operator in ℋ_Γ.")

    def _length(self, page):
        S, run = self.run.space, self.run
        page.used("A and c(γ); the equation A 1 = 1 − Σ c(γ), and ‖1‖² = Σ ν_v = 2|Ω|/h − |Γ| (Proposition 5).")
        page.computed("1 = (I − A)⁻¹ Σ c(γ) = " + self._vector(S.u) + ".", f"‖1‖² = {text(S.uu)}, |Γ| = {len(S.boundary)}.")
        page.found(f"The sum of the valences of all the vertices is {text(S.uu)}.",
                   f"The total length is |Ω| = ({text(S.uu)} + {len(S.boundary)})/2 · h = {run.measure(int(S.steps.p))}.")
        page.check(S.steps.q == 1, "The total length is a multiple of h.")
        need = graphs.pulse_count(int(S.steps.p))
        page.check(len(run.pulses) >= need, f"The pulses are known up to the time 2|Ω| + h = {run.measure(need)}: this is enough.")

    # -- a vertex found in Step 1 or 2 ----------------------------------------------------
    def _beside(self, i):
        state = self.run.record.state
        return [g for g, c in zip(state.S.boundary, state.S.c) if c == state.v[i]]

    def _tables(self):
        """Matrices of <x, y> and <Ax, y> for the vectors of the found vertices."""
        if self._products is None:
            from flint import fmpq_mat
            state = self.run.record.state
            V = fmpq_mat(len(state.v), state.S.N, [e for v in state.v for e in v.entries()])
            left = V * state.S.G
            self._products = ((left * V.transpose()).tolist(), (left * state.S.A * V.transpose()).tolist())
        return self._products

    def _vertex(self, page, i):
        """The vector of the vertex i and its place among the vertices 0..i."""
        state, S = self.run.record.state, self.run.space
        name, names, beside = state.names[i], state.names, self._beside(i)
        plain, moved = self._tables()
        nu, source = state.nu[i], state.came[i]
        if source is None:
            page.used(f"The vector c({beside[0]})" + (f" = c({') = c('.join(beside[1:])}): these boundary vertices have a common neighbor"
                                                     if len(beside) > 1 else "") + f": it is the vector of the vertex next to {beside[0]}.")
            page.computed(f"‖α({name})‖² = ‖c({beside[0]})‖² = ½(1 + M_1({beside[0]},{beside[0]})) = {text(plain[i][i])}.")
        else:
            page.used(f"{names[source]} is found and has exactly one open edge, o = 1. Its equation ν A α({names[source]}) = Σ m α has one unknown "
                      "term, and this is the vector of the next vertex (5.1).")
            old = [(j, state.nu[source] * state.nu[j] * moved[source][j]) for j in range(i)]
            page.computed(f"α({name}) = z({names[source]}) = {text(state.nu[source])} A α({names[source]})"
                          + "".join(f" − {'' if m == 1 else text(m) + ' '}α({names[j]})" for j, m in old if m != 0) + ".",
                          f"‖α({name})‖² = {text(plain[i][i])}.")
        page.computed(f"α({name}) = {self._vector(state.v[i])}.")
        page.computed(f"The valence ν({name}) = 1/‖α‖² = {text(nu)}.")
        joined, loops = [], nu * nu * moved[i][i]
        for j in range(i):
            m = nu * state.nu[j] * moved[i][j]
            if m != 0:
                joined.append((names[j], m))
        page.computed("Edges to the found vertices, m = ν ν' ⟨Aα, α'⟩ (4.2): " + (self._cut(
            f"m({name},{w}) = {text(m)}" for w, m in joined) if joined else "all the numbers are zero") + "."
            + (f" Loop ends: {text(loops)}." if loops != 0 else ""))
        spent = len(beside) + sum((m for _, m in joined), S.uu * 0) + loops
        opened = nu - spent
        page.computed(f"Open edges: o({name}) = ⟨1, z({name})⟩ = {text(nu)} − {text(spent)} = {text(opened)}.")
        page.computed("Eikonal coordinates: τ_γ = 1 + min{k : ⟨A^k c(γ), α⟩ ≠ 0} = "
                      + self._cut(f"{text(t)} ({g})" for g, t in zip(S.boundary, S.coordinates(state.v[i]))) + ", in units of h.")
        kind = "a point of valence 2 inside an edge" if nu == 2 else f"a branching vertex of valence {text(nu)}"
        page.found(f"{name}: {kind}" + (f", joined to {', '.join(w for w, _ in joined)}" if joined else "")
                   + f"; open edges: {text(opened)}.", f"Distances to the boundary: {state.distances(i)}.")
        page.check(nu.q == 1 and nu >= 2, f"1/‖α‖² = {text(nu)} is an integer ≥ 2.")
        mean = S.ip(S.u, state.v[i])
        page.check(mean == 1, f"⟨1, α⟩ = {text(mean)} (it must be 1).")
        if i:
            page.check(all(plain[i][j] == 0 for j in range(i)),
                       f"α({name}) is orthogonal to the vectors of the {count_text(i, 'vertex', 'vertices')} found before.")
        page.check(all(m.q == 1 and m > 0 for _, m in joined) and loops.q == 1 and loops >= 0 and int(loops.p) % 2 == 0,
                   "The numbers of edges are nonnegative integers, the number of loop ends is even.")
        page.check(opened >= 0, "There are not more edges than the valence allows"
                   + (", and the equation ν A α = Σ m α holds: no open edges are left." if opened == 0 else "."))

    # -- Step 2 -----------------------------------------------------------------------
    def _step2(self, page):
        state, first = self.run.record.state, self.run.record.state.steps[0]
        page.used("The found vertices v with their open edges: z_v = ν_v A α_v − Σ m_vw α_w is the sum of the vectors of the neighbors "
                  "which are not found, o_v = ⟨1, z_v⟩ is their number (5.1).")
        page.computed("After Step 1 the numbers of the open edges are " + self._cut(
            f"o({state.names[i]}) = {o}" for i, o in enumerate(first.open)) + ".")
        new = len(state.v) - first.vertices
        if new:
            page.found(f"{count_text(new, 'vertex', 'vertices')}, one after another: "
                       + self._cut((state.names[i] for i in range(first.vertices, len(state.v))), most=40) + ".")
        page.computed("Whenever o_v = 1, the vector z_v is that of the next vertex; its valence, edges and open edges are "
                      "computed, and the step is repeated.") if new else None
        rest = [(state.names[i], o) for i, o in enumerate(state.op) if o > 0]
        if rest:
            page.found("Vertices with open edges at the end: " + self._cut(f"{v}: {text(o)}" for v, o in rest) + ".")
        else:
            page.found("There are no open edges left.")
        page.check(all(o != 1 for o in state.op), "No found vertex has exactly one open edge: the step cannot be applied any more.")

    def _step2_items(self):
        state = self.run.record.state
        before = state.steps[0].vertices
        for number, step in enumerate(state.steps[1:], 1):
            if step.kind != "P":
                continue
            start, end = before, step.vertices
            before = end
            if end - start == 1:
                yield Item(step.title, lambda page, i=start: self._vertex(page, i), key=("P", number))
            else:
                yield Item(step.title, lambda page, s=step, a=start, b=end: self._passage(page, s, a, b),
                           lambda a=start, b=end: [Item(f"Vertex {state.names[i]}", lambda page, i=i: self._vertex(page, i),
                                                        result=f"valence {text(state.nu[i])}") for i in range(a, b)],
                           key=("P", number), result=count_text(end - start, "vertex", "vertices"))

    def _passage(self, page, step, start, end):
        state = self.run.record.state
        page.used(f"The single open edge of {state.names[state.came[start]]}.")
        page.computed(f"{end - start} vectors one after another; every entry below shows one of them.")
        page.found(*step.lines[1:])
        page.check(True, "Every vector satisfies the conditions (4.2) of a vertex; they are listed in the entries below.")

    def _all_found(self, page):
        state = self.run.record.state
        page.used("The found vertices and the numbers of their open edges.")
        page.found("There are no open edges, so all the vertices and all the edges are found by Steps 1 and 2.")
        page.check(len(state.v) == state.S.N, f"The number of the found vertices {len(state.v)} is the dimension N = {state.S.N}.")
        total = sum(state.nu, state.S.uu * 0)
        page.check(total == state.S.uu, f"The sum of their valences {text(total)} is ‖1‖² = {text(state.S.uu)}.")

    # -- Step 3 -----------------------------------------------------------------------
    def _open_names(self):
        state = self.run.record.state
        return [state.names[x] for x in self.run.record.active]

    def _pairs(self, name):
        """[(pair, name of the pair)] of the open vertices, by their numbers in ``active``."""
        names = self._open_names()
        size = range(len(names))
        return [((a, b), f"{name}({names[a]},{names[b]})") for a in size for b in size if a <= b]

    def _step3(self, page):
        record, state = self.run.record, self.run.record.state
        page.used("The found vertices with open edges: " + self._cut(
            f"{state.names[x]} ({text(state.op[x])})" for x in record.active) + ". They are the new sources and receivers.")
        page.computed("The pulses between them through the unknown part, Φ_vw(k) and F_vw(k) = 2^(k+1) Φ_vw(k). An edge of the length ℓh "
                      "between v and w gives F_vw(ℓ−2) = 1 as its first pulse. The edges are read off and subtracted one after another.")
        result = next((e for e in record.closing if e[0] == "result"), None)
        if result is not None:
            self._closing_result(page, result)

    def _step3_items(self):
        record, state = self.run.record, self.run.record.state
        names, L = state.names, self.run.measure
        yield Item("The numbers Φ and F", self._phi)
        for number, event in enumerate(record.closing):
            status = ""
            if event[0] == "edge":
                _, x, y, length, n, _ = event
                title = f"{'Edge' if n == 1 else f'{n} edges'} {names[x]}–{names[y]} of length {L(length)}"
            elif event[0] == "loop":
                _, x, length, n, _ = event
                title = f"{'Loop' if n == 1 else f'{n} loops'} at {names[x]} of length {L(length)}"
            elif event[0] == "echo":
                title, (_, _, rest, ends) = f"The pulses which return to {names[event[1]]}", event
                status = "bad" if ends < 0 or int(ends.p) % 2 or ends == 0 and any(rest) else ""
            else:
                title, status = "Result of Step 3", "good" if event[1] is not None else "bad"
            yield Item(title, lambda page, k=number: self._closing(page, k), status=status)

    def _phi(self, page):
        record, state = self.run.record, self.run.record.state
        values = record.pulses.values
        page.used("The vectors z_v of the vertices with open edges and the operator A_X = P_X A P_X, where P_X is the projector onto the "
                  "orthogonal complement of the vectors of the found vertices (5.2).")
        for x in record.active[:self.most]:
            page.computed(f"z({state.names[x]}) = {self._vector(state.z[x])};  o({state.names[x]}) = {text(state.op[x])}.")
        self._phi_tables(page)
        left = state.left
        page.found(f"The sum of the valences of the vertices which are not found: ‖1‖² − Σ ν_v = {text(state.S.uu)} − "
                   f"{text(state.S.uu - left)} = {text(left)}.", self._enough())
        page.check(all(values[0][a][a] > 0 for a in range(len(record.active))), "Φ_vv(0) = ‖z_v‖² > 0 for every open vertex.")

    def _enough(self):
        """Which numbers are compared in Steps 3 and 4, and why they are enough."""
        state, last = self.run.record.state, self.run.record.last
        return (f"The vectors A_X^k z_v span a space of the dimension N − |Y| = {state.S.N} − {len(state.v)} = {last // 2}, where |Y| is the number of the "
                f"found vertices. So a graph has the given response if its numbers Φ(k) are equal to the given ones for k ≤ 2(N − |Y|) = {last} (Lemma 6.2).")

    def _phi_tables(self, page):
        values = self.run.record.pulses.values
        page.computed("Φ_vw(k) = ⟨A_X^k z_v, z_w⟩, the sum over the walks from v to w with k+1 points in the unknown part:")
        count = self.run.record.last + 1
        self._series(page, COMPUTED, "k", [(n, lambda k, p=p: values[k][p[0]][p[1]]) for p, n in self._pairs("Φ")], 0, count)
        page.computed("F_vw(k) = 2^(k+1) Φ_vw(k):")
        self._series(page, COMPUTED, "k", [(n, lambda k, p=p: values[k][p[0]][p[1]] * 2 ** (k + 1)) for p, n in self._pairs("F")], 0, count)

    def _numbers(self, values):
        return "(" + self._cut([text(e) for e in values], most=self.most and 2 * self.most) + ")"

    def _closing(self, page, number):
        record, state = self.run.record, self.run.record.state
        names, L, event = state.names, self.run.measure, record.closing[number]
        if event[0] == "result":
            self._closing_result(page, event)
            return
        values, active = record.pulses.values, record.active
        count = record.last + 1
        given = lambda x, y: [values[k][active.index(x)][active.index(y)] * 2 ** (k + 1) for k in range(count)]
        earlier = record.closing[:number]
        if event[0] == "edge":
            _, x, y, length, n, rest = event
            before = next((e[5] for e in reversed(earlier) if e[0] == "edge" and e[1:3] == (x, y)), None)
            page.used(f"F({names[x]},{names[y]})" + (" after the subtractions made before" if before else "") + ": "
                      + self._numbers(before or given(x, y)))
            page.computed(f"The first nonzero number is F({length - 2}) = {n}. So {count_text(n, 'edge')} of length "
                          f"(k+2)h = {L(length)} join{'s' if n == 1 else ''} {names[x]} and {names[y]}.",
                          f"One such edge gives (T^k)_(1,{length - 1}), k = 0, 1, …: " + self._numbers(_path_walks(length, count)[1]) + ".",
                          "What is left after the subtraction: " + self._numbers(rest) + ".")
            page.found(f"{count_text(n, 'edge')} {names[x]}–{names[y]}, length {L(length)}.")
            used = lambda v: sum(e[4] for e in earlier if e[0] == "edge" and v in e[1:3])
            page.check(True, f"F({length - 2}) = {n} is a positive integer.")
            for v in (x, y):
                page.check(used(v) + n <= state.op[v], f"{names[v]}: {used(v) + n} of the {text(state.op[v])} open edges are used.")
        elif event[0] == "echo":
            _, x, rest, ends = event
            page.used(f"F({names[x]},{names[x]}): " + self._numbers(given(x, x)))
            joined = [e for e in earlier if e[0] == "edge" and x in e[1:3]]
            page.computed("The contributions of the edges found: " + (self._cut(
                f"{product_text(e[4], 1)} × (T^k)_(1,1) of the edge of length {L(e[3])}" for e in joined) if joined else "none") + ".",
                "What is left: " + self._numbers(rest) + ".")
            page.found(f"{text(ends)} open ends at {names[x]} are left; they can only belong to loops." if ends else
                       f"All the open edges of {names[x]} are used.")
            page.check(ends >= 0 and int(ends.p) % 2 == 0, f"The number of the ends left, {text(ends)}, is even and not negative.")
            if ends == 0:
                page.check(not any(rest), "Nothing is left.")
        else:
            _, x, length, n, rest = event
            previous = next(e for e in reversed(earlier) if e[0] in ("echo", "loop") and e[1] == x)
            before = previous[2] if previous[0] == "echo" else previous[4]
            page.used(f"F({names[x]},{names[x]}) after the subtractions made before: " + self._numbers(before))
            page.computed(f"The free ends are compared with infinite edges. The first difference is at k = {length - 2}: the waves which "
                          f"went around {count_text(n, 'loop')} of length {L(length)} come back.",
                          f"One such loop gives 2[(T^k)_(1,1) + (T^k)_(1,{length - 1})].",
                          "What is left after the subtraction: " + self._numbers(rest) + ".")
            page.found(f"{count_text(n, 'loop')} at {names[x]}, length {L(length)}.")
            page.check(True, "The number of the loops is a positive integer, not more than half of the ends left.")

    def _closing_result(self, page, event):
        state, L, (_, found, why) = self.run.record.state, self.run.measure, event
        if found is None:
            page.found("Closing is not possible, there are hidden vertices. Go to Step 4.")
            page.check(False, f"{why[0].upper()}{why[1:]}.")
            return
        page.found("The last edges: " + self._cut((f"{'' if n == 1 else f'{n} × '}{state.names[x]}–{state.names[y]}, length {L(length)}"
                                                 for x, y, length, n in found), "; ", most=40) + ".")
        page.check(True, f"All the numbers F(k), k ≤ {self.run.record.last}, are explained by these edges, and no open edges remain. These numbers are "
                         "enough, see 'The numbers Φ and F'.")
        page.check(True, f"The sum of the valences of the points on them is {text(state.left)}, as it must be.")

    # -- Step 4 -----------------------------------------------------------------------
    def _not_run(self, page):
        page.found("A graph was found before this step, and the search was not continued."
                   if self.run.solutions else "The search was stopped before this step.",
                   "'Find all graphs' runs the search to its end.")

    @staticmethod
    def _entries(node):
        """The choices of the next layer: (numbered ones, vertices without suitable edges inside, repetitions), each as (vertices, edges)."""
        numbered, unsuitable, again = [], [], []
        for chosen in list(node.children):
            if chosen.children:
                for leaf in list(chosen.children):
                    (again if leaf.status == "repeated" else numbered).append((chosen, leaf))
            elif not chosen.missing:
                (again if chosen.status == "repeated" else unsuitable).append((chosen, None))
        return numbered, unsuitable, again

    def _stands_for(self, node):
        """The numbers of the partial graphs which stand for a node of the record: those with the same vertices and edges."""
        if node.status == "repeated":
            return self._stands_for(node.same)
        if node.kind == "graph":
            return [node.graph.number]
        out = []
        for leaf in list(node.children):
            out += [e for e in self._stands_for(leaf) if e not in out]
        return out

    def _same(self, node):
        """Which choices a repetition repeats."""
        numbers = self._stands_for(node.same)
        if not numbers:
            return ""
        return f"choice {numbers[0]}" if len(numbers) == 1 else "choices " + (
            ", ".join(numbers) if len(numbers) < 4 else f"{numbers[0]}, …, {numbers[-1]}")

    def _choices(self, node):
        """The entries for the choices of the next layer."""
        (numbered, unsuitable, again), j = self._entries(node), node.layer + 1
        for chosen, leaf in numbered:
            yield self._entry(chosen, leaf, f"Layer {j}, choice {leaf.graph.number}")
        if unsuitable:
            yield Item(f"Layer {j}: vertices without suitable edges", lambda page: self._unsuitable(page, j), lambda: [
                self._entry(chosen, leaf, f"Layer {j}, only vertices") for chosen, leaf in unsuitable],
                "bad" if all(chosen.done for chosen, _ in unsuitable) else "open", count_text(len(unsuitable), "choice"), key=("again", id(node)))
        if again:
            yield Item(f"Layer {j}: repetitions", lambda page: self._again(page, j), lambda: [
                self._entry(chosen, leaf, f"Layer {j}, {self._same(leaf or chosen) or 'an earlier choice'} again") for chosen, leaf in again],
                "same", count_text(len(again), "choice"), key=("again", id(node)))
        inside = sum(chosen.missing for chosen in node.children)
        if node.missing or inside:
            yield Item(f"Layer {j}: {count_text(node.missing + inside, 'more choice')}", self._too_many, status="open")

    def _entry(self, chosen, leaf, name):
        last = leaf or chosen
        status, result = self._verdict(chosen, leaf)
        deeper = leaf is not None and (leaf.children or leaf.missing)
        return Item(f"{name}: {self._short(chosen, leaf)}", lambda page: self._choice(page, chosen, leaf),
                    (lambda: self._choices(leaf)) if deeper else None, status, result, last, ("L", chosen.layer, id(last)),
                    leads=last.alive)

    def _again(self, page, j):
        page.found(f"These choices of the layer {j} give partial graphs which differ from those considered before only by a relabeling of the new "
                   "vertices. They are skipped and get no numbers of their own.")

    def _unsuitable(self, page, j):
        page.found(f"These vertices of the layer {j} satisfy the equations for Φ({2 * j - 2}), but no edges between them satisfy those for "
                   f"Φ({2 * j - 1}). So they give no partial graph and get no numbers.")

    def _too_many(self, page):
        page.found(f"The search went through these choices, but the record keeps only {self.run.record.search.limit} of them "
                   "and the ways to the graphs found.")

    def _short(self, chosen, leaf):
        first, g = len(chosen.graph.nu) - len(chosen.columns), chosen.graph
        out = f"{'valence' if len(chosen.columns) == 1 else 'valences'} " + self._cut(str(nu) for _, nu, _ in chosen.columns)
        if leaf is not None:
            inside = [(f"loop at {g.name(first + a)}" if a == b else f"{g.name(first + a)}–{g.name(first + b)}")
                      + (f" ×{m}" if m > 1 else "") for a, b, m in leaf.edges]
            out += "; " + (self._cut(inside, most=6) if inside else "no edges inside")
        return out

    def _earlier(self, node):
        same = self._same(node)
        return f"that of the {same}" if same else "one considered before"

    def _verdict(self, chosen, leaf):
        last = leaf or chosen
        names = self._open_names()
        if last.status == "found":
            return "good", f"graph {last.same + 1}" if last.same is not None else "graph found"
        if last.status == "repeated":
            return "same", "repetition"
        if last.status == "rejected":
            kind = last.why[0]
            layer = last.layer + 1 if leaf is not None else last.layer
            if kind == "length":
                return "bad", "too many open edges"
            if kind == "sum":
                return "bad", "wrong total length"
            if kind == "pulse":
                k, v, w = last.why[1:4]
                return "bad", f"wrong Φ({k})" if len(names) == 1 else f"wrong Φ({names[v]},{names[w]})({k})"
            return "bad", f"wrong Φ({2 * layer - 2 if kind == 'vertices' else 2 * layer - 1})"
        if last.alive:
            return "good", "leads to a graph"
        if not last.done:
            return "open", "not finished"
        if leaf is None:
            return "bad", "no edges inside fit"
        return "bad", f"no layer {last.layer + 1} fits" if not (last.children or last.missing) else "all ways are rejected"

    def search_rows(self, most=36):
        """The choices of Step 4 for the picture of the search: [(layer, row of the parent, text, verdict, status, node)] and the number of the layers.

        Everything is shown if there are not more than ``most`` choices; otherwise the ways to the graphs and some of the others.
        """
        root, rows = self.run.record.search.root, []

        def count(node, limit):
            total, waiting = 0, [node]
            while waiting and total <= limit:
                numbered, _, _ = self._entries(waiting.pop())
                total += len(numbered)
                waiting += [leaf for _, leaf in numbered]
            return total

        everything = count(root, most) <= most

        def write(node, parent, layer):
            numbered, unsuitable, again = self._entries(node)
            skipped = others = 0
            for chosen, leaf in numbered:
                if not everything:
                    if len(rows) >= most or not leaf.alive and others >= (4 if layer == 1 else 1):
                        skipped += 1
                        continue
                    others += not leaf.alive
                status, result = self._verdict(chosen, leaf)
                rows.append((layer, parent, f"{leaf.graph.number}: {self._short(chosen, leaf)}", result, status, leaf))
                if leaf.children:
                    write(leaf, len(rows) - 1, layer + 1)
            hidden = node.missing + sum(chosen.missing for chosen in node.children)
            for n, one, many in ((skipped + hidden, "more choice", "more choices"), (len(unsuitable), "choice without suitable edges", "choices without suitable edges"),
                                 (len(again), "repetition", "repetitions")):
                if n:
                    rows.append((layer, parent, f"… {n} {one if n == 1 else many}", "", "same", None))

        write(root, None, 1)
        return rows, max((row[0] for row in rows), default=1)

    def search_head(self):
        """What the search begins with: the vertices with open edges."""
        names, search = self._open_names(), self.run.record.search
        if len(names) == 1:
            value = lambda k: text(self.run.record.pulses.values[k][0][0])
            return f"{names[0]}: {count_text(search.opened[0], 'open edge')}\nΦ(0) = {value(0)}, Φ(1) = {value(1)}"
        return "Open edges\n" + self._cut((f"{v}: {o}" for v, o in zip(names, search.opened)), most=8)

    def _root(self, page):
        search, root = self.run.record.search, self.run.record.search.root
        names = self._open_names()
        page.used("The open edges: " + self._cut(f"{v}: {o}" for v, o in zip(names, search.opened)) + "; the numbers Φ_vw(k); the sum of "
                  f"the valences of the vertices which are not found, {search.left}.",
                  "The layer j consists of the unknown points y at the distance j·h from the found vertices; they are called yj.1, yj.2, …. "
                  "A partial graph with the layers 1, …, j has a number of j parts, one for every layer: 3.1 is the choice 1 of the layer 2 "
                  "after the choice 3 of the layer 1.", "The numbers Φ(2j−2) and "
                  "Φ(2j−1) depend only on the first j layers (Proposition 6): Φ(2j−2) determines which vertices the layer j can have, "
                  "Φ(2j−1) which edges are inside of it.")
        if search.order == "valence":
            page.used(f"The order of the search: first all the partial graphs whose new vertices have valences ≤ {search.start}, then the bound grows by one "
                      "each time. So the choices of a layer are numbered in this order, too.")
            if not root.done and search.finished >= 2:
                page.found(f"All the partial graphs with valences up to {search.finished} have been considered.")
        self._equations(page, root)
        self._next(page, root)
        page.found(f"Partial graphs considered: {search.partial_graphs}; rejected: {search.rejected}; skipped because they differ from an "
                   f"earlier one only by a relabeling: {search.repeated}.")

    def _equations(self, page, node):
        """The right-hand sides for the layer node.layer + 1."""
        if node.rest is None:
            return
        search, j, g = self.run.record.search, node.layer + 1, node.graph
        names = self._open_names()
        value = lambda v, w, k: self.run.record.pulses.values[k][v][w]
        others = " For the pairs not in the list it is 0." if len(search.pairs) > 1 else ""
        if j > 1:
            rows = [(y, row) for y, row in enumerate(node.old) if any(row)]
            page.computed(f"The amplitudes ψ_v = ψ_v^({j - 1}) at the layers found, by ν_y ψ_v^(k+1)(y) = Σ m ψ_v^k (5.3): " + self._cut(
                (f"ψ_{names[v]}({g.name(y)}) = {text(e)}" for y, row in rows for v, e in enumerate(row) if e), most=self.most and 24) + ".")
        lines = []
        for q, (v, w) in enumerate(search.pairs):
            terms = [product_text(g.nu[y], row[v], row[w]) + f" [{g.name(y)}]" for y, row in enumerate(node.old) if row[v] and row[w]]
            if value(v, w, 2 * j - 2) or terms:
                lines.append(f"({names[v]},{names[w]}): {text(value(v, w, 2 * j - 2))}" + (" − " + self._cut(terms, " − ") if terms else "")
                             + (f" = {text(node.rest[q])}" if terms else ""))
        page.computed(f"For the vertices of the layer {j}: Σ s_v s_w/ν must be Φ_vw({2 * j - 2})"
                      + (" − Σ ν ψ_v ψ_w over the layers before" if j > 1 else "") + " (5.8)." + others)
        page.table(COMPUTED, self._limited(lines))
        if node.inside is None:
            return
        lines = []
        for q, (v, w) in enumerate(search.pairs):
            whole = value(v, w, 2 * j - 1)
            if whole or node.inside[q]:
                lines.append(f"({names[v]},{names[w]}): {text(whole)}" + (f" − {text(whole - node.inside[q])} = {text(node.inside[q])}"
                                                                         if whole != node.inside[q] else ""))
        page.computed(f"For the edges at the layer {j}: Σ ψ_v m ψ_w must be Φ_vw({2 * j - 1})"
                      + (" without the edges between the layers before" if j > 1 else "") + " (5.6)." + others)
        page.table(COMPUTED, self._limited(lines) or ["all the numbers are 0"])

    def _limited(self, lines, factor=2):
        most = None if self.most is None else factor * self.most
        return lines if most is None or len(lines) <= most else lines[:most] + [f"… ({len(lines) - most} more pairs)"]

    def _next(self, page, node):
        """What happened to a partial graph with open edges."""
        j, ends = node.layer + 1, sum(node.graph.ends)
        if node.budget is not None:
            good = page.check(ends <= node.budget, f"Open edges {ends}, valences left for the layers {j}, {j + 1}, …: {node.budget}. "
                              + ("There is enough length left." if ends <= node.budget else "The total length would be exceeded."))
            if not good:
                return
        if node.rest is not None:
            if not page.check(all(e >= 0 for e in node.rest), f"The numbers for Φ({2 * j - 2}) are not negative."):
                return
        if node.inside is not None:
            if not page.check(all(e >= 0 for e in node.inside), f"The numbers for Φ({2 * j - 1}) are not negative."):
                return
        number = len(node.children) + node.missing
        numbered, unsuitable, again = self._entries(node)
        if node.done:
            page.found(f"Choices of the vertices of the layer {j} which satisfy all the equations: {number}. The others were excluded while "
                       "the layer was being composed.")
            if not number:
                page.check(False, f"No vertices of the layer {j} satisfy the equations. Rejected.")
            elif numbered and not node.missing and not any(chosen.missing for chosen in node.children):
                names = [leaf.graph.number for _, leaf in numbered]
                page.found(f"Together with the edges inside the layer they give {count_text(len(names), 'partial graph')}: the "
                           f"choice{'s' if len(names) > 1 else ''} " + (", ".join(names) if len(names) < 4 else f"{names[0]}, …, {names[-1]}")
                           + ("." if not again else f"; {count_text(len(again), 'repetition')} left out."))
        else:
            page.found(f"Choices of the vertices of the layer {j} considered so far: {number}. The search did not finish this branch.")

    def _vertex_text(self, g, y, j):
        """Where the edges of the new vertex y come from."""
        names = self._open_names()
        came = [(names[v], m) for v, m in enumerate(g.roots[y]) if m] if j == 1 else \
            [(g.name(x), m) for x, m in sorted(g.near[y].items()) if g.layer[x] < j]
        return ", ".join(v + (f" ({m} edges)" if m > 1 else "") for v, m in came)

    def _choice(self, page, chosen, leaf):
        """The vertices of a layer and the edges inside of it."""
        search, names = self.run.record.search, self._open_names()
        above, g, j = chosen.parent, chosen.graph, chosen.layer
        n = len(g.nu) - len(chosen.columns)
        new = range(n, len(g.nu))
        k0, k1 = 2 * j - 2, 2 * j - 1
        source = "found vertices" if j == 1 else f"layer {j - 1}"
        ends = [(names[v], m) for v, m in enumerate(search.opened)] if j == 1 else \
            [(g.name(x), m) for x, m in zip(above.graph.front, above.graph.ends)]
        before = above.graph.number
        if leaf is not None and leaf.status != "repeated":
            page.used(f"The partial graph {leaf.graph.number}: " + (f"the partial graph {before}, continued by " if before else "")
                      + f"the choice {leaf.graph.history[-1]} of the layer {j}.")
        page.used(f"The open edges of the {source}: " + self._cut(f"{v}: {m}" for v, m in ends) + f"; the numbers for Φ({k0}) and Φ({k1}), see "
                  + (f"the choice {before}." if before else "the entry of Step 4."))
        page.computed("(a) The vertices. The open edges are distributed among new vertices y, and the valences are chosen; s_v(y) = "
                      + ("m_vy" if j == 1 else f"Σ m ψ_v^({j - 2}) over the edges from the layer {j - 1}") + " (5.7):")
        page.table(COMPUTED, self._cut_lines([
            f"{g.name(y)}: valence {nu}, edges from {self._vertex_text(g, y, j)};  " + ", ".join(
                f"s_{names[v]} = {text(e)}" for v, e in enumerate(s) if e) for y, (_, nu, s) in zip(new, chosen.columns)]))
        lines, good = [], True
        for q, (v, w) in enumerate(search.pairs):
            terms = [(y, s[v] * s[w] / nu, product_text(s[v], s[w]) + f"/{nu}") for y, (_, nu, s) in zip(new, chosen.columns) if s[v] and s[w]]
            total = sum((t for _, t, _ in terms), search.pairs and above.rest[q] * 0)
            good = good and total == above.rest[q]
            if terms:
                lines.append(f"({names[v]},{names[w]}): " + self._cut((f"{e} [{g.name(y)}]" for y, _, e in terms), " + ") + f" = {text(total)}")
        page.computed("Σ s_v s_w/ν:")
        page.table(COMPUTED, self._limited(lines))
        page.found(f"Layer {j}: {count_text(len(chosen.columns), 'vertex', 'vertices')}, "
                   + self._cut((f"{g.name(y)} of valence {g.nu[y]}" for y in new if g.nu[y] > 2), most=24)
                   + (("; " if any(g.nu[y] > 2 for y in new) else "") + f"{sum(1 for y in new if g.nu[y] == 2)} of valence 2 (an edge goes on)"
                      if any(g.nu[y] == 2 for y in new) else "") + ".")
        page.check(good, f"The sums are equal to the numbers for Φ({k0}), for all the pairs.")
        spent = sum(nu for _, nu, _ in chosen.columns)
        page.check(spent <= above.budget, f"The sum of the new valences {spent} is not more than what is left, {above.budget}.")
        lines = [f"({names[v]},{names[w]}): {text(e)}" for (v, w), e in zip(search.pairs, chosen.target) if e or above.inside[search.pairs.index((v, w))]]
        page.computed(f"(b) The edges inside the layer. From the numbers for Φ({k1}) " + (f"the edges to the layer {j - 1} are subtracted; "
                      if j > 1 else "nothing has to be subtracted; ") + "the edges inside must give:")
        page.table(COMPUTED, self._limited(lines) or ["0 for all the pairs"])
        if chosen.status == "rejected":
            page.check(False, f"One of these numbers is negative: the edges to the layer {j - 1} already give more than Φ({k1}). Rejected.")
            return
        if chosen.status == "repeated":
            page.check(False, f"The partial graph differs from {self._earlier(chosen)} only by a relabeling of the new vertices. It gives "
                              "nothing new and is skipped.")
            return
        if leaf is None:
            if chosen.done:
                page.check(False, f"No edges between the vertices of the layer {j} give these numbers. Rejected.")
            else:
                page.found("The search was stopped here.")
            return
        psi, lines, sums = g.psi, [], [e * 0 for e in chosen.target]
        for a, b, m in leaf.edges:
            x, y = n + a, n + b
            what, terms = f"loop at {g.name(x)}" if a == b else f"edge {g.name(x)}–{g.name(y)}", []
            for q, (v, w) in enumerate(search.pairs):
                e = 2 * m * psi[x][v] * psi[x][w] if a == b else m * (psi[x][v] * psi[y][w] + psi[y][v] * psi[x][w])
                sums[q] += e
                if e:
                    terms.append(f"({names[v]},{names[w]}): {text(e)}")
            lines.append(f"{m} × {what}: " + self._cut(terms))
        if lines:
            page.computed("Every edge gives ψ_v(x)ψ_w(y) + ψ_v(y)ψ_w(x), a loop 2ψ_v(x)ψ_w(x), with ψ_v(y) = s_v(y)/ν_y:")
            page.table(COMPUTED, self._cut_lines(lines))
        page.found("Inside the layer: " + (self._cut((line.split(":")[0] for line in lines), most=24) if lines else "no edges") + ".")
        page.check(sums == list(chosen.target), f"The sums are equal to these numbers: all the pulses F(k), k ≤ {k1}, are reproduced.")
        if leaf.status == "repeated":
            page.check(False, f"The partial graph differs from {self._earlier(leaf)} only by a relabeling of the new vertices. It gives nothing "
                              "new and is skipped.")
            return
        rest = [(g.name(n + a), r) for a, r in enumerate(leaf.ends) if r]
        if rest:
            page.found("(c) Open edges of the new layer: " + self._cut(f"{v}: {r}" for v, r in rest) + f". Go to the layer {j + 1}.")
            self._equations(page, leaf)
            self._next(page, leaf)
            return
        page.found("(d) There are no open edges: the graph is complete.")
        self._final(page, leaf)

    def _cut_lines(self, lines):
        most = None if self.most is None else 2 * self.most
        return lines if most is None or len(lines) <= most else lines[:most] + [f"… ({len(lines) - most} more)"]

    def _final(self, page, leaf):
        search, names = self.run.record.search, self._open_names()
        total = sum(leaf.graph.nu)
        if not page.check(total == search.left, f"The sum of the valences of the new vertices is {total}; it must be {search.left}."):
            return
        if leaf.status == "found":
            page.check(True, f"All the numbers Φ_vw(k), k ≤ {search.last}, computed from this graph are equal to the given ones. This is enough "
                             "for the equality of the responses, see 'The numbers Φ and F' in Step 3.")
            if leaf.same is not None:
                solution = self.run.solutions[leaf.same]
                page.found(f"This is the graph {leaf.same + 1}: " + self._cut(
                    (f"{a}–{b}: {self.run.measure(m)}" for a, b, m in solution.found.edges), most=40) + ".")
                if solution.found.state.node is leaf:
                    label = solution.found.state.hidden_names
                    if label:
                        page.found("Names in the graph: " + self._cut(f"{leaf.graph.name(y)} = {name}" for y, name in label.items()) + ".")
                else:
                    page.found("It was found before, " + ("in Step 3." if solution.found.state.hidden is None else "by another choice."))
        elif leaf.status == "rejected" and leaf.why[0] == "pulse":
            k, v, w, value = leaf.why[1:]
            given = self.run.record.pulses.values[k][v][w]
            page.check(False, f"The numbers Φ(k) of this graph are compared with the given ones for k = 0, 1, …, {search.last}. The first difference: "
                              f"Φ({names[v]},{names[w]})({k}) = {text(value)} instead of {text(given)}. Rejected.")

    # -- the graphs found ---------------------------------------------------------------
    def _results(self, page):
        from .procedure import search_text, theorem_text
        run = self.run
        page.found(search_text(run))
        families = {}
        for k, s in enumerate(run.solutions, 1):
            families.setdefault(s.family, []).append(str(k))
        if len(run.solutions) > 1:
            page.found("Graphs related by gluing (equal reduced graphs) form " + count_text(len(families), "family", "families") + ": "
                       + self._cut(("{" + self._cut(f) + "}" for f in families.values()), most=24) + ".")
        page.found(theorem_text(run))

    def _result_items(self):
        from .procedure import SHORT_RELATION
        for k, s in enumerate(self.run.solutions, 1):
            yield Item(f"Graph {k}", lambda page, s=s: self._result(page, s), key=("G", k - 1), result=SHORT_RELATION[s.relation],
                       status="good" if all(c.passed for c in s.checks) else "bad")

    def _result(self, page, s):
        from .procedure import RELATION, edges_text
        run, p = self.run, s.picture
        page.used("The given pulses" + (" and, only for the comparison, the given graph." if run.edges is not None else "."))
        page.computed(f"The response of the graph found, by the direct computation of the waves on it: {len(run.pulses)} pulses for every pair.")
        if p is not None:
            page.computed(f"The vectors a_v of all its {p.size} vertices (with the points at the multiples of h); {p.distinct} of them are different, "
                          f"the dimension of the space is {run.space.N}.")
        if p is not None and p.groups:
            page.computed("Points with equal vectors, which can be glued (Proposition 8): " + self._cut(
                "{" + ", ".join(self._point(s, v) for v in group) + "}" for group in p.groups) + ".")
        page.found("Edges: " + edges_text(run, s.found.edges) + ".",
                   "Valences: " + self._cut(f"{v}: {s.found.valence[v]}" for v in s.found.distance) + ".",
                   *(["The reduced graph (all such points glued): " + self._reduced(p.reduced) + "."] if p is not None else []),
                   RELATION[s.relation])
        if s.isometry:
            moved = [(v, w) for v, w in s.isometry.items() if v not in run.boundary]
            page.found("The isometry: " + self._cut(f"{v} → {w}" for v, w in moved) + ".")
        for check in s.checks:
            page.check(check.passed, check.text + ".")
        if p is None:
            page.found("The space ℋ_Γ was not computed: the leaf peeling does not need it, and there was nothing to compare with its help.")
            return
        page.found(f"The graph is visible from the boundary: the {p.size} vectors are different and span ℋ_Γ." if p.visible else
                   f"Not a check of the result: the graph is {'visible only after gluing' if p.visible_after_gluing else 'not visible from the boundary'}. "
                   "The method does not need this.")

    @staticmethod
    def _point(s, v):
        if isinstance(v, tuple):
            a, b, _ = s.found.edges[v[0]]
            return f"{a}–{b} at {v[1]}h"
        return str(v)

    def _reduced(self, edges):
        fresh, L = {}, self.run.measure
        name = lambda v: fresh.setdefault(v, f"q{len(fresh) + 1}") if isinstance(v, tuple) else str(v)
        return self._cut((f"{name(a)}–{name(b)}: {L(n)}" for a, b, n in edges), most=40)

    # -- one step of a graph found ---------------------------------------------------------
    def of_step(self, solution, number):
        """The items which belong to the step ``number`` of a graph found: for the page Procedure."""
        steps = solution.found.steps
        step = steps[number]
        top = {item.key: item for item in self.items() if isinstance(item.key, str)}
        out = self._of_first_steps(step, number, top)
        if out is not None:
            return out + self._final_checks(solution, number)
        out = []
        if step.kind in ("C", "C?"):
            out = list(top["C"].children())
        else:
            first = steps[number - 1].layer + 1
            path, node = [], solution.found.state.node
            while node.parent is not None:                      # leaf (edges inside), its parent (vertices), ...
                path.append((node.parent, node))
                node = node.parent.parent
            if first == 1:
                out.append(top["L"])
            for chosen, leaf in reversed(path):
                if first <= chosen.layer <= step.layer:
                    out.append(Item(f"Layer {chosen.layer}, choice {leaf.graph.number}: {self._short(chosen, leaf)}",
                                    lambda page, c=chosen, e=leaf: self._choice(page, c, e), node=leaf))
        return out + self._final_checks(solution, number)

    def _final_checks(self, solution, number):
        if number < len(solution.found.steps) - 1:
            return []
        return [Item("The final checks", lambda page: self._result(page, solution))]

    @staticmethod
    def _of_first_steps(step, number, top):
        """The items of a step before Step 3, or None."""
        if step.kind == "R1":
            return list(top["R1"].children())
        if step.kind == "P":
            item = next(i for i in top["P"].children() if i.key == ("P", number))
            return list(item.children()) if item.has_children else [item]
        return None


class PeelingDetails(Details):
    """The record of the leaf peeling; Steps 3 and 4 are those of the article."""

    def _first_items(self):
        record, state, out = self.run.record, self.run.record.state, []
        log = record.peeling
        if log is None or not log.first:
            return out, False
        out.append(Item("Leaves: the boundary edges", self._leaves, self._leaf_items if state else None, key="S",
                        result=count_text(len(log.leaves), "edge")))
        if state is None:
            return out + ([self._failure()] if record.failure else []), False
        out.append(Item("Peeling of the sheaves", self._sheaves, self._sheaf_items if log.sheaves else None, key="Q",
                        result=count_text(len(log.sheaves), "sheaf", "sheaves") if log.sheaves else "nothing to do"))
        if log.core is not None:
            out.append(Item("The core: the peeling ends", self._core, key="K",
                            result=count_text(len(log.core["contact"]), "vertex", "vertices") + " reached"))
        if record.failure:
            return out + [self._failure()], False
        return out, log.core is not None or not any(state.op)

    @staticmethod
    def _of_first_steps(step, number, top):
        if step.kind == "S":
            return [top["S"]] + top["S"].children()
        if step.kind == "Q":
            return [top["Q"].children()[number - 1]]
        return [top["K"]] if step.kind == "K" else None

    def _poly(self, p, order=None):
        """The first terms of a power series."""
        terms = []
        for k, e in enumerate(p.coeffs()):
            if e != 0:
                power = "" if k == 0 else "z" if k == 1 else f"z^{k}"
                terms.append(text(e) if k == 0 else ("" if e == 1 else "-" if e == -1 else f"{text(e)} ") + power)
        shown = terms if self.most is None else terms[:self.most // 2]
        out = " + ".join(shown).replace("+ -", "− ") or "0"
        return out + (" + …" if len(shown) < len(terms) or order else "")

    # -- the boundary edges --------------------------------------------------------------
    def _leaves(self, page):
        log = self.run.record.peeling
        page.used("The pulses M_j.")
        page.computed("The scattering matrix S, and its first terms at every boundary vertex and between every two of them.")
        state = self.run.record.state
        if state is not None:
            for x in sorted({leaf.vertex for leaf in log.leaves}):
                at = [leaf for leaf in log.leaves if leaf.vertex == x]
                page.found(f"{state.names[x]}: valence {text(state.nu[x])}, end of the boundary edges " + self._cut(
                    f"{leaf.name} (length {self.run.measure(leaf.length)})" for leaf in at) + ".")

    def _leaf_items(self):
        yield Item("The scattering matrix", self._matrix_page)
        for leaf in self.run.record.peeling.leaves:
            yield Item(f"The boundary edge at {leaf.name}", lambda page, e=leaf: self._leaf(page, e),
                       result=f"length {self.run.measure(leaf.length)}")

    def _matrix_page(self, page):
        log, names = self.run.record.peeling, self.run.boundary
        size = range(len(names))
        page.used("The pulses M_j as a matrix of power series, B(z) = Σ M_j z^(j+1); z^n is the delay by the time nh. In B the waves are reflected at "
                  "the boundary with the amplitude −1 (Dirichlet conditions).")
        page.computed("S = B (I − B)⁻¹: the waves which come back to γ' from γ if they leave the graph freely at the boundary. The coefficients of z^n:")
        columns = [(f"S({names[a]},{names[b]})", lambda n, a=a, b=b: log.first[a, b][n]) for a in size for b in size if a <= b]
        self._series(page, COMPUTED, "n", columns, 0, log.order)
        order = log.order
        B = [[to_poly([0] + [row[a, b] for row in self.run.pulses]) for b in names] for a in names]
        good = all((log.first[0, b] - B[0][b] - sum((B[0][k].mul_low(log.first[k, b], order) for k in size), to_poly([0]))).truncate(order) == 0
                   for b in size)
        page.found(f"S is known up to z^{order - 1}. {'All its' if len(names) > 1 else 'Its'} entries begin with the first arrivals.")
        page.check(good, f"S = B + B S, tested for the row of {names[0]}.")
        page.check(all(log.first[a, b] == log.first[b, a] for a in size for b in size), "S is symmetric.")

    def _leaf(self, page, leaf):
        log, state, L = self.run.record.peeling, self.run.record.state, self.run.measure
        i, x, n = leaf.place, leaf.vertex, leaf.length
        nu, name = state.nu[x], state.names[x]
        own = log.first[i, i]
        page.used(f"S({leaf.name},{leaf.name}) = {self._poly(own, True)} and the first terms of S({leaf.name}, ·).")
        page.computed(f"The wave goes to the end of the edge and back; the end of valence ν reflects it with the amplitude 2/ν − 1. The first term is "
                      f"{text(own[2 * n])} z^{2 * n}, so 2ℓ = {2 * n} and ν = 2/(1 + ({text(own[2 * n])})) = {text(nu)}.")
        common = []
        for other in log.leaves:
            if other is not leaf:
                value = log.first[i, other.place][n + other.length]
                if value != 0:
                    common.append(other.name)
                    page.computed(f"S({leaf.name},{other.name}) has the term {text(value)} z^{n + other.length} at the sum of the two lengths, {n} + "
                                  f"{other.length}: the two edges have a common end.")
        page.found(f"The edge {leaf.name}–{name} has the length {L(n)}; {name} has the valence {text(nu)}"
                   + (f"; {', '.join(common)} end{'s' if len(common) == 1 else ''} at {name}, too." if common else "."))
        page.check(all(own[k] == 0 for k in range(2 * n)), f"Nothing comes back before the time {L(2 * n)}.")
        page.check(nu.q == 1 and nu >= 3, f"ν = {text(nu)} is an integer ≥ 3.")
        for other in log.leaves:
            if other.name in common:
                page.check(log.first[i, other.place][n + other.length] == 2 / nu, f"The amplitude between {leaf.name} and {other.name} is 2/ν = {text(2 / nu)}.")

    # -- the sheaves ----------------------------------------------------------------------
    def _sheaves(self, page):
        log, state = self.run.record.peeling, self.run.record.state
        page.used("The found vertices with the numbers of their edges which are not found, and the scattering matrix.")
        page.computed("A sheaf is a vertex all of whose edges except one are boundary edges. It is removed; the vertex becomes a boundary vertex of the "
                      "smaller graph, and the scattering matrix is recalculated for the smaller graph. Its first terms show the new boundary edge.")
        page.found("Sheaves removed: " + (self._cut((state.names[e.vertex] for e in log.sheaves), most=40) if log.sheaves else "none") + ".")
        if log.core is None:
            page.found("There are no open edges left: the graph is a tree, and it is found completely." if not any(state.op) else
                       "The method is not finished.")
        else:
            page.check(all(o > 1 for o in log.core["open"]), "Every vertex reached has at least two edges which are not found: there is no sheaf any more.")

    def _sheaf_items(self):
        state = self.run.record.state
        for k, sheaf in enumerate(self.run.record.peeling.sheaves, 1):
            yield Item(f"Sheaf {k}, at {state.names[sheaf.vertex]}", lambda page, e=sheaf: self._sheaf(page, e), key=("Q", k),
                       result=f"edge to {state.names[sheaf.leaf.vertex]}")

    def _sheaf(self, page, sheaf):
        state, L = self.run.record.state, self.run.measure
        x, nu, new = state.names[sheaf.vertex], state.nu[sheaf.vertex], sheaf.leaf
        end, n = state.names[new.vertex], new.length
        q, best = nu / 2 - 1, min(sheaf.leaves, key=lambda e: e.length)
        page.used(f"The vertex {x} of valence {text(nu)} with the boundary edges " + self._cut(
            f"{e.name} (length {L(e.length)})" for e in sheaf.leaves) + ": only one edge is not found.",
            "The scattering matrix S before this step.")
        page.computed(f"The wave at {x} caused by a pulse coming along {best.name}: u = 1 + z^(−{2 * best.length}) S({best.name},{best.name}) = "
                      f"{self._poly(sheaf.wave, True)}.",
                      f"q = ν/2 − 1 = {text(q)}, D = 1/(1 − q u) = {self._poly(sheaf.factor, True)}.",
                      f"The scattering matrix of the smaller graph: S({x},{x}) = ((q + 1) u − 1) D = {self._poly(sheaf.row[new], True)}.")
        if sheaf.others:
            page.computed(f"S({x},o) = z^(−{best.length}) S({best.name},o) D for the other boundary vertices o; to S(o,o') the product q c_o c_o' D is added, "
                          f"c_o = z^(−{best.length}) S({best.name},o).")
            page.table(COMPUTED, self._cut_lines([f"S({x},{o.name}) = {self._poly(sheaf.row[o], True)}" for o in sheaf.others]))
        value, common = sheaf.row[new][2 * n], [o for o in sheaf.others if o.vertex == new.vertex and sheaf.row[o][n + o.length] != 0]
        page.found(f"The first return at {x} is {text(value)} z^{2 * n}: the edge has the length {L(n)}, its end has the valence "
                   f"2/(1 + ({text(value)})) = {text(state.nu[new.vertex])}.",
                   f"The edge {x}–{end}: " + (f"the first arrivals show that {self._cut(o.name for o in common)} end{'s' if len(common) == 1 else ''} "
                                             f"at the same vertex, {end}." if common else f"{end} is a new vertex."))
        page.check(sheaf.equal, f"All the boundary edges at {x} give the same wave u.")
        page.check(sheaf.wave[0] == 2 / nu, f"u(0) = 2/ν = {text(2 / nu)}.")
        page.check(all(sheaf.row[new][k] == 0 for k in range(2 * n)), f"Nothing comes back to {x} before the time {L(2 * n)}.")
        if common:
            page.check(all(sheaf.row[o][n + o.length] == 2 / state.nu[new.vertex] for o in common),
                       f"The first arrivals have the amplitude 2/ν = {text(2 / state.nu[new.vertex])}.")

    # -- the core -------------------------------------------------------------------------
    def _core(self, page):
        core, state, L = self.run.record.peeling.core, self.run.record.state, self.run.measure
        names, chosen = [state.names[x] for x in core["contact"]], core["leaves"]
        size = range(len(names))
        page.used("The vertices reached, with one boundary edge of the present graph at each of them: " + self._cut(
            f"{v} ({leaf.name}, length {L(leaf.length)}, open edges {text(o)})" for v, leaf, o in zip(names, chosen, core["open"])) + ".",
            "The last scattering matrix S.")
        page.computed("The waves at these vertices: W_vw = δ_vw + z^(−ℓ_v−ℓ_w) S. The coefficients of z^n:")
        columns = lambda name, M: [(f"{name}({names[a]},{names[b]})", lambda n, a=a, b=b: M[a][b][n]) for a in size for b in size if a <= b]
        self._series(page, COMPUTED, "n", columns("W", core["waves"]), 0, core["order"])
        page.computed("T = z⁻¹(1 − z²)(diag(ν/2) − W⁻¹) + z diag(o): the part of the graph which is not found, with fixed values at these vertices:")
        self._series(page, COMPUTED, "n", columns("T", core["T"]), 0, core["order"] - 1)
        page.computed("T(0) is the number of the edges of length h between v and w (for v = w: of the ends of loops), and T − T(0) = Σ F_vw(k) (z/(1+z²))^(k+1). "
                      "So the numbers F of Step 3 are found: F(k) = Σ n/(k+1)·C(k+1, (k+1−n)/2)·T_n.")
        direct = [(f"loop at {state.names[x]}" if x == y else f"{state.names[x]}–{state.names[y]}") + (f" × {n}" if n > 1 else "")
                  for (x, y), m in core["direct"].items() for n in (m // 2 if x == y else m,)]
        page.found("Leaf peeling ends here: the core with the cycles is left. The red bars in the picture show where it stops: at "
                   + self._cut(f"{v} ({text(o)} open edges)" for v, o in zip(names, core["open"])) + ".",
                   f"Found by leaf peeling: the length {L(core['found'])} of {L(core['whole'])}." if "found" in core else "",
                   f"Edges of length {L(1)} between the vertices reached: " + (self._cut(direct, most=40) if direct else "none") + ".")
        page.lines[FOUND] = [(kind, line) for kind, line in page.lines[FOUND] if line]
        if core["rank"]:
            page.computed("The sum of the valences in the unknown part X is ‖1_X‖² = ⟨(I − A_X)⁻² z, z⟩, z = Σ z_v; it follows from the numbers "
                          f"t(k) = Σ_vw Φ_vw(k) = ⟨A_X^k z, z⟩. They come from a space of the dimension {core['rank']}.")
            page.found(f"The sum of the valences of the points which are not found is {text(core['left'])}.")
            page.check(core["left"].q == 1, "It is an integer.")
        page.check(all(core["waves"][a][a][0] == 2 / state.nu[x] for a, x in enumerate(core["contact"])), "W(0) = diag(2/ν).")
        page.check(all(core["T"][a][b][0].q == 1 and core["T"][a][b][0] >= 0 for a in size for b in size),
                   "The numbers T(0) are nonnegative integers.")

    def _phi(self, page):
        record, state = self.run.record, self.run.record.state
        page.used("The numbers F computed for the core, see the entry before.", "Open edges: " + self._cut(
            f"{state.names[x]}: {text(state.op[x])}" for x in record.active) + ".")
        self._phi_tables(page)
        page.found(f"The sum of the valences of the vertices which are not found: {text(state.left)}.", self._enough())
        page.check(all(record.pulses.values[0][a][a] > 0 for a in range(len(record.active))), "Φ_vv(0) > 0 for every open vertex.")

    def _enough(self):
        """The dimension N is not known here; the valences are used instead."""
        left = text(self.run.record.state.left)
        return (f"The valences are at least 2, so two different unknown parts have together at most {left} vertices. So a graph has the given response if its "
                f"numbers Φ(k) are equal to the given ones for k < {left}.")

    def _all_found(self, page):
        page.used("The numbers of the open edges.")
        page.found("There are no open edges: " + ("the graph is a tree, found by the leaf peeling alone." if self.run.record.peeling.core is None else
                                                  "the edges between the vertices reached complete the graph."))
        page.check(not any(self.run.record.state.op), "All the numbers of the open edges are 0.")


def details_of(run, most=12):
    """The record of the method used."""
    return (PeelingDetails if run.method == "peeling" else Details)(run, most)


def to_poly(values):
    from flint import fmpq_poly
    from .space import to_flint
    return fmpq_poly([to_flint(e) for e in values])


# ---------------------------------------------------------------------- the whole record as a text
MARKS = {"ok": "[ok]   ", "bad": "[no]   "}


def details_text(run, choices=2000):
    """The whole record; at most ``choices`` entries of Step 4 are written out."""
    details = details_of(run, None)
    lines, left = [], [choices]

    def write(item, depth):
        if item.status == "same" and item.node is not None:      # a repetition: its title says everything
            lines.append(f"    {item.title}   [{item.result}]")
            return
        if item.key and item.key[0] == "L" and isinstance(item.key, tuple):
            if left[0] <= 0 and not item.leads:
                left[0] -= 1
                return
            left[0] -= 1
        result = f"   [{item.result}]" if item.result else ""
        lines.extend(["", "=" * 110, item.title + result, "=" * 110] if depth == 0 else ["", "--- " + item.title + result])
        for name, content in item.parts():
            lines.append(f"  {name.upper()}")
            lines.extend("    " + MARKS.get(kind, "  " if kind == "table" else "") + line for kind, line in content)
        for child in item.children():
            write(child, depth + 1)

    for item in details.items():
        write(item, 0)
    if left[0] < 0:
        lines += ["", f"({-left[0]} more choices of Step 4 were considered; they are not written out.)"]
    return "\n".join(lines).lstrip("\n")
