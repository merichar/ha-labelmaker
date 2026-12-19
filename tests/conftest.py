"""Shared test fixtures."""

import pytest

# Import this repo's custom_components first, so Home Assistant's test config
# folder doesn't shadow it when Home Assistant loads custom integrations.
import custom_components  # noqa: F401


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Load integrations from custom_components in every test."""
    return
