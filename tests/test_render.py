"""Test the layout files, icon placement, guides, SVG and PNG."""

import io
import json
import re
import xml.etree.ElementTree as ET
from copy import deepcopy
from pathlib import Path

import pytest
import yaml
from PIL import Image

from custom_components.labelmaker.render import (
    DecalError,
    DecalSize,
    LayoutError,
    build_decal,
    load_icons,
    load_layout,
    parse_layout,
    render_png,
    render_svg,
)
from custom_components.labelmaker.render.icons import CEILING_ICONS
from custom_components.labelmaker.render.layout import Role
from custom_components.labelmaker.render.path import parse_path

ROOT = Path(__file__).parent.parent
BUILT_IN = ROOT / "custom_components" / "labelmaker" / "layouts"
COMMUNITY = ROOT / "layouts" / "community"
FILES = sorted([*BUILT_IN.glob("*.yaml"), *COMMUNITY.glob("*.yaml")])
CUT_DECALS = json.loads((ROOT / "tests/fixtures/cut_decals.json").read_text())
SVG = "{http://www.w3.org/2000/svg}"


@pytest.fixture(scope="module")
def icons():
    """Load the icons once."""
    return load_icons()


@pytest.fixture
def inovelli():
    """Return the Inovelli Blue layout."""
    return load_layout(BUILT_IN / "inovelli-blue.yaml")


@pytest.fixture
def data():
    """Return the Inovelli Blue layout file's contents, to change and parse."""
    return deepcopy(yaml.safe_load((BUILT_IN / "inovelli-blue.yaml").read_text()))


@pytest.mark.parametrize("file", FILES, ids=lambda file: file.stem)
def test_layout_files(file, icons) -> None:
    """Load every layout, then build it with each size and one icon per slot."""
    layout = load_layout(file)
    assert layout.id == file.stem
    for role in layout.roles.values():
        assert role.suggest is None or role.suggest in icons
    for part in layout.parts:
        for slot in part.slots:
            for size in DecalSize:
                slots = {f"{part.id}.{slot.id}": ["lightbulb"]}
                assert render_svg(build_decal(layout, slots, icons, size))


def test_layout_ids_are_unique() -> None:
    """Give every layout its own id."""
    ids = [load_layout(file).id for file in FILES]
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize(
    "cut", CUT_DECALS, ids=lambda cut: f"{cut['slot']}-{'-'.join(cut['icons'])}"
)
def test_matches_cut_decals(cut, icons) -> None:
    """Place icons within 0.25 mm of the reference decals.

    The references measured ink at a lower resolution, so their sizes vary slightly.
    """
    layout = load_layout(BUILT_IN / f"{cut['layout']}.yaml")
    decal = build_decal(layout, {cut["slot"]: cut["icons"]}, icons)
    part_id = cut["slot"].split(".")[0]
    part = next(part for part in layout.parts if part.id == part_id)
    for icon, box in zip(decal.parts[0].icons, cut["boxes"], strict=True):
        assert icon.moved(-part.x, -part.y).box == pytest.approx(box, abs=0.25)


@pytest.mark.parametrize(
    "slots",
    [
        {"bottom.left": ["sofa"]},
        {"bottom.left": ["sofa"], "top.right": ["palette"]},
    ],
)
def test_full_size_is_one_piece(inovelli, icons, slots) -> None:
    """Make one paddle-size rectangle with a 3 mm gap across the middle."""
    decal = build_decal(inovelli, slots, icons)
    assert [part.id for part in decal.parts] == ["whole"]
    outline, gap = decal.parts[0].guides
    assert outline.box() == pytest.approx((0, 0, 25.4, 34.544))
    assert gap.box().height == pytest.approx(3, abs=0.01)
    assert (gap.box().top + gap.box().bottom) / 2 == pytest.approx(34.544 / 2)
    assert len(decal.parts[0].icons) == len(slots)
    assert (decal.width, decal.height) == pytest.approx((25.4, 34.544))


def test_full_size_without_whole(data, icons) -> None:
    """Make a full-size piece for each part with icons if there's no whole piece."""
    del data["whole"]
    for part in data["parts"]:
        del part["at"]
    layout = parse_layout(data)
    decal = build_decal(layout, {"bottom.left": ["sofa"]}, icons)
    assert [part.id for part in decal.parts] == ["bottom"]
    assert (decal.width, decal.height) == pytest.approx((25.4, 17.272))


def test_empty_parts_are_skipped(inovelli, icons) -> None:
    """Trim only the halves that have icons."""
    slots = {"bottom.left": ["sofa"], "top.right": []}
    decal = build_decal(inovelli, slots, icons, DecalSize.TRIMMED)
    assert [part.id for part in decal.parts] == ["bottom"]


def test_parts_do_not_overlap(inovelli, icons) -> None:
    """Stack parts with space between them."""
    slots = {"bottom.left": ["sofa"], "top.right": ["palette"]}
    top, bottom = build_decal(inovelli, slots, icons, DecalSize.TRIMMED).parts
    assert bottom.box.top == pytest.approx(top.box.bottom + 3)


def test_trimmed_edges_keep_the_aligned_corner(inovelli, icons) -> None:
    """Move in only the edges that no icons are aligned to."""
    slots = {"bottom.left": ["mdi:lamps"]}
    part = build_decal(inovelli, slots, icons, DecalSize.TRIMMED).parts[0]
    icon = part.icons[0].box
    margin = 0.05 * 25.4
    assert icon.left == pytest.approx(margin)
    assert part.box.bottom - icon.bottom == pytest.approx(margin)
    assert part.box.right - icon.right == pytest.approx(margin)
    assert icon.top - part.box.top == pytest.approx(margin)


def test_trimmed_edges_stay_where_both_corners_are_used(inovelli, icons) -> None:
    """Keep both side edges when icons are aligned to each."""
    slots = {"bottom.left": ["sofa"], "bottom.right": ["lamps"]}
    part = build_decal(inovelli, slots, icons, DecalSize.TRIMMED).parts[0]
    assert part.box.width == pytest.approx(25.4)


def test_trimmed_guides_depend_on_icon_count(icons) -> None:
    """Use the narrow frame for one icon and the full frame for two."""
    layout = load_layout(BUILT_IN / "toggle-switch-plate.yaml")

    def width(*names: str) -> float:
        slots = {"plate.row": names}
        return build_decal(layout, slots, icons, DecalSize.TRIMMED).width / 25.4

    assert width("sofa") == pytest.approx(0.91875)
    assert width("lamps", "sofa") == pytest.approx(1.31875)


@pytest.mark.parametrize("size", DecalSize)
def test_no_outline(inovelli, icons, size) -> None:
    """Leave out every guide and keep the size and the icons' positions."""
    slots = {"bottom.left": ["sofa"], "top.right": ["palette"]}
    outlined = build_decal(inovelli, slots, icons, size)
    bare = build_decal(inovelli, slots, icons, size, outline=False)
    assert (bare.width, bare.height) == (outlined.width, outlined.height)
    assert "stroke" in render_svg(outlined)
    assert "stroke" not in render_svg(bare)
    for with_guides, without in zip(outlined.parts, bare.parts, strict=True):
        assert with_guides.icons == without.icons
        assert without.guides == ()


def test_ceiling_icons(inovelli, icons) -> None:
    """Hang ceiling fixtures above icons that sit on the baseline."""
    assert all(name in icons for name in CEILING_ICONS)
    decal = build_decal(inovelli, {"bottom.left": ["globe-light", "sofa"]}, icons)
    light, sofa = decal.parts[0].icons
    assert light.box.top == pytest.approx((0.68 + 0.28) * 25.4)
    assert sofa.box.bottom == pytest.approx((0.68 + 0.63) * 25.4)


@pytest.mark.parametrize(
    ("slots", "message"),
    [
        ({}, "no icons"),
        ({"bottom.left": []}, "no icons"),
        ({"middle.left": ["sofa"]}, "no slot named middle.left"),
        ({"bottom.left": ["buggy"]}, "no icon named buggy"),
        ({"bottom.left": ["sofa"] * 3}, "holds 2 at most"),
        ({"bottom.left": ["sofa"] * 2, "bottom.right": ["sofa"] * 2}, "overlap"),
    ],
)
def test_decal_errors(inovelli, icons, slots, message) -> None:
    """Explain why a decal can't be built."""
    with pytest.raises(DecalError, match=message):
        build_decal(inovelli, slots, icons)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda d: d.update(schema=2), r"^layout: schema: expected 1"),
        (lambda d: d.update(units="cm"), r"units:"),
        (
            lambda d: d.update(color="red"),
            r"color: (not a valid option|extra keys not allowed)",
        ),
        (lambda d: d.pop("name"), r"name: required"),
        (lambda d: d["parts"][1].update(id="top"), r"parts: two parts"),
        (lambda d: d["parts"][0].update(id='"><script>'), r"parts\[0\].id"),
        (lambda d: d["parts"][0].update(size=[1, -1]), r"parts\[0\].size: .*height"),
        (lambda d: d["parts"][0].update(size=[1, float("nan")]), r"parts\[0\].size"),
        (lambda d: d["parts"][0].update(size=[99, 1]), r"parts\[0\].size: larger"),
        (
            lambda d: d["parts"][0].update(guides=[{"rect": [0, 0, 2, 1]}]),
            r"parts\[0\].guides\[0\]: outside",
        ),
        (
            lambda d: d["parts"][0].update(guides=[{"path": "M0,0 L1"}]),
            r"parts\[0\].guides\[0\].path: invalid path",
        ),
        (
            lambda d: d["parts"][0].update(guides=[{"circle": [0.3, 0.3, 0.2]}]),
            r"parts\[0\].trim.edges: works with one rect",
        ),
        (
            lambda d: d["parts"][0]["slots"][1].update(box=[0.5, 0, 0.9, 0.3]),
            r"parts\[0\].slots\[1\].box: outside",
        ),
        (
            lambda d: d["parts"][0]["slots"][1].update(align=["middle", "left"]),
            r"parts\[0\].slots\[1\].align",
        ),
        (lambda d: d["parts"][1].pop("at"), r"parts\[1\].at: required"),
        (lambda d: d.pop("whole"), r"parts\[0\].at: works with whole"),
        (lambda d: d["parts"][1].update(at=[0, 1]), r"parts\[1\].at: puts"),
        (
            lambda d: d["roles"].update(room={"slot": "top.left", "suggest": "sofa"}),
            r"roles.room.suggest: expected an mdi",
        ),
        (lambda d: d["roles"].update(room="top.middle"), r"roles.room: no slot"),
    ],
)
def test_layout_errors(data, change, message) -> None:
    """Name the field that's wrong."""
    change(data)
    with pytest.raises(LayoutError, match=message):
        parse_layout(data)


def test_layout_error_names_the_file(tmp_path) -> None:
    """Name the file that can't be read."""
    file = tmp_path / "bad.yaml"
    file.write_text("id: [")
    with pytest.raises(LayoutError, match=r"^bad\.yaml: "):
        load_layout(file)


def test_roles(inovelli) -> None:
    """Read a role as a slot alone or with a suggested icon."""
    assert inovelli.roles["main"] == Role("bottom.left")
    assert inovelli.roles["custom"] == Role("top.right", "mdi:palette")


def test_millimeters(data, inovelli) -> None:
    """Leave millimeters alone."""
    data["units"] = "mm"
    assert parse_layout(data).parts[0].width == 1.0
    assert inovelli.parts[0].width == 25.4


def test_svg(inovelli, icons) -> None:
    """Write real sizes, a group for each piece, and only guides and fills."""
    slots = {"bottom.left": ["lamps", "sofa"], "top.right": ["palette"]}
    root = ET.fromstring(render_svg(build_decal(inovelli, slots, icons)))
    assert root.get("width") == "25.4mm"
    assert root.get("height") == "34.544mm"
    assert root.get("viewBox") == "0 0 25.4 34.544"
    assert [group.get("id") for group in root] == ["whole"]
    trimmed = build_decal(inovelli, slots, icons, DecalSize.TRIMMED)
    root = ET.fromstring(render_svg(trimmed))
    assert [group.get("id") for group in root] == ["top", "bottom"]
    paths = root.findall(f".//{SVG}path")
    assert len(paths) == len(list(root.iter())) - 3
    assert [path.get("fill") for path in root[1]] == ["none", "#000000", "#000000"]
    assert all("transform" not in path.attrib for path in paths)


def test_png(inovelli, icons) -> None:
    """Draw icons in black at the requested resolution, and guides on request."""
    decal = build_decal(inovelli, {"bottom.left": ["sofa"]}, icons)
    image = Image.open(io.BytesIO(render_png(decal, dpi=180)))
    assert image.size == (180, 245)
    assert image.info["dpi"] == pytest.approx((180, 180), abs=0.1)
    assert image.getpixel((90, 0)) == 255
    assert image.getextrema() == (0, 255)
    guided = Image.open(io.BytesIO(render_png(decal, dpi=180, guides=True)))
    assert guided.getpixel((90, 0)) < 255


def test_png_size_limit(inovelli, icons) -> None:
    """Refuse a resolution that takes too much memory."""
    decal = build_decal(inovelli, {"bottom.left": ["sofa"]}, icons)
    with pytest.raises(DecalError, match="too large"):
        render_png(decal, dpi=5000)


@pytest.mark.parametrize(
    ("data", "box"),
    [
        ("M1 1h2v3H1z", (1, 1, 3, 4)),
        ("m1,1 2,0 0,3z m5 5l1 1", (1, 1, 7, 7)),
        ("M0 0zl2 2", (0, 0, 2, 2)),
        ("M0 5a5 5 0 0110 0", (0, 0, 10, 5)),
        ("M0 5a5 5 0 1 0 10 0", (0, 5, 10, 10)),
        ("M0 0Q5 10 10 0T20 0", (0, -5, 20, 5)),
        ("M0 0C0 4 4 4 4 0S8-4 8 0", (0, -3, 8, 3)),
    ],
)
def test_paths(data, box) -> None:
    """Read each kind of command and write it back unchanged in shape."""
    path = parse_path(data)
    assert path.box(0.001) == pytest.approx(box, abs=0.01)
    assert parse_path(path.data()).box(0.001) == pytest.approx(box, abs=0.01)


@pytest.mark.parametrize("data", ["", "L1 1", "M1", "M0 0 L1 x", "M0 0 A1 1 0 2 0 1 1"])
def test_bad_paths(data) -> None:
    """Reject malformed path data."""
    with pytest.raises(ValueError):
        parse_path(data)


def test_every_icon_parses(icons) -> None:
    """Read every bundled icon."""
    assert re.fullmatch(r"\d+\.\d+\.\d+", icons.version)
    for name in icons.names:
        assert parse_path(icons._paths[name])
