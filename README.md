# Labelmaker

![CI](https://github.com/merichar/ha-labelmaker/actions/workflows/ci.yml/badge.svg)
![Validate](https://github.com/merichar/ha-labelmaker/actions/workflows/validate.yml/badge.svg)

Home Assistant custom component for Labelmaker.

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
4. Follow the configuration steps



## Features

<!-- TODO: Update this section before first release -->

## Support

- [Report an issue](https://github.com/merichar/ha-labelmaker/issues)
- [View documentation](https://github.com/merichar/ha-labelmaker)

## Development

Want to contribute? See [DEVELOPMENT.md](DEVELOPMENT.md) for development setup and guidelines.

## License


This project is licensed under the MIT License: See the [LICENSE](LICENSE) file for details.
