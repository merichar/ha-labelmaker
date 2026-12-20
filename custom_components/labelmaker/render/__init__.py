"""Place icons in a layout and render the decal as SVG or PNG.

This package imports nothing from Home Assistant. Lengths are millimeters, with
y pointing down, unless a name says otherwise.
"""

from .decal import Decal, DecalSize, Part, build_decal
from .errors import DecalError, LayoutError
from .icons import IconSet, load_icons
from .layout import Layout, load_layout, parse_layout
from .png import render_png
from .svg import render_svg

__all__ = [
    "IconSet",
    "Decal",
    "DecalError",
    "Layout",
    "LayoutError",
    "DecalSize",
    "Part",
    "build_decal",
    "load_icons",
    "load_layout",
    "parse_layout",
    "render_png",
    "render_svg",
]
