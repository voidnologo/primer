"""Simple solids for the `model` figure: their faces, their size, and where a 3D printer would need supports.

Everything is built from convex pieces, so the page can slice a model at any height and draw it in the right
order from any side. Up is z, and lengths are in whatever unit the lesson uses.
"""
from __future__ import annotations

import math
from typing import Any

Point = tuple[float, float, float]
Face = list[Point]                       # corners, counterclockwise seen from outside
Piece = list[tuple[Face, bool]]          # a convex solid: faces, and whether each is hidden inside its part

ROUND = 24                               # sides on anything round
SIZES = {"box": ("width", "depth", "height"), "cylinder": ("across", "height"), "cone": ("across the bottom", "across the top", "height"),
         "sphere": ("across",), "tube": ("across", "across the hole", "height"), "ramp": ("width", "depth", "height")}


def _ring(across: float, z: float, sides: int = ROUND) -> Face:
    return [(across / 2 * math.cos(2 * math.pi * k / sides), across / 2 * math.sin(2 * math.pi * k / sides), z) for k in range(sides)]


def _between(low: Face, high: Face) -> list[Face]:
    n = len(low)
    return [[low[k], low[(k + 1) % n], high[(k + 1) % n], high[k]] for k in range(n)]


def _solid(low: Face, high: Face) -> Piece:
    """The solid between two outlines with the same number of corners. Either may shrink to a point."""
    faces = [list(reversed(low)), high, *_between(low, high)]
    return [(f, False) for f in map(_tidy, faces) if len(f) > 2]


def _tidy(face: Face) -> Face:
    """Drop corners that fall on the one before."""
    return [p for k, p in enumerate(face) if math.dist(p, face[k - 1]) > 1e-9]


def _shape(shape: str, size: list[float]) -> list[Piece]:
    """The pieces of a shape standing on z = 0, centered on x and y."""
    if shape in ("box", "ramp"):
        w, d, h = size
        low = [(-w / 2, -d / 2, 0), (w / 2, -d / 2, 0), (w / 2, d / 2, 0), (-w / 2, d / 2, 0)]
        rise = (h, h, h, h) if shape == "box" else (0, 0, h, h)          # a ramp climbs toward the back
        return [_solid(low, [(x, y, z) for (x, y, _), z in zip(low, rise)])]
    if shape == "cylinder":
        return [_solid(_ring(size[0], 0), _ring(size[0], size[1]))]
    if shape == "cone":
        return [_solid(_ring(size[0], 0), _ring(size[1], size[2]))]
    if shape == "sphere":
        r, bands = size[0] / 2, ROUND // 2
        rings = [_ring(2 * r * math.sin(math.pi * k / bands), r - r * math.cos(math.pi * k / bands)) for k in range(bands + 1)]
        return [[(f, False) for a, b in zip(rings, rings[1:]) for f in map(_tidy, _between(a, b)) if len(f) > 2]]
    outer, inner, h = size                                               # a tube, as a ring of wedges
    out, hole, pieces = _ring(outer, 0), _ring(inner, 0), []
    for k in range(ROUND):
        j = (k + 1) % ROUND
        low = [hole[k], out[k], out[j], hole[j]]
        faces = _solid(low, [(x, y, h) for x, y, _ in low])
        pieces.append([(f, n in (2, 4)) for n, (f, _) in enumerate(faces)])      # the cuts between wedges
    return pieces


def _placed(part: dict[str, Any]) -> list[Piece]:
    pieces = _shape(part["shape"], part["size"])
    lying = part.get("lying")
    turned = {"x": lambda p: (p[2], p[1], -p[0]), "y": lambda p: (p[0], p[2], -p[1])}.get(lying, lambda p: p)
    pieces = [[([turned(p) for p in f], inside) for f, inside in piece] for piece in pieces]
    every = [p for piece in pieces for f, _ in piece for p in f]
    low = [min(p[k] for p in every) for k in range(3)]
    high = [max(p[k] for p in every) for k in range(3)]
    x, y, z = part.get("at", [0, 0, 0])
    move = (x - (low[0] + high[0]) / 2, y - (low[1] + high[1]) / 2, z - low[2])
    return [[([tuple(round(a + b, 4) for a, b in zip(p, move)) for p in f], inside) for f, inside in piece] for piece in pieces]


def normal(face: Face) -> Point:
    """Which way a face looks, as a direction one long. Summed over its edges, so any corner count works."""
    x = sum((a[1] - b[1]) * (a[2] + b[2]) for a, b in zip(face, [*face[1:], face[0]]))
    y = sum((a[2] - b[2]) * (a[0] + b[0]) for a, b in zip(face, [*face[1:], face[0]]))
    z = sum((a[0] - b[0]) * (a[1] + b[1]) for a, b in zip(face, [*face[1:], face[0]]))
    long = math.sqrt(x * x + y * y + z * z) or 1
    return (x / long, y / long, z / long)


def _inside(piece: Piece, p: Point) -> bool:
    return all(sum(n * (a - b) for n, a, b in zip(normal(f), p, f[0])) < -1e-6 for f, _ in piece)


def _cut(face: Face, through: Point, out: Point) -> tuple[Face, Face]:
    """Split a face by a plane: what lies on the inner side, and what lies on the outer."""
    far = [sum(o * (a - b) for o, a, b in zip(out, p, through)) for p in face]
    inner, outer = [], []
    for k, (p, d) in enumerate(zip(face, far)):
        q, e = face[(k + 1) % len(face)], far[(k + 1) % len(face)]
        if d <= 1e-9:
            inner.append(p)
        if d >= -1e-9:
            outer.append(p)
        if (d < -1e-9 and e > 1e-9) or (d > 1e-9 and e < -1e-9):
            mid = tuple(a + (b - a) * d / (d - e) for a, b in zip(p, q))
            inner.append(mid)
            outer.append(mid)
    return tuple(f if len(f) > 2 and _area(f) > 1e-6 else [] for f in map(_tidy, (inner, outer)))


def _area(face: Face) -> float:
    a = face[0]
    total = [0.0, 0.0, 0.0]
    for b, c in zip(face[1:], face[2:]):
        u, v = [[q - p for p, q in zip(a, end)] for end in (b, c)]
        for k in range(3):
            total[k] += u[(k + 1) % 3] * v[(k + 2) % 3] - u[(k + 2) % 3] * v[(k + 1) % 3]
    return math.sqrt(sum(t * t for t in total)) / 2


def _held(face: Face, below: list[Face]) -> tuple[list[Face], list[Face]]:
    """Which of an underside rests on something, and which of it hangs in the air."""
    resting, hanging = [], [face]
    n = normal(face)
    for top in below:
        flat = sum(a * b for a, b in zip(n, normal(top))) < -0.999
        if not flat or abs(sum(a * (p - q) for a, p, q in zip(n, top[0], face[0]))) > 1e-3:
            continue
        still_hanging = []
        for part in hanging:
            for a, b in zip(top, [*top[1:], top[0]]):
                if not part:
                    break
                along = [q - p for p, q in zip(a, b)]
                m = normal(top)
                out = tuple(along[(k + 1) % 3] * m[(k + 2) % 3] - along[(k + 2) % 3] * m[(k + 1) % 3] for k in range(3))
                part, beyond = _cut(part, a, out)
                if beyond:
                    still_hanging.append(beyond)
            if part:
                resting.append(part)
        hanging = still_hanging
    return resting, hanging


def build(draw: dict[str, Any]) -> dict[str, Any]:
    """Every face with its part and piece, the overall size, and which faces hang too steeply to print."""
    parts = [_placed(p) for p in draw["parts"]]
    limit = draw.get("overhang")
    faces, hanging = [], {}
    tops = [(m, j, f) for m, pieces in enumerate(parts) for j, q in enumerate(pieces) for f, _ in q if normal(f)[2] > 0]
    for n, pieces in enumerate(parts):
        for k, piece in enumerate(pieces):
            for f, hidden in piece:
                face: dict[str, Any] = {"part": n, "piece": k, "at": [list(p) for p in f]}
                if hidden:
                    face["hidden"] = True
                elif limit is not None:
                    down = -normal(f)[2]                 # 0 for an upright wall, 1 for a flat underside
                    steep = math.degrees(math.asin(max(-1.0, min(1.0, down))))
                    on_bed = max(p[2] for p in f) < 1e-6
                    if steep > limit + 0.01 and not on_bed:
                        others = [q for m, other in enumerate(parts) for j, q in enumerate(other) if (m, j) != (n, k)]

                        def buried(part: Face) -> bool:
                            x, y, z = (sum(p[i] for p in part) / len(part) for i in range(3))
                            return any(_inside(q, (x, y, z - 1e-3)) for q in others)
                        rests, hangs = _held(f, [t for m, j, t in tops if (m, j) != (n, k)])
                        rests += [part for part in hangs if buried(part)]
                        hangs = [part for part in hangs if not buried(part)]
                        faces += [{**face, "at": [[round(v, 4) for v in p] for p in part]} for part in rests]
                        faces += [{**face, "at": [[round(v, 4) for v in p] for p in part], "hangs": True} for part in hangs]
                        if hangs:
                            hanging[n] = max(hanging.get(n, 0), round(steep))
                        continue
                faces.append(face)
    every = [p for f in faces for p in f["at"]]
    low, high = ([fn(p[k] for p in every) for k in range(3)] for fn in (min, max))
    return {"faces": faces, "low": low, "high": high, "hanging": {draw["parts"][n]["name"]: a for n, a in hanging.items()}}


def part_box(part: dict[str, Any]) -> list[tuple[float, float]]:
    every = [p for piece in _placed(part) for f, _ in piece for p in f]
    return [(min(p[k] for p in every), max(p[k] for p in every)) for k in range(3)]
