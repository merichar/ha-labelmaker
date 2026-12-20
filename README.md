<h1 align="center">
  <img src="https://raw.githubusercontent.com/merichar/ha-labelmaker/main/images/wordmark.svg" alt="Labelmaker" width="480">
</h1>

<p align="center">
  Icon decals for switches, receptacles and anything else in the house,<br>
  drawn from your Home Assistant devices.
</p>

<p align="center">
  <a href="https://github.com/merichar/ha-labelmaker/releases"><img src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fmerichar%2Fha-labelmaker%2Fmain%2Fcustom_components%2Flabelmaker%2Fmanifest.json&amp;query=%24.version&amp;label=version&amp;color=blue&amp;style=flat-square" alt="Version"></a>
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=merichar&amp;repository=ha-labelmaker&amp;category=integration"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5?style=flat-square" alt="HACS"></a>
  <a href="https://github.com/merichar/ha-labelmaker/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/merichar/ha-labelmaker/ci.yml?branch=main&amp;label=CI&amp;style=flat-square" alt="CI"></a>
  <a href="https://github.com/merichar/ha-labelmaker/actions/workflows/validate.yml"><img src="https://img.shields.io/github/actions/workflow/status/merichar/ha-labelmaker/validate.yml?branch=main&amp;label=Validate&amp;style=flat-square" alt="Validate"></a>
</p>

---

## Features

Labelmaker is in development. This part works now:

- **Device decals:** choose layouts, then add a layout's label to a device. Its icons come from the device's main entity, area and labels.
- **Previews:** each decal appears as an image on its device's page and updates when the device's icons, area or labels change.
- **Decal files:** `scripts/render.py` makes a real-size SVG or PNG from a layout and a list of Material Design Icons.
- **Layouts:** the Inovelli Blue, the Lutron Aurora and a toggle switch plate are included. You can write your own or [submit one](https://github.com/merichar/ha-labelmaker/issues/new?template=layout.yml).

Changing a single device's decal, exporting from Home Assistant, printing and cutting are planned. The [design document](DESIGN.md) describes them.

## Installation

Choose one of the following:

### Option A: HACS Default Repository

Once this component is accepted into the HACS default repository, you can install it directly:

1. Ensure [HACS](https://hacs.xyz/) is installed
2. In Home Assistant, go to HACS -> Integrations
3. Click "+ Explore & Download Repositories"
4. Search for "Labelmaker"
5. Click "Download"
6. Restart Home Assistant

### Option B: HACS Custom Repository

Use this method for any component, whether or not it's in the HACS default repository.

1. Ensure [HACS](https://hacs.xyz/) is installed
2. In Home Assistant, go to HACS -> Integrations
3. Click the three dots menu (top right) -> Custom repositories
4. Add this repository: `https://github.com/merichar/ha-labelmaker`
5. Category: Integration
6. Click "Add"
7. Click "Labelmaker" in the list
8. Click "Download"
9. Restart Home Assistant

### Option C: Manual Installation

1. Download the latest release from [GitHub](https://github.com/merichar/ha-labelmaker/releases)
2. Extract the zip file
3. Copy the `custom_components/labelmaker` directory to your Home Assistant's `custom_components` directory:
   ```
   <config>/custom_components/labelmaker/
   ```
   Where `<config>` is your Home Assistant configuration directory (the one with `configuration.yaml`)
4. Restart Home Assistant

## Configuration


### UI Configuration

1. Go to Settings -> Devices & Services
2. Click "+ Add Integration"
3. Search for "Labelmaker"
4. Choose your layouts, then a label for each one
5. Add a layout's label to each device that gets a decal

To change the layouts, their labels or the labels with custom icons later, select Configure on Labelmaker's page.


## Support

- [Report an issue](https://github.com/merichar/ha-labelmaker/issues)
- [View documentation](https://github.com/merichar/ha-labelmaker)

## Development

Want to contribute? See [DEVELOPMENT.md](DEVELOPMENT.md) for development setup and guidelines.

This component was made from [copier-ha-component](https://github.com/merichar/copier-ha-component), a Copier template for Home Assistant components.

## License


This project is licensed under the MIT License: See the [LICENSE](LICENSE) file for details.
