"""Find the layouts that come with Labelmaker and the user's own."""

from __future__ import annotations

from pathlib import Path

from homeassistant.core import HomeAssistant

from .const import DOMAIN, LOGGER
from .render import Layout, LayoutError, load_layout

BUILT_IN = Path(__file__).parent / "layouts"


def _load(folders: list[Path]) -> dict[str, Layout]:
    """Load every layout by ID. A later folder replaces an earlier one's layouts."""
    layouts: dict[str, Layout] = {}
    for folder in folders:
        for file in sorted([*folder.glob("*.yaml"), *folder.glob("*.yml")]):
            try:
                layout = load_layout(file)
            except LayoutError as err:
                LOGGER.error("Skipping a layout. %s", err)
                continue
            layouts[layout.id] = layout
    return layouts


async def async_load_layouts(hass: HomeAssistant) -> dict[str, Layout]:
    """Return the built-in layouts and the ones in the configuration folder."""
    folders = [BUILT_IN, Path(hass.config.path(DOMAIN, "layouts"))]
    return await hass.async_add_executor_job(_load, folders)
