#!/usr/bin/env python3
"""Render a decal from a layout file.

Usage: python scripts/render.py LAYOUT.yaml OUT.svg|OUT.png SLOT=ICON[,ICON] ...
           [--size full|trimmed] [--no-outline] [--dpi DPI]

Example: python scripts/render.py layouts/community/my-layout.yaml my-layout.png \
             bottom.left=lamps,sofa
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from custom_components.labelmaker.render import (  # noqa: E402
    DecalError,
    DecalSize,
    LayoutError,
    build_decal,
    load_icons,
    load_layout,
    render_png,
    render_svg,
)


def main() -> int:
    """Render one decal and print the size of each part."""
    parser = argparse.ArgumentParser(description="Render a decal from a layout file.")
    parser.add_argument("layout", type=Path)
    parser.add_argument("output", type=Path, help="a file ending in .svg or .png")
    parser.add_argument("slots", nargs="+", metavar="SLOT=ICON[,ICON]")
    parser.add_argument("--size", choices=list(DecalSize), default=DecalSize.FULL)
    parser.add_argument(
        "--no-outline",
        dest="outline",
        action="store_false",
        help="leave out the guides, for material that's already cut to size",
    )
    parser.add_argument("--dpi", type=float, default=300, help="PNG resolution")
    args = parser.parse_args()
    if args.output.suffix not in (".svg", ".png"):
        parser.error("the output file must end in .svg or .png")

    slots = {}
    for item in args.slots:
        slot, _, names = item.partition("=")
        if not names:
            parser.error(f"expected SLOT=ICON, not {item}")
        slots[slot] = names.split(",")
    try:
        decal = build_decal(
            load_layout(args.layout),
            slots,
            load_icons(),
            DecalSize(args.size),
            args.outline,
        )
        if args.output.suffix == ".svg":
            args.output.write_text(render_svg(decal), encoding="utf-8")
        else:
            args.output.write_bytes(render_png(decal, args.dpi, guides=True))
    except (DecalError, LayoutError) as err:
        print(err, file=sys.stderr)
        return 1
    for part in decal.parts:
        width, height = part.box.width, part.box.height
        print(
            f"{part.id}: {width:.1f} x {height:.1f} mm "
            f"({width / 25.4:.2f} x {height / 25.4:.2f} in)"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
