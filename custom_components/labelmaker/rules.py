"""Choose a device's icons from Home Assistant's registries."""

from __future__ import annotations

from collections.abc import Sequence

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import label_registry as lr

from .const import DOMAIN
from .render import Layout
from .render.layout import ROLES

# A device's controlled entity is the first of these it has.
_CONTROLS = ("light", "fan", "switch")
_SEVERAL_LIGHTS = "mdi:lightbulb-group"
_OUTLET = "mdi:power-socket-us"
_DEFAULT_ICONS = {
    "alarm_control_panel": "mdi:shield-home",
    "button": "mdi:gesture-tap-button",
    "camera": "mdi:cctv",
    "climate": "mdi:thermostat",
    "cover": "mdi:window-shutter",
    "event": "mdi:gesture-tap-button",
    "fan": "mdi:fan",
    "humidifier": "mdi:air-humidifier",
    "lawn_mower": "mdi:robot-mower",
    "light": "mdi:lightbulb",
    "lock": "mdi:lock",
    "media_player": "mdi:cast",
    "remote": "mdi:remote",
    "siren": "mdi:bullhorn",
    "switch": "mdi:lightbulb",
    "vacuum": "mdi:robot-vacuum",
    "valve": "mdi:valve",
    "water_heater": "mdi:water-boiler",
}


@callback
def async_choose_icons(
    hass: HomeAssistant,
    device: dr.AnyDeviceEntry,
    layout: Layout,
    custom_labels: Sequence[str],
) -> dict[str, list[str]]:
    """Return the icons for each of the layout's slots, in role order."""
    entities = _controls(hass, device)
    icons = {
        "main": _main_icon(entities, layout),
        "room": _room_icon(hass, device, entities),
        "custom": _custom_icons(hass, device, layout, custom_labels),
    }
    slots: dict[str, list[str]] = {}
    for name in ROLES:
        if (role := layout.roles.get(name)) and icons[name]:
            slots.setdefault(role.slot, []).extend(icons[name])
    return slots


def _controls(hass: HomeAssistant, device: dr.AnyDeviceEntry) -> list[er.RegistryEntry]:
    """Return the device's lights, fans or switches, or else its main entity.

    The device's main entity comes first when there are several.
    """
    entities = sorted(
        (
            entity
            for entity in er.async_entries_for_device(er.async_get(hass), device.id)
            if entity.platform != DOMAIN and entity.entity_category is None
        ),
        key=lambda entity: (entity.original_name is not None, entity.entity_id),
    )
    for domain in _CONTROLS:
        if found := [entity for entity in entities if entity.domain == domain]:
            return found
    return entities[:1]


def _main_icon(entities: list[er.RegistryEntry], layout: Layout) -> list[str]:
    """Return the entity's own icon, the layout's suggestion or a default."""
    if entities and entities[0].icon:
        return [entities[0].icon]
    if (role := layout.roles.get("main")) and role.suggest:
        return [role.suggest]
    if not entities:
        return []
    entity = entities[0]
    if entity.domain == "light" and len(entities) > 1:
        return [_SEVERAL_LIGHTS]
    if (
        entity.domain == "switch"
        and (entity.device_class or entity.original_device_class) == "outlet"
    ):
        return [_OUTLET]
    icon = _DEFAULT_ICONS.get(entity.domain)
    return [icon] if icon else []


def _room_icon(
    hass: HomeAssistant, device: dr.AnyDeviceEntry, entities: list[er.RegistryEntry]
) -> list[str]:
    """Return the entity's area icon if its area differs from the device's."""
    if not entities or entities[0].area_id is None:
        return []
    if entities[0].area_id == _device_area(hass, device):
        return []
    area = ar.async_get(hass).async_get_area(entities[0].area_id)
    return [area.icon] if area and area.icon else []


def _device_area(hass: HomeAssistant, device: dr.AnyDeviceEntry) -> str | None:
    """Return the device's area, or its parent device's."""
    if device.area_id is None and (
        parent_id := getattr(device, "parent_device_id", None)
    ):
        parent = dr.async_get(hass).async_get(parent_id)
        return parent.area_id if parent else None
    return device.area_id


def _custom_icons(
    hass: HomeAssistant,
    device: dr.AnyDeviceEntry,
    layout: Layout,
    custom_labels: Sequence[str],
) -> list[str]:
    """Return the icons of the device's custom labels."""
    role = layout.roles.get("custom")
    icons = []
    for label_id in custom_labels:
        label = lr.async_get(hass).async_get_label(label_id)
        if label and label_id in device.labels:
            icons.append(label.icon or (role.suggest if role else None))
    return [icon for icon in icons if icon]
