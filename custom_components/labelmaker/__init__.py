"""The Labelmaker integration."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .decals import DecalManager, LabelmakerConfigEntry

PLATFORMS = [Platform.IMAGE]


async def async_setup_entry(hass: HomeAssistant, entry: LabelmakerConfigEntry) -> bool:
    """Choose the decals and add their previews."""
    manager = DecalManager(hass, entry)
    await manager.async_setup()
    entry.runtime_data = manager
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: LabelmakerConfigEntry) -> bool:
    """Remove the previews."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
