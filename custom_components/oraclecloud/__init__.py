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

    from .billing_view import setup_billing

    coordinator = OCIUpdateCoordinator(hass, entry)

    await setup_billing(hass, entry, coordinator)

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

    if not hass.services.has_service(DOMAIN, "create_backup"):
        import voluptuous as vol
        from homeassistant.core import ServiceCall, SupportsResponse

        from .oci_backups import async_create_oci_backup

        async def _handle_create_backup(call: ServiceCall) -> dict[str, object]:
            entries = hass.data.get(DOMAIN) or {}
            coord = next(iter(entries.values()), None)
            if coord is None:
                raise RuntimeError("No oraclecloud entry loaded")
            return await async_create_oci_backup(
                hass,
                coord,
                resource_type=str(call.data["resource_type"]),
                resource_id=str(call.data["resource_id"]),
                availability_domain=str(call.data.get("availability_domain") or ""),
                display_name=call.data.get("display_name"),
            )

        hass.services.async_register(
            DOMAIN,
            "create_backup",
            _handle_create_backup,
            schema=vol.Schema(
                {
                    vol.Required("resource_type"): str,
                    vol.Required("resource_id"): str,
                    vol.Optional("availability_domain", default=""): str,
                    vol.Optional("display_name"): str,
                }
            ),
            supports_response=SupportsResponse.OPTIONAL,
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


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Delete cached billing aggregates when an account is removed."""
    from homeassistant.helpers.storage import Store

    await Store(hass, 1, f"{DOMAIN}.billing.{entry.entry_id}", private=True).async_remove()
