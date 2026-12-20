# Labelmaker Design

Labelmaker is a Home Assistant integration for labeling physical things: switches, receptacles, remotes, breakers, cables or anything else with room for a decal. It uses entities and areas to choose icons, arranges them in a layout and lets you download the decal or send it to a printer or cutter.

See [Milestones](#milestones) for the planned order of work and [To Verify](#to-verify) for assumptions to test.

## Scope

HA Labelmaker designs the decal. The printer's integration or the cutter's software controls the machine.

| HA Labelmaker | Cutter or printer |
|---|---|
| Which devices get a decal | Blade offset, overshoot and cut order |
| Icon selection and order | Where the decal goes on the mat |
| Sizes, margins, alignment and visual weight | Printer protocol, USB and network connections |
| SVG and PNG output | Retries, calibration and cutting the tape |

Labelmaker implements no printer protocols or cutter commands. You can export an SVG without setting up a machine.

## Terms

- A **decal** is the design for one device, or for something you describe in a manual decal. A **Home Assistant label** is a tag that gives a device a decal or adds a custom icon.
- A **layout** is a YAML file that describes a decal's parts, guides and slots. "Template" refers to a Home Assistant Jinja template.
- A **part** is a section of a decal that can be cut as its own piece. The layout sets how many parts there are.
- A **slot** is a named place on a part for icons or, on tape, text.
- A **guide** is an outline you cut and discard, such as a weeding box or an alignment frame.
- A **role** describes what an icon represents (`main`, `room` or `custom`).
- An **output** is a printer or cutter configured in HA Labelmaker.

## How a Decal Is Made

1. **Select devices** by Home Assistant label, omit devices marked Skip and include manual decals.
2. **Choose the layout and controlled entity** using any settings in the override or manual decal.
3. **Choose icons** by applying the rules for each role and the decal's room setting.
4. **Fill the slots** in role order, then replace or clear any slots specified in the override or manual decal.
5. **Render the decal** as SVG and generate PNGs for previews and printers.
6. **Export or send the decal** on request.

Placement and rendering use plain Python with no Home Assistant imports, so they can be tested independently.

## Selecting Devices

Setup has two steps, and the options repeat them later:

1. **Choose layouts.** Pick the ones that fit the items in the house.
2. **Choose a Home Assistant label for each layout.** Each field lists the existing labels. The default is a new label named `labelmaker_` and the layout's `id` in snake case (e.g., `labelmaker_inovelli_blue`), or the existing label with that name.

Add that label to a device to give it a decal in that layout. A device with more than one of these labels uses the first in the options' list. Setup can finish with no layouts chosen.

Labelmaker keeps track of each label by its Home Assistant ID, so renaming one is safe. It never deletes a label. If you stop using a layout, remove its label yourself.

Each selected device gets one decal unless its override says to skip it. A remote with several buttons can use a layout with several parts.

## Rules

| Role | Shown when | Icon |
|---|---|---|
| `main` | Always | What the item is or controls |
| `room` | The entity's area differs from the device's area | The controlled entity's area icon |
| `custom` | The device has a Home Assistant label chosen for custom icons in the options | The Home Assistant label's icon |

The **room rule** compares where the labeled item is (the device's area, or the area set in a manual decal) with where the thing it controls is (the controlled entity's area). An entity without its own area inherits its device's area.

The **controlled entity** is the device's light, fan or switch if it has one, and otherwise its main entity. An override can name a different one.

The **main icon** is the first of these that's set:

1. The icon in the override or manual decal.
2. The icon set on the controlled entity in Home Assistant.
3. The icon the layout suggests for the `main` role.
4. A default for the entity's type: `mdi:lightbulb` for lights and switches, `mdi:lightbulb-group` for a device with several lights, `mdi:power-socket-us` for switches that Home Assistant identifies as outlets, `mdi:fan` for fans and others such as `mdi:lock` for locks.

**Custom icons** mark anything else worth knowing about an item, such as a scene control or a receptacle on generator power. The options list the Home Assistant labels that add one. A device with several gets an icon for each, in the order the options list them. Each custom icon is the one set on the Home Assistant label, or the layout's suggestion if it has none. An override or manual decal can choose its own.

The icon fields show suggestions as placeholders. An empty **main icon** field shows the icon the decal gets if it's left empty. An empty **custom icons** field shows the layout's suggestion, which isn't used until someone picks it.

## Overrides and Manual Decals

Names that appear in Home Assistant use sentence case, to match the rest of its interface.

An **override** changes one device's decal. A **manual decal** describes something with no device, such as an ordinary switch, a breaker or a storage bin. Add either as a [config subentry](https://developers.home-assistant.io/blog/2025/02/16/config-subentries) on Labelmaker's page in **Settings > Devices & services**.

| Field | Meaning |
|---|---|
| Layout | Replaces the layout set in the options |
| Entity | What the labeled item controls, when it isn't the device's own entity. The rules use this entity's icon and area |
| Area | Where the labeled item is (manual decals only, optional). Without it, the automatic room setting shows no room icon |
| Room | Automatic, always or never |
| Main icon | Replaces the main icon |
| Custom icons | Replace the custom icons |
| Icon position | Automatic, empty or a list of icons for each slot |
| Output | Replaces the default output |
| Skip | Leaves the device without a decal (overrides only) |

A slot override replaces all icons the rules assign to that slot. For example, set `top.left` to `[mdi:garage]` to mark one Inovelli Blue switch.

When an override's device is removed, HA Labelmaker raises a repair issue and keeps the override until someone deletes it.

## Layouts

Layouts contain geometry and named slots. They contain no code, Jinja or machine commands. HA Labelmaker validates each layout on load and identifies the file and field for each error.

The options and any override or manual decal determine which layout to use. Layouts never select devices.

### Inovelli Blue

Inovelli's switch fits a Decora wall plate, but its paddle is narrower than the opening because a light bar sits beside it.

Each half of the paddle is its own part. At full size, the decal is one rectangle the size of the whole paddle, with two cuts across the middle that leave a 3 mm gap between the halves. Trimmed, each half that has icons is a separate small piece.

```yaml
id: inovelli-blue
name: Inovelli Blue
schema: 1
units: in

whole:
  size: [1.0, 1.36]
  guides:
    - rect: [0, 0, 1.0, 1.36]
    - path: "M0,0.621 H1.0 M0,0.739 H1.0"

parts:
  - id: top
    at: [0, 0]
    size: [1.0, 0.68]
    trim: {edges: [left, right, bottom], margin: 0.05}
    guides:
      - rect: [0, 0, 1.0, 0.68]
    slots:
      - {id: left, box: [0.05, 0.05, 0.9, 0.35], align: [left, middle], max: 2, gap: 0.05}
      - {id: right, box: [0.05, 0.05, 0.9, 0.35], align: [right, middle], max: 2, gap: 0.05}

  - id: bottom
    at: [0, 0.68]
    size: [1.0, 0.68]
    trim: {edges: [left, right, top], margin: 0.05}
    guides:
      - rect: [0, 0, 1.0, 0.68]
    slots:
      - {id: left, box: [0.05, 0.28, 0.9, 0.35], align: [left, bottom], max: 2, gap: 0.05, hang: true}
      - {id: right, box: [0.05, 0.28, 0.9, 0.35], align: [right, bottom], max: 2, gap: 0.05, hang: true}

roles:
  main: bottom.left
  room: bottom.left
  custom: {slot: top.right, suggest: mdi:palette}
```

### Toggle Switch Plate

The frame sits to the left of a toggle switch's opening. Its notch lines up with the opening, and the frame peels away after the icons are pressed down.

```yaml
id: toggle-switch-plate
name: Toggle Switch Plate
schema: 1
units: in

parts:
  - id: plate
    size: [1.31875, 1.1875]
    guides:
      - path: "M0,0 H1.31875 V0.125 H1.1 V1.0625 H1.31875 V1.1875 H0 Z"
    trim:
      max: 1
      guides:
        - path: "M0.4,0 H1.31875 V0.125 H1.1 V1.0625 H1.31875 V1.1875 H0.4 Z"
    slots:
      - {id: row, box: [0.175, 0.41875, 0.75, 0.35], align: [right, bottom], max: 2, gap: 0.05, hang: true}

roles:
  main: plate.row
  room: plate.row
```

### Fields

- **`schema`:** the version of the layout format.
- **`units`:** `in` or `mm`. All lengths use this unit except `tape`, which is always in millimeters. See [Units](#units).
- **`whole`:** the `size` and `guides` of a single piece that holds every part. It's optional. With it, a full-size decal is always this one piece, even when some parts are empty.
- **`parts`:** one entry for each piece that can be cut separately. A part with no icons isn't cut separately.
- **`at`:** the part's top-left corner on the whole piece. Every part has one if the layout has `whole`.
- **`size`:** width and height. The origin is the top-left corner, with y pointing down.
- **`trim`:** what the trimmed [size](#size-and-outline) means for this part, in one of two forms:
  - **`edges` and `margin`:** the edges of a `rect` that can move in, and the space to leave around the icons. An edge stays where it is if any icons are aligned to it.
  - **`guides` and `max`:** a smaller set of guides, and the most icons it has room for. A decal with more icons gets the full size.
- **`guides`:** a `rect` (`[x, y, width, height]`), a `circle` (`[x, y, radius]`) or an SVG `path`.
- **`slots`:**
  - **`box`:** `[x, y, width, height]`. The box's height is the icon size.
  - **`align`:** `left`, `center` or `right`, then `top`, `middle` or `bottom`.
  - **`max` and `gap`:** the most icons the slot holds, and the space between them.
  - **`hang`:** places ceiling fixtures at the top of the box, so a row reads like a room.
- **`roles`:** the slot each role fills. Roles that share a slot appear in the order `main`, `room`, `custom`. A role that isn't listed is left off. To suggest an icon, write the role as `{slot: ..., suggest: mdi:...}`. A suggested main icon applies to every decal that uses the layout. A suggested custom icon applies only when a device has a custom decal.

Refer to a slot as `part.slot`, such as `top.right`. Slots can share space, as the left and right corners do above. Labelmaker reports an error when icons overlap or a slot has more than its maximum.

Layouts have no inheritance. To vary one, copy the file.

Make one layout for each product or size, and name it after what it fits. Similar products can have different dimensions (e.g., two switches that fit the same wall plate).

### Parts or Slots

Make something its own part only if it can be lined up without the others, such as a decal for one button on a keypad. When parts are cut separately, the ones without icons are skipped, so the rest can't depend on them for position.

When positions depend on each other, use one part with several slots. An empty slot leaves blank material that keeps the others the right distance apart, and trimming moves only the outer edges.

### Size and Outline

Choose the size and outline each time you export or send a decal, because they depend on the material being used. They aren't saved with the decal, and changing them doesn't mark it as out of date. Previews show the full size with its outline.

**Size** is how much material the decal takes up:

| Size | Result |
|---|---|
| Full (default) | One piece the size of the whole surface, if the layout defines it. Otherwise, each part that has icons, at its full size |
| Trimmed | A smaller piece, as the layout defines it |

The layout decides what **trimmed** means, because only its author knows which edges line the decal up. The Inovelli Blue moves its edges in around the icons and keeps the corner they're aligned to. The toggle switch plate switches to a narrower frame when there's one icon. If a part has no `trim`, choosing trimmed cuts it at full size.

**Cut the outline** is on by default. The outline separates the decal from the sheet and lines it up with the item it goes on. Turn it off for material that's already cut to size, so the blade stays away from the edges. Only the icons are cut, in the same positions, and the file keeps the same size. All of the layout's `guides` are left out, including any inside the outline.

### Units

Choose the unit that matches the product. Wall plate dimensions are in inches and tape widths are in millimeters. Labelmaker converts lengths to millimeters on load using exactly 25.4 mm per inch. Messages and settings follow Home Assistant's unit system.

### Where Layouts Live

- **Built in:** `custom_components/labelmaker/layouts/`. The first three are the Inovelli Blue, the toggle switch plate and the Lutron Aurora, a round dimmer knob.
- **Your own:** `/config/labelmaker/layouts/`. A layout with the same `id` as a built-in one replaces it. Add one in either of these ways:
  - **Add layout,** on Labelmaker's page, takes pasted YAML. It checks the layout, shows a preview and saves the file.
  - Copy the file into the folder, then run `labelmaker.reload`.
- **Shared:** `layouts/community/` in this repository. Submit one with the layout issue form or a pull request. Each one comes with a preview image and a note saying what it was made with, such as vinyl or 24 mm tape.

## Icons

Icons come from [Material Design Icons](https://pictogrammers.com/library/mdi/) (MDI). Home Assistant's icon shapes live in its frontend, where an integration has no supported way to read them, so HA Labelmaker includes its own copy of the path data. It's about 800 KB compressed. MDI uses the Apache 2.0 license, and its license and notice are included.

Labelmaker tracks the MDI version used by Home Assistant's frontend. `scripts/update_icons.py` downloads that version and rebuilds the file. A weekly workflow runs it and opens a pull request when the version changes, and the new icons arrive with the next Labelmaker release.

Icon packs that load in the browser, such as custom brand icons, can't be used. A decal with an icon Labelmaker doesn't have shows an error in place of a preview.

### Size and Weight

MDI pads each icon differently inside its 24-unit box, so Labelmaker measures the shape itself:

1. **Fit:** scale the shape to the slot's height, or to the same width if it's wider than it is tall.
2. **Balance:** shrink a heavy shape by the cube root of the reference ink over its ink, never below 80 percent. Ink is the filled area, and the reference is a third of the icon's square. Solid icons otherwise look larger than icons made of lines.

### Thin Shapes

An icon that looks fine on screen can have strokes or gaps too thin to make at its finished size. The limit belongs to the machine, so it depends on where the decal is going:

- **Cutter:** the smallest feature the machine reports.
- **Printer:** the size of one printed dot.
- **Downloaded SVG:** a setting in the options, 0.9 mm (0.035 inch) by default.

Labelmaker measures the thinnest stroke and the thinnest gap in each finished decal, after sizing, and compares them with the limit. A decal under the limit shows a warning that names the icon and the measurement. `send` refuses it unless the call says to send it anyway. `export` returns the file with the warning.

To fix a warning, choose a different icon or a layout with a larger slot. The machine can adjust its movements or refuse the job. It never changes the design.

## SVG Convention

The SVG is the contract between HA Labelmaker and everything that makes a decal.

- **Filled shapes are kept:** vinyl that stays, or ink. They use `fill-rule="evenodd"`, so holes are unambiguous.
- **Stroked shapes with no fill are guides.** A cutter cuts them and they're thrown away. A printer leaves them out.
- **Everything else is scrap.**
- **Size is real.** `width` and `height` are always in millimeters, and the `viewBox` uses the same units.
- **Each piece is a group,** so a cutter can place the pieces separately. Its `id` is the part's, or `whole` for a single piece. Pieces are stacked from top to bottom, 3 mm apart.

Shapes are plain paths. The file uses no styles, clipping, text or transforms, because cutting software supports them unevenly.

## Entities and Actions

Each decal has an image entity for its preview. Device decals appear on the device's page. Previews update when an area, entity, device, override or layout changes. If the decal has an output, a button beside the preview sends it.

| Action | Behavior |
|---|---|
| `labelmaker.export` | Returns a download link for the selected decals as SVG or PNG files. Multiple files come in a ZIP archive. |
| `labelmaker.build` | Returns a download link for a one-off decal made from the supplied layout and icons. It saves no decal. |
| `labelmaker.send` | Sends the selected decals to their outputs. |
| `labelmaker.reload` | Reloads the layout files. |

`export` and `send` use Home Assistant's target picker to select a device, area or floor. `export` also reports each decal's finished size so you can check the scale after import. It never sends a job.

Choose the [size and outline](#size-and-outline) in the `export`, `build` or `send` call. The defaults are full size with the outline. A printer or cutter can have its own defaults, which its send buttons use.

Choose SVG or PNG in the `export` or `build` call. The default is PNG for tape layouts and SVG for all others. A decal with text is available only as a PNG. If you name a printer, the PNG is the one it would print.

`export` and `build` return a signed, time-limited download link in the JSON response. HA Labelmaker serves the file with its media type (e.g., `image/svg+xml` or `application/zip`). A notification shows the link for calls made by hand. Scripts can request SVG text directly.

This call builds a one-off Inovelli Blue decal.

```yaml
action: labelmaker.build
data:
  layout: inovelli-blue
  slots:
    bottom.left: [mdi:lamps, mdi:sofa]
response_variable: decal
```

Rendering runs in a worker thread, outside Home Assistant's event loop. It uses Pillow, which Home Assistant already includes. Labelmaker installs no other packages.

## Outputs

Each output type has one module with a function that takes a decal and returns a result or an error message.

### Adding an Output

Outputs are config subentries, added from HA Labelmaker's page:

| Kind | Settings | In Home Assistant |
|---|---|---|
| Printer | A printer that another integration has already set up, and its tape width | HA Labelmaker's entities are linked to the printer's existing device |
| Cutter | The machine's address | A new device |

### Choosing an Output

A decal goes to the first of these that's set:

1. The output named in the `send` call.
2. The output set in the override or manual decal.
3. The default for its kind of layout.

Tape layouts go only to printers. All other layouts go only to cutters. The first printer and cutter added become the defaults for their respective layouts. You can change either default in the options.

A single `send` call can include both kinds of decals. Labelmaker groups them by output.

### Printers

Labelmaker renders each part in a format the printer's integration accepts, then calls the action that integration provides.

The first is [Epson LabelWorks](https://github.com/eoleedi/ha-epson-labelworks), through `epson_labelworks.print_label`. The action scales an image to fit the tape width and the decal length. It takes a PNG or JPEG. To print at actual size, Labelmaker sends a PNG that covers the full tape width and the exact `length_mm`, on a white background.

That integration supports the LW-600P. The plan is to contribute LW-PX800 support there using the [LW-PX900 library](https://github.com/jpeley/LW-PX900-Library-and-CLI) as a protocol reference.

A tape part specifies the tape width in millimeters and can use `auto` for its length. This example uses inches for `size`.

```yaml
parts:
  - id: decal
    tape: 24             # always in millimeters
    size: [auto, 0.68]   # as long as its contents
```

Tape slots can hold text as well as icons, for decals such as a breaker's or a cable's. Only printers support text. Cutting text would require converting glyphs to paths.

The output refuses a part that's taller than the tape that's loaded or selected.

### Cutters

A cutter output posts the SVG to a machine on the network that handles the cutting. That machine is a separate project. Labelmaker uses two requests:

- **`GET /capabilities`** returns the smallest feature the machine can cut and its usable area. Labelmaker checks a decal against both before sending it.
- **`POST /jobs`** takes the SVG, a name and a quantity. It returns a job ID, a status and a link to a preview.

The machine holds each job until someone standing at it picks a spot on the mat, traces the job with the blade up and starts the cut, all on the machine's own web page. Labelmaker never starts a cut.

### Other Cutters

Import the exported SVG into the cutter's software to place the design on the material and generate machine commands. For cutters that require a format such as HPGL, use a converter.

### Tracking Sent Decals

When an output accepts a decal, Labelmaker stores a fingerprint of the design. A later change to the design marks the decal out of date. Each output's sensor counts those decals and its button resends them.

For a cutter, acceptance means the job is queued. Labelmaker can't tell whether anyone cut or applied the decal.

## Milestones

1. **Renderer:** the layout format, icon data, sizing, outlines, SVG and PNG. Tests compare the results with decals that have already been cut.
2. **Integration:** options, rules, image previews, the thin-shape check, `export` and `reload`.
3. **Overrides:** both subentry types, `build` and **Add layout**.
4. **Printing:** tape layouts, the printer output, `send`, its buttons and tracking.
5. **Cutting:** the cutter output.

The LW-PX800 tests don't depend on HA Labelmaker and can happen at any time before the fourth milestone.

## To Verify

- **Previews in forms:** that a setup or options form can show the preview image for **Add layout**.
- **Download links:** that a signed link in a notification downloads the file, in a browser and in the mobile apps.
- **SVG in cutting software:** that common programs import the file at its real size and cut the guides as well as the filled shapes. Also, that they keep the icons' position when there's no outline.
- **LW-PX800:** its USB ID, whether it accepts the LW-PX900's commands, whether it prints over the network and its printable height on each tape.

## Open Questions

- **Fonts:** Printing text takes a font. Should HA Labelmaker include a font or use one the user supplies?
- **LW-PX800 support:** If the Epson integration can't support the LW-PX800, should Labelmaker make an exception to its rule against printer protocols?
