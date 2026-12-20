"""Load and check layout files."""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path as FilePath
from typing import Any

import voluptuous as vol
import yaml

from .errors import LayoutError
from .path import Box, Path, circle, parse_path, rect

SCHEMA_VERSION = 1
ROLES = ("main", "room", "custom")
EDGES = ("left", "top", "right", "bottom")
_MM_PER_UNIT = {"in": 25.4, "mm": 1.0}
_MAX_SIZE_MM = 1000


@dataclass(frozen=True)
class Slot:
    """A place for icons on a part."""

    id: str
    box: Box
    horizontal: str
    vertical: str
    max: int
    gap: float
    hang: bool


@dataclass(frozen=True)
class EdgeTrim:
    """A trim that moves edges in to the icons."""

    edges: tuple[str, ...]
    margin: float


@dataclass(frozen=True)
class GuideTrim:
    """A trim that switches to smaller guides when there are few enough icons."""

    guides: tuple[Path, ...]
    max: int


@dataclass(frozen=True)
class Whole:
    """A single piece that holds every part."""

    width: float
    height: float
    guides: tuple[Path, ...]


@dataclass(frozen=True)
class LayoutPart:
    """A section of a decal that can be cut as its own piece, at its full size.

    X and y are its top-left corner on the whole piece.
    """

    id: str
    x: float
    y: float
    width: float
    height: float
    guides: tuple[Path, ...]
    slots: tuple[Slot, ...]
    trim: EdgeTrim | GuideTrim | None


@dataclass(frozen=True)
class Role:
    """The slot a role fills and the icon the layout suggests for it."""

    slot: str
    suggest: str | None = None


@dataclass(frozen=True)
class Layout:
    """A kind of decal. Lengths are millimeters, whatever units the file uses."""

    id: str
    name: str
    units: str
    whole: Whole | None
    parts: tuple[LayoutPart, ...]
    roles: dict[str, Role]


def _number(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise vol.Invalid("expected a number")
    if not math.isfinite(value):
        raise vol.Invalid("expected a finite number")
    return float(value)


def _path_data(value: Any) -> Path:
    if not isinstance(value, str):
        raise vol.Invalid("expected SVG path data")
    try:
        return parse_path(value)
    except ValueError as err:
        raise vol.Invalid(f"invalid path: {err}") from err


def _align(value: Any) -> tuple[str, str]:
    if (
        not isinstance(value, list)
        or len(value) != 2
        or value[0] not in ("left", "center", "right")
        or value[1] not in ("top", "middle", "bottom")
    ):
        raise vol.Invalid("expected left, center or right, then top, middle or bottom")
    return value[0], value[1]


def _numbers(*names: str, positive: int) -> vol.All:
    """Accept a list of numbers, the last few of them above zero."""

    def check(value: list[float]) -> list[float]:
        if len(value) != len(names):
            raise vol.Invalid(f"expected [{', '.join(names)}]")
        for name, item in list(zip(names, value, strict=True))[len(names) - positive :]:
            if item <= 0:
                raise vol.Invalid(f"expected a {name} above zero")
        return value

    return vol.All([_number], check)


_ID = vol.All(
    str, vol.Match(r"^[a-z0-9]+(-[a-z0-9]+)*\Z", msg="expected lowercase kebab case")
)
_NOT_NEGATIVE = vol.All(_number, vol.Range(min=0))
_COUNT = vol.All(vol.Any(int, msg="expected a whole number"), vol.Range(min=1))
_GUIDE = vol.All(
    {
        vol.Exclusive("rect", "shape"): _numbers(
            "x", "y", "width", "height", positive=2
        ),
        vol.Exclusive("circle", "shape"): _numbers("x", "y", "radius", positive=1),
        vol.Exclusive("path", "shape"): _path_data,
    },
    vol.Length(min=1, msg="expected rect, circle or path"),
)
_GUIDES = vol.All([_GUIDE], vol.Length(min=1))
_EDGE_TRIM = vol.Schema(
    {
        vol.Required("edges"): vol.All([vol.In(EDGES)], vol.Length(min=1)),
        vol.Required("margin"): _NOT_NEGATIVE,
    }
)
_GUIDE_TRIM = vol.Schema({vol.Required("guides"): _GUIDES, vol.Required("max"): _COUNT})


def _trim(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise vol.Invalid("expected edges and margin, or guides and max")
    return _EDGE_TRIM(value) if "edges" in value else _GUIDE_TRIM(value)


_SLOT = {
    vol.Required("id"): _ID,
    vol.Required("box"): _numbers("x", "y", "width", "height", positive=2),
    vol.Required("align"): _align,
    vol.Optional("max", default=1): _COUNT,
    vol.Optional("gap", default=0): _NOT_NEGATIVE,
    vol.Optional("hang", default=False): bool,
}
_WHOLE = {
    vol.Required("size"): _numbers("width", "height", positive=2),
    vol.Required("guides"): _GUIDES,
}
_PART = {
    vol.Required("id"): _ID,
    vol.Optional("at"): _numbers("x", "y", positive=0),
    vol.Required("size"): _numbers("width", "height", positive=2),
    vol.Optional("guides", default=list): _GUIDES,
    vol.Optional("trim"): _trim,
    vol.Required("slots"): vol.All([_SLOT], vol.Length(min=1)),
}
_ROLE = vol.Schema(
    {
        vol.Required("slot"): str,
        vol.Optional("suggest"): vol.All(
            str,
            vol.Match(r"^mdi:[a-z0-9]+(-[a-z0-9]+)*\Z", msg="expected an mdi: icon"),
        ),
    }
)


def _role(value: Any) -> Role:
    return Role(value) if isinstance(value, str) else Role(**_ROLE(value))


_LAYOUT = vol.Schema(
    {
        vol.Required("id"): _ID,
        vol.Required("name"): vol.All(str, vol.Length(min=1)),
        vol.Required("schema"): vol.Any(
            SCHEMA_VERSION, msg=f"expected {SCHEMA_VERSION}"
        ),
        vol.Required("units"): vol.In(list(_MM_PER_UNIT)),
        vol.Optional("whole"): _WHOLE,
        vol.Required("parts"): vol.All([_PART], vol.Length(min=1)),
        vol.Optional("roles", default=dict): {vol.In(ROLES): _role},
    }
)


def load_layout(file: FilePath) -> Layout:
    """Read a layout file. Raise LayoutError naming the file and field if it's bad."""
    try:
        data = yaml.safe_load(file.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as err:
        raise LayoutError(f"{file.name}: {err}") from err
    return parse_layout(data, file.name)


def parse_layout(data: Any, source: str = "layout") -> Layout:
    """Check a layout and convert its lengths to millimeters."""
    if not isinstance(data, dict):
        raise LayoutError(f"{source}: expected a layout")
    try:
        data = _LAYOUT(data)
    except vol.MultipleInvalid as err:
        problems = "; ".join(
            f"{_field(error.path)}: {error.error_message}" for error in err.errors
        )
        raise LayoutError(f"{source}: {problems}") from err

    def fail(field: list[Any], message: str) -> LayoutError:
        return LayoutError(f"{source}: {_field(field)}: {message}")

    unit = _MM_PER_UNIT[data["units"]]

    def piece(item: dict[str, Any], where: list[Any]) -> tuple[Box, tuple[Path, ...]]:
        width, height = (length * unit for length in item["size"])
        if max(width, height) > _MAX_SIZE_MM:
            raise fail([*where, "size"], f"larger than {_MAX_SIZE_MM} mm")
        outline = Box(0, 0, width, height)
        guides = _guides(item["guides"], unit)
        for number, guide in enumerate(guides):
            if not outline.contains(guide.box(), tolerance=0.02):
                raise fail([*where, "guides", number], "outside the piece")
        return outline, guides

    whole: Whole | None = None
    if "whole" in data:
        whole_outline, guides = piece(data["whole"], ["whole"])
        whole = Whole(whole_outline.width, whole_outline.height, guides)

    parts: list[LayoutPart] = []
    for index, item in enumerate(data["parts"]):
        where = ["parts", index]
        outline, guides = piece(item, where)
        if whole and "at" not in item:
            raise fail([*where, "at"], "required when the layout has whole")
        if "at" in item and not whole:
            raise fail([*where, "at"], "works with whole")
        left, top = (length * unit for length in item.get("at", (0, 0)))
        area = Box(left, top, left + outline.width, top + outline.height)
        if whole and not whole_outline.contains(area):
            raise fail([*where, "at"], "puts the part outside the whole piece")

        trim: EdgeTrim | GuideTrim | None = None
        if "trim" in item:
            rule = item["trim"]
            if "edges" in rule:
                if len(item["guides"]) != 1 or "rect" not in item["guides"][0]:
                    raise fail([*where, "trim", "edges"], "works with one rect guide")
                trim = EdgeTrim(tuple(rule["edges"]), rule["margin"] * unit)
            else:
                trim = GuideTrim(_guides(rule["guides"], unit), rule["max"])
                for number, guide in enumerate(trim.guides):
                    if not outline.contains(guide.box(), tolerance=0.02):
                        raise fail(
                            [*where, "trim", "guides", number], "outside the piece"
                        )

        slots = []
        for number, slot in enumerate(item["slots"]):
            x, y, w, h = (length * unit for length in slot["box"])
            box = Box(x, y, x + w, y + h)
            if not outline.contains(box):
                raise fail([*where, "slots", number, "box"], "outside the piece")
            slots.append(
                Slot(
                    slot["id"],
                    box,
                    *slot["align"],
                    slot["max"],
                    slot["gap"] * unit,
                    slot["hang"],
                )
            )
        if _repeated(slot.id for slot in slots):
            raise fail([*where, "slots"], "two slots have the same id")
        parts.append(
            LayoutPart(
                item["id"],
                left,
                top,
                outline.width,
                outline.height,
                guides,
                tuple(slots),
                trim,
            )
        )
    if _repeated(part.id for part in parts):
        raise fail(["parts"], "two parts have the same id")

    names = {f"{part.id}.{slot.id}" for part in parts for slot in part.slots}
    for name, role in data["roles"].items():
        if role.slot not in names:
            raise fail(["roles", name], f"no slot named {role.slot}")
    return Layout(
        data["id"], data["name"], data["units"], whole, tuple(parts), data["roles"]
    )


def _guides(items: list[dict[str, Any]], unit: float) -> tuple[Path, ...]:
    """Return guides as paths in millimeters."""
    paths = []
    for item in items:
        if "rect" in item:
            path = rect(*item["rect"])
        elif "circle" in item:
            path = circle(*item["circle"])
        else:
            path = item["path"]
        paths.append(path.transform(unit))
    return tuple(paths)


def _repeated(ids: Any) -> bool:
    """Return whether any id appears twice."""
    items = list(ids)
    return len(set(items)) != len(items)


def _field(path: list[Any]) -> str:
    """Write a field's location, such as parts[0].size."""
    text = ""
    for key in path:
        text += f"[{key}]" if isinstance(key, int) else f".{key}"
    return text.lstrip(".") or "layout"
