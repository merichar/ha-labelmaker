"""Render decals as SVG files for cutters."""

from __future__ import annotations

from .decal import Decal
from .path import number


def render_svg(decal: Decal) -> str:
    """Return the decal as an SVG in millimeters.

    Filled paths are kept and stroked paths are guides. Each part is a group.
    """
    width, height = number(decal.width), number(decal.height)
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}mm" '
        f'height="{height}mm" viewBox="0 0 {width} {height}">'
    ]
    for part in decal.parts:
        lines.append(f'  <g id="{part.id}">')
        lines += [
            f'    <path fill="none" stroke="#000000" stroke-width="0.1" '
            f'd="{guide.data()}"/>'
            for guide in part.guides
        ]
        lines += [
            f'    <path fill="#000000" fill-rule="evenodd" d="{icon.path.data()}"/>'
            for icon in part.icons
        ]
        lines.append("  </g>")
    lines.append("</svg>")
    return "\n".join(lines) + "\n"
