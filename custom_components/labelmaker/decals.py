"""Keep a decal for every device that has a layout's label."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers import label_registry as lr
from homeassistant.helpers.debounce import Debouncer

from .const import (
    CONF_CUSTOM_LABELS,
    CONF_LABEL,
    CONF_LAYOUT,
    CONF_LAYOUTS,
    DOMAIN,
    LOGGER,
)
from .layouts import async_load_layouts
from .render import (
    Decal,
    DecalError,
    DecalSize,
    IconSet,
    Layout,
    build_decal,
    load_icons,
)
from .rules import async_choose_icons

type LabelmakerConfigEntry = ConfigEntry[DecalManager]

_REGISTRY_EVENTS = (
    ar.EVENT_AREA_REGISTRY_UPDATED,
    dr.EVENT_DEVICE_REGISTRY_UPDATED,
    er.EVENT_ENTITY_REGISTRY_UPDATED,
    lr.EVENT_LABEL_REGISTRY_UPDATED,
)
_UPDATE_DELAY = 0.5


@dataclass(frozen=True)
class DecalSpec:
    """Everything that determines a device's decal."""

    device_id: str
    layout: Layout
    slots: dict[str, list[str]] = field(hash=False)


class DecalManager:
    """Choose each device's decal and tell the entities when one changes."""

    def __init__(self, hass: HomeAssistant, entry: LabelmakerConfigEntry) -> None:
        """Keep the config entry."""
        self.hass = hass
        self.entry = entry
        self.specs: dict[str, DecalSpec] = {}
        self._layouts: dict[str, Layout] = {}
        self._icons: IconSet | None = None
        self._listeners: list[Callable[[], None]] = []
        self._debouncer = Debouncer(
            hass,
            LOGGER,
            cooldown=_UPDATE_DELAY,
            immediate=False,
            function=self.async_update,
        )

    async def async_setup(self) -> None:
        """Load the layouts and icons, choose the decals and watch for changes."""
        self._layouts = await async_load_layouts(self.hass)
        self._icons = await self.hass.async_add_executor_job(load_icons)
        self.async_update()
        for event in _REGISTRY_EVENTS:
            self.entry.async_on_unload(
                self.hass.bus.async_listen(event, self._async_registry_updated)
            )
        self.entry.async_on_unload(self._debouncer.async_shutdown)

    @callback
    def async_add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Call a function after every update. Return a function to stop."""
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    @callback
    def _async_registry_updated(self, event: Event[Any]) -> None:
        """Schedule an update after areas, devices, entities or labels change."""
        self._debouncer.async_schedule_call()

    @callback
    def async_update(self) -> None:
        """Choose the decal for every device with a layout's label."""
        options = self.entry.options
        devices = dr.async_get(self.hass)
        specs: dict[str, DecalSpec] = {}
        for item in options.get(CONF_LAYOUTS, []):
            if not (layout := self._layouts.get(item[CONF_LAYOUT])):
                continue
            for device in dr.async_entries_for_label(devices, item[CONF_LABEL]):
                if device.id in specs or device.disabled_by:
                    continue
                specs[device.id] = DecalSpec(
                    device.id,
                    layout,
                    async_choose_icons(
                        self.hass, device, layout, options.get(CONF_CUSTOM_LABELS, [])
                    ),
                )
        for device_id in self.specs.keys() - specs.keys():
            self.async_report(device_id, None)
        self.specs = specs
        self._async_check_layouts()
        for listener in list(self._listeners):
            listener()

    @callback
    def _async_check_layouts(self) -> None:
        """Report layouts that were chosen but can't be found."""
        for item in self.entry.options.get(CONF_LAYOUTS, []):
            layout_id = item[CONF_LAYOUT]
            if layout_id in self._layouts:
                ir.async_delete_issue(self.hass, DOMAIN, f"layout_{layout_id}")
            else:
                ir.async_create_issue(
                    self.hass,
                    DOMAIN,
                    f"layout_{layout_id}",
                    is_fixable=False,
                    severity=ir.IssueSeverity.ERROR,
                    translation_key="missing_layout",
                    translation_placeholders={"layout": layout_id},
                )

    def build(
        self,
        spec: DecalSpec,
        size: DecalSize = DecalSize.FULL,
        outline: bool = True,
    ) -> Decal:
        """Build a decal. Run this in a worker thread."""
        if self._icons is None:
            raise DecalError("The icons aren't loaded")
        return build_decal(spec.layout, spec.slots, self._icons, size, outline)

    @callback
    def async_report(self, device_id: str, error: str | None) -> None:
        """Show or clear a repair issue for a decal that can't be made."""
        if error is None:
            ir.async_delete_issue(self.hass, DOMAIN, f"decal_{device_id}")
            return
        device = dr.async_get(self.hass).async_get(device_id)
        name = (device.name_by_user or device.name) if device else None
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            f"decal_{device_id}",
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="decal_error",
            translation_placeholders={"device": name or device_id, "error": error},
        )
