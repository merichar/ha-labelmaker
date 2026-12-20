"""Test setup, icon rules and previews in Home Assistant."""

from __future__ import annotations

from http import HTTPStatus
from typing import Any

import pytest
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers import label_registry as lr
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.labelmaker.config_flow import NEW_LABEL
from custom_components.labelmaker.const import DOMAIN
from custom_components.labelmaker.decals import DecalManager


@pytest.fixture
def other(hass: HomeAssistant) -> MockConfigEntry:
    """Return another integration's config entry."""
    entry = MockConfigEntry(domain="buggy", title="Buggy")
    entry.add_to_hass(hass)
    return entry


def add_device(
    hass: HomeAssistant,
    other: MockConfigEntry,
    name: str = "Porch",
    domains: tuple[str, ...] = ("light",),
    labels: set[str] | None = None,
    **entity: Any,
) -> dr.DeviceEntry:
    """Add a device that belongs to the other integration."""
    devices = dr.async_get(hass)
    device = devices.async_get_or_create(
        config_entry_id=other.entry_id, identifiers={("buggy", name)}, name=name
    )
    for number, domain in enumerate(domains):
        er.async_get(hass).async_get_or_create(
            domain,
            "buggy",
            f"{name}{number}",
            config_entry=other,
            device_id=device.id,
            **entity,
        )
    updated = devices.async_update_device(device.id, labels=labels or set())
    assert isinstance(updated, dr.DeviceEntry)
    return updated


async def setup(
    hass: HomeAssistant, layout: str = "inovelli-blue", **options: Any
) -> MockConfigEntry:
    """Set up Labelmaker with one layout, on the label "decal"."""
    if not lr.async_get(hass).async_get_label("decal"):
        lr.async_get(hass).async_create("decal")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Labelmaker",
        options={"layouts": [{"layout": layout, "label": "decal"}], **options},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def update(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Apply registry changes without waiting for the delay."""
    manager: DecalManager = entry.runtime_data
    manager.async_update()
    await hass.async_block_till_done()


def light_id(hass: HomeAssistant, name: str) -> str:
    """Return the entity ID of a device's first light."""
    entity_id = er.async_get(hass).async_get_entity_id("light", "buggy", f"{name}0")
    assert entity_id
    return entity_id


def preview(hass: HomeAssistant, device: dr.DeviceEntry) -> str | None:
    """Return the entity ID of a device's preview."""
    return er.async_get(hass).async_get_entity_id("image", DOMAIN, device.id)


def icons(hass: HomeAssistant, device: dr.DeviceEntry) -> list[str]:
    """Return the icons in a device's preview."""
    entity_id = preview(hass, device)
    assert entity_id
    state = hass.states.get(entity_id)
    assert state
    result: list[str] = state.attributes["icons"]
    return result


async def test_preview_on_another_integrations_device(
    hass: HomeAssistant, other: MockConfigEntry, hass_client: Any, caplog: Any
) -> None:
    """Link the preview to the device without taking the device over."""
    device = add_device(hass, other, labels={"decal"})
    entry = await setup(hass)
    entity_id = preview(hass, device)
    assert entity_id
    entity = er.async_get(hass).async_get(entity_id)
    assert entity and entity.device_id == device.id
    devices = dr.async_entries_for_config_entry(dr.async_get(hass), other.entry_id)
    assert [item.id for item in devices] == [device.id]
    assert not dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)

    client = await hass_client()
    response = await client.get(f"/api/image_proxy/{entity_id}")
    assert response.status == HTTPStatus.OK
    assert (await response.read()).startswith(b"\x89PNG")

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert dr.async_get(hass).async_get(device.id)
    assert preview(hass, device) is None
    assert "attempts to" not in caplog.text
    assert "ERROR" not in caplog.text


async def test_follows_the_label(hass: HomeAssistant, other: MockConfigEntry) -> None:
    """Add a preview when a device gets the label, and remove it after."""
    device = add_device(hass, other)
    entry = await setup(hass)
    devices = dr.async_get(hass)
    assert preview(hass, device) is None
    for _ in range(2):
        devices.async_update_device(device.id, labels={"decal"})
        await update(hass, entry)
        entity_id = preview(hass, device)
        assert entity_id and hass.states.get(entity_id)
        devices.async_update_device(device.id, labels=set())
        await update(hass, entry)
        assert preview(hass, device) is None
        assert hass.states.get(entity_id) is None


async def test_removed_device(hass: HomeAssistant, other: MockConfigEntry) -> None:
    """Remove the preview when its device is deleted."""
    device = add_device(hass, other, labels={"decal"})
    entry = await setup(hass)
    dr.async_get(hass).async_remove_device(device.id)
    await update(hass, entry)
    assert preview(hass, device) is None


async def test_main_icon(hass: HomeAssistant, other: MockConfigEntry) -> None:
    """Use the default, then the entity's own icon."""
    one = add_device(hass, other, "One", labels={"decal"})
    two = add_device(hass, other, "Two", ("light", "light"), {"decal"})
    plug = add_device(
        hass, other, "Plug", ("switch",), {"decal"}, original_device_class="outlet"
    )
    entry = await setup(hass)
    assert icons(hass, one) == ["mdi:lightbulb"]
    assert icons(hass, two) == ["mdi:lightbulb-group"]
    assert icons(hass, plug) == ["mdi:power-socket-us"]

    er.async_get(hass).async_update_entity(light_id(hass, "One"), icon="mdi:lamp")
    await update(hass, entry)
    assert icons(hass, one) == ["mdi:lamp"]


async def test_room_icon(hass: HomeAssistant, other: MockConfigEntry) -> None:
    """Add the area's icon only when the light is in another area."""
    areas = ar.async_get(hass)
    here = areas.async_create("Hall", icon="mdi:coat-rack")
    there = areas.async_create("Den", icon="mdi:sofa")
    device = add_device(hass, other, labels={"decal"})
    dr.async_get(hass).async_update_device(device.id, area_id=here.id)
    entry = await setup(hass)
    assert "mdi:coat-rack" not in icons(hass, device)

    er.async_get(hass).async_update_entity(
        light_id(hass, "Porch"), name="Den light", area_id=there.id
    )
    await update(hass, entry)
    assert "mdi:sofa" in icons(hass, device)


async def test_custom_icon(hass: HomeAssistant, other: MockConfigEntry) -> None:
    """Use a custom label's icon, or the layout's suggestion."""
    labels = lr.async_get(hass)
    labels.async_create("generator", icon="mdi:engine")
    labels.async_create("scenes")
    labels.async_create("unrelated", icon="mdi:cat")
    device = add_device(hass, other, labels={"decal", "generator", "unrelated"})
    plain = add_device(hass, other, "Plain", labels={"decal", "scenes"})
    none = add_device(hass, other, "None", labels={"decal"})
    await setup(hass, custom_labels=["generator", "scenes"])
    assert set(icons(hass, device)) == {"mdi:lightbulb", "mdi:engine"}
    assert set(icons(hass, plain)) == {"mdi:lightbulb", "mdi:palette"}
    assert icons(hass, none) == ["mdi:lightbulb"]


async def test_bad_icon(hass: HomeAssistant, other: MockConfigEntry) -> None:
    """Report an icon that doesn't exist, then clear the report."""
    device = add_device(hass, other, labels={"decal"})
    entities = er.async_get(hass)
    entities.async_update_entity(light_id(hass, "Porch"), icon="mdi:not-an-icon")
    entry = await setup(hass)
    issues = ir.async_get(hass)
    issue = issues.async_get_issue(DOMAIN, f"decal_{device.id}")
    assert issue and issue.translation_placeholders
    assert issue.translation_placeholders["device"] == "Porch"

    entities.async_update_entity(light_id(hass, "Porch"), icon=None)
    await update(hass, entry)
    assert issues.async_get_issue(DOMAIN, f"decal_{device.id}") is None


async def test_missing_layout(hass: HomeAssistant, other: MockConfigEntry) -> None:
    """Report a chosen layout that has no file."""
    add_device(hass, other, labels={"decal"})
    await setup(hass, layout="gone")
    assert ir.async_get(hass).async_get_issue(DOMAIN, "layout_gone")


async def test_setup_flow(hass: HomeAssistant) -> None:
    """Choose layouts, reuse one label and create another."""
    mine = lr.async_get(hass).async_create("My switches")
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["step_id"] == "user"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"layouts": ["inovelli-blue", "lutron-aurora"]}
    )
    assert result["step_id"] == "labels"
    schema = result["data_schema"]
    assert schema
    fields = [str(key) for key in schema.schema]

    both = dict.fromkeys(fields, mine.label_id)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], both)
    assert result["errors"] == {"base": "same_label"}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {fields[0]: NEW_LABEL, fields[1]: mine.label_id}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    created = lr.async_get(hass).async_get_label_by_name("labelmaker_inovelli_blue")
    assert created
    assert result["options"] == {
        "layouts": [
            {"layout": "inovelli-blue", "label": created.label_id},
            {"layout": "lutron-aurora", "label": mine.label_id},
        ]
    }
    again = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert again["reason"] == "single_instance_allowed"


async def test_options_flow(hass: HomeAssistant, other: MockConfigEntry) -> None:
    """Keep the labels, change the rest and redraw."""
    add_device(hass, other, labels={"decal"})
    entry = await setup(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"layouts": ["inovelli-blue"]}
    )
    schema = result["data_schema"]
    assert schema
    (field,) = schema.schema
    assert field.default() == "decal"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {str(field): "decal"}
    )
    assert result["step_id"] == "custom_labels"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"custom_labels": ["decal"]}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options["layouts"] == [{"layout": "inovelli-blue", "label": "decal"}]
    assert entry.options["custom_labels"] == ["decal"]
    assert len(entry.runtime_data.specs) == 1


async def test_options_without_layouts(hass: HomeAssistant) -> None:
    """Remove every layout."""
    entry = await setup(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"layouts": []}
    )
    result = await hass.config_entries.options.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options["layouts"] == []
