"""The Oracle Cloud Infrastructure integration."""

from __future__ import annotations

import logging

_LOGGER = logging.getLogger(__name__)

import importlib

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .frontend import async_setup_frontend
from .pii_migration import async_sanitize_entry_and_registry

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.BUTTON,
    Platform.BINARY_SENSOR,
    Platform.DEVICE_TRACKER,
    Platform.UPDATE,
]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Oracle Cloud Infrastructure from a config entry."""
    await async_sanitize_entry_and_registry(hass, entry, "Oracle Cloud Infrastructure")
    await hass.async_add_import_executor_job(
        importlib.import_module, "custom_components.oraclecloud.coordinator"
    )
    from .coordinator import OCIUpdateCoordinator

    coordinator = OCIUpdateCoordinator(hass, entry)

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    entry.async_create_background_task(
        hass,
        coordinator.async_refresh(),
        f"{DOMAIN}_first_refresh_{entry.entry_id}",
    )

    # Register update listener for configuration/options changes
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))

    # Pre-load diagnostics platform to avoid blocking import warning
    try:
        await hass.async_add_import_executor_job(
            importlib.import_module, "custom_components.oraclecloud.diagnostics"
        )
    except Exception as err:
        _LOGGER.debug("Ignoring optional setup error: %s", err)

    show_sidebar = bool(entry.options.get("show_in_sidebar", False))
    entry.async_on_unload(
        await async_setup_frontend(hass, show_in_sidebar=show_sidebar)
    )
    return True


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload config entry."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    if unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        hass.data[DOMAIN].pop(entry.entry_id)

    return unload_ok
