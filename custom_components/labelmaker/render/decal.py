"""Place icons in a layout's slots and set each part's guides."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from enum import StrEnum
from itertools import combinations

from .errors import DecalError
from .icons import CEILING_ICONS, IconSet
from .layout import EdgeTrim, GuideTrim, Layout, LayoutPart, Slot
from .path import Box, Path, rect, union

# Space between parts in one file.
_PART_GAP_MM = 3.0


class DecalSize(StrEnum):
    """How much material a decal takes up."""

    FULL = "full"
    TRIMMED = "trimmed"


@dataclass(frozen=True)
class PlacedIcon:
    """An icon at its final size and position."""

    name: str
    path: Path
    box: Box

    def moved(self, dx: float, dy: float) -> PlacedIcon:
        """Return the icon moved by a distance."""
        left, top, right, bottom = self.box
        box = Box(left + dx, top + dy, right + dx, bottom + dy)
        return PlacedIcon(self.name, self.path.transform(1, dx, dy), box)


@dataclass(frozen=True)
class Part:
    """One finished piece of a decal. Its box includes the guides.

    Its id is the layout part's, or "whole" for a single piece that holds them all.
    """

    id: str
    box: Box
    guides: tuple[Path, ...]
    icons: tuple[PlacedIcon, ...]

    def moved(self, dx: float, dy: float) -> Part:
        """Return the part moved by a distance."""
        left, top, right, bottom = self.box
        return Part(
            self.id,
            Box(left + dx, top + dy, right + dx, bottom + dy),
            tuple(guide.transform(1, dx, dy) for guide in self.guides),
            tuple(icon.moved(dx, dy) for icon in self.icons),
        )


@dataclass(frozen=True)
class Decal:
    """A finished decal, with its pieces stacked from top to bottom."""

    layout: str
    parts: tuple[Part, ...]

    @property
    def width(self) -> float:
        """Return the width of the widest part."""
        return max(part.box.right for part in self.parts)

    @property
    def height(self) -> float:
        """Return the height of all the parts and the space between them."""
        return self.parts[-1].box.bottom


def build_decal(
    layout: Layout,
    slots: Mapping[str, Sequence[str]],
    icons: IconSet,
    size: DecalSize = DecalSize.FULL,
    outline: bool = True,
) -> Decal:
    """Build a decal from icon names for each slot, such as {"top.right": [...]}.

    Make one piece at full size if the layout defines the whole decal. Otherwise make
    a piece for each part that has icons. Without the outline, leave out every guide
    and keep the icons where they are.
    """
    known = {f"{part.id}.{slot.id}" for part in layout.parts for slot in part.slots}
    for name in slots:
        if name not in known:
            raise DecalError(f"Layout {layout.id} has no slot named {name}")

    whole = layout.whole if size is DecalSize.FULL else None
    on_whole: list[PlacedIcon] = []
    parts: list[Part] = []
    y = 0.0
    for part in layout.parts:
        placed: list[PlacedIcon] = []
        used: list[Slot] = []
        for slot in part.slots:
            name = f"{part.id}.{slot.id}"
            if names := slots.get(name):
                placed += _fill_slot(slot, name, names, icons)
                used.append(slot)
        if not placed:
            continue
        for a, b in combinations(placed, 2):
            if a.box.overlaps(b.box):
                raise DecalError(f"{a.name} and {b.name} overlap in {part.id}")
        if whole:
            on_whole += [icon.moved(part.x, part.y) for icon in placed]
            continue
        guides, box = _guides_and_box(part, used, placed, size)
        finished = Part(part.id, box, guides, tuple(placed)).moved(
            -box.left, y - box.top
        )
        parts.append(finished)
        y = finished.box.bottom + _PART_GAP_MM
    if whole and on_whole:
        box = Box(0, 0, whole.width, whole.height)
        parts.append(Part("whole", box, whole.guides, tuple(on_whole)))
    if not parts:
        raise DecalError("The decal has no icons")
    if not outline:
        parts = [replace(part, guides=()) for part in parts]
    return Decal(layout.id, tuple(parts))


def _fill_slot(
    slot: Slot, where: str, names: Sequence[str], icons: IconSet
) -> list[PlacedIcon]:
    """Size a slot's icons and place them in a row."""
    if len(names) > slot.max:
        raise DecalError(f"{where} holds {slot.max} at most, not {len(names)}")
    shapes = [icons.get(name) for name in names]
    sizes = [slot.box.height * shape.balance for shape in shapes]
    widths = [shape.width * size for shape, size in zip(shapes, sizes, strict=True)]
    total = sum(widths) + slot.gap * (len(shapes) - 1)
    if total > slot.box.width + 1e-6:
        raise DecalError(f"{where} is too narrow for {', '.join(names)}")

    x = slot.box.left
    if slot.horizontal == "center":
        x += (slot.box.width - total) / 2
    elif slot.horizontal == "right":
        x = slot.box.right - total

    out = []
    for shape, size, width in zip(shapes, sizes, widths, strict=True):
        height = shape.height * size
        if slot.vertical == "top" or (slot.hang and shape.name in CEILING_ICONS):
            y = slot.box.top
        elif slot.vertical == "middle":
            y = slot.box.top + (slot.box.height - height) / 2
        else:
            y = slot.box.bottom - height
        path = shape.path.transform(size, x, y)
        out.append(PlacedIcon(shape.name, path, Box(x, y, x + width, y + height)))
        x += width + slot.gap
    return out


def _guides_and_box(
    part: LayoutPart,
    used: list[Slot],
    placed: list[PlacedIcon],
    size: DecalSize,
) -> tuple[tuple[Path, ...], Box]:
    """Return a part's guides and the area it takes up."""
    content = union([icon.box for icon in placed])
    full = part.guides, Box(0, 0, part.width, part.height)
    trim = part.trim
    if size is DecalSize.FULL or trim is None:
        return full

    if isinstance(trim, GuideTrim):
        if len(placed) > trim.max:
            return full
        box = union([guide.box() for guide in trim.guides])
        if not box.contains(content):
            raise DecalError(f"The trimmed guides for {part.id} don't fit its icons")
        return trim.guides, box
    return _trim_edges(part.guides[0].box(), content, used, trim)


def _trim_edges(
    outline: Box, content: Box, used: list[Slot], trim: EdgeTrim
) -> tuple[tuple[Path, ...], Box]:
    """Move edges in to the icons, except where icons are aligned to them."""
    anchored = {slot.horizontal for slot in used} | {slot.vertical for slot in used}
    edges = outline._asdict()
    for edge in trim.edges:
        if edge in anchored:
            continue
        if edge in ("left", "top"):
            edges[edge] = max(edges[edge], getattr(content, edge) - trim.margin)
        else:
            edges[edge] = min(edges[edge], getattr(content, edge) + trim.margin)
    box = Box(**edges)
    return (rect(box.left, box.top, box.width, box.height),), box
