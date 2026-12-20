"""Preview each device's decal as an image."""

from __future__ import annotations

from typing import Any

from homeassistant.components.image import ImageEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .decals import DecalManager, DecalSpec, LabelmakerConfigEntry
from .render import DecalError, render_png


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LabelmakerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add a preview for every decal, and follow devices that gain or lose one."""
    manager = entry.runtime_data
    added: set[str] = set()

    @callback
    def update() -> None:
        registry = er.async_get(hass)
        current = set(manager.specs)
        for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
            if entity.domain == "image" and entity.unique_id not in current:
                registry.async_remove(entity.entity_id)
        new = current - added
        added.clear()
        added.update(current)
        async_add_entities(DecalImage(hass, manager, device_id) for device_id in new)

    update()
    entry.async_on_unload(manager.async_add_listener(update))


class DecalImage(ImageEntity):
    """A preview of one device's decal, shown on that device's page."""

    _attr_content_type = "image/png"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_has_entity_name = True
    _attr_translation_key = "decal"

    def __init__(
        self, hass: HomeAssistant, manager: DecalManager, device_id: str
    ) -> None:
        """Link the preview to the device."""
        super().__init__(hass)
        self._manager = manager
        self._device_id = device_id
        self._spec: DecalSpec | None = None
        self._png: bytes | None = None
        self._attr_unique_id = device_id
        self.device_entry = dr.async_get(hass).async_get(device_id)

    async def async_added_to_hass(self) -> None:
        """Draw the decal, then again whenever it changes."""
        self.async_on_remove(self._manager.async_add_listener(self._async_changed))
        await self._async_draw()

    @callback
    def _async_changed(self) -> None:
        """Draw the decal if its layout, icons or settings changed."""
        spec = self._manager.specs.get(self._device_id)
        if spec and spec != self._spec:
            self.hass.async_create_task(self._async_redraw())

    async def _async_redraw(self) -> None:
        """Draw the decal and update the state."""
        await self._async_draw()
        self.async_write_ha_state()

    async def _async_draw(self) -> None:
        """Draw the current decal, or report why it can't be made."""
        spec = self._manager.specs.get(self._device_id)
        if spec is None:
            return
        self._spec = spec
        error = png = None
        try:
            png = await self.hass.async_add_executor_job(self._render, spec)
        except DecalError as err:
            error = str(err)
        if spec is not self._spec:
            return
        self._png = png
        self._attr_available = png is not None
        self._attr_image_last_updated = dt_util.utcnow()
        self._attr_extra_state_attributes = _attributes(spec)
        self._manager.async_report(self._device_id, error)

    def _render(self, spec: DecalSpec) -> bytes:
        """Return the decal as a PNG with its guides."""
        return render_png(self._manager.build(spec), guides=True)

    async def async_image(self) -> bytes | None:
        """Return the preview."""
        return self._png


def _attributes(spec: DecalSpec) -> dict[str, Any]:
    """Describe the decal in the entity's attributes."""
    return {
        "layout": spec.layout.name,
        "icons": [icon for icons in spec.slots.values() for icon in icons],
    }
