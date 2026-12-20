"""Fill shapes as 1-bit images."""

from __future__ import annotations

from PIL import Image, ImageChops, ImageDraw

from .path import Point


def fill_mask(contours: list[list[Point]], size: tuple[int, int]) -> Image.Image:
    """Return the contours filled by the even-odd rule, in pixels."""
    mask = Image.new("1", size)
    for contour in contours:
        if len(contour) > 2:
            layer = Image.new("1", size)
            ImageDraw.Draw(layer).polygon(contour, fill=1)
            mask = ImageChops.logical_xor(mask, layer)
    return mask
