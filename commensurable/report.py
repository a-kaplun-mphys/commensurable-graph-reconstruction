"""The report of a run: one document for the window, for a web page, for LaTeX and as plain text.

``build(run)`` collects the document as a list of blocks; ``to_html``, ``to_latex`` and ``to_text`` write it. The pictures are painted by painting.py, so they
are the same everywhere: SVG in the web page, TikZ in LaTeX, and on the screen in the window (window/report.py). The blocks:

    ("head", level, text)                       a heading
    ("text", text)                              a paragraph
    ("note", status, text, more)                the main result; status: good, bad, open
    ("facts", [(name, value)])                  short facts
    ("table", head, rows, caption)              a table of numbers or texts
    ("figure", Picture)                         a picture
    ("gallery", [Picture])                      pictures side by side
    ("step", label, title, lines, table, Picture or None, details)
    ("checks", [(passed, text)])
    ("list", [text])
    ("remark", text)                            a sentence about the pictures; not in the plain text
    ("tree", [details.Item])                    the whole record (web page only)
"""
import datetime
import html as _html
import math
import re
from dataclasses import dataclass, field

from . import graphs, notation, version
from .details import details_of
from .drawing import layout
from .painting import Sheet, paint_compared, paint_given, paint_response, paint_search, paint_step, search_size
from .procedure import RELATION, SHORT_RELATION, STEP_NAMES, edges_text, found_as, method_text, names_text, number_text, order_text, search_text, theorem_text

LEVELS = {"short": "result only", "steps": "with the steps", "full": "with every detail"}


@dataclass
class Picture:
    caption: str
    width: int
    height: int
    paint: object                  # paint(surface)

    def sheet(self, wide=1.0):
        s = Sheet(self.width, self.height, wide)
        self.paint(s)
        return s


def rows_used(pictures):
    """(top, bottom): the rows of the sheets which are used by these pictures; the rest is left out in the web page and in the window."""
    parts = [p.sheet().extent(10) for p in pictures]
    return max(0, min(e[1] for e in parts)), min(max(p.height for p in pictures), max(e[3] for e in parts))


@dataclass
class Report:
    title: str
    subtitle: str
    blocks: list = field(default_factory=list)


class Places(dict):
    """The positions of the graphs found, computed when they are needed: an isometric graph is drawn over the given one."""

    def __init__(self, run, given=None):
        super().__init__()
        self.run = run
        self.given = given if given else layout(run.edges) if run.edges else {}

    def __missing__(self, number):
        solution = self.run.solutions[number]
        if solution.isometry and self.given:
            self[number] = {v: self.given[w] for v, w in solution.isometry.items()}
        else:
            self[number] = self.arranged(solution.found.edges)
        return self[number]

    def arranged(self, edges, previous=None):
        """Another graph with the same boundary: its boundary vertices are where those of the given graph are."""
        ends = {v: p for v, p in self.given.items() if v in self.run.boundary}
        if len(self.run.boundary) > 1:
            return layout(edges, fixed=ends, previous=previous)
        places, g = layout(edges, previous=previous), self.run.boundary[0]
        middle = lambda some: tuple(sum(p[k] for p in some.values()) / len(some) for k in (0, 1))
        (x, y), (a, b) = middle(places), middle(self.given) if ends else (0.0, 0.0)
        wish = math.atan2(ends[g][1] - b, ends[g][0] - a) if ends else math.pi
        turn = wish - math.atan2(places[g][1] - y, places[g][0] - x)
        c, s = math.cos(turn), math.sin(turn)
        return {v: (a + c * (p[0] - x) - s * (p[1] - y), b + s * (p[0] - x) + c * (p[1] - y)) for v, p in places.items()}


def minus(text):
    """A number with a true minus sign."""
    return str(text).replace("-", "−")


def count(n, one, many=None):
    return f"{n} {one if n == 1 else many or one + 's'}"


def joined(run, edges):
    """The edges with their lengths; a length is not separated from its edge at the end of a line."""
    return edges_text(run, edges).replace(": ", ":\u00a0")


# ---------------------------------------------------------------------- the document
def build(run, level="steps", title="", places=None, positions=None, chosen=0, pictures=24, listed=200):
    """The report. ``places``: positions of the given graph, ``positions``: those of the graphs found, ``chosen``: the graph whose steps are shown;
    not more than ``pictures`` graphs are drawn and ``listed`` are listed."""
    positions = Places(run, places) if positions is None else positions
    given = getattr(positions, "given", None) or places or {}
    now = datetime.datetime.now()
    out = Report(title or ("Reconstruction of a graph" if run.edges is not None else "Reconstruction from a response"),
                 f"{version.APP_NAME} {version.__version__}, {now.day} {now:%B %Y, %H:%M}")
    add = out.blocks.append
    solutions, L = run.solutions, run.measure

    # -- the result ----------------------------------------------------------------
    n = len(solutions)
    passed = all(c.passed for s in solutions for c in s.checks)
    if n == 0:
        headline = "No graph has this response." if run.complete else "No graph was found in the given time."
    elif run.complete:
        headline = "Exactly one graph has this response." if n == 1 else f"Exactly {n} graphs have this response."
        if n > 1:
            m = len(run.families)
            headline += " They are related by gluing." if m == 1 else f" After gluing they are {m} different graphs."
    else:
        headline = "A graph with this response was found." if n == 1 else f"{n} graphs with this response were found."
    status = "bad" if n and not passed else "good" if n and run.complete else "open"
    more = search_text(run) if not run.complete or not n else f"The search was complete: all graphs with lengths in hℕ, h = {number_text(run.h)}, are found."
    if n and run.edges is not None:
        same = next((k for k, s in enumerate(solutions, 1) if s.relation == "isometric"), None)
        more += " " + ("The graph found is the given graph." if n == 1 and same else f"The graph {same} is the given graph." if same else
                       "The given graph itself was not found yet." if not run.complete else "")
    add(("note", status, headline if passed else headline + " A CHECK FAILED.", more.strip()))
    facts = [("Boundary", names_text(run.boundary)),
             ("Step", f"h = {number_text(run.h)}" + (f", the largest possible step divided by {run.finer}" if run.finer > 1 else ""))]
    length = sum(e[2] for e in run.edges) if run.edges is not None else sum(e[2] for e in solutions[0].found.edges) if solutions else None
    if length:
        facts.append(("Total length", f"|Ω| = {L(length)}" + (f" = {length}h" if run.h != 1 else "")))
    if run.edges is not None:
        hidden = graphs.hidden_vertices(run.edges)
        facts.append(("Hidden vertices", f"{len(hidden)}: {names_text(hidden)}" if hidden else "none"))
    if run.space is not None:
        facts.append(("Space of the vertices", f"N = dim ℋ_Γ = {run.space.N}"))
    facts += [("Partial graphs tested in Step 4", f"{run.stats.partial}"), ("Time", f"{run.seconds:.2f} s")]
    add(("facts", facts))

    # -- the data ------------------------------------------------------------------
    if run.edges is not None:
        add(("head", 1, "The given graph"))
        texts, kinds = [L(e[2]) for e in run.edges], {v: graphs.BOUNDARY if k == 1 else graphs.INTERIOR for v, k in graphs.valences(run.edges).items()}
        add(("figure", Picture("Orange: hidden vertices, to which neither a boundary edge nor a tree is attached." if graphs.hidden_vertices(run.edges) else "", 640, 400,
                               lambda s, texts=texts: paint_given(s, run.edges, given, texts, kinds, graphs.hidden_vertices(run.edges), box=(0, 0, 640, 400), margin=56))))
        cycles = len(run.edges) - len(kinds) + 1
        words = [count(sum(k == graphs.INTERIOR for k in kinds.values()), "interior vertex", "interior vertices"), count(len(run.boundary), "boundary vertex", "boundary vertices"),
                 count(len(run.edges), "edge"), count(cycles, "independent cycle")]
        add(("text", f"{', '.join(words[:-1])}, {words[-1]}. Edges: {joined(run, run.edges)}."))
        p = run.picture
        if p is not None:
            state = "visible" if p.visible else "visible after gluing" if p.visible_after_gluing else "not visible, even after gluing"
            add(("text", f"The subdivided graph has |V| = {p.size} interior vertices with {p.distinct} different vectors; the dimension of the space ℋ_Γ is "
                         f"{run.space.N}. The graph is {state}."))
    add(("head", 1, "The response"))
    add(("text", "A unit pulse is sent from γ at the time 0. The amplitude of the pulse which arrives at γ' at the time (j+1)h is M_j(γ',γ). "
                 f"{count(len(run.pulses), 'number')} for every pair, up to the time {L(len(run.pulses))}, are the only input of the procedure."))
    pairs = [(a, b) for i, a in enumerate(run.boundary) for b in run.boundary[i:]]
    shown, rows = pairs[:6], run.pulses[:14]
    add(("table", ["time"] + [f"M_j({a},{b})" for a, b in shown], [[L(j + 1)] + [minus(row[a, b]) for a, b in shown] for j, row in enumerate(rows)],
         "The first pulses" + (f"; {len(pairs) - len(shown)} more pairs" if len(pairs) > len(shown) else "")
         + (f"; {len(run.pulses) - len(rows)} more moments" if len(run.pulses) > len(rows) else "") + "."))
    if len(run.boundary) <= 8:
        high = max(150, 66 + 74 * len(run.boundary))
        add(("figure", Picture(f"The pulses sent from {run.boundary[0]}. Bars upwards are positive, downwards negative.", 640, high,
                               lambda s: paint_response(s, run, run.boundary[0]))))

    # -- the steps -----------------------------------------------------------------
    if solutions and level != "short":
        solution = solutions[chosen]
        add(("head", 1, "The procedure, step by step" + (f", for the graph {chosen + 1}" if n > 1 else "")))
        add(("text", method_text(run)))
        details = details_of(run) if level == "full" else None
        for k, step in enumerate(solution.found.steps):
            numbers = [(f"F({a},{b})", [minus(e) for e in values]) for (a, b), values in list(step.table.items())[:12]]
            size = max((len(values) for _, values in numbers), default=0)
            if not numbers:
                table = None
            elif size < len(numbers) <= 8:                       # few moments: one row for each of them, as in the article
                table = ["k"] + [name for name, _ in numbers], [[str(step.first + i)] + [values[i] for _, values in numbers] for i in range(size)]
            else:
                table = ["k"] + [str(step.first + i) for i in range(size)], [[name] + values for name, values in numbers]
            picture = Picture("", 300, 220, lambda s, k=k: paint_step(s, run, solution, k, positions[chosen], captions=False, margin=32))
            extra = [(item.title, item.result, item.parts()) for item in details.of_step(solution, k)] if details else []
            add(("step", STEP_NAMES[step.kind], step.title, step.lines, table, picture, extra))
        add(("remark", "In the pictures the parts found in the step are orange, those found before are green; dashed lines are open edges."
                       + (" The numbers F(k) = 2^(k+1)Φ(k) are the pulses between found vertices which pass k+1 unknown points." if any(s.table for s in solution.found.steps) else "")))
        search = run.record.search
        if search is not None and (search.root.children or search.root.budget is not None):
            details = details or details_of(run)
            rows, layers = details.search_rows(36)
            if rows:
                width, height = search_size(rows, layers)
                add(("head", 2, "The search in Step 4"))
                add(("figure", Picture("The choices of the layers. Every way from the left to the right is one partial graph; ✗ marks where it contradicts the pulses.",
                                       width, height, lambda s, rows=rows: paint_search(s, rows, layers, details.search_head()))))
        s = run.stats
        add(("text", f"Step 4{order_text(run)}: {count(s.partial, 'partial graph')} tested, {count(s.rejected, 'contradiction')}, "
                     f"{count(s.repeated, 'repetition')} skipped, {run.seconds:.2f} s in all."))

    # -- the graphs ----------------------------------------------------------------
    if solutions:
        add(("head", 1, "The graph found" if n == 1 else "The graphs found"))
        if n > 1 or run.edges is not None and solutions[0].relation != "isometric" or run.edges is None:
            size = (640, 400) if n == 1 else (400, 290) if n <= 4 else (300, 220)

            def picture(k):
                s = solutions[k]
                words = f"Graph {k + 1}" + (f": {SHORT_RELATION[s.relation]}" if s.relation != "unknown" else "") + (f", family {s.family + 1}" if len(run.families) > 1 else "")
                return Picture(words, *size, lambda c: paint_compared(c, run, s.found.edges, positions[k], s.picture, (0, 0, *size), margin=34, note=False, found=s.found))
            add(("gallery", [picture(k) for k in range(min(n, pictures))]))
            if any(s.picture is not None and s.picture.groups for s in solutions[:pictures]):
                add(("remark", "Rings of one color mark points with equal waves; they can be glued without changing the response (Proposition 8)."))
        if n > 1:
            add(("table", ["graph", "edges", "relation to the given graph"] if run.edges is not None else ["graph", "edges"],
                 [[str(k) + found_as(s).replace(" (choice ", ", choice ").rstrip(")"), joined(run, s.found.edges)] + ([SHORT_RELATION[s.relation]] if run.edges is not None else [])
                  for k, s in enumerate(solutions[:listed], 1)],
                 f"The first {listed} of {n} graphs." if n > listed else ""))
        else:
            add(("text", f"Edges: {joined(run, solutions[0].found.edges)}."))
            add(("text", RELATION[solutions[0].relation]))
        add(("head", 2, "Checks"))
        if n == 1:
            add(("checks", [(c.passed, c.text + ".") for c in solutions[0].checks]))
        else:
            checked = {}
            for s in solutions:
                for c in s.checks:
                    kind = re.sub(r"Total length .*?,", "Total length:", c.text)
                    checked.setdefault(kind, []).append(c.passed)
            add(("checks", [(all(v), f"{t} (all {len(v)} graphs)." if all(v) else f"{t} (fails for {v.count(False)} of {len(v)} graphs).") for t, v in checked.items()]))
    add(("head", 1, "What is guaranteed"))
    add(("text", theorem_text(run)))
    if level == "full":
        add(("head", 1, "The whole record"))
        add(("tree", details_of(run)))
    add(("text", f"The theorems and sections are those of the article: {version.ARTICLE}"))
    return out


# ---------------------------------------------------------------------- plain text
def _columns(head, rows):
    table = [head] + rows
    widths = [max(len(row[k]) if k < len(row) else 0 for row in table) for k in range(len(head))]
    return ["  ".join(e.rjust(widths[k]) if k and len(head) > 3 else e.ljust(widths[k]) for k, e in enumerate(row)).rstrip() for row in table]


def to_text(report):
    lines = [report.title, report.subtitle]
    for place, (kind, *e) in enumerate(report.blocks):
        if kind == "head":
            below = [b[0] for b in report.blocks[place + 1:]]
            below = below[:below.index("head")] if "head" in below else below
            if all(b in ("figure", "gallery", "remark", "tree") for b in below) and below:
                continue                                         # only pictures
            lines += ["", e[1].upper() if e[0] == 1 else e[1], ""] if e[0] == 1 else ["", e[1]]
        elif kind == "text":
            lines.append("  " + e[0])
        elif kind == "note":
            lines += ["", "  " + e[1], "  " + e[2], ""]
        elif kind == "facts":
            width = max(len(name) for name, _ in e[0])
            lines += [f"  {name.ljust(width)}  {value}" for name, value in e[0]]
        elif kind == "table":
            lines += ["    " + row for row in _columns(e[0], e[1])] + (["    " + e[2]] if e[2] else [])
        elif kind == "step":
            label, title, texts, table, _, details = e
            lines += ["", f"  [{label}] {title}"] + ["      " + line for line in texts]
            if table:
                lines += ["      " + row for row in _columns(*table)]
            for title, result, parts in details:
                lines.append(f"      - {title}" + (f"  [{result}]" if result else ""))
                for name, content in parts:
                    lines.append(f"        {name}:")
                    lines += ["          " + {"ok": "[ok] ", "bad": "[no] "}.get(k, "") + line for k, line in content]
        elif kind == "checks":
            lines += [f"  {'[ok]  ' if good else '[FAIL]'} {text}" for good, text in e[0]]
        elif kind == "list":
            lines += ["  - " + text for text in e[0]]
    return "\n".join(lines).replace("\u00a0", " ") + "\n"


# ---------------------------------------------------------------------- web page
STYLE = """
:root { --ink: #111827; --muted: #667085; --line: #e4e7ec; --found: #0f766e; --new: #d97706; --blue: #1d4ed8; }
* { box-sizing: border-box; }
body { margin: 0; background: #f5f6f8; color: var(--ink); font: 15.5px/1.55 "Segoe UI", "Helvetica Neue", Arial, sans-serif; }
main { max-width: 900px; margin: 28px auto; padding: 40px 52px 48px; background: #fff; border: 1px solid var(--line); border-radius: 10px; }
header { border-bottom: 3px solid var(--found); padding-bottom: 14px; margin-bottom: 22px; }
h1 { font-size: 27px; line-height: 1.25; margin: 0 0 4px; }
h2 { font-size: 20px; margin: 36px 0 10px; padding-bottom: 5px; border-bottom: 1px solid var(--line); }
h3 { font-size: 16.5px; margin: 24px 0 8px; }
p { margin: 8px 0; }
a { color: var(--blue); }
i { font-family: Georgia, "Times New Roman", serif; }
sub, sup { font-size: 72%; line-height: 0; }
.formula { white-space: nowrap; }
.sub { color: var(--muted); }
.note { border-left: 5px solid; border-radius: 6px; padding: 12px 18px; margin: 18px 0; }
.note b { font-size: 18px; display: block; }
.good { background: #ecfdf5; border-color: #10b981; } .good b { color: #047857; }
.open { background: #fff7ed; border-color: #f59e0b; } .open b { color: #92400e; }
.bad { background: #fef2f2; border-color: #ef4444; } .bad b { color: #b91c1c; }
dl { display: grid; grid-template-columns: max-content 1fr; gap: 4px 22px; margin: 14px 0; }
dt { color: var(--muted); } dd { margin: 0; }
.wide { overflow-x: auto; margin: 12px 0; }
table { border-collapse: collapse; font-size: 14px; font-variant-numeric: tabular-nums; }
th { text-align: right; font-weight: 600; color: var(--muted); border-bottom: 1.5px solid #98a2b3; padding: 4px 12px; white-space: nowrap; }
td { text-align: right; padding: 3px 12px; border-bottom: 1px solid var(--line); }
table.words th, table.words td, th:first-child, td:first-child { text-align: left; }
.caption { color: var(--muted); font-size: 13.5px; margin: 4px 0 14px; }
figure { margin: 14px 0; text-align: center; }
figure svg { display: inline-block; }
figcaption { color: var(--muted); font-size: 13.5px; }
.gallery { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 14px; }
.gallery figure { margin: 0; border: 1px solid var(--line); border-radius: 8px; padding: 8px; break-inside: avoid; }
.step { display: grid; grid-template-columns: minmax(0, 1fr) 300px; gap: 6px 22px; padding: 14px 0; border-top: 1px solid var(--line); break-inside: avoid; }
.step h3 { margin: 0 0 6px; } .step figure { margin: 0; } .step .wide, .step .more { grid-column: 1 / -1; }
.label { display: inline-block; background: #e7f6f3; color: var(--found); font-size: 12.5px; font-weight: 600; border-radius: 4px; padding: 1px 8px; margin-right: 8px; }
.checks { list-style: none; padding: 0; } .checks li { padding-left: 26px; position: relative; margin: 5px 0; }
.checks li::before { content: "✓"; color: #047857; font-weight: 700; position: absolute; left: 2px; }
.checks li.no::before { content: "✗"; color: #b91c1c; }
details { border-left: 2px solid var(--line); padding-left: 12px; margin: 4px 0; }
summary { cursor: pointer; } summary .result { color: var(--muted); } summary.good { color: #047857; background: none; } summary.bad { color: #b91c1c; background: none; }
.part { color: var(--blue); font-size: 11.5px; font-weight: 700; letter-spacing: .04em; margin-top: 10px; }
pre { font: 12.5px/1.45 Consolas, "DejaVu Sans Mono", monospace; background: #f9fafb; padding: 8px 12px; border-radius: 6px; overflow-x: auto; margin: 6px 0; }
footer { margin-top: 34px; border-top: 1px solid var(--line); padding-top: 12px; color: var(--muted); font-size: 13.5px; }
@media (max-width: 720px) { main { margin: 0; padding: 20px; border: 0; } .step { grid-template-columns: 1fr; } }
@media print { body { background: #fff; font-size: 11pt; } main { border: 0; margin: 0; padding: 0; max-width: none; } h2, h3 { break-after: avoid; } figure, table { break-inside: avoid; } }
"""


def _parts_html(parts):
    out = []
    for name, content in parts:
        out.append(f'<div class="part">{name.upper()}</div>')
        table = []
        for kind, line in content + [("", None)]:
            if kind == "table":
                table.append(_html.escape(notation.names(line), quote=False))
                continue
            if table:
                out.append("<pre>" + "\n".join(table) + "</pre>")
                table = []
            if line is None:
                break
            if kind in ("ok", "bad"):
                out.append(f'<ul class="checks"><li{" class=" + chr(34) + "no" + chr(34) if kind == "bad" else ""}>{notation.html(line)}</li></ul>')
            else:
                out.append(f"<p>{notation.html(line)}</p>")
    return "\n".join(out)


def _tree_html(details, choices=400):
    """The whole record as entries which can be opened; at most ``choices`` entries of Step 4."""
    left = [choices]

    def write(item):
        if isinstance(item.key, tuple) and item.key[0] == "L":
            left[0] -= 1
            if left[0] < 0 and not item.leads:
                return ""
        inside = _parts_html(item.parts())
        repeated = item.status == "same" and item.node is not None
        children = "" if repeated else "".join(map(write, item.children()))
        result = f' <span class="result">{notation.html(item.result)}</span>' if item.result else ""
        return (f'<details><summary{" class=" + chr(34) + item.status + chr(34) if item.status in ("good", "bad") else ""}>{notation.html(item.title)}{result}</summary>'
                f"{inside}{children}</details>")

    text = "\n".join(map(write, details.items()))
    return text + (f"<p>{-left[0]} more choices of Step 4 are not written out.</p>" if left[0] < 0 else "")


def _table_html(head, rows, caption=""):
    words = ' class="words"' if any(len(e) > 24 for row in rows for e in row) else ""
    cells = lambda row, tag: "<tr>" + "".join(f"<{tag}>{notation.html(e)}</{tag}>" for e in row) + "</tr>"
    return (f'<div class="wide"><table{words}><thead>{cells(head, "th")}</thead><tbody>' + "".join(cells(row, "td") for row in rows) + "</tbody></table>"
            + (f'<div class="caption">{notation.html(caption)}</div>' if caption else "") + "</div>")


def _figure_html(picture, rows=None):
    top, bottom = rows or rows_used([picture])
    drawn = picture.sheet().svg(picture.caption, inline=True, part=(0, top, picture.width, bottom))
    return f"<figure>{drawn}" + (f"<figcaption>{notation.html(picture.caption)}</figcaption>" if picture.caption else "") + "</figure>"


def to_html(report):
    """A web page in one file, without anything from the net; it can be printed or saved as PDF from the browser."""
    out = []
    for kind, *e in report.blocks:
        if kind == "head":
            out.append(f"<h{e[0] + 1}>{notation.html(e[1])}</h{e[0] + 1}>")
        elif kind in ("text", "remark"):
            out.append(f"<p>{notation.html(e[0])}</p>")
        elif kind == "note":
            out.append(f'<div class="note {e[0]}"><b>{notation.html(e[1])}</b>{notation.html(e[2])}</div>')
        elif kind == "facts":
            out.append("<dl>" + "".join(f"<dt>{notation.html(a)}</dt><dd>{notation.html(b)}</dd>" for a, b in e[0]) + "</dl>")
        elif kind == "table":
            out.append(_table_html(*e))
        elif kind == "figure":
            out.append(_figure_html(e[0]))
        elif kind == "gallery":
            rows = rows_used(e[0])
            out.append('<div class="gallery">' + "".join(_figure_html(p, rows) for p in e[0]) + "</div>")
        elif kind == "step":
            label, title, lines, table, picture, details = e
            text = "".join(f"<p>{notation.html(line)}</p>" for line in lines)
            more = "".join(f"<details><summary>{notation.html(a)}" + (f' <span class="result">{notation.html(b)}</span>' if b else "") + f"</summary>{_parts_html(c)}</details>"
                           for a, b, c in details)
            out.append(f'<section class="step"><div><h3><span class="label">{label}</span>{notation.html(title)}</h3>{text}</div>'
                       + (_figure_html(picture) if picture else "<div></div>") + (_table_html(*table) if table else "")
                       + (f'<div class="more">{more}</div>' if more else "") + "</section>")
        elif kind == "checks":
            out.append('<ul class="checks">' + "".join(f'<li{"" if good else " class=" + chr(34) + "no" + chr(34)}>{notation.html(text)}</li>' for good, text in e[0]) + "</ul>")
        elif kind == "list":
            out.append("<ul>" + "".join(f"<li>{notation.html(text)}</li>" for text in e[0]) + "</ul>")
        elif kind == "tree":
            out.append(_tree_html(e[0]))
    title = _html.escape(report.title)
    return (f'<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>{title}</title>\n'
            f"<style>{STYLE}</style>\n</head>\n<body>\n<main>\n<header><h1>{title}</h1><div class=\"sub\">{_html.escape(report.subtitle)}</div></header>\n" + "\n".join(out)
            + f'\n<footer>{_html.escape(version.APP_NAME)} {version.__version__}, {_html.escape(version.CREDITS)}. <a href="{version.GITHUB_URL}">Program on GitHub</a>, '
            f'<a href="{version.AUTHOR_URL}">website of the author</a>.</footer>\n</main>\n</body>\n</html>\n')


# ---------------------------------------------------------------------- LaTeX
def _cell(text):
    """A number as a fraction, or a text."""
    found = re.fullmatch(r"(−?)(\d+)/(\d+)", text)
    if found:
        return rf"${'-' if found[1] else ''}\frac{{{found[2]}}}{{{found[3]}}}$"
    if re.fullmatch(r"−?\d+", text):
        return "$" + text.replace("−", "-") + "$"
    return notation.latex(text)


def _table_latex(head, rows, caption=""):
    long = any(len(e) > 24 for row in rows for e in row)
    if long:                                                    # texts: the longest column gets the free space
        k = max(range(len(head)), key=lambda k: max(len(row[k]) for row in rows))
        columns = "".join(r"p{0.54\textwidth}" if i == k else "l" for i in range(len(head)))
        body = [r"\begin{longtable}{" + columns + "}", r"\toprule", " & ".join(map(notation.latex, head)) + r" \\", r"\midrule", r"\endhead"]
        body += [" & ".join(map(notation.latex, row)) + r" \\" for row in rows]
        return "\n".join([r"{\footnotesize"] + body + [r"\bottomrule", r"\end{longtable}}"] + ([rf"\noindent{{\footnotesize {notation.latex(caption)}}}\par"] if caption else []))
    body = [r"\begin{center}\footnotesize\renewcommand{\arraystretch}{1.25}", r"\begin{tabular}{" + "l" + "r" * (len(head) - 1) + "}", r"\toprule",
            " & ".join(map(notation.latex, head)) + r" \\", r"\midrule"]
    body += [" & ".join(map(_cell, row)) + r" \\" for row in rows]
    return "\n".join(body + [r"\bottomrule", r"\end{tabular}"] + ([rf"\\[2pt] {notation.latex(caption)}"] if caption else []) + [r"\end{center}"])


def _figure_latex(picture, colors, width):
    text = picture.sheet(1.2).tikz(width, colors)
    return text + (rf"\\[2pt] {{\footnotesize {notation.latex(picture.caption)}}}" if picture.caption else "")


def to_latex(report):
    """A document for pdflatex, with the pictures in TikZ."""
    out, colors = [], {}
    for kind, *e in report.blocks:
        if kind == "head":
            out.append((r"\section{" if e[0] == 1 else r"\subsection{") + notation.latex(e[1]) + "}")
        elif kind in ("text", "remark"):
            out.append(notation.latex(e[0]) + "\n")
        elif kind == "note":
            out.append(rf"\begin{{center}}\fcolorbox{{{'cgrgood' if e[0] == 'good' else 'cgropen'}}}{{white}}{{\parbox{{0.93\textwidth}}{{\textbf{{{notation.latex(e[1])}}}\\ {notation.latex(e[2])}}}}}\end{{center}}")
        elif kind == "facts":
            out.append("\n".join([r"\begin{center}\begin{tabular}{ll}"] + [f"{notation.latex(a)} & {notation.latex(b)}" + r" \\" for a, b in e[0]] + [r"\end{tabular}\end{center}"]))
        elif kind == "table":
            out.append(_table_latex(*e))
        elif kind == "figure":
            out.append(r"\begin{center}" + "\n" + _figure_latex(e[0], colors, min(15.5, e[0].width / 46)) + "\n" + r"\end{center}")
        elif kind == "gallery":
            across = 1 if len(e[0]) == 1 else 2 if len(e[0]) <= 4 else 3
            width = (12.0, 7.4, 4.9)[across - 1]
            cells = [rf"\begin{{minipage}}[t]{{{0.98 / across:.3f}\textwidth}}\centering" + "\n" + _figure_latex(p, colors, width) + "\n" + r"\end{minipage}" for p in e[0]]
            rows = ["\\hfill\n".join(cells[k:k + across]) for k in range(0, len(cells), across)]
            out.append("\\noindent" + "\n\n\\medskip\\noindent".join(rows) + "\n")
        elif kind == "step":
            label, title, lines, table, picture, _ = e
            text = rf"\subsection*{{{notation.latex(label)}: {notation.latex(title)}}}" + "\n" + "\n\n".join(notation.latex(line) for line in lines)
            if picture:
                text += "\n" + r"\begin{center}" + "\n" + _figure_latex(picture, colors, 8.4) + "\n" + r"\end{center}"
            out.append(text + ("\n" + _table_latex(*table) if table else ""))
        elif kind == "checks":
            out.append(r"\begin{itemize}" + "\n" + "\n".join(rf"\item[{'$' + chr(92) + 'checkmark$' if good else '$' + chr(92) + 'times$'}] {notation.latex(text)}" for good, text in e[0])
                       + "\n" + r"\end{itemize}")
        elif kind == "list":
            out.append(r"\begin{itemize}" + "\n" + "\n".join(rf"\item {notation.latex(text)}" for text in e[0]) + "\n" + r"\end{itemize}")
        elif kind == "tree":
            out.append("The whole record is contained in the web page and in the text file of the program.\n")
    defined = [rf"\definecolor{{{name}}}{{HTML}}{{{value[1:].upper()}}}" for value, name in colors.items()]
    return "\n".join([r"% Written by " + f"{version.APP_NAME} {version.__version__}", r"\documentclass[a4paper,11pt]{article}", r"\usepackage[T1]{fontenc}",
                      r"\usepackage[utf8]{inputenc}", r"\usepackage{amsmath,amssymb,booktabs,longtable,array,tikz}", r"\usetikzlibrary{arrows.meta}",
                      r"\usepackage[margin=2.3cm]{geometry}", r"\usepackage[hidelinks]{hyperref}", r"\setlength{\parindent}{0pt}\setlength{\parskip}{5pt}",
                      r"\definecolor{cgrgood}{HTML}{10B981}\definecolor{cgropen}{HTML}{F59E0B}"] + defined
                     + [r"\title{" + notation.latex(report.title) + "}", r"\author{}", r"\date{" + notation.latex(report.subtitle) + "}", r"\begin{document}", r"\maketitle", ""]
                     + out + ["", r"\end{document}", ""])
