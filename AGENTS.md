# Instructions for AI Coding Agents

Labelmaker is a Home Assistant custom component. Its domain is `labelmaker`, and its code is in `custom_components/labelmaker/`. [DEVELOPMENT.md](DEVELOPMENT.md) has the full guide.

## Commands

Set up the environment once:

```bash
uv venv
source .venv/bin/activate
uv pip install -e .[dev]
```

Run these before every commit. CI runs the same checks:

```bash
ruff check .
ruff format --check .
uvx yamllint .
pytest
```

## Adding Code

- **Platforms and features:** generate them with `python scripts/scaffold.py <name>`, then edit the result. `python scripts/scaffold.py --list` shows what's available. Run the `entity` scaffold first if the component has several platforms.
- **Overwriting:** `--force` replaces a file and any changes in it.
- **Event loop:** use async libraries. Run blocking code with `hass.async_add_executor_job`.
- **Text:** keep `strings.json` and `translations/en.json` identical.
- **Requirements:** list packages the component needs in `manifest.json`, with exact versions. `pyproject.toml` is for development only.
- **Tests:** add one for each change. Use made-up data, never a real token, address or device.

## Releases

Release only when asked. Set `version` in `manifest.json`, then tag the commit with the same bare number (e.g., `1.2.0`, not `v1.2.0`).

## Template

This component was made from [copier-ha-component](https://github.com/merichar/copier-ha-component). `copier update --trust` brings in the template's changes. Don't edit `.copier-answers.yml` by hand.
