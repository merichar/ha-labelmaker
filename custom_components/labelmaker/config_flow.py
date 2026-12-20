"""Set up Labelmaker and change its options."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import label_registry as lr
from homeassistant.helpers.selector import (
    LabelSelector,
    LabelSelectorConfig,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .const import (
    CONF_CUSTOM_LABELS,
    CONF_LABEL,
    CONF_LAYOUT,
    CONF_LAYOUTS,
    DOMAIN,
)
from .layouts import async_load_layouts
from .render import Layout

type LayoutLabels = list[dict[str, str]]

# Stands for a label to create. A label's ID never has a colon.
NEW_LABEL = "labelmaker:new"


def _layouts_schema(layouts: Mapping[str, Layout], chosen: list[str]) -> vol.Schema:
    """Return a form that lists every layout."""
    options = [
        SelectOptionDict(value=layout.id, label=layout.name)
        for layout in sorted(layouts.values(), key=lambda layout: layout.name)
    ]
    return vol.Schema(
        {
            vol.Optional(CONF_LAYOUTS, default=chosen): SelectSelector(
                SelectSelectorConfig(
                    options=options, multiple=True, mode=SelectSelectorMode.LIST
                )
            )
        }
    )


def _label_fields(layouts: Mapping[str, Layout], chosen: list[str]) -> dict[str, str]:
    """Return a field name for each chosen layout.

    Home Assistant shows a field's name when it has no translation, so use the
    layout's name, and add its ID when two names match.
    """
    names = Counter(layouts[layout_id].name for layout_id in chosen)
    return {
        layout_id: name if names[name] == 1 else f"{name} ({layout_id})"
        for layout_id in chosen
        for name in (layouts[layout_id].name,)
    }


def _new_label_name(layout_id: str) -> str:
    """Return the name of the label to create for a layout."""
    return f"{DOMAIN}_{layout_id.replace('-', '_')}"


@callback
def _async_labels_schema(
    hass: HomeAssistant, fields: dict[str, str], current: Mapping[str, str | None]
) -> vol.Schema:
    """Return a form with a list of labels for each chosen layout.

    Offer a new label first when there isn't one with its name.
    """
    registry = lr.async_get(hass)
    labels = [
        SelectOptionDict(value=label.label_id, label=label.name)
        for label in sorted(
            registry.async_list_labels(), key=lambda label: label.name.casefold()
        )
    ]
    schema: dict[Any, Any] = {}
    for layout_id, field in fields.items():
        name = _new_label_name(layout_id)
        options = list(labels)
        if existing := registry.async_get_label_by_name(name):
            default = existing.label_id
        else:
            default = NEW_LABEL
            options.insert(0, SelectOptionDict(value=NEW_LABEL, label=f"{name} (new)"))
        chosen = current.get(layout_id)
        if chosen in [option["value"] for option in options]:
            default = chosen
        schema[vol.Required(field, default=default)] = SelectSelector(
            SelectSelectorConfig(options=options, mode=SelectSelectorMode.DROPDOWN)
        )
    return vol.Schema(schema)


@callback
def _async_layout_labels(
    hass: HomeAssistant,
    layouts: Mapping[str, Layout],
    fields: dict[str, str],
    user_input: dict[str, Any],
) -> LayoutLabels:
    """Match each layout to its label, and create the new labels."""
    registry = lr.async_get(hass)
    out = []
    for layout_id, field in fields.items():
        label_id = user_input[field]
        if label_id == NEW_LABEL:
            name = _new_label_name(layout_id)
            label = registry.async_get_label_by_name(name) or registry.async_create(
                name,
                description=f"Makes decals with the {layouts[layout_id].name} layout",
                icon="mdi:label",
            )
            label_id = label.label_id
        out.append({CONF_LAYOUT: layout_id, CONF_LABEL: label_id})
    return out


def _same_label_twice(user_input: dict[str, Any]) -> bool:
    """Return whether two layouts have the same label."""
    labels = [label for label in user_input.values() if label != NEW_LABEL]
    return len(set(labels)) != len(labels)


class LabelmakerConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up Labelmaker."""

    VERSION = 1

    def __init__(self) -> None:
        """Start with no layouts."""
        self._layouts: dict[str, Layout] = {}
        self._chosen: list[str] = []

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> LabelmakerOptionsFlow:
        """Return the options flow."""
        return LabelmakerOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose layouts."""
        if user_input is not None:
            self._chosen = user_input[CONF_LAYOUTS]
            if self._chosen:
                return await self.async_step_labels()
            return self._async_finish([])
        self._layouts = await async_load_layouts(self.hass)
        return self.async_show_form(
            step_id="user", data_schema=_layouts_schema(self._layouts, [])
        )

    async def async_step_labels(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose a label for each layout."""
        fields = _label_fields(self._layouts, self._chosen)
        errors = {}
        if user_input is not None:
            if not _same_label_twice(user_input):
                return self._async_finish(
                    _async_layout_labels(self.hass, self._layouts, fields, user_input)
                )
            errors["base"] = "same_label"
        current = {key: (user_input or {}).get(name) for key, name in fields.items()}
        return self.async_show_form(
            step_id="labels",
            data_schema=_async_labels_schema(self.hass, fields, current),
            errors=errors,
        )

    def _async_finish(self, layouts: LayoutLabels) -> ConfigFlowResult:
        """Create the config entry."""
        return self.async_create_entry(
            title="Labelmaker", data={}, options={CONF_LAYOUTS: layouts}
        )


class LabelmakerOptionsFlow(OptionsFlowWithReload):
    """Change the layouts, their labels and the labels with custom icons."""

    def __init__(self) -> None:
        """Start with no layouts."""
        self._layouts: dict[str, Layout] = {}
        self._chosen: list[str] = []
        self._fields: dict[str, str] = {}
        self._label_input: dict[str, Any] = {}

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose layouts."""
        if user_input is not None:
            self._chosen = user_input[CONF_LAYOUTS]
            return await (
                self.async_step_labels()
                if self._chosen
                else self.async_step_custom_labels()
            )
        self._layouts = await async_load_layouts(self.hass)
        chosen = [
            layout_id for layout_id in self._current() if layout_id in self._layouts
        ]
        return self.async_show_form(
            step_id="init", data_schema=_layouts_schema(self._layouts, chosen)
        )

    async def async_step_labels(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose a label for each layout."""
        self._fields = _label_fields(self._layouts, self._chosen)
        current: dict[str, Any] = self._current()
        errors = {}
        if user_input is not None:
            if not _same_label_twice(user_input):
                self._label_input = user_input
                return await self.async_step_custom_labels()
            errors["base"] = "same_label"
            current = {key: user_input.get(name) for key, name in self._fields.items()}
        return self.async_show_form(
            step_id="labels",
            data_schema=_async_labels_schema(self.hass, self._fields, current),
            errors=errors,
        )

    async def async_step_custom_labels(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose the labels with custom icons."""
        if user_input is not None:
            layouts = _async_layout_labels(
                self.hass, self._layouts, self._fields, self._label_input
            )
            return self.async_create_entry(data={CONF_LAYOUTS: layouts, **user_input})
        options = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_CUSTOM_LABELS, default=options.get(CONF_CUSTOM_LABELS, [])
                ): LabelSelector(LabelSelectorConfig(multiple=True)),
            }
        )
        return self.async_show_form(step_id="custom_labels", data_schema=schema)

    def _current(self) -> dict[str, str]:
        """Return the label for each layout in the current options."""
        return {
            item[CONF_LAYOUT]: item[CONF_LABEL]
            for item in self.config_entry.options.get(CONF_LAYOUTS, [])
        }
