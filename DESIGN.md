# Labelmaker Design

Labelmaker is a Home Assistant integration that designs labels for the things Home Assistant knows about: wall switches, switch plates, remotes and buttons. It picks the icons from the device's entities and areas, arranges them in a layout and hands the result to a cutter, a printer or a file.

This document describes the planned design. Nothing here is built yet. [Milestones](#milestones) gives the order, and [To Verify](#to-verify) lists what hasn't been tested.

## Scope

Labelmaker decides what a label says and where each shape goes. The machine that makes the label, or the software that drives it, decides how to make it.

| Labelmaker | Cutter or printer |
|---|---|
| Which devices get a label | Blade offset, overshoot and cut order |
| Which icons, and their order | Where the label goes on the mat |
| Sizes, margins, alignment and visual weight | Printer protocol, USB and network connections |
| SVG and PNG output | Retries, calibration and cutting the tape |

This split has two results:

- A label works with any cutter that has software to import an SVG.
- Labelmaker contains no printer protocols. Each printer's own integration supplies them.

Cutter code lives in a separate Python package, described in [Cutter Files](#cutter-files). Labelmaker uses it only to write a file for a cutter that isn't on the network.

## Terms

- **Label:** the design for one device or manual entry.
- **Layout:** a YAML file that describes a kind of label: its pieces, guides and slots. The word "template" is reserved for Home Assistant's Jinja templates.
- **Part:** one physical piece of a label. A Decora label has two, one for each half of the paddle.
- **Slot:** a named place in a part that holds icons.
- **Guide:** an outline that is cut but not kept, such as a weeding box or an alignment frame.
- **Role:** the reason an icon is on a label: `fixture`, `room` or `scene`.
- **Output:** somewhere a finished label can go: a printer, a cutter or a file.

"Label" by itself always means the physical label in this document. Home Assistant's own tagging feature is called a "Home Assistant label."

## How a Label Is Made

1. **Select** the devices that carry the chosen Home Assistant label, plus the manual entries.
2. **Apply the rules** to turn each device's entities and areas into roles with icons.
3. **Apply the override,** if the device has one.
4. **Place** the icons in the layout's slots.
5. **Render** the result as an SVG, then as a PNG for previews and printers.
6. **Send** it to an output when someone chooses to.

Steps 4 and 5 are plain Python with no Home Assistant imports, so they can be tested on their own.

## Selecting Devices

Home Assistant doesn't record that a device is mounted on a wall, and choosing every device with a light would include bulbs and lamps. Devices are opted in with a Home Assistant label, chosen in Labelmaker's options (e.g., `wall-switch`). The options also set the default layout.

Each device has one label. A remote with several buttons uses a layout with several parts.

## Rules

| Role | Shown when | Icon |
|---|---|---|
| `fixture` | Always | The icon set on the light, fan or switch entity, then a default for its domain |
| `room` | The entity's area differs from the device's area | The area's icon |
| `scene` | The device has the Home Assistant label chosen for scene switches | `mdi:palette` |

**The room rule** uses two areas Home Assistant already stores. The device's area is where the switch is mounted. The entity's area, when it's set separately, is where the light is. An entity with no area of its own inherits the device's, so no room icon appears.

**Fixture icons** come from the entity registry, which holds an icon only if someone set one. An entity that shows the standard icon for its domain has nothing stored, so Labelmaker supplies the default: `lightbulb` for lights, `fan` for fans and `power-socket-us` for switches.

Choosing between several fixtures is a judgment call, so the rules don't attempt it. A device with more than one light gets `lightbulb-group`, and an override can replace it.

## Overrides and Manual Labels

Both are [config subentries](https://developers.home-assistant.io/blog/2025/02/16/config-subentries), added from Labelmaker's page in **Settings > Devices & services**.

- **An override** changes the label for one device.
- **A manual label** describes something with no device, such as an ordinary switch.

They share these fields:

| Field | Meaning |
|---|---|
| Layout | Replaces the default layout |
| Controlled entity | The light, fan or outlet the switch operates, when it isn't the switch's own. The rules use this entity's icon and area |
| Room | Automatic, always or never |
| Slots | For each slot: automatic, empty or a list of icons |
| Output | Replaces the default output |
| Skip | Leaves the device without a label (overrides only) |

A slot override replaces everything the rules put in that slot. For example, a garage mark in the top-left corner of one switch is a slot override and takes no new code.

When an override's device is removed, Labelmaker raises a repair issue and keeps the override until someone deletes it.

## Layouts

A layout is data: geometry and named slots. It contains no code, no Jinja and no instructions for a particular machine, so installing someone else's layout can't run anything. Labelmaker checks every layout when it loads and reports the file and field for anything it rejects.

Layouts don't say which devices they fit. The options and overrides decide that, so two layouts can never claim the same device.

### Decora Paddle

```yaml
id: decora-paddle
name: Decora Paddle
schema: 1
units: in

parts:
  - id: top
    size: [1.0, 0.68]
    guides:
      - rect: [0, 0, 1.0, 0.68]
    slots:
      - {id: left, box: [0.05, 0.05, 0.9, 0.35], align: [left, middle], max: 2, gap: 0.05}
      - {id: right, box: [0.05, 0.05, 0.9, 0.35], align: [right, middle], max: 2, gap: 0.05}

  - id: bottom
    size: [1.0, 0.68]
    trim: {edge: top, margin: 0.05}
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
    slots:
      - {id: row, box: [0.175, 0.41875, 0.75, 0.35], align: [right, bottom], max: 2, gap: 0.05, hang: true}

roles:
  fixture: plate.row
  room: plate.row
```

### Fields

- **`schema`:** the version of the layout format.
- **`units`:** `in` or `mm`. Every number in the file uses it, except `tape`, which is always in millimeters. See [Units](#units).
- **`parts`:** one entry for each physical piece. A part with no icons isn't made.
- **`size`:** width and height. The origin is the top-left corner, with y pointing down.
- **`trim`:** moves one edge in to the nearest slot in use, plus a margin. Guides are clipped to match.
- **`guides`:** a `rect` (`[x, y, width, height]`), a `circle` (`[x, y, radius]`) or an SVG `path`.
- **`slots`:**
  - **`box`:** `[x, y, width, height]`. The box's height is the icon size.
  - **`align`:** `left`, `center` or `right`, then `top`, `middle` or `bottom`.
  - **`max` and `gap`:** the most icons the slot holds, and the space between them.
  - **`hang`:** places ceiling fixtures at the top of the box, so a row reads like a room.
- **`roles`:** the slot each role fills. Roles that share a slot appear in the order `fixture`, `room`, `scene`. A role that isn't listed is left off.

Slots refer to each other as `part.slot`, such as `top.right`. Slots can share space, as the left and right corners do above. Labelmaker reports an error when icons overlap or a slot has more than its maximum.

Layouts have no inheritance. To vary one, copy the file.

### Units

- **Each layout chooses its own units,** so its numbers match the product it fits. Decora is an inch standard, and tape is sold in millimeters.
- **Labelmaker works in millimeters.** It converts a layout when it loads. An inch is exactly 25.4 mm, so the conversion loses nothing.
- **Messages and settings follow Home Assistant's unit system.** Labelmaker has no units option of its own.

### Where Layouts Live

- **Built in:** `custom_components/labelmaker/layouts/`. The first three are the Decora paddle, the toggle plate and a round label.
- **Your own:** `/config/labelmaker/layouts/`. A layout with the same `id` as a built-in one replaces it.
- **Shared:** `layouts/community/` in this repository, by pull request. Each one comes with a preview image and a note saying what it was made with, such as vinyl or 24 mm tape.

## Icons

Icons come from [Material Design Icons](https://pictogrammers.com/library/mdi/) (MDI). Home Assistant's icon shapes live in its frontend, where an integration has no supported way to read them, so Labelmaker includes its own copy of the path data. It's about 800 KB compressed. MDI uses the Apache 2.0 license, and its license and notice are included.

The copy is pinned to the MDI version Home Assistant's frontend uses, so every icon in the icon picker is available. `scripts/update_icons.py` downloads that version and rebuilds the file. A weekly workflow runs it and opens a pull request when the version changes, and the new icons arrive with the next Labelmaker release.

Icon packs that load in the browser, such as custom brand icons, can't be used. A label with an icon Labelmaker doesn't have shows an error in place of a preview.

### Size and Weight

MDI pads each icon differently inside its 24-unit box, so Labelmaker measures the shape itself:

1. **Fit:** scale the shape to the slot's height, or to the same width if it's wider than it is tall.
2. **Balance:** shrink a heavy shape by the cube root of the reference ink over its ink, never below 80 percent. Ink is the filled area, and the reference is a third of the icon's square. Solid icons otherwise look larger than icons made of lines.

### Thin Shapes

An icon that looks fine on screen can have strokes or gaps too thin to make at its finished size. The limit belongs to the machine, so each output has its own:

- **Cutter:** the smallest feature the machine reports.
- **Printer:** the size of one printed dot.
- **File:** a number set for the machine the file is for, 0.9 mm (0.035 inch) by default.

Labelmaker measures the thinnest stroke and the thinnest gap in each finished label, after sizing, and compares them with the output's limit. A label under the limit shows a warning that names the icon and the measurement. `send` refuses it unless the call says to send it anyway. `export` returns the file with the warning.

The two sides fix different problems:

- **Labelmaker changes the design.** A shape that's too thin gets a larger size or a different icon, and a person makes that choice.
- **The machine changes its movements,** such as its blade compensation and cut order. It makes the shape it's given or refuses it, and never alters it.

## SVG Convention

The SVG is the contract between Labelmaker and everything that makes a label.

- **Filled shapes are kept:** vinyl that stays, or ink. They use `fill-rule="evenodd"`, so holes are unambiguous.
- **Stroked shapes with no fill are guides.** A cutter cuts them and they're thrown away. A printer leaves them out.
- **Everything else is scrap.**
- **Size is real.** `width` and `height` are always in millimeters, and the `viewBox` uses the same units.
- **Each part is a group** with the part's `id`, so a cutter can place the parts separately.

Shapes are plain paths. The file uses no styles, clipping, text or transforms, because cutting software supports them unevenly.

## Entities and Actions

**Each label has an image entity** that shows its preview. For a device, the entity is linked to that device, so the preview appears on the switch's own device page. A preview updates when an area, entity, device, override or layout changes.

**A label whose output is a printer or cutter also has a button** that sends it. The button sits beside the preview, so sending one label takes no action call.

| Action | Does |
|---|---|
| `labelmaker.export` | Returns a download link for the targeted labels, as SVG, PNG or HPGL: one file, or a zip file for several |
| `labelmaker.build` | Returns a download link for a layout and icons given in the call; nothing is saved |
| `labelmaker.send` | Sends the targeted labels to an output |
| `labelmaker.reload` | Reads the layout files again |

`export` never sends anything to a machine. It works with no outputs set up, using the default limit for files. Naming an output makes the file for that machine: its limit is checked, and a printer's file is the same PNG that `send` would print.

`export` and `send` use Home Assistant's target picker, so one call can cover a device, an area or a floor.

An action's response is JSON, so it can't hold a file. The link is served by Labelmaker with the file's own type (e.g., `image/svg+xml` or `application/zip`) and is signed, so it works in a browser for a limited time. Both actions can also return the SVG as text, for scripts. A notification shows the link when the action is run by hand.

A one-off label looks like this:

```yaml
action: labelmaker.build
data:
  layout: decora-paddle
  slots:
    bottom.left: [mdi:lamps, mdi:sofa]
response_variable: label
```

Rendering runs in a worker thread, outside Home Assistant's event loop. It uses Pillow, which Home Assistant already includes. The only package Labelmaker installs is the one for cutter files.

## Outputs

An output is a machine or a file format that labels can go to. Each kind is one module with one function: it takes a label and returns a result or an error message.

### Adding an Output

Outputs are config subentries, added from Labelmaker's page:

| Kind | Settings | In Home Assistant |
|---|---|---|
| Printer | A printer that another integration has already set up, and its tape width | Labelmaker's entities are linked to the printer's existing device |
| Cutter | The machine's address | A new device |
| File | A name, a format (SVG, PNG or HPGL) and a limit for thin shapes | No device |

A printer or cutter gets two entities: a sensor that counts its out-of-date labels and a button that sends them.

### Choosing an Output

A label goes to the first of these that's set:

1. The output named in the `send` or `export` call.
2. The output in the label's override or manual entry.
3. The default for its kind of layout.

A layout with `tape` can go only to a printer or a file. A layout without it can go only to a cutter or a file. The options hold one default for each kind, and the first printer and the first cutter added become the defaults. With one of each, every label finds its machine without a choice.

One `send` call can include both kinds. Labelmaker sorts the labels by output and sends each group to its machine.

### Printers

Labelmaker renders each part as a PNG at the printer's resolution, then calls an action that the printer's integration provides.

The first is [Epson LabelWorks](https://github.com/eoleedi/ha-epson-labelworks), through `epson_labelworks.print_label`. The action scales an image to fit the tape width and the label length. To print at actual size, the PNG covers the full tape width and the exact `length_mm`, on a white background.

That integration supports the LW-600P. Support for the LW-PX800 belongs there as a contribution, with the [LW-PX900 library](https://github.com/jpeley/LW-PX900-Library-and-CLI) as a reference for the protocol. If that isn't possible, Labelmaker can include a PX800 output of its own.

Tape layouts add two fields to a part:

```yaml
parts:
  - id: label
    tape: 24             # always in millimeters
    size: [auto, 0.68]   # as long as its contents
```

Tape slots can hold text as well as icons, for labels such as a breaker's or a cable's. Text is for printers only: cutting it takes the font's outlines, which is separate work.

The output refuses a part that's taller than the tape that's loaded or selected.

### Cutters

A cutter output posts the SVG to a machine on the network that handles the cutting. That machine is a separate project. Labelmaker uses two requests:

- **`GET /capabilities`** returns the smallest feature the machine can cut and its usable area. Labelmaker checks a label against both before sending it.
- **`POST /jobs`** takes the SVG, a name and a quantity. It returns a job ID, a status and a link to a preview.

The machine holds each job until someone standing at it picks a spot on the mat, traces the job with the blade up and starts the cut, all on the machine's own web page. Labelmaker never starts a cut.

### Files

A file output describes a machine Labelmaker can't reach, such as a cutter that only works with its maker's software. It has a name, a format and a limit for thin shapes. `labelmaker.export` uses it, and there's nothing to send.

### Cutter Files

A cutter that takes HPGL, such as the VEVOR Smart series, can be used without a networked machine. Its file output has the HPGL format and a cutter profile, and the export is a job ready to send to the cutter from any computer connected to it.

- **The profile** holds what's specific to a model: units, blade offset, smallest feature, the part of the mat it can reach and where the head parks.
- **Placement** is part of the job, because HPGL positions are absolute. The export call takes a starting position on the mat and arranges the labels from there, with space between them. It refuses a job that goes outside the profile's reach.
- **Each export is a zip file with two jobs:** a trace, which follows the edges of the work with the blade up, and the cut.

The conversion from SVG to HPGL is a separate Python package. The networked cutter uses the same package, so both produce the same cuts. The first profile is the VEVOR Smart 2. Other models in the series get a profile after someone has tested one.

### Tracking What's Been Made

Labelmaker stores a fingerprint of each label's design when the label is sent. If the design changes later, such as after an area gets a new icon, the label is marked out of date. A user can then find and send every label that no longer matches the house.

## Milestones

1. **Renderer:** the layout format, icon data, sizing, SVG and PNG. Tests compare the results with labels that have already been cut.
2. **Integration:** options, rules, image previews, the thin-shape check, `export` and `reload`.
3. **Overrides:** both subentry types and `build`.
4. **Printing:** tape layouts, the printer output, `send`, its buttons and tracking.
5. **Cutting:** the cutter package and HPGL files, then the cutter output.

The LW-PX800 tests don't depend on Labelmaker and can happen at any time before the fourth milestone.

## To Verify

- **Linked entities:** that a preview on another integration's device survives a restart, a reload and that device's removal, on the oldest supported Home Assistant version.
- **Download links:** that a signed link in a notification downloads the file, in a browser and in the mobile apps.
- **SVG size in cutting software:** that Cricut Design Space and Silhouette Studio import the file at its real size and keep the guides apart from the filled shapes.
- **LW-PX800:** its USB ID, whether it accepts the LW-PX900's commands, whether it prints over the network and its printable height on each tape.

## Open Questions

- **Fonts:** Printing text takes a font. The choice is one font included with Labelmaker or the user's own.
- **Default sizes:** Decora paddles vary by manufacturer. The choice is one layout for each size or a size setting in the options.
