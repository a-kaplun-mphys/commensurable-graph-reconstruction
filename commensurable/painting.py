"""All pictures of the program. They are painted on a surface: the window (window/board.py) or a ``Sheet``, which gives an SVG file or a TikZ picture.

A surface has a width and a height in pixels of 1/96 inch, y goes downwards, and four things can be painted on it: ``line`` (through points), ``circle``,
``box`` and ``text``. ``measure`` tells the width of a text. So a picture in a report or in an article is the same as in the window.
"""
import html
import math
import re

from . import graphs, notation
from .drawing import curves, label_point, layers_layout, part

INK, MUTED, LINE, FAINT, PAPER = "#111827", "#667085", "#98a2b3", "#e4e7ec", "#ffffff"
FOUND, NEW, OPEN, BOUNDARY = "#0f766e", "#d97706", "#98a2b3", "#475467"
GOOD, BAD = "#047857", "#b91c1c"
CHOSEN, UNFINISHED = "#1d4ed8", "#b45309"      # UNFINISHED: a vertex which needs more edges
REST, LIMIT = "#3b82f6", "#dc2626"             # leaf peeling: what is found after it, and the bars where it stops
RINGS = ("#7e22ce", "#1d4ed8", "#be185d", "#a16207", "#0e7490", "#4d7c0f", "#c2410c", "#6d28d9")      # points with equal waves

# name: (size in points, bold)
FONTS = {"normal": (10, False), "small": (9, False), "tiny": (8, False), "bold": (10, True), "head": (13, True), "large": (17, True)}


class Fit:
    """Transformation of the plane of a picture to a rectangle (x0, y0, x1, y1) of a surface."""

    def __init__(self, points, box, margin=46, largest=190):
        x0, y0, x1, y1 = box
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        width, height = max(xs) - min(xs) or 1e-6, max(ys) - min(ys) or 1e-6
        self.scale = max(1.0, min((x1 - x0 - 2 * margin) / width, (y1 - y0 - 2 * margin) / height, largest))
        self.cx, self.cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        self.mx, self.my = (x0 + x1) / 2, (y0 + y1) / 2

    def __call__(self, p):
        return self.mx + (p[0] - self.cx) * self.scale, self.my + (p[1] - self.cy) * self.scale

    def back(self, x, y):
        return (x - self.mx) / self.scale + self.cx, (y - self.my) / self.scale + self.cy


# ---------------------------------------------------------------------- a sheet of paper
def _shorter(points, tolerance=0.12):
    """A polyline with fewer points which looks the same."""
    if len(points) < 3:
        return list(points)
    (x0, y0), (x1, y1) = points[0], points[-1]
    dx, dy = x1 - x0, y1 - y0
    norm = math.hypot(dx, dy)
    far, k = max((abs((x - x0) * dy - (y - y0) * dx) / norm if norm > 1e-9 else math.dist((x, y), (x0, y0)), k)
                 for k, (x, y) in enumerate(points[1:-1], 1))
    if far <= tolerance:
        return [points[0], points[-1]]
    return _shorter(points[:k + 1], tolerance)[:-1] + _shorter(points[k:], tolerance)


class Sheet:
    """Records what is painted on it."""

    def __init__(self, width, height, wide=1.0):
        self.width, self.height, self.items, self.wide = width, height, [], wide      # wide: how much wider the letters are than usual

    def line(self, points, color=INK, width=1.0, dash=None, smooth=False, arrow=False, round_ends=False):
        self.items.append(("line", [tuple(p) for p in points], color, width, dash, smooth, arrow, round_ends))

    def circle(self, x, y, r, fill=None, outline=None, width=1.0, dash=None):
        self.items.append(("circle", x, y, r, fill, outline, width, dash))

    def box(self, x0, y0, x1, y1, fill=None, outline=None, width=1.0, radius=0, dash=None):
        self.items.append(("box", x0, y0, x1, y1, fill, outline, width, radius, dash))

    def text(self, x, y, text, color=INK, font="normal", anchor="center"):
        for k, line in enumerate(str(text).split("\n")):
            step = FONTS[font][0] * 1.72
            up = (str(text).count("\n") / 2 - k) * step if anchor in ("center", "w", "e") else -k * step
            self.items.append(("text", x, y - up, line, color, font, anchor))

    def measure(self, text, font="normal"):
        """The width of a text, estimated."""
        size, bold = FONTS[font]
        wide = sum(0.29 if c in "ilj.,:;'|!()[] ⟨⟩·‖" else 0.36 if c in "frt-–₀₁₂₃₄₅₆₇₈₉" else 0.86 if c in "mwMW…" else 0.68 if c.isupper() else 0.555 for c in text)
        return wide * size * 4 / 3 * (1.06 if bold else 1.0) * self.wide

    def extent(self, margin=0):
        """(x0, y0, x1, y1): the part of the sheet which is used, with a margin."""
        xs, ys = [], []
        for kind, *e in self.items:
            if kind == "line":
                points, r = e[0], e[2] / 2
                if e[4] and len(points) == 3:                    # a curve does not reach its middle point
                    points = [tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c for a, b, c in zip(*points)) for t in (k / 10 for k in range(11))]
                xs += [x + d for x, _ in points for d in (-r, r)]
                ys += [y + d for _, y in points for d in (-r, r)]
            elif kind == "circle":
                r = e[2] + (e[5] / 2 if e[4] else 0)
                xs += [e[0] - r, e[0] + r]
                ys += [e[1] - r, e[1] + r]
            elif kind == "box":
                xs += [e[0], e[2]]
                ys += [e[1], e[3]]
            elif e[2].strip():
                x, y, text, _, font, anchor = e
                high, wide = FONTS[font][0] * 4 / 3, self.measure(text, font)
                x -= 0 if anchor[-1] == "w" else wide if anchor[-1] == "e" else wide / 2
                y -= 0.65 * high if anchor in ("center", "w", "e") else 0
                xs += [x, x + wide]
                ys += [y, y + 1.3 * high]
        if not xs:
            return 0, 0, self.width, self.height
        return min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin

    # -- SVG ------------------------------------------------------------------------
    def svg(self, title="", scale=1.0, inline=False, part=None):
        """The picture as SVG. ``inline``: for a web page, where it can become smaller than its natural size; ``part``: the part (x0, y0, x1, y1) which is shown."""
        number = lambda x: f"{x:.1f}".rstrip("0").rstrip(".") if abs(x) > 0.04 else "0"
        x0, y0, x1, y1 = part or (0, 0, self.width, self.height)
        size = f'style="width:{number((x1 - x0) * scale)}px;max-width:100%;height:auto"' if inline else \
            f'width="{number((x1 - x0) * scale)}" height="{number((y1 - y0) * scale)}"'
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{number(x0)} {number(y0)} {number(x1 - x0)} {number(y1 - y0)}" {size} '
               'font-family="\'Segoe UI\', \'Helvetica Neue\', Arial, sans-serif" role="img">']
        if title:
            out.append(f"<title>{html.escape(title)}</title>")
        if any(e[0] == "line" and e[6] for e in self.items):
            out.append('<defs><marker id="arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto">'
                       '<path d="M0,0.5 L8,4 L0,7.5 z" fill="context-stroke"/></marker></defs>')
        paint = lambda fill, outline, width, dash: (f' fill="{fill or "none"}"' + (f' stroke="{outline}" stroke-width="{number(width)}"' if outline else "")
                                                    + (f' stroke-dasharray="{",".join(map(str, dash))}"' if dash else ""))
        for kind, *e in self.items:
            if kind == "line":
                points, color, width, dash, smooth, arrow, round_ends = e
                if smooth and len(points) == 3:                  # as in the window: a quadratic curve
                    (a, b, c), path = points, "M{} {} Q{} {} {} {}"
                    path = path.format(*map(number, (*a, *b, *c)))
                else:
                    path = "M" + " L".join(f"{number(x)} {number(y)}" for x, y in _shorter(points))
                out.append(f'<path d="{path}"{paint(None, color, width, dash)}' + (' stroke-linecap="round" stroke-linejoin="round"' if round_ends else "")
                           + (' marker-end="url(#arrow)"' if arrow else "") + "/>")
            elif kind == "circle":
                x, y, r, fill, outline, width, dash = e
                out.append(f'<circle cx="{number(x)}" cy="{number(y)}" r="{number(r)}"{paint(fill, outline, width, dash)}/>')
            elif kind == "box":
                x0, y0, x1, y1, fill, outline, width, radius, dash = e
                out.append(f'<rect x="{number(x0)}" y="{number(y0)}" width="{number(x1 - x0)}" height="{number(y1 - y0)}"'
                           + (f' rx="{radius}"' if radius else "") + f'{paint(fill, outline, width, dash)}/>')
            else:
                x, y, text, color, font, anchor = e
                points, bold = FONTS[font]
                place = {"w": "start", "e": "end"}.get(anchor[-1:] if anchor != "center" else "", "middle")
                down = 0.35 * points * 4 / 3 if anchor in ("center", "w", "e") else points * 4 / 3
                out.append(f'<text x="{number(x)}" y="{number(y + down)}" font-size="{number(points * 4 / 3)}" fill="{color}" text-anchor="{place}"'
                           + (' font-weight="600"' if bold else "") + f">{html.escape(text)}</text>")
        return "\n".join(out + ["</svg>"])

    # -- TikZ -----------------------------------------------------------------------
    def tikz(self, width=None, colors=None):
        """The picture for LaTeX (packages tikz and amssymb). ``width`` in cm; ``colors`` collects {color: name}, None: they are defined in the picture."""
        unit = (width or min(15.5, self.width / 45)) / self.width
        own, names = colors is None, {} if colors is None else colors

        def color(value):
            if value == PAPER:
                return "white"
            return names.setdefault(value, f"cgr{value[1:].lower()}")

        number = lambda x: f"{x * unit:.3f}".rstrip("0").rstrip(".") if abs(x * unit) > 5e-4 else "0"
        at = lambda x, y: f"({number(x)},{number(-y)})"
        points_of = lambda w: f"{max(0.3, w * unit * 28.45 * 0.9):.2f}pt"
        dashed = lambda d: [f"dash pattern=on {points_of(d[0])} off {points_of(d[1])}"] if d else []
        out = []
        for kind, *e in self.items:
            if kind == "line":
                points, ink, thick, dash, smooth, arrow, round_ends = e
                options = [color(ink), f"line width={points_of(thick)}"] + dashed(dash) + (["-Stealth"] if arrow else []) + (["line cap=round"] if round_ends else [])
                if smooth and len(points) == 3:
                    a, b, c = points
                    first = tuple(p + 2 * (q - p) / 3 for p, q in zip(a, b))
                    second = tuple(p + 2 * (q - p) / 3 for p, q in zip(c, b))
                    path = f"{at(*a)} .. controls {at(*first)} and {at(*second)} .. {at(*c)}"
                else:
                    path = "--".join(at(*p) for p in _shorter(points, 0.35))
                out.append(rf"\draw[{','.join(options)}] {path};")
            elif kind == "circle":
                x, y, r, fill, outline, thick, dash = e
                out.append(rf"\path[{self._paint(fill, outline, color, points_of(thick), dashed(dash))}] {at(x, y)} circle ({number(r)});")
            elif kind == "box":
                x0, y0, x1, y1, fill, outline, thick, radius, dash = e
                style = self._paint(fill, outline, color, points_of(thick), dashed(dash) + ([f"rounded corners={points_of(radius)}"] if radius else []))
                out.append(rf"\path[{style}] {at(x0, y0)} rectangle {at(x1, y1)};")
            elif e[2].strip():
                x, y, text, ink, font, anchor = e
                place = {"center": "", "w": ",anchor=west", "e": ",anchor=east", "nw": ",anchor=north west", "n": ",anchor=north"}[anchor]
                size = FONTS[font][0] * 4 / 3 * unit * 28.45
                size = (r"\normalsize" if size > 9.5 else r"\footnotesize" if size > 7.5 else r"\scriptsize" if size > 5.8 else r"\tiny") + (r"\bfseries" if FONTS[font][1] else "")
                out.append(rf"\node[text={color(ink)},inner sep=0pt,font={size}{place}] at {at(x, y)} " + "{" + _tikz_text(text) + "};")
        head = [rf"\definecolor{{{name}}}{{HTML}}{{{value[1:].upper()}}}" for value, name in names.items()] if own else []
        return "\n".join(head + [r"\begin{tikzpicture}"] + ["  " + line for line in out] + [r"\end{tikzpicture}"])

    @staticmethod
    def _paint(fill, outline, color, thick, more):
        return ",".join(([f"fill={color(fill)}"] if fill else []) + ([f"draw={color(outline)}", f"line width={thick}"] if outline else []) + more)


def _tikz_text(text):
    """Names such as x₁ become formulas."""
    if re.fullmatch(r"[A-Za-zγ][₀-₉]*'?", text):
        return "$" + notation.latex(text).replace("$", "") + "$"
    return notation.latex(text)


# ---------------------------------------------------------------------- parts of the pictures
def wrapped(s, text, width, font="small"):
    """The text in lines of at most this width."""
    lines = []
    for row in str(text).split("\n"):
        words, now = row.split(" "), ""
        for word in words:
            longer = f"{now} {word}".strip()
            if now and s.measure(longer, font) > width:
                lines.append(now)
                now = word
            else:
                now = longer
        lines.append(now)
    return "\n".join(lines)


def cut(s, text, width, font="small"):
    """The text, shortened to this width."""
    if s.measure(text, font) <= width:
        return text
    while text and s.measure(text + "…", font) > width:
        text = text[:-1]
    return text.rstrip(" ,;") + "…"


def legend(s, x, y, items, font="small"):
    """Small circles with their meaning in one line; returns where it ends."""
    for fill, outline, text in items:
        s.circle(x + 4, y, 4, fill, outline, 2)
        s.text(x + 14, y, text, MUTED, font, "w")
        x += 14 + s.measure(text, font) + 18
    return x


def paint_name(s, v, positions, lines, fit, text, color=INK, font="bold"):
    """The name of a vertex in the widest gap between its edges. ``lines``: [((a, b, n), curve)]."""
    x, y = fit(positions[v])
    angles = []
    for (a, b, _), line in lines:
        if v in (a, b):
            points = [fit(p) for p in line]
            if a == v:
                q = part(points, 0, 0.12)[-1]
                angles.append(math.atan2(q[1] - y, q[0] - x))
            if b == v:
                q = part(points, 0.88, 1)[0]
                angles.append(math.atan2(q[1] - y, q[0] - x))
    angles.sort()
    gaps = [((angles[(k + 1) % len(angles)] - a) % (2 * math.pi) or 2 * math.pi, a) for k, a in enumerate(angles)]
    width, start = max(gaps) if gaps else (2 * math.pi, 0)
    angle = start + width / 2
    distance = 16.5 + (0.42 * s.measure(text, font) - 1.5) * abs(math.cos(angle))
    s.text(x + distance * math.cos(angle), y + distance * math.sin(angle), text, color, font)


def paint_length(s, line, fit, text, color=INK, away=11):
    """The length beside the middle of an edge; a wide text is farther from a vertical edge."""
    screen = [fit(p) for p in line]
    (x0, y0), (x1, y1) = label_point(screen), label_point(screen, 1)
    away += abs(x1 - x0) * max(0, s.measure(text, "small") / 2 - 4)
    s.text(x0 + away * (x1 - x0), y0 + away * (y1 - y0), text, color, "small")


def usual_length(edges):
    """The length of most edges, if the graph has many; then only the other lengths are written, as in Figure 10 of the article."""
    if len(edges) < 8:
        return None
    lengths = [n for _, _, n in edges]
    most = max(set(lengths), key=lengths.count)
    share = lengths.count(most) / len(lengths)
    return most if share == 1 or share >= 0.6 and len(edges) >= 12 else None


def _usual_note(s, x, y, edges, text):
    same = len({n for _, _, n in edges}) == 1
    s.text(x, y, f"all edges have length {text}" if same else f"edges without a number: length {text}", MUTED, "small", "e")


def paint_points(s, line, fit, n, color, r=2.5):
    """The points of the subdivided graph inside of an edge of n steps."""
    screen = [fit(p) for p in line]
    for k in range(1, n):
        x, y = part(screen, k / n, k / n)[0]
        s.circle(x, y, r, PAPER, color)


# ---------------------------------------------------------------------- graphs
def paint_given(s, edges, positions, texts, kinds, hidden=(), wrong=(), unfinished=(), marked=(), chosen=(), fit=None, points=False, lengths=True, names=True,
                box=None, margin=66, captions=True):
    """The given graph. ``edges``: (a, b, steps), ``texts``: the lengths; ``kinds``: {vertex: type}. Returns the transformation used."""
    box = box or (0, 0, s.width, s.height)
    lines = curves(edges, positions)
    fit, usual = fit or Fit([p for line in lines for p in line] + list(positions.values()), box, margin), usual_length(edges)
    for i, ((_, _, n), line) in enumerate(zip(edges, lines)):
        color = CHOSEN if i in chosen else BOUNDARY
        s.line([fit(p) for p in line], color, 3 if i in chosen else 2)
        if points and n * 7 < fit.scale * sum(math.dist(p, q) for p, q in zip(line, line[1:])):
            paint_points(s, line, fit, n, color)
        if lengths and (n != usual or i in chosen):
            paint_length(s, line, fit, texts[i])
    pairs = list(zip(edges, lines))
    for v in kinds:
        x, y = fit(positions[v])
        outer = kinds[v] == graphs.BOUNDARY
        r, color = (4.5, PAPER) if outer else (6.5, NEW if v in hidden else FOUND)
        s.circle(x, y, r, color, BAD if v in wrong else BOUNDARY if outer else color, 2)
        if v in wrong:
            s.circle(x, y, 10, None, BAD, 2)
        elif v in unfinished:
            s.circle(x, y, 10, None, UNFINISHED, 1, (3, 3))
        if v in marked:
            s.circle(x, y, 13, None, CHOSEN, 2)
        if names:
            paint_name(s, v, positions, pairs, fit, notation.name(v), BAD if v in wrong else INK)
    if captions:
        items = [(PAPER, BOUNDARY, "boundary vertex"), (FOUND, FOUND, "interior vertex")] + ([(NEW, NEW, "hidden vertex")] if hidden else [])
        if unfinished:
            items.append((PAPER, UNFINISHED, "needs more edges"))
        if wrong:
            items.append((PAPER, BAD, "too many edges for a boundary vertex"))
        x = legend(s, box[0] + 14, box[3] - 16, items)
        if usual and lengths and x + 190 < box[2]:
            _usual_note(s, box[2] - 14, box[3] - 16, edges, texts[next(i for i, e in enumerate(edges) if e[2] == usual)])
    return fit


def crowded(positions, vertices, fit, room=34, few=9):
    """Are most of the vertices so close to each other that names of the width ``room`` would overlap?"""
    places = [fit(positions[v]) for v in vertices]
    if len(places) < few:
        return False
    nearest = sorted(min(math.dist(p, q) for j, q in enumerate(places) if j != i) for i, p in enumerate(places))
    return nearest[len(nearest) // 2] < room


def paint_compared(s, run, edges, positions, picture, box, names=None, margin=60, note=True, found=None):
    """A graph with the response, with rings around the points with equal waves. ``found``: shows how far the leaf peeling went."""
    lines = curves(edges, positions)
    fit = Fit([p for line in lines for p in line], box, margin)
    count, usual = graphs.valences(edges), usual_length(edges)
    peeled = found is not None and found.peeled
    for i, ((_, _, n), line) in enumerate(zip(edges, lines)):
        color = BOUNDARY if not peeled else REST if found.after_limit(max(found.pieces[i])) else FOUND
        s.line([fit(p) for p in line], color, 3 if peeled and note else 2)
        if n != usual:
            paint_length(s, line, fit, run.measure(n))
    if peeled and found.limit is not None:
        paint_limit(s, found, lines, fit, *(() if box[3] - box[1] > 320 else (13, 4.5, 3)))
    pairs, tight = list(zip(edges, lines)), not note and crowded(positions, count, fit)
    if names and crowded(positions, count, fit, 80, 7):          # there is no room for two names of a vertex
        names = None
    for v in count:
        x, y = fit(positions[v])
        color = REST if peeled and found.after_limit(found.birth[v]) else FOUND
        outer = count[v] == 1
        s.circle(x, y, (3 if tight else 4.5) if outer else 4 if tight else 6.5, PAPER if outer else color, BOUNDARY if outer else color, 1.5 if tight else 2)
        if outer or not tight:                                   # in a small picture of a large graph only the boundary is named
            paint_name(s, v, positions, pairs, fit, (names or {}).get(v) or notation.name(v), font="small" if tight else "bold")
    for k, group in enumerate(picture.groups if picture else ()):
        for v in group:
            if isinstance(v, tuple):
                i, j = v
                x, y = fit(part(lines[i], j / edges[i][2], j / edges[i][2])[0])
            else:
                x, y = fit(positions[v])
            s.circle(x, y, 9 if note else 5.5, None, RINGS[k % len(RINGS)], 2 if note else 1.5)
    if picture and picture.groups and note:
        s.text(box[0] + 16, box[3] - 8, "Rings of one color: points with equal waves, which can be glued.", MUTED, "small", "w")
    if usual and note:
        _usual_note(s, box[2] - 16, box[1] + 10, edges, run.measure(usual))
    if peeled and note:
        y = box[3] - (28 if picture and picture.groups else 8)
        if found.limit is None:
            legend(s, box[0] + 16, y, ((FOUND, FOUND, "found by leaf peeling: the whole graph"),))
        else:
            legend(s, box[0] + 16, y, ((FOUND, FOUND, "found by leaf peeling"), (REST, REST, "found by Steps 3 and 4")))
            _limit_legend(s, box[0] + 16, y - 20, "leaf peeling stops here")


def paint_limit(s, found, lines, fit, away=20, half=6, width=4):
    """Bars across the edges at the places where the leaf peeling stops: next to the vertices reached, on the edges of the core."""
    for (a, b, _), line, births in zip(found.edges, lines, found.pieces):
        if not found.after_limit(max(births)):
            continue
        screen = [fit(p) for p in line]
        total = sum(math.dist(p, q) for p, q in zip(screen, screen[1:])) or 1
        t = min(away / total, 0.3)
        for v, place in ((a, t), (b, 1 - t)):
            if v in found.contact:
                points = part(screen, max(place - 0.02, 0), min(place + 0.02, 1))
                (x0, y0), (x1, y1) = points[0], points[-1]
                x, y = part(screen, place, place)[0]
                norm = math.hypot(x1 - x0, y1 - y0) or 1
                nx, ny = -(y1 - y0) / norm * half, (x1 - x0) / norm * half
                s.line([(x - nx, y - ny), (x + nx, y + ny)], LIMIT, width)


def _limit_legend(s, x, y, text):
    s.line([(x + 4, y - 7), (x + 4, y + 7)], LIMIT, 4)
    s.text(x + 14, y, text, LIMIT, "small", "w")


def peeled_length(found):
    return sum(n for (_, _, n), births in zip(found.edges, found.pieces) if not found.after_limit(max(births)))


def paint_step(s, run, solution, now, positions, box=None, captions=True, margin=64):
    """The graph found so far. ``captions``: with the length found and the legend."""
    found = solution.found
    x0, y0, x1, y1 = box or (0, 0, s.width, s.height)
    lines = curves(found.edges, positions)
    stopped = found.limit is not None and now >= found.limit      # leaf peeling has come to its end
    inner = (x0, y0 + 24, x1, y1 - (64 if stopped else 44)) if captions else (x0, y0, x1, y1)
    fit = Fit([p for line in lines for p in line], inner, margin)
    shade = lambda birth: NEW if birth == now else REST if found.after_limit(birth) else FOUND
    known, usual = 0, usual_length(found.edges)
    for (a, b, n), line, births, points in zip(found.edges, lines, found.pieces, found.points):
        screen = [fit(p) for p in line]
        for k, birth in enumerate(births):
            if birth <= now:
                known += 1
                s.line(part(screen, k / n, (k + 1) / n), shade(birth), 4 if birth == now else 3, round_ends=True)
        total = sum(math.dist(p, q) for p, q in zip(screen, screen[1:])) or 1
        reach = min(34 / total, 0.42 if n > 1 else 0.3)
        for k, birth in enumerate(births):                      # open edges of the found vertices
            if birth <= now:
                continue
            if (k == 0 and found.birth[a] <= now) or (k > 0 and points[k - 1] <= now):
                s.line(part(screen, k / n, k / n + reach), OPEN, 2, (4, 4))
            if (k == n - 1 and found.birth[b] <= now) or (k < n - 1 and points[k] <= now):
                s.line(part(screen, (k + 1) / n - reach, (k + 1) / n), OPEN, 2, (4, 4))
        if n != usual and all(birth <= now for birth in births):
            paint_length(s, line, fit, run.measure(n), NEW if max(births) == now else INK, 13)
        for k, birth in enumerate(points):
            if birth <= now and total / n > 7:
                x, y = part(screen, (k + 1) / n, (k + 1) / n)[0]
                s.circle(x, y, 2.5, PAPER, shade(birth))
    if stopped:
        paint_limit(s, found, lines, fit)
    pairs = list(zip(found.edges, lines))
    for v, birth in found.birth.items():
        if birth > now:
            continue
        x, y = fit(positions[v])
        if v in run.boundary:
            s.circle(x, y, 4.5, PAPER, BOUNDARY, 2)
            paint_name(s, v, positions, pairs, fit, notation.name(v), BOUNDARY, "normal")
            continue
        s.circle(x, y, 7, shade(birth), PAPER)
        paint_name(s, v, positions, pairs, fit, notation.name(v), shade(birth))
    step = found.steps[now]
    if step.contact:                                             # Step 3: the connection which is not an edge
        names = found.state.names
        a, b = names[step.contact[0]], names[step.contact[1]]
        if a in positions and b in positions and a != b:
            p, q = fit(positions[a]), fit(positions[b])
            nx, ny = -(q[1] - p[1]), q[0] - p[0]
            norm = math.hypot(nx, ny) or 1
            mx, my = (p[0] + q[0]) / 2 + 26 * nx / norm, (p[1] + q[1]) / 2 + 26 * ny / norm
            s.line([p, (mx, my), q], NEW, 2, (6, 5), smooth=True)
            mx, my = (mx + (p[0] + q[0]) / 2) / 2, (my + (p[1] + q[1]) / 2) / 2
            s.circle(mx, my, 11, PAPER, NEW, 2, (3, 3))
            s.text(mx, my, "?", NEW, "bold")
    if not captions:
        return
    total = sum(e[2] for e in found.edges)
    s.text(x0 + 14, y0 + 18, "Graph found so far", INK, "bold", "w")
    s.text(x1 - 14, y0 + 18, f"length found: {run.measure(known)} of {run.measure(total)}", MUTED, "small", "e")
    bar = lambda a, b, color: s.box(x0 + 14 + (x1 - x0 - 28) * a, y0 + 32, x0 + 14 + (x1 - x0 - 28) * b, y0 + 36, color)
    bar(0, 1, FAINT)
    bar(0, known / total, FOUND)
    before = ((FOUND, FOUND, "found before"),)
    if stopped:
        before, whole = ((FOUND, FOUND, "by leaf peeling"), (REST, REST, "after it")), peeled_length(found) / total
        bar(whole, known / total, REST)
        s.line([(x0 + 14 + (x1 - x0 - 28) * whole, y0 + 28), (x0 + 14 + (x1 - x0 - 28) * whole, y0 + 40)], LIMIT, 3)
        _limit_legend(s, x0 + 14, y1 - 36, f"leaf peeling stops here; found by it: {run.measure(peeled_length(found))} of {run.measure(total)}")
    x = legend(s, x0 + 14, y1 - 16, ((NEW, NEW, "found in this step"),) + before + ((PAPER, BOUNDARY, "boundary"),))
    if x + 90 < x1:
        s.line([(x, y1 - 16), (x + 26, y1 - 16)], OPEN, 2, (4, 4))
        s.text(x + 32, y1 - 16, "open edge", MUTED, "small", "w")
    if usual:
        _usual_note(s, x1 - 14, y0 + 48, found.edges, run.measure(usual))


# ---------------------------------------------------------------------- the partial graphs of Step 4
def paint_layers(s, run, node, box=None):
    """The partial graph of a choice in Step 4, drawn in layers, as in Figure 6 of the article."""
    record, g = run.record, node.graph
    width, height = (s.width, s.height) if box is None else (box[2], box[3])
    names = [record.state.names[x] for x in record.active]
    ends = {len(g.nu) - len(node.ends) + a: r for a, r in enumerate(node.ends) if r}
    columns, bends = layers_layout(g, len(names))
    last = max(g.layer)
    left, right = 60, width - 70
    at = lambda column: left + (right - left) * column / max(last, 1)
    place = {}
    for column, members in enumerate(columns):
        for k, v in enumerate(members):
            place[v] = (at(column), 40 + (height - 56) * (k + 0.5) / len(members))
    for column in range(last + 1):
        x = at(column)
        if column:
            s.box(x - 26, 30, x + 26, height - 8, "#fff7ed" if column == last else "#f0fdfa", radius=8)
        s.text(x, 16, "found" if column == 0 else f"layer {column}", MUTED, "small")
    color = lambda y: NEW if g.layer[y] == last else FOUND

    def bundle(p, q, count, ink):
        nx, ny = -(q[1] - p[1]), q[0] - p[0]
        norm = math.hypot(nx, ny) or 1
        for k in range(count):
            d = 24 * (k - (count - 1) / 2)
            s.line([p, ((p[0] + q[0]) / 2 + d * nx / norm, (p[1] + q[1]) / 2 + d * ny / norm), q], ink, 2, smooth=True)

    for y in range(len(g.nu)):
        for v, m in enumerate(g.roots[y]):
            bundle(place["v", v], place[y], m, color(y))
        for z, m in g.near[y].items():
            if z < y and g.layer[z] < g.layer[y]:
                bundle(place[z], place[y], m, color(y))
            elif z < y:
                (xa, ya), (xb, yb) = place[z], place[y]
                for k in range(m):
                    s.line([(xa, ya), (xa + 2 * (16 + 9 * bends[z, y] + 7 * k), (ya + yb) / 2), (xb, yb)], color(y), 2, smooth=True)
            elif z == y:
                xa, ya = place[y]
                for k in range(m // 2):
                    r = 7 + 3 * k
                    s.circle(xa, ya - r, r, None, color(y), 2)
    for y, r in ends.items():
        xa, ya = place[y]
        for k in range(r):
            s.line([(xa, ya), (xa + 34, ya + 9 * (k - (r - 1) / 2))], OPEN, 2, (4, 3))
    for v, name in enumerate(names):
        x, y = place["v", v]
        s.circle(x, y, 6, FOUND)
        s.text(x - 12, y, notation.name(name), FOUND, "bold", "e")
    for y in range(len(g.nu)):
        xa, ya = place[y]
        s.circle(xa, ya, 3.5 if g.nu[y] == 2 else 6, PAPER if g.nu[y] == 2 else color(y), color(y), 2)
        loops = g.near[y].get(y, 0) // 2
        s.text(xa - 4, ya - (12 if not loops else 20 + 6 * (loops - 1)), g.name(y) + (f" ({g.nu[y]})" if g.nu[y] > 2 else ""), INK, "small")
    title = f"Partial graph {g.number}" if node.kind == "graph" and node.status != "repeated" else f"Layer {last}"
    s.text(8, height - 10, f"{title}.  (…): valence" + ("; dashed: open edges" if ends else ""), MUTED, "small", "w")


# ---------------------------------------------------------------------- the search as a tree
ROW, FIRST, COLUMN, GAP = 27, 168, 214, 34


def search_size(rows, layers):
    """The natural size of the picture of the search tree."""
    return 20 + FIRST + layers * (COLUMN + GAP) + 130, 44 + ROW * max(1, len(rows))


def paint_search(s, rows, layers, head, chosen=None):
    """The choices of Step 4 as a tree, as in Figure 8 of the article.

    ``rows``: [(layer, parent row or None, text, verdict, status, key)] in the order of the drawing (details.search_rows). Returns [(box, key)].
    """
    top, places = 40, []
    middle = lambda row: top + ROW * row + ROW / 2
    x_of = lambda layer: 10 if layer == 0 else 10 + FIRST + GAP + (layer - 1) * (COLUMN + GAP)
    colors = {"good": (GOOD, "#ecfdf5", "#6ee7b7"), "bad": (BAD, PAPER, FAINT), "open": (NEW, "#fffaf0", "#fcd9a8"), "same": (LINE, PAPER, FAINT), "": (MUTED, PAPER, FAINT)}
    for layer in range(1, layers + 1):
        s.text(x_of(layer) + COLUMN / 2, 18, f"layer {layer}", MUTED, "small")
    children = {}
    for k, row in enumerate(rows):
        children.setdefault(row[1], []).append(k)
    start = middle(0) if not rows else middle((children[None][0] + children[None][-1]) / 2)
    lines = wrapped(s, notation.names(head), FIRST - 16, "small")
    half = 9 * (lines.count("\n") + 1) + 6
    start = max(start, half + 4)
    s.box(10, start - half, 10 + FIRST, start + half, "#f9fafb", LINE, 1, 4)
    s.text(10 + FIRST / 2, start, lines, INK, "small")
    for k, (layer, parent, text, verdict, status, key) in enumerate(rows):
        x, y = x_of(layer), middle(k)
        p = (10 + FIRST, start) if parent is None else (x_of(rows[parent][0]) + COLUMN, middle(parent))
        ink, fill, edge = colors[status]
        if status != "same" and key is not None:
            s.line([p, (x - 2, y)], LINE, 1, arrow=True)
            s.box(x, y - 10, x + COLUMN, y + 10, fill, CHOSEN if chosen is not None and key is chosen else edge if status != "bad" else LINE,
                  2 if chosen is not None and key is chosen else 1, 3)
            s.text(x + 8, y, cut(s, text, COLUMN - 16, "small"), INK, "small", "w")
        else:
            s.text(x + 8, y, text, MUTED, "small", "w")
        if verdict and k not in children:
            end = x + COLUMN + 12
            s.text(end, y, ("✗ " if status == "bad" else "") + verdict, ink, "small", "w")
        places.append(((x, y - 11, x + COLUMN, y + 11), key))
    return places


# ---------------------------------------------------------------------- numbers
def paint_response(s, run, source, again=None, box=None):
    """The pulses sent from ``source``: bars; those of the graph found (``again``): rings."""
    left, above, right, below = box or (0, 0, s.width, s.height)
    names = run.boundary
    top, x0, x1 = above + 16, left + 78, right - 24
    size = (below - 40 - top) / len(names)
    largest = max((abs(float(row[g, source])) for row in run.pulses for g in names), default=1) or 1
    count = len(run.pulses)
    place = lambda j: x0 + (x1 - x0) * (j + 0.5) / count
    step = (x1 - x0) / count
    for r, g in enumerate(names):
        middle = top + size * (r + 0.5)
        scale = 0.4 * size / largest
        s.text(left + 12, middle, f"{notation.name(source)} → {notation.name(g)}", INK, "bold", "w")
        s.line([(x0, middle), (x1, middle)], LINE)
        for j, row in enumerate(run.pulses):
            value, x = row[g, source], place(j)
            if value:
                s.line([(x, middle), (x, middle - float(value) * scale)], CHOSEN, max(1.5, min(6, step * 0.35)))
            if again is not None and (value or again[j][g, source]):
                other = again[j][g, source]
                s.circle(x, middle - float(other) * scale, min(4, max(2, step * 0.45)), None, FOUND if other == value else BAD, 2 if step > 6 else 1)
            if value and step > 34 and size > 70:
                s.text(x, middle - float(value) * scale + (-12 if value > 0 else 12), str(value), MUTED, "tiny")
    every = max(1, math.ceil(count * 34 / (x1 - x0)))
    for j in range(0, count, every):
        s.text(place(j), below - 26, run.measure(j + 1), MUTED, "small")
    s.text(x1, below - 10, "time", MUTED, "small", "e")


def paint_distances(s, run, solution, step=None):
    """The eikonal coordinates of the vertices found, or of those found up to a step: one axis for every boundary vertex."""
    found, names = solution.found, run.boundary
    largest = max(max(t) for _, _, _, t in found.everything)
    points = [point for point in found.everything if step is None or point[0] <= step]
    vertices, same = [p for p in points if p[1] != 2], {}
    for _, _, name, t in vertices:
        same.setdefault(tuple(t), []).append(name)
    same = [" = ".join(map(notation.name, group)) for group in same.values() if len(group) > 1]
    s.text(16, 20, "Eikonal coordinates" + ("" if step is None else f" of the vertices found up to step {step + 1}"), INK, "bold", "w")
    line = ("Every axis: the time at which the wave from this boundary vertex first reaches the vertex, i.e., the distance d(γ, v). Small rings: points of the subdivided graph.  "
            + (f"Different vertices with equal coordinates: {', '.join(same[:8])}{', …' if len(same) > 8 else ''}." if same else "Different vertices have different coordinates."))
    line = wrapped(s, line, s.width - 40, "small")
    s.text(16, 33, line, MUTED, "small", "nw")
    x0, x1, top = 90, s.width - 40, 62 + 15 * line.count("\n")
    size = min(160, (s.height - top - 34) / len(names))
    place = lambda t: x0 + (x1 - x0) * t / (largest + 0.5)
    late = {k for k, one in enumerate(found.steps) if one.kind == "L"}
    for k, g in enumerate(names):
        y = top + size * (k + 0.72)
        s.text(16, y, notation.name(g), BOUNDARY, "bold", "w")
        s.line([(x0, y), (x1, y)], LINE, 1, arrow=True)
        for t in range(0, largest + 1, max(1, largest // 20 + 1)):
            s.line([(place(t), y - 3), (place(t), y + 3)], LINE)
            s.text(place(t), y + 14, run.measure(t) if t else "0", MUTED, "small")
        stacks = {}
        for birth, valence, name, t in points:
            color, x = NEW if (birth in late if step is None else birth == step) else FOUND, place(t[k])
            if valence == 2:
                s.circle(x, y, 2.5, PAPER, color)
                continue
            level = stacks.get(t[k], 0)
            stacks[t[k]] = level + 1
            if y - 12 - 15 * level > y - size + 24 or level == 0:
                h = y - 12 - 15 * level
                s.circle(x, h, 5, color)
                s.text(x + 9, h, notation.name(name), color, "small", "w")
        for t, number in stacks.items():                         # too many for the place above the axis
            shown = max(1, sum(1 for level in range(number) if y - 12 - 15 * level > y - size + 24))
            if number > shown:
                s.text(place(t) + 27, y - 12 - 15 * (shown - 1), f"+{number - shown}", MUTED, "small", "w")
    if step is None and late:
        legend(s, 16, s.height - 14, [(FOUND, None, "found in Steps 1–3" if run.method == "space" else "found before Step 4"), (NEW, None, "found in Step 4 (hidden vertices)")])


# ---------------------------------------------------------------------- the scheme of the procedure
SCHEME = (("D", "Data", "pulses at the times (j+1)h"), ("R1", "Step 1", "space ℋ, operator A, first vertices"), ("P", "Step 2", "pass along single open edges"),
          ("C", "Step 3", "close by edges between found vertices"), ("L", "Step 4", "build the hidden part in layers"), ("E", "Result", "all graphs with the given response"))
PEELING_SCHEME = (SCHEME[0], ("S", "Leaves", "boundary edges from the first returns"), ("Q", "Sheaves", "peel, recalculate the data"),
                  ("K", "Core", "the peeling ends"), ("C", "Step 3", "edges between found vertices")) + SCHEME[4:]


def paint_scheme(s, method, kinds, now):
    """The scheme of Figure 2. ``kinds``: the kinds of the steps of the graph shown, ``now``: the number of the present one. Returns [(x0, x1, key)]."""
    scheme = PEELING_SCHEME if method == "peeling" else SCHEME
    kinds = ["C" if k == "C?" else k for k in kinds]
    present, before = kinds[now] if kinds else None, set(kinds[:now + 1])
    if kinds:
        before |= {"D"} | ({"E"} if now == len(kinds) - 1 else set())
    gap, top, bottom = 18, 13, s.height - 5
    size = (s.width - 20 - gap * (len(scheme) - 1)) / len(scheme)
    places = []
    for k, (key, title, text) in enumerate(scheme):
        x = 10 + k * (size + gap)
        fill, ink, line, width = ("#fef3e2", "#92400e", NEW, 2) if key == present else ("#e7f6f3", FOUND, "#99d5cf", 1) if key in before else (
            "#f9fafb", LINE if kinds else MUTED, FAINT, 1)
        s.box(x, top, x + size, bottom, fill, line, width, 6)
        lines = wrapped(s, text, size - 8, "tiny")
        rows = lines.count("\n") + 1
        head = (top + bottom) / 2 - (15 + 11.5 * rows) / 2        # the title and the text together stand in the middle
        s.text(x + size / 2, head + 7, title, ink, "bold")
        s.text(x + size / 2, head + 16 + 11.5 * rows / 2, lines, ink, "tiny")
        if k:
            s.line([(x - gap + 1, (top + bottom) / 2), (x - 2, (top + bottom) / 2)], LINE, 1, arrow=True)
        if key == "L":                                           # next layer
            ink = NEW if key == present else LINE
            curve = [(x + size * (0.72 - 0.44 * t), top - 11 * 4 * t * (1 - t)) for t in (e / 12 for e in range(13))]
            s.line(curve, ink, 1, (3, 2), arrow=True)
        places.append((x, x + size, key))
    return places


def paint_logo(s, size):
    """The main example as a small sign: found vertices, the hidden one in another color."""
    k = size / 64
    at = lambda x, y: (k * x, k * y)
    s.box(0, 0, size, size, "#0f766e", radius=round(13 * k))
    corners = [at(32, 17), at(15, 45), at(49, 45)]
    for a, b in ((0, 1), (1, 2), (0, 2)):
        s.line([corners[a], corners[b]], PAPER, 3 * k, round_ends=True)
    for p in corners:
        s.line([at(32, 37), p], "#fdba74", 2.4 * k, round_ends=True)
    for p, q in zip(corners, (at(32, 7), at(6, 54), at(58, 54))):
        s.line([p, q], PAPER, 3 * k, round_ends=True)
        s.circle(*p, 4.6 * k, PAPER)
    s.circle(*at(32, 37), 5.4 * k, "#f59e0b", PAPER, 1.6 * k)
