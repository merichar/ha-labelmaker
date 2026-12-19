"""Test Labelmaker component setup and initialization."""

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

DOMAIN = "labelmaker"


async def test_setup_entry(hass: HomeAssistant) -> None:
    """Test setting up entry."""
    entry = MockConfigEntry(domain=DOMAIN, title="Test", data={"name": "Test"})
    entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_unload_entry(hass: HomeAssistant) -> None:
    """Test unloading entry."""
    entry = MockConfigEntry(domain=DOMAIN, title="Test", data={"name": "Test"})
    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert await hass.config_entries.async_unload(entry.entry_id)
