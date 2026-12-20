# Labelmaker Design

Labelmaker is a Home Assistant integration for labeling wall switches, switch plates, remotes and buttons. It uses entities and areas to choose icons, arranges them in a layout and lets you download the label or send it to a printer or cutter.

See [Milestones](#milestones) for the planned order of work and [To Verify](#to-verify) for assumptions to test.

## Scope

HA Labelmaker designs the label. The printer's integration or the cutter's software controls the machine.

| HA Labelmaker | Cutter or printer |
|---|---|
| Which devices get a label | Blade offset, overshoot and cut order |
| Icon selection and order | Where the label goes on the mat |
| Sizes, margins, alignment and visual weight | Printer protocol, USB and network connections |
| SVG and PNG output | Retries, calibration and cutting the tape |

Labelmaker implements no printer protocols or cutter commands. You can export an SVG without setting up a machine.

## Terms

- A **label** is the design for one device, or for something you describe in a manual label. A **Home Assistant label** is a tag used to select devices or identify scene switches.
- A **layout** is a YAML file that describes a label's parts, guides and slots. "Template" refers to a Home Assistant Jinja template.
- A **part** is one physical piece of a label. The layout sets how many parts there are.
- A **slot** is a named place on a part for icons or, on tape, text.
- A **guide** is an outline you cut and discard, such as a weeding box or an alignment frame.
- A **role** describes what an icon represents (`fixture`, `room` or `scene`).
- An **output** is a printer or cutter configured in HA Labelmaker.

## How a Label Is Made

1. **Select devices** by Home Assistant label, omit devices marked Skip and include manual labels.
2. **Choose the layout and controlled entity** using any settings in the override or manual label.
3. **Choose icons** by applying the rules for each role and the label's room setting.
4. **Fill the slots** in role order, then replace or clear any slots specified in the override or manual label.
5. **Render the label** as SVG and generate PNGs for previews and printers.
6. **Export or send the label** on request.

Placement and rendering use plain Python with no Home Assistant imports, so they can be tested independently.

## Selecting Devices

Choose a Home Assistant label (e.g., `wall-switch`) and a default layout in HA Labelmaker's options. Tag the devices you want to include. Selecting every device with a light entity would also include bulbs and lamps.

Each selected device gets one label unless its override says to skip it. A remote with several buttons can use a layout with several parts.

## Rules

| Role | Shown when | Icon |
|---|---|---|
| `fixture` | Always | The icon set on the light, fan or switch entity, then a default for its type |
| `room` | The entity's area differs from the device's area | The controlled entity's area icon |
| `scene` | The device has the Home Assistant label chosen for scene switches | `mdi:palette` |

The **room rule** compares the switch's location (the device's area, or the area set in a manual label) with the fixture's location (the controlled entity's area). An entity without its own area inherits its device's area.

For the **fixture icon**, HA Labelmaker uses the icon set in the entity registry. If none is set, it uses `mdi:fan` for fans, `mdi:power-socket-us` for switches that Home Assistant identifies as outlets and `mdi:lightbulb` for everything else. A device with several lights gets `mdi:lightbulb-group` unless an override specifies otherwise.

## Overrides and Manual Labels

An **override** changes one device's label. A **manual label** describes something with no device, such as an ordinary switch. Add either as a [config subentry](https://developers.home-assistant.io/blog/2025/02/16/config-subentries) on Labelmaker's page in **Settings > Devices & services**.

| Field | Meaning |
|---|---|
| Layout | Replaces the default layout |
| Controlled entity | The light, fan or outlet the switch operates, when it isn't the switch's own. The rules use this entity's icon and area |
| Area | Where the switch is (manual labels only, optional). Without it, the automatic room setting shows no room icon |
| Room | Automatic, always or never |
| Slots | Automatic, empty or a list of icons for each slot |
| Outer cut | Full size, trimmed or none |
| Output | Replaces the default output |
| Skip | Leaves the device without a label (overrides only) |

A slot override replaces all icons the rules assign to that slot. For example, set `top.left` to `[mdi:garage]` to mark one Decora switch.

When an override's device is removed, HA Labelmaker raises a repair issue and keeps the override until someone deletes it.

## Layouts

Layouts contain geometry and named slots. They contain no code, Jinja or machine commands. HA Labelmaker validates each layout on load and identifies the file and field for each error.

The default layout and any override or manual label determine which layout to use. Layouts never select devices.

### Decora Paddle

Each half of the paddle is its own part, and only a half with icons is cut. Most switches get just the bottom half. Adding a scene icon adds the top half, with no change of layout.

```yaml
id: decora-paddle
name: Decora Paddle
schema: 1
units: in

parts:
  - id: top
    size: [1.0, 0.68]
    trim: {edges: [left, right, bottom], margin: 0.05}
    guides:
      - rect: [0, 0, 1.0, 0.68]
    slots:
      - {id: left, box: [0.05, 0.05, 0.9, 0.35], align: [left, middle], max: 2, gap: 0.05}
      - {id: right, box: [0.05, 0.05, 0.9, 0.35], align: [right, middle], max: 2, gap: 0.05}

  - id: bottom
    size: [1.0, 0.68]
    trim: {edges: [left, right, top], margin: 0.05}
    guides:
      - rect: [0, 0, 1.0, 0.68]
    slots:
      - {id: left, box: [0.05, 0.28, 0.9, 0.35], align: [left, bottom], max: 2, gap: 0.05, hang: true}
      - {id: right, box: [0.05, 0.28, 0.9, 0.35], align: [right, bottom], max: 2, gap: 0.05, hang: true}

roles:
  fixture: bottom.left
  room: bottom.left
  scene: top.right
```

### Toggle Plate

The frame sits to the left of a toggle switch's opening. Its notch lines up with the opening, and the frame peels away after the icons are pressed down.

```yaml
id: toggle-plate-left
name: Toggle Plate, Left of Opening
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
  fixture: plate.row
  room: plate.row
```

### Fields

- **`schema`:** the version of the layout format.
- **`units`:** `in` or `mm`. All lengths use this unit except `tape`, which is always in millimeters. See [Units](#units).
- **`parts`:** one entry for each physical piece. A part with no icons isn't made.
- **`size`:** width and height. The origin is the top-left corner, with y pointing down.
- **`trim`:** what a trimmed [outer cut](#outer-cut) means for this part, in one of two forms:
  - **`edges` and `margin`:** the edges of a `rect` that can move in, and the space to leave around the icons. An edge stays where it is if any icons are aligned to it.
  - **`guides` and `max`:** a smaller set of guides, and the most icons it has room for. A label with more icons gets the full size.
- **`guides`:** a `rect` (`[x, y, width, height]`), a `circle` (`[x, y, radius]`) or an SVG `path`.
- **`slots`:**
  - **`box`:** `[x, y, width, height]`. The box's height is the icon size.
  - **`align`:** `left`, `center` or `right`, then `top`, `middle` or `bottom`.
  - **`max` and `gap`:** the most icons the slot holds, and the space between them.
  - **`hang`:** places ceiling fixtures at the top of the box, so a row reads like a room.
- **`roles`:** the slot each role fills. Roles that share a slot appear in the order `fixture`, `room`, `scene`. A role that isn't listed is left off.

Refer to a slot as `part.slot`, such as `top.right`. Slots can share space, as the left and right corners do above. Labelmaker reports an error when icons overlap or a slot has more than its maximum.

Layouts have no inheritance. To vary one, copy the file.

### Parts or Slots

Make something its own part only if it can be lined up without the others, such as a label for one button on a keypad. Parts without icons are skipped, so the remaining parts can't depend on them for position.

When positions depend on each other, use one part with several slots. An empty slot leaves blank material that keeps the others the right distance apart, and trimming moves only the outer edges.

### Outer Cut

The outer cut separates a label from the sheet and lines it up with the switch. It comes from the layout's guides. The options set it for every label, and an override or manual label can change it for one.

| Outer cut | Result |
|---|---|
| Full size (default) | Each part that has icons, at its whole size |
| Trimmed | A smaller outline, as the layout defines it |
| None | The icons alone, with no outline |

The layout decides what **trimmed** means, because only its author knows which edges line the label up. The Decora paddle moves its outline in around the icons and keeps the corner they're aligned to. The toggle plate switches to a narrower frame when there's one icon. If a part has no `trim`, choosing trimmed cuts it at full size.

**None** is for cutting the material apart by hand or placing the icons with transfer tape.

### Units

Choose the unit that matches the product. Decora dimensions are in inches and tape widths are in millimeters. Labelmaker converts lengths to millimeters on load using exactly 25.4 mm per inch. Messages and settings follow Home Assistant's unit system.

### Where Layouts Live

- **Built in:** `custom_components/labelmaker/layouts/`. The first three are the Decora paddle, the toggle plate and a round label.
- **Your own:** `/config/labelmaker/layouts/`. A layout with the same `id` as a built-in one replaces it.
- **Shared:** `layouts/community/` in this repository. Submit one with the layout issue form or a pull request. Each one comes with a preview image and a note saying what it was made with, such as vinyl or 24 mm tape.

## Icons

Icons come from [Material Design Icons](https://pictogrammers.com/library/mdi/) (MDI). Home Assistant's icon shapes live in its frontend, where an integration has no supported way to read them, so HA Labelmaker includes its own copy of the path data. It's about 800 KB compressed. MDI uses the Apache 2.0 license, and its license and notice are included.

Labelmaker tracks the MDI version used by Home Assistant's frontend. `scripts/update_icons.py` downloads that version and rebuilds the file. A weekly workflow runs it and opens a pull request when the version changes, and the new icons arrive with the next Labelmaker release.

Icon packs that load in the browser, such as custom brand icons, can't be used. A label with an icon Labelmaker doesn't have shows an error in place of a preview.

### Size and Weight

MDI pads each icon differently inside its 24-unit box, so Labelmaker measures the shape itself:

1. **Fit:** scale the shape to the slot's height, or to the same width if it's wider than it is tall.
2. **Balance:** shrink a heavy shape by the cube root of the reference ink over its ink, never below 80 percent. Ink is the filled area, and the reference is a third of the icon's square. Solid icons otherwise look larger than icons made of lines.

### Thin Shapes

An icon that looks fine on screen can have strokes or gaps too thin to make at its finished size. The limit belongs to the machine, so it depends on where the label is going:

- **Cutter:** the smallest feature the machine reports.
- **Printer:** the size of one printed dot.
- **Downloaded SVG:** a setting in the options, 0.9 mm (0.035 inch) by default.

Labelmaker measures the thinnest stroke and the thinnest gap in each finished label, after sizing, and compares them with the limit. A label under the limit shows a warning that names the icon and the measurement. `send` refuses it unless the call says to send it anyway. `export` returns the file with the warning.

To fix a warning, choose a different icon or a layout with a larger slot. The machine can adjust its movements or refuse the job. It never changes the design.

## SVG Convention

The SVG is the contract between HA Labelmaker and everything that makes a label.

- **Filled shapes are kept:** vinyl that stays, or ink. They use `fill-rule="evenodd"`, so holes are unambiguous.
- **Stroked shapes with no fill are guides.** A cutter cuts them and they're thrown away. A printer leaves them out.
- **Everything else is scrap.**
- **Size is real.** `width` and `height` are always in millimeters, and the `viewBox` uses the same units.
- **Each part is a group** with the part's `id`, so a cutter can place the parts separately.

Shapes are plain paths. The file uses no styles, clipping, text or transforms, because cutting software supports them unevenly.

## Entities and Actions

Each label has an image entity for its preview. Device labels appear on the device's page. Previews update when an area, entity, device, override or layout changes. If the label has an output, a button beside the preview sends it.

| Action | Behavior |
|---|---|
| `labelmaker.export` | Returns a download link for the selected labels as SVG or PNG files. Multiple files come in a ZIP archive. |
| `labelmaker.build` | Returns a download link for a one-off label made from the supplied layout and icons. It saves no label. |
| `labelmaker.send` | Sends the selected labels to their outputs. |
| `labelmaker.reload` | Reloads the layout files. |

`export` and `send` use Home Assistant's target picker to select a device, area or floor. `export` also reports each label's finished size so you can check the scale after import. It never sends a job.

Choose SVG or PNG in the `export` or `build` call. The default is PNG for tape layouts and SVG for all others. A label with text is available only as a PNG. If you name a printer, the PNG is the one it would print.

`export` and `build` return a signed, time-limited download link in the JSON response. HA Labelmaker serves the file with its media type (e.g., `image/svg+xml` or `application/zip`). A notification shows the link for calls made by hand. Scripts can request SVG text directly.

This call builds a one-off Decora label.

```yaml
action: labelmaker.build
data:
  layout: decora-paddle
  slots:
    bottom.left: [mdi:lamps, mdi:sofa]
response_variable: label
```

Rendering runs in a worker thread, outside Home Assistant's event loop. It uses Pillow, which Home Assistant already includes. Labelmaker installs no other packages.

## Outputs

Each output type has one module with a function that takes a label and returns a result or an error message.

### Adding an Output

Outputs are config subentries, added from HA Labelmaker's page:

| Kind | Settings | In Home Assistant |
|---|---|---|
| Printer | A printer that another integration has already set up, and its tape width | HA Labelmaker's entities are linked to the printer's existing device |
| Cutter | The machine's address | A new device |

### Choosing an Output

A label goes to the first of these that's set:

1. The output named in the `send` call.
2. The output set in the override or manual label.
3. The default for its kind of layout.

Tape layouts go only to printers. All other layouts go only to cutters. The first printer and cutter added become the defaults for their respective layouts. You can change either default in the options.

A single `send` call can include both kinds of labels. Labelmaker groups them by output.

### Printers

Labelmaker renders each part in a format the printer's integration accepts, then calls the action that integration provides.

The first is [Epson LabelWorks](https://github.com/eoleedi/ha-epson-labelworks), through `epson_labelworks.print_label`. The action scales an image to fit the tape width and the label length. It takes a PNG or JPEG. To print at actual size, Labelmaker sends a PNG that covers the full tape width and the exact `length_mm`, on a white background.

That integration supports the LW-600P. The plan is to contribute LW-PX800 support there using the [LW-PX900 library](https://github.com/jpeley/LW-PX900-Library-and-CLI) as a protocol reference.

A tape part specifies the tape width in millimeters and can use `auto` for its length. This example uses inches for `size`.

```yaml
parts:
  - id: label
    tape: 24             # always in millimeters
    size: [auto, 0.68]   # as long as its contents
```

Tape slots can hold text as well as icons, for labels such as a breaker's or a cable's. Only printers support text. Cutting text would require converting glyphs to paths.

The output refuses a part that's taller than the tape that's loaded or selected.

### Cutters

A cutter output posts the SVG to a machine on the network that handles the cutting. That machine is a separate project. Labelmaker uses two requests:

- **`GET /capabilities`** returns the smallest feature the machine can cut and its usable area. Labelmaker checks a label against both before sending it.
- **`POST /jobs`** takes the SVG, a name and a quantity. It returns a job ID, a status and a link to a preview.

The machine holds each job until someone standing at it picks a spot on the mat, traces the job with the blade up and starts the cut, all on the machine's own web page. Labelmaker never starts a cut.

### Other Cutters

Import the exported SVG into the cutter's software to place the design on the material and generate machine commands. For cutters that require a format such as HPGL, use a converter.

### Tracking Sent Labels

When an output accepts a label, Labelmaker stores a fingerprint of the design. A later change to the design marks the label out of date. Each output's sensor counts those labels and its button resends them.

For a cutter, acceptance means the job is queued. Labelmaker can't tell whether anyone cut or applied the label.

## Milestones

1. **Renderer:** the layout format, icon data, sizing, outer cuts, SVG and PNG. Tests compare the results with labels that have already been cut.
2. **Integration:** options, rules, image previews, the thin-shape check, `export` and `reload`.
3. **Overrides:** both subentry types and `build`.
4. **Printing:** tape layouts, the printer output, `send`, its buttons and tracking.
5. **Cutting:** the cutter output.

The LW-PX800 tests don't depend on HA Labelmaker and can happen at any time before the fourth milestone.

## To Verify

- **Linked entities:** that a preview on another integration's device survives a restart, a reload and that device's removal, on the oldest supported Home Assistant version.
- **Download links:** that a signed link in a notification downloads the file, in a browser and in the mobile apps.
- **SVG in cutting software:** that common programs import the file at its real size and cut the guides as well as the filled shapes.
- **LW-PX800:** its USB ID, whether it accepts the LW-PX900's commands, whether it prints over the network and its printable height on each tape.

## Open Questions

- **Fonts:** Printing text takes a font. Should HA Labelmaker include a font or use one the user supplies?
- **Default sizes:** Decora paddles vary by manufacturer. Should each size have its own layout, or should the options include a size setting?
- **LW-PX800 support:** If the Epson integration can't support the LW-PX800, should Labelmaker make an exception to its rule against printer protocols?
