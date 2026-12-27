"""OCI UpdateEntity classes backed strictly by the official oci Python SDK (zero SSH)."""

from __future__ import annotations

import importlib
from typing import Any

from homeassistant.components.update import (
    UpdateDeviceClass,
    UpdateEntity,
    UpdateEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_AUTO_BACKUP, DOMAIN
from .coordinator_updates import install_os_updates_sync
from .oci_backups import async_create_oci_backup

_INSTALL_BACKUP_NOTES = (
    UpdateEntityFeature.INSTALL
    | UpdateEntityFeature.BACKUP
    | UpdateEntityFeature.RELEASE_NOTES
)
_INSTALL_NOTES = UpdateEntityFeature.INSTALL | UpdateEntityFeature.RELEASE_NOTES


class _OCIBaseUpdateEntity(CoordinatorEntity[Any], UpdateEntity):
    """Shared base for OCI update entities."""

    _attr_has_entity_name = True
    _bucket_key: str = ""
    _oci_update_type: str = ""
    _updatable_via_ha: bool = True
    _update_method: str = "oci_sdk"

    def __init__(self, coordinator: Any, entry: ConfigEntry, resource_id: str, label: str) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._resource_id = resource_id
        self._attr_unique_id = f"{entry.entry_id}_{self._oci_update_type}_{resource_id[-12:]}"
        self._attr_name = f"{label} ({self._oci_update_type.replace('_', ' ').title()})"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"OCI ({entry.title})",
            manufacturer="Oracle",
            model="Oracle Cloud Infrastructure",
        )

    def _item(self) -> dict[str, Any]:
        updates = (self.coordinator.data or {}).get("oci_updates") or {}
        bucket = updates.get(self._bucket_key) or {}
        return dict(bucket.get(self._resource_id) or {})

    @property
    def installed_version(self) -> str | None:
        return str(self._item().get("installed_version") or "") or None

    @property
    def latest_version(self) -> str | None:
        return str(self._item().get("latest_version") or "") or None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        item = self._item()
        updates = (self.coordinator.data or {}).get("oci_updates") or {}
        return {
            "oci_update_type": self._oci_update_type,
            "resource_id": self._resource_id,
            "updatable_via_ha": self._updatable_via_ha,
            "update_method": self._update_method,
            "next_maintenance_window": item.get("next_maintenance_window") or updates.get("next_maintenance_window") or None,
        }


class OCIOSManagementUpdateEntity(_OCIBaseUpdateEntity):
    """OS Management Hub managed-instance update entity (official SDK, zero SSH)."""

    _bucket_key = "os_management_hub"
    _oci_update_type = "os_management_hub"
    _attr_device_class = UpdateDeviceClass.FIRMWARE
    _attr_supported_features = _INSTALL_BACKUP_NOTES

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        item = self._item()
        sec = int(item.get("security_updates_available", 0) or 0)
        return {
            **super().extra_state_attributes,
            "security_updates_available": sec,
            "bug_updates_available": int(item.get("bug_updates_available", 0) or 0),
            "enhancement_updates_available": int(item.get("enhancement_updates_available", 0) or 0),
            "is_reboot_required": bool(item.get("is_reboot_required", False)),
            "is_security_release": sec > 0,
            "os_family": item.get("os_family"),
        }

    async def async_install(self, version: str | None, backup: bool, **kwargs: Any) -> None:
        del version, kwargs
        if backup or self._entry.options.get(CONF_AUTO_BACKUP, True):
            inst = ((self.coordinator.data or {}).get("instances") or {}).get(self._resource_id) or {}
            ad = str(inst.get("availability_domain") or "")
            if ad:
                await async_create_oci_backup(
                    self.hass, self.coordinator,
                    resource_type="os_management_hub",
                    resource_id=self._resource_id,
                    availability_domain=ad,
                )
        await self.hass.async_add_executor_job(
            install_os_updates_sync, self.coordinator.config, self._resource_id
        )


class OCIComputeImageUpdateEntity(_OCIBaseUpdateEntity):
    """Read-only official platform image update detector (non-in-place replacement)."""

    _bucket_key = "compute_images"
    _oci_update_type = "compute_image"
    _updatable_via_ha = False
    _update_method = "oci_instance_replace"
    _attr_supported_features = UpdateEntityFeature.RELEASE_NOTES

    def release_notes(self) -> str | None:
        item = self._item()
        lat = item.get("latest_image_name") or item.get("latest_version")
        return f"Newer official platform image available: **{lat}**" if lat else None


class OCIAutonomousDBUpdateEntity(_OCIBaseUpdateEntity):
    """OCI Autonomous Database version upgrade entity."""

    _bucket_key = "autonomous_databases"
    _oci_update_type = "autonomous_database"
    _attr_supported_features = _INSTALL_BACKUP_NOTES

    async def async_install(self, version: str | None, backup: bool, **kwargs: Any) -> None:
        del kwargs
        target_ver = version or self.latest_version
        if backup or self._entry.options.get(CONF_AUTO_BACKUP, True):
            await async_create_oci_backup(
                self.hass, self.coordinator,
                resource_type="autonomous_database",
                resource_id=self._resource_id,
            )

        def _apply() -> None:
            db_mod = importlib.import_module("oci.database")
            client = db_mod.DatabaseClient(self.coordinator.config)
            details = db_mod.models.UpdateAutonomousDatabaseDetails(db_version=target_ver)
            client.update_autonomous_database(self._resource_id, details)

        await self.hass.async_add_executor_job(_apply)


class OCIDBSystemUpdateEntity(_OCIBaseUpdateEntity):
    """OCI Base DB System patch update entity."""

    _bucket_key = "db_systems"
    _oci_update_type = "db_system"
    _attr_supported_features = _INSTALL_BACKUP_NOTES

    async def async_install(self, version: str | None, backup: bool, **kwargs: Any) -> None:
        del version, kwargs
        item = self._item()
        patch_id = str(item.get("patch_id") or "")
        home_id = str(item.get("db_home_id") or "")
        if not patch_id or not home_id:
            return
        if backup or self._entry.options.get(CONF_AUTO_BACKUP, True):
            await async_create_oci_backup(
                self.hass, self.coordinator,
                resource_type="db_system",
                resource_id=self._resource_id,
            )

        def _apply() -> None:
            db_mod = importlib.import_module("oci.database")
            client = db_mod.DatabaseClient(self.coordinator.config)
            details = db_mod.models.UpdateDbHomeDetails(
                db_version=db_mod.models.PatchDetails(patch_id=patch_id, action="APPLY")
            )
            client.update_db_home(home_id, details)

        await self.hass.async_add_executor_job(_apply)


class OCIMySQLUpdateEntity(_OCIBaseUpdateEntity):
    """OCI MySQL HeatWave version upgrade entity."""

    _bucket_key = "mysql_systems"
    _oci_update_type = "mysql_heatwave"
    _attr_supported_features = _INSTALL_BACKUP_NOTES

    async def async_install(self, version: str | None, backup: bool, **kwargs: Any) -> None:
        del kwargs
        target_ver = version or self.latest_version
        if backup or self._entry.options.get(CONF_AUTO_BACKUP, True):
            await async_create_oci_backup(
                self.hass, self.coordinator,
                resource_type="mysql_heatwave",
                resource_id=self._resource_id,
            )

        def _apply() -> None:
            mysql_mod = importlib.import_module("oci.mysql")
            client = mysql_mod.DbSystemClient(self.coordinator.config)
            details = mysql_mod.models.UpdateDbSystemDetails(mysql_version=target_ver)
            client.update_db_system(self._resource_id, details)

        await self.hass.async_add_executor_job(_apply)


class OCIOKEUpdateEntity(_OCIBaseUpdateEntity):
    """OCI Container Engine (OKE) Kubernetes cluster upgrade entity."""

    _bucket_key = "oke_clusters"
    _oci_update_type = "oke_cluster"
    _attr_supported_features = _INSTALL_NOTES

    async def async_install(self, version: str | None, backup: bool, **kwargs: Any) -> None:
        del backup, kwargs
        target_ver = version or self.latest_version

        def _apply() -> None:
            oke_mod = importlib.import_module("oci.container_engine")
            client = oke_mod.ContainerEngineClient(self.coordinator.config)
            details = oke_mod.models.UpdateClusterDetails(kubernetes_version=target_ver)
            client.update_cluster(self._resource_id, details)

        await self.hass.async_add_executor_job(_apply)
