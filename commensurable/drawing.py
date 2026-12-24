"""Positions and curves for drawing metric graphs with loops and parallel edges."""
import heapq
import math
import random


def layout(edges, fixed=None, previous=None):
    """Planar positions of the vertices. ``fixed``: vertices which stay where they are; ``previous``: a good start."""
    names = list(dict.fromkeys(v for a, b, _ in edges for v in (a, b)))
    fixed = {v: p for v, p in (fixed or {}).items() if v in names}
    n = len(names)
    if n == 1:
        return {names[0]: (0.0, 0.0)}
    index = {v: i for i, v in enumerate(names)}
    mean = sum(e[2] for e in edges) / len(edges)
    near = [{} for _ in range(n)]
    for a, b, length in edges:
        i, j = index[a], index[b]
        if i != j:                                     # soft lengths: long edges do not dominate the picture
            d = 0.6 + 0.4 * (length / mean) ** 0.7
            near[i][j] = near[j][i] = min(near[i].get(j, d), d)
    distance = [_distances(near, i) for i in range(n)]
    apart = 1.2 + 0.6 * max(d for row in distance for d in row if d < math.inf)       # separate parts of an unfinished graph
    distance = [[min(d, apart) if d == math.inf else d for d in row] for row in distance]
    straight = list({frozenset((index[a], index[b])) for a, b, _ in edges if a != b})
    straight = [tuple(s) for s in straight]

    def majorize(pos, rounds):
        for _ in range(rounds):
            for i, v in enumerate(names):
                if v in fixed:
                    continue
                wx = wy = total = 0.0
                for j in range(n):
                    if i == j:
                        continue
                    d = distance[i][j]
                    w = 1.0 / (d * d)
                    dx, dy = pos[i][0] - pos[j][0], pos[i][1] - pos[j][1]
                    norm = math.hypot(dx, dy) or 1e-9
                    wx += w * (pos[j][0] + d * dx / norm)
                    wy += w * (pos[j][1] + d * dy / norm)
                    total += w
                pos[i] = [wx / total, wy / total]
        return pos

    def cost(pos):
        crossings = 0
        for k, (a, b) in enumerate(straight):
            for c, d in straight[:k]:
                if len({a, b, c, d}) == 4 and _cross(pos[a], pos[b], pos[c], pos[d]):
                    crossings += 1
        near = 0.0
        for a, b in straight:                          # vertices lying on other edges
            for v in range(n):
                if v not in (a, b):
                    near += max(0.0, 0.25 - _distance(pos[v], pos[a], pos[b])) * 6
        stress = sum((math.dist(pos[i], pos[j]) - distance[i][j]) ** 2 / distance[i][j] ** 2
                     for i in range(n) for j in range(i))
        return crossings + near + 0.5 * stress / n

    source, best = random.Random(1), None
    size = max(max(row) for row in distance) or 1.0
    starts = 14 if n <= 14 else 6 if n <= 30 else 2 if n <= 60 else 1         # large graphs: a quick picture
    rounds = max(5, min(120, 900_000 // (n * n)))
    for attempt in range(starts):
        pos = []
        for i, v in enumerate(names):
            if v in fixed:
                pos.append(list(fixed[v]))
            elif attempt == 0 and previous and v in previous:
                pos.append(list(previous[v]))
            elif attempt == 0:
                angle = 2 * math.pi * i / n
                pos.append([size * math.cos(angle) / 2, size * math.sin(angle) / 2])
            else:
                pos.append([source.uniform(-size, size) / 2, source.uniform(-size, size) / 2])
        pos = majorize(pos, rounds)
        value = cost(pos) if starts > 1 else 0.0
        if best is None or value < best[0] - 1e-9:
            best = (value, pos)
    return {v: tuple(best[1][i]) for i, v in enumerate(names)}


def _distances(near, start):
    """Lengths of the shortest paths from a vertex (Dijkstra)."""
    out, heap = [math.inf] * len(near), [(0.0, start)]
    out[start] = 0.0
    while heap:
        d, i = heapq.heappop(heap)
        if d > out[i]:
            continue
        for j, e in near[i].items():
            if d + e < out[j]:
                out[j] = d + e
                heapq.heappush(heap, (d + e, j))
    return out


def _cross(a, b, c, d):
    side = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0


def _distance(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    norm = dx * dx + dy * dy
    t = 0 if norm == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / norm))
    return math.dist(p, (a[0] + t * dx, a[1] + t * dy))


def layers_layout(g, roots):
    """Order of the vertices of a partial graph (layers.Partial) in columns: ``("v", v)`` for the found vertices, then the layers.

    Returns the columns and, for every edge (x, y), x < y, inside a layer, a number which tells how far it has to be bent.
    """
    columns = [[("v", v) for v in range(roots)]]
    for j in range(1, max(g.layer) + 1):
        columns.append([y for y in range(len(g.nu)) if g.layer[y] == j])
    near = {v: [] for column in columns for v in column}
    for y in range(len(g.nu)):
        for v, m in enumerate(g.roots[y]):
            if m:
                near[y].append(("v", v))
                near["v", v].append(y)
        near[y] += [z for z in g.near[y] if z != y]
    height = {v: (k + 0.5) / len(column) for column in columns for k, v in enumerate(column)}
    for sweep in range(8):                                     # every vertex goes to the mean height of its neighbors
        for column in columns[1:] if sweep % 2 == 0 else reversed(columns[1:]):
            wish = {v: sum(height[z] for z in near[v]) / len(near[v]) if near[v] else height[v] for v in column}
            column.sort(key=lambda v: wish[v])
            height.update({v: (k + 0.5) / len(column) for k, v in enumerate(column)})
    place = {v: k for column in columns for k, v in enumerate(column)}
    bends = {(z, y): abs(place[z] - place[y]) for y in range(len(g.nu)) for z in g.near[y] if z < y and g.layer[z] == g.layer[y]}
    return columns, bends


SAMPLES = 48


def curves(edges, positions):
    """For every edge a polyline (list of points) from its first to its second end, in the units of ``positions``."""
    spread = [math.dist(positions[a], positions[b]) for a, b, _ in edges if a != b]
    unit = sorted(spread)[len(spread) // 2] if spread else 1.0
    groups = {}
    for i, (a, b, _) in enumerate(edges):
        groups.setdefault(frozenset((a, b)), []).append(i)
    out = [None] * len(edges)
    for key, members in groups.items():
        if len(key) == 2:
            a0, b0 = edges[members[0]][:2]
            members = sorted(members, key=lambda i: edges[i][2])
            for k, i in enumerate(members):
                a, b, _ = edges[i]
                p, q = positions[a], positions[b]
                offset = (k - (len(members) - 1) / 2) * min(0.42, 1.05 / (len(members) - 1 or 1)) * min(unit, math.dist(p, q) or unit)
                if (a, b) != (a0, b0):
                    offset = -offset
                nx, ny = -(q[1] - p[1]), q[0] - p[0]
                norm = math.hypot(nx, ny) or 1e-9
                middle = ((p[0] + q[0]) / 2 + 2 * offset * nx / norm, (p[1] + q[1]) / 2 + 2 * offset * ny / norm)
                line = []
                for s in range(SAMPLES + 1):
                    t = s / SAMPLES
                    line.append(((1 - t) ** 2 * p[0] + 2 * t * (1 - t) * middle[0] + t * t * q[0],
                                 (1 - t) ** 2 * p[1] + 2 * t * (1 - t) * middle[1] + t * t * q[1]))
                out[i] = line
            continue
        v = next(iter(key))
        p = positions[v]
        used = set()                                           # directions of the other edges at v
        for ends, group in groups.items():
            if len(ends) == 2 and v in ends:
                w = next(x for x in ends if x != v)
                angle = math.atan2(positions[w][1] - p[1], positions[w][0] - p[0])
                spreading = 0.0 if len(group) == 1 else 0.35 * (len(group) - 1)
                used |= {angle - spreading, angle + spreading}
        used = sorted(a % (2 * math.pi) for a in used)
        gaps = [(0.0, 2 * math.pi)]
        if used:
            inside = []                                        # a gap between two parallel edges is not free
            for k, x in enumerate(used):
                following = used[(k + 1) % len(used)]
                inside.append((x, (following - x) % (2 * math.pi) or 2 * math.pi))
            gaps = [g for g in inside if not any(
                len(ends) == 2 and v in ends and len(group) > 1 and abs(((math.atan2(
                    positions[next(x for x in ends if x != v)][1] - p[1],
                    positions[next(x for x in ends if x != v)][0] - p[0]) - g[0] - g[1] / 2) + math.pi) % (2 * math.pi)
                    - math.pi) < 0.01 for ends, group in groups.items())] or inside
        start, width = max(gaps, key=lambda g: g[1])
        members = sorted(members, key=lambda i: edges[i][2])
        for k, i in enumerate(members):
            sector = width / len(members)                       # loops are petals in disjoint sectors
            angle = start + sector * (k + 0.5)
            half = min(0.62, 0.42 * sector)
            size = unit * min(1.15, 0.62 + 0.09 * edges[i][2]) * (1 + 0.5 * (0.62 - half))
            first = (p[0] + size * math.cos(angle - half), p[1] + size * math.sin(angle - half))
            second = (p[0] + size * math.cos(angle + half), p[1] + size * math.sin(angle + half))
            line = []
            for s in range(SAMPLES + 1):
                t = s / SAMPLES
                u, v3 = 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t)
                w = (1 - t) ** 3 + t ** 3
                line.append((w * p[0] + u * first[0] + v3 * second[0], w * p[1] + u * first[1] + v3 * second[1]))
            out[i] = line
    return out


def part(line, start, end):
    """The part of a polyline between the fractions start and end of its length."""
    lengths = [0.0]
    for p, q in zip(line, line[1:]):
        lengths.append(lengths[-1] + math.dist(p, q))
    total = lengths[-1] or 1e-9

    def at(fraction):
        s = max(0.0, min(1.0, fraction)) * total
        for k in range(1, len(line)):
            if s <= lengths[k] or k == len(line) - 1:
                step = lengths[k] - lengths[k - 1] or 1e-9
                t = min(1.0, (s - lengths[k - 1]) / step)
                p, q = line[k - 1], line[k]
                return p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])

    inner = [p for p, s in zip(line, lengths) if start * total < s < end * total]
    return [at(start)] + inner + [at(end)]


def label_point(line, away=0.0, fraction=0.5):
    """Point near the middle of a curve, shifted to its left side."""
    a, b = part(line, fraction - 0.02, fraction + 0.02)[0], part(line, fraction - 0.02, fraction + 0.02)[-1]
    nx, ny = -(b[1] - a[1]), b[0] - a[0]
    norm = math.hypot(nx, ny) or 1e-9
    m = part(line, fraction, fraction)[0]
    return m[0] + away * nx / norm, m[1] + away * ny / norm
