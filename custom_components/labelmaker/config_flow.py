"""Config flow for Labelmaker integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required("name"): str,
    }
)


class LabelmakerConfigFlow(ConfigFlow, domain="labelmaker"):
    """Handle a config flow for Labelmaker."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        if user_input is None:
            return self.async_show_form(
                step_id="user", data_schema=STEP_USER_DATA_SCHEMA
            )

        # TODO: Validate user input and create entry
        return self.async_create_entry(title=user_input["name"], data=user_input)
