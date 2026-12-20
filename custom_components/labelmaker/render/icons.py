"""Load Material Design Icons and measure their shapes."""

from __future__ import annotations

import gzip
import json
from functools import cached_property
from pathlib import Path as FilePath
from typing import NamedTuple

from .errors import DecalError
from .mask import fill_mask
from .path import Box, Path, parse_path

ICONS_FILE = FilePath(__file__).parent.parent / "icons" / "mdi.json.gz"

# Icons that hang from the top of a slot with `hang`.
CEILING_ICONS = frozenset(
    {
        "ceiling-fan",
        "ceiling-fan-light",
        "ceiling-light",
        "ceiling-light-multiple",
        "ceiling-light-multiple-outline",
        "ceiling-light-outline",
        "chandelier",
        "globe-light",
        "globe-light-outline",
        "light-flood-down",
        "light-recessed",
        "track-light",
        "track-light-off",
    }
)

# Heavy shapes shrink toward the weight of one that fills this much of its square.
_REFERENCE_INK = 1 / 3
_MIN_BALANCE = 0.8
_INK_PIXELS = 1000


class Icon(NamedTuple):
    """An icon's shape, moved to the origin and scaled to fit a unit square.

    Balance is the scale that evens out the icon's visual weight.
    """

    name: str
    path: Path
    width: float
    height: float
    balance: float


class IconSet:
    """Material Design Icons, by name."""

    def __init__(self, version: str, paths: dict[str, str]) -> None:
        """Keep the path data and measure icons when they're first used."""
        self.version = version
        self._paths = paths
        self._icons: dict[str, Icon] = {}

    def __contains__(self, name: str) -> bool:
        """Return whether the set has the icon."""
        return name.removeprefix("mdi:") in self._paths

    @cached_property
    def names(self) -> list[str]:
        """Return the icon names in order."""
        return sorted(self._paths)

    def get(self, name: str) -> Icon:
        """Return an icon by name, with or without the mdi: prefix."""
        key = name.removeprefix("mdi:")
        if key not in self._paths:
            raise DecalError(f"Labelmaker has no icon named {name}")
        if key not in self._icons:
            self._icons[key] = _measure(key, self._paths[key])
        return self._icons[key]


def load_icons(file: FilePath = ICONS_FILE) -> IconSet:
    """Read the icon file."""
    data = json.loads(gzip.decompress(file.read_bytes()))
    return IconSet(data["version"], data["icons"])


def _measure(name: str, data: str) -> Icon:
    """Fit an icon's shape to a unit square and find its balance."""
    path = parse_path(data).closed()
    box: Box = path.box(tolerance=0.001)
    scale = 1 / max(box.width, box.height)
    path = path.transform(scale, -box.left * scale, -box.top * scale)
    balance = (_REFERENCE_INK / _ink(path)) ** (1 / 3)
    return Icon(
        name,
        path,
        box.width * scale,
        box.height * scale,
        min(1.0, max(_MIN_BALANCE, balance)),
    )


def _ink(path: Path) -> float:
    """Return the share of the unit square that the shape fills."""
    contours = path.transform(_INK_PIXELS).flatten(tolerance=0.5)
    size = (_INK_PIXELS + 1, _INK_PIXELS + 1)
    return fill_mask(contours, size).histogram()[255] / _INK_PIXELS**2
