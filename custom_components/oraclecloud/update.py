"""Native self-update entity and official OCI SDK update entities."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .self_update_base import async_setup_self_update
from .update_entities import (
    OCIAutonomousDBUpdateEntity,
    OCIComputeImageUpdateEntity,
    OCIDBSystemUpdateEntity,
    OCIMySQLUpdateEntity,
    OCIOKEUpdateEntity,
    OCIOSManagementUpdateEntity,
)

_ENTITY_SPECS = (
    ("os_management_hub", OCIOSManagementUpdateEntity),
    ("compute_images", OCIComputeImageUpdateEntity),
    ("autonomous_databases", OCIAutonomousDBUpdateEntity),
    ("db_systems", OCIDBSystemUpdateEntity),
    ("mysql_systems", OCIMySQLUpdateEntity),
    ("oke_clusters", OCIOKEUpdateEntity),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up OCI SDK update entities and the fallback native self-update entity."""
    await async_setup_self_update(hass, entry, async_add_entities)
    coordinator = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    if coordinator is None:
        return

    added: set[tuple[str, str]] = set()

    def _sync_entities() -> None:
        updates = (coordinator.data or {}).get("oci_updates") or {}
        new_entities = []
        for bucket_key, cls in _ENTITY_SPECS:
            bucket = updates.get(bucket_key) or {}
            if not isinstance(bucket, dict):
                continue
            for res_id, info in bucket.items():
                key = (bucket_key, str(res_id))
                if key in added or not isinstance(info, dict):
                    continue
                added.add(key)
                label = str(info.get("display_name") or res_id)
                new_entities.append(cls(coordinator, entry, str(res_id), label))
        if new_entities:
            async_add_entities(new_entities)

    _sync_entities()
    entry.async_on_unload(coordinator.async_add_listener(_sync_entities))
