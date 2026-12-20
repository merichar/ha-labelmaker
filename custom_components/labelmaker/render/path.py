"""Parse, transform, write and flatten SVG paths."""

from __future__ import annotations

import math
import re
from typing import NamedTuple

Point = tuple[float, float]

_COMMAND = re.compile(r"\s*([MmLlHhVvCcSsQqTtAaZz])")
_NUMBER = re.compile(r"\s*,?\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)")
_FLAG = re.compile(r"\s*,?\s*([01])")
_ARGUMENTS = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7}


class Box(NamedTuple):
    """A rectangle given by its edges."""

    left: float
    top: float
    right: float
    bottom: float

    @property
    def width(self) -> float:
        """Return the distance from left to right."""
        return self.right - self.left

    @property
    def height(self) -> float:
        """Return the distance from top to bottom."""
        return self.bottom - self.top

    def overlaps(self, other: Box) -> bool:
        """Return whether the two rectangles share any area."""
        return (
            self.left < other.right
            and other.left < self.right
            and self.top < other.bottom
            and other.top < self.bottom
        )

    def contains(self, other: Box, tolerance: float = 1e-6) -> bool:
        """Return whether the other rectangle is inside this one."""
        return (
            other.left >= self.left - tolerance
            and other.top >= self.top - tolerance
            and other.right <= self.right + tolerance
            and other.bottom <= self.bottom + tolerance
        )


def union(boxes: list[Box]) -> Box:
    """Return the smallest rectangle around all the given ones."""
    return Box(
        min(box.left for box in boxes),
        min(box.top for box in boxes),
        max(box.right for box in boxes),
        max(box.bottom for box in boxes),
    )


class Segment(NamedTuple):
    """One absolute path command: M, L, C, A or Z.

    Points are the command's points in order, ending with its endpoint. Arc holds
    an A command's radii, rotation in degrees, large flag and sweep flag.
    """

    command: str
    points: tuple[Point, ...] = ()
    arc: tuple[float, float, float, int, int] | None = None


class Path(tuple[Segment, ...]):
    """A path made of absolute segments."""

    __slots__ = ()

    def transform(self, scale: float = 1, dx: float = 0, dy: float = 0) -> Path:
        """Return the path scaled about the origin, then moved."""
        return Path(
            Segment(
                command,
                tuple((x * scale + dx, y * scale + dy) for x, y in points),
                arc and (arc[0] * scale, arc[1] * scale, *arc[2:]),
            )
            for command, points, arc in self
        )

    def closed(self) -> Path:
        """Return the path with every subpath closed."""
        out: list[Segment] = []
        for segment in self:
            if segment.command == "M" and out and out[-1].command != "Z":
                out.append(Segment("Z"))
            out.append(segment)
        if out and out[-1].command != "Z":
            out.append(Segment("Z"))
        return Path(out)

    def data(self) -> str:
        """Return the path as SVG path data."""
        out = []
        for command, points, arc in self:
            numbers = [number(n) for n in arc or ()]
            numbers += [f"{number(x)},{number(y)}" for x, y in points]
            out.append(command + " ".join(numbers))
        return "".join(out)

    def flatten(self, tolerance: float = 0.01) -> list[list[Point]]:
        """Return each subpath as points no farther than tolerance from the curve."""
        contours: list[list[Point]] = []
        for command, points, arc in self:
            if command == "M":
                contours.append([points[0]])
                continue
            contour = contours[-1]
            if command == "Z":
                if contour[-1] != contour[0]:
                    contour.append(contour[0])
            elif command == "L":
                contour.append(points[0])
            elif command == "C":
                contour += _flatten_cubic(contour[-1], *points, tolerance)
            else:
                contour += _flatten_arc(contour[-1], *arc, points[0], tolerance)
        return contours

    def box(self, tolerance: float = 0.01) -> Box:
        """Return the rectangle around the path."""
        points = [point for contour in self.flatten(tolerance) for point in contour]
        xs, ys = zip(*points, strict=True)
        return Box(min(xs), min(ys), max(xs), max(ys))


def number(value: float) -> str:
    """Write a number with up to four decimal places."""
    text = f"{value:.4f}".rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def rect(x: float, y: float, width: float, height: float) -> Path:
    """Return a rectangle."""
    corners = ((x + width, y), (x + width, y + height), (x, y + height))
    return Path(
        (Segment("M", ((x, y),)), *(Segment("L", (c,)) for c in corners), Segment("Z"))
    )


def circle(x: float, y: float, radius: float) -> Path:
    """Return a circle given its center, as two half-circle arcs."""
    arc = (radius, radius, 0.0, 0, 1)
    return Path(
        (
            Segment("M", ((x - radius, y),)),
            Segment("A", ((x + radius, y),), arc),
            Segment("A", ((x - radius, y),), arc),
            Segment("Z"),
        )
    )


def parse_path(data: str) -> Path:
    """Parse SVG path data. Raise ValueError if it's malformed."""
    out: list[Segment] = []
    x = y = start_x = start_y = 0.0
    control: Point | None = None
    previous = ""
    position = 0
    while data[position:].strip():
        match = _COMMAND.match(data, position)
        if not match:
            raise ValueError(f"unexpected text at character {position + 1}")
        position = match.end()
        letter = match[1]
        command = letter.upper()
        if not out and command != "M":
            raise ValueError("a path starts with M")
        if command == "Z":
            if out[-1].command != "Z":
                out.append(Segment("Z"))
            x, y = start_x, start_y
            previous = "Z"
            continue

        first = True
        while first or _NUMBER.match(data, position):
            values = []
            for index in range(_ARGUMENTS[command]):
                pattern = _FLAG if command == "A" and index in (3, 4) else _NUMBER
                match = pattern.match(data, position)
                if not match:
                    raise ValueError(f"{letter} has too few numbers")
                values.append(float(match[1]))
                position = match.end()
            if not all(map(math.isfinite, values)):
                raise ValueError("numbers must be finite")

            ox, oy = (x, y) if letter.islower() else (0.0, 0.0)
            if command == "H":
                points = [(values[0] + ox, y)]
            elif command == "V":
                points = [(x, values[0] + oy)]
            elif command == "A":
                points = [(values[5] + ox, values[6] + oy)]
            else:
                points = [
                    (values[i] + ox, values[i + 1] + oy)
                    for i in range(0, len(values), 2)
                ]

            if command == "M" and first:
                start_x, start_y = points[0]
                out.append(Segment("M", (points[0],)))
            else:
                if out[-1].command == "Z":
                    out.append(Segment("M", ((x, y),)))
                if command in "MLHV":
                    out.append(Segment("L", (points[0],)))
                elif command == "A":
                    rx, ry, rotation, large, sweep = values[:5]
                    if not rx or not ry:
                        out.append(Segment("L", (points[0],)))
                    else:
                        arc = (abs(rx), abs(ry), rotation, int(large), int(sweep))
                        out.append(Segment("A", (points[0],), arc))
                else:
                    if command in "ST":
                        family = "CS" if command == "S" else "QT"
                        mirror = (x, y)
                        if control and previous and previous in family:
                            mirror = (2 * x - control[0], 2 * y - control[1])
                        points.insert(0, mirror)
                    control = points[-2]
                    if command in "QT":
                        middle, end = points
                        points = [
                            _between((x, y), middle, 2 / 3),
                            _between(end, middle, 2 / 3),
                            end,
                        ]
                    out.append(Segment("C", tuple(points)))
            x, y = points[-1]
            previous = command
            first = False
    if not out:
        raise ValueError("the path is empty")
    return Path(out)


def _between(a: Point, b: Point, t: float) -> Point:
    """Return the point a fraction of the way from a to b."""
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def _flatten_cubic(
    p0: Point, p1: Point, p2: Point, p3: Point, tolerance: float
) -> list[Point]:
    """Return points along a cubic curve, without its first."""
    bend = max(
        math.hypot(a[0] - 2 * b[0] + c[0], a[1] - 2 * b[1] + c[1])
        for a, b, c in ((p0, p1, p2), (p1, p2, p3))
    )
    count = max(1, math.ceil(math.sqrt(0.75 * bend / tolerance)))
    out = []
    for i in range(1, count):
        t = i / count
        weights = ((1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t**3)
        curve = list(zip(weights, (p0, p1, p2, p3), strict=True))
        out.append((sum(w * p[0] for w, p in curve), sum(w * p[1] for w, p in curve)))
    return [*out, p3]


def _flatten_arc(
    start: Point,
    rx: float,
    ry: float,
    rotation: float,
    large: int,
    sweep: int,
    end: Point,
    tolerance: float,
) -> list[Point]:
    """Return points along an elliptical arc, without its first."""
    if start == end:
        return []
    cos, sin = math.cos(math.radians(rotation)), math.sin(math.radians(rotation))
    dx, dy = (start[0] - end[0]) / 2, (start[1] - end[1]) / 2
    # Work on a unit circle, where the arc's ends are (ux, uy) and (-ux, -uy).
    ux, uy = (cos * dx + sin * dy) / rx, (cos * dy - sin * dx) / ry
    size = ux * ux + uy * uy
    if size > 1:
        rx, ry = rx * math.sqrt(size), ry * math.sqrt(size)
        ux, uy = ux / math.sqrt(size), uy / math.sqrt(size)
        size = 1.0
    offset = math.sqrt((1 - size) / size) * (-1 if large == sweep else 1)
    cx, cy = offset * uy, -offset * ux
    first = math.atan2(uy - cy, ux - cx)
    turn = (math.atan2(-uy - cy, -ux - cx) - first) % math.tau
    if not sweep:
        turn -= math.tau
    step = 2 * math.acos(max(0.0, 1 - tolerance / max(rx, ry)))
    count = max(1, math.ceil(abs(turn) / step))
    middle = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
    out = []
    for i in range(1, count):
        angle = first + turn * i / count
        x, y = rx * (math.cos(angle) + cx), ry * (math.sin(angle) + cy)
        out.append((cos * x - sin * y + middle[0], sin * x + cos * y + middle[1]))
    return [*out, end]
