"""The given graph in the window: edges, types and places of the vertices, or only a response. Every change can be undone."""
import math

from .. import graphs
from ..drawing import layout
from ..procedure import from_graph, from_response, load_edges, load_places, load_types


class Model:
    def __init__(self):
        self.edges = []                    # [a, b, exact length, text]
        self.types = {}                    # vertices whose type was chosen; the type of the others follows from the valence
        self.positions = {}
        self.response = None               # a Run made from a response, if no graph is given
        self.title, self.place = "", ""    # the name of the graph, and where it is in the article
        self.finer = 1                     # a wish of the graph: the step h/finer
        self.kinds, self.listed = {}, []   # the types of all vertices; the vertices in the order of the list
        self.count, self.wrong, self.unfinished = {}, set(), set()     # valences; vertices with too many or too few edges for their type
        self.loose = set()                 # vertices without edges which were not placed by hand
        self._past = []

    # -- undo -------------------------------------------------------------------------
    def _state(self):
        return [e[:] for e in self.edges], dict(self.types), dict(self.positions), self.response, self.title, self.place, self.finer, set(self.loose)

    def remember(self):
        """To be called before every change."""
        self._past.append(self._state())
        del self._past[:-100]

    def undo(self):
        """Takes the last change back; returns what was changed: "places" (only the picture), "graph", or "" if there is nothing to take back."""
        if not self._past:
            return ""
        now, then = self._state(), self._past.pop()
        self.edges, self.types, self.positions, self.response, self.title, self.place, self.finer, self.loose = then
        self.classify()
        return "places" if now[:2] + now[3:7] == then[:2] + then[3:7] else "graph"

    @property
    def can_undo(self):
        return bool(self._past)

    # -- graphs from files, examples and constructions --------------------------------------
    def load(self, data, title="", place="", keep_places=False):
        """Takes over a graph file or a response file; raises an exception and changes nothing if it is not correct."""
        if "response" in data:
            run = from_response(data)
            self.remember()
            self.edges, self.types, self.positions, self.response = [], {}, {}, run
        else:
            values, types, places = load_edges(data), load_types(data), load_places(data)
            self.remember()
            known = self.positions if keep_places else {}
            self.edges = [[a, b, value, str(e["length"])] for (a, b, value), e in zip(values, data["edges"])]
            self.types, self.response = types, None
            names = {v for e in self.edges for v in e[:2]} | set(types)
            self.positions = {v: p for v, p in (places or known).items() if v in names}
            if not self.positions and data.get("hint"):
                self.positions = layout(self.integer_edges(), previous=data["hint"])
        self.title, self.place, self.finer, self.loose = title, place, int(data.get("finer", 1)), set()
        self.arrange()

    def hide(self):
        """Only the response is kept."""
        data = from_graph([tuple(e[:3]) for e in self.edges])
        data.edges = None
        self.edges, self.types, self.positions, self.response = [], {}, {}, data
        self.arrange()

    def data(self):
        """The graph in the format of the graph files, with the picture."""
        out = {"vertices": [{"name": v, "type": self.kinds[v], "position": [round(c, 4) for c in self.positions[v]]} for v in self.listed],
               "edges": [{"a": a, "b": b, "length": text} for a, b, _, text in self.edges]}
        return dict(out, finer=self.finer) if self.finer > 1 else out

    def clear(self):
        self.remember()
        self.edges, self.types, self.positions, self.response, self.title, self.place, self.finer, self.loose = [], {}, {}, None, "", "", 1, set()
        self.classify()

    # -- what follows from the edges ----------------------------------------------------------
    def integer_edges(self):
        """Edges with integer lengths for the pictures; equal lengths if they are not commensurable."""
        if not self.edges:
            return []
        try:
            _, numbers = graphs.common_step([e[2] for e in self.edges])
        except graphs.GraphError:
            numbers = [1] * len(self.edges)
        return [(e[0], e[1], n) for e, n in zip(self.edges, numbers)]

    def classify(self):
        """All vertices (the boundary first) and their types: the type chosen or, if there is none, that given by the valence."""
        edges = [tuple(e[:3]) for e in self.edges]
        self.count = graphs.valences(edges)
        self.kinds = {v: graphs.BOUNDARY if n == 1 else graphs.INTERIOR for v, n in self.count.items()}
        self.kinds.update(self.types)
        errors = graphs.type_errors(edges, self.types)
        self.wrong = {v for v in errors if self.types[v] == graphs.BOUNDARY and self.count.get(v, 0) > 1}
        self.unfinished = set(errors) - self.wrong              # more edges are needed
        self.listed = sorted(self.kinds, key=lambda v: (self.kinds[v] != graphs.BOUNDARY, graphs._natural(v)))

    def arrange(self, again=False):
        """Positions of all vertices; those without edges are put beside the graph until they are moved or joined. ``again``: a new picture."""
        self.classify()
        linked = {v for e in self.edges for v in e[:2]}
        if again:
            old = self.positions
            self.positions = {}
            shuffled = {v: (y, -x) for v, (x, y) in old.items() if v in linked}      # another start than the present picture
            if linked:
                self.positions = layout(self.integer_edges(), previous=shuffled if len(shuffled) > 1 else None)
        known = {v: p for v, p in self.positions.items() if v in self.kinds and not (v in self.loose and v in linked)}
        if not linked <= set(known):
            start = {v: p for v, p in known.items() if v in linked}
            known.update(layout(self.integer_edges(), previous=start if len(start) > 1 else None))
        self.loose = {v for v in self.listed if v not in linked and (v not in known or v in self.loose)}
        fixed = [p for v, p in known.items() if v not in self.loose]
        right, top = max((p[0] for p in fixed), default=0.0), min((p[1] for p in fixed), default=0.0)
        rows = max(4, math.ceil(math.sqrt(len(self.loose))))
        for k, v in enumerate(v for v in self.listed if v in self.loose):
            known[v] = (right + (0.9 if fixed else 0) + 0.8 * (k // rows), top + 0.6 * (k % rows))
        self.positions = known

    def next_name(self, kind):
        """The next free name: g1, g2, ... or v1, v2, ..., or as most vertices of this type in the graph are called."""
        used = [v.rstrip("0123456789") for v in self.listed if self.kinds[v] == kind and v[-1:].isdigit()]
        prefix = max(dict.fromkeys(used), key=used.count) if used else "g" if kind == graphs.BOUNDARY else "v"
        k = 1
        while f"{prefix}{k}" in self.kinds:
            k += 1
        return f"{prefix}{k}"

    def hidden(self):
        try:
            return set(graphs.hidden_vertices(self.integer_edges()))
        except (ValueError, KeyError):
            return set()

    # -- constructions of the article ---------------------------------------------------------
    def partner(self, p):
        """The graph of Theorem 2: in every edge of the subdivided graph the middle half is replaced by p parallel edges."""
        h, numbers = graphs.common_step([e[2] for e in self.edges])
        name, k, used = h / 4, 0, set(self.kinds)
        edges = []

        def fresh():
            nonlocal k
            k += 1
            while f"q{k}" in used:
                k += 1
            return f"q{k}"

        from ..procedure import number_text
        short, middle = number_text(name), number_text(h / 2)
        for (a, b, _, _), n in zip(self.edges, numbers):
            last = a
            for step in range(n):
                first, second = fresh(), fresh()
                edges.append((last, first, short if step == 0 else middle))
                edges += [(first, second, middle)] * p
                last = second
            edges.append((last, b, short))
        return {"edges": [{"a": a, "b": b, "length": n} for a, b, n in edges]}

    def with_all_boundary_edges(self):
        """A boundary edge at every interior vertex which has none."""
        count, ends = self.count, set()
        for a, b, _, _ in self.edges:
            for v, w in ((a, b), (b, a)):
                if count[w] == 1:
                    ends.add(v)
        h, _ = graphs.common_step([e[2] for e in self.edges])
        from ..procedure import number_text
        data = self.data()
        k, names = 1, set(self.kinds)
        for v in self.listed:
            if self.kinds[v] == graphs.INTERIOR and v not in ends:
                while f"g{k}" in names:
                    k += 1
                names.add(f"g{k}")
                data["edges"].append({"a": f"g{k}", "b": v, "length": number_text(h)})
        return {"edges": data["edges"]}
