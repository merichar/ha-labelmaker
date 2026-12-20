"""Render decals as PNG images."""

from __future__ import annotations

import io

from PIL import Image, ImageDraw

from .decal import Decal
from .errors import DecalError
from .mask import fill_mask
from .path import Path, Point

# Draw at this many times the final size, then shrink, to smooth the edges.
_SMOOTHING = 4
_MAX_PIXELS = 50_000_000
_GUIDE_GRAY = 160


def render_png(decal: Decal, dpi: float = 300, guides: bool = False) -> bytes:
    """Return the decal as a PNG with black icons on white.

    Guides are gray lines, drawn only on request.
    """
    scale = dpi / 25.4 * _SMOOTHING
    size = (
        max(1, round(decal.width * dpi / 25.4)) * _SMOOTHING,
        max(1, round(decal.height * dpi / 25.4)) * _SMOOTHING,
    )
    if size[0] * size[1] > _MAX_PIXELS:
        raise DecalError(f"The decal is too large to draw at {dpi:g} dpi")

    def pixels(path: Path) -> list[list[Point]]:
        return path.transform(scale).flatten(tolerance=0.5)

    image = Image.new("L", size, 255)
    draw = ImageDraw.Draw(image)
    for part in decal.parts:
        if guides:
            for guide in part.guides:
                for contour in pixels(guide):
                    draw.line(contour, fill=_GUIDE_GRAY, width=2 * _SMOOTHING)
        for icon in part.icons:
            image.paste(0, mask=fill_mask(pixels(icon.path), size))
    image = image.reduce(_SMOOTHING)
    out = io.BytesIO()
    image.save(out, "PNG", dpi=(dpi, dpi))
    return out.getvalue()
