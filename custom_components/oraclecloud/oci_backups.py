"""Native OCI SDK backup helpers (zero SSH). Emits faserf_backup_created with cloud_native=True."""

from __future__ import annotations

import importlib
import logging
from datetime import UTC, datetime
from typing import Any

import oci

_LOGGER = logging.getLogger(__name__)
EVENT_BACKUP_CREATED = "faserf_backup_created"


def _emit_cloud_backup_event(hass: Any, info: dict[str, Any]) -> None:
    bus = getattr(hass, "bus", None)
    if bus is not None and callable(getattr(bus, "async_fire", None)):
        bus.async_fire(EVENT_BACKUP_CREATED, info)


def create_instance_boot_volume_backup_sync(
    compute_client: Any,
    blockstorage_client: Any,
    compartment_id: str,
    availability_domain: str,
    instance_id: str,
    display_name: str | None = None,
) -> dict[str, Any]:
    """Create an incremental OCI Boot Volume backup for a Compute instance."""
    attachments = compute_client.list_boot_volume_attachments(
        availability_domain=availability_domain,
        compartment_id=compartment_id,
        instance_id=instance_id,
    ).data
    if not attachments:
        raise RuntimeError(f"No boot volume attachment found for {instance_id}")
    boot_vol_id = str(attachments[0].boot_volume_id)
    ts = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    name = display_name or f"ha-pre-update-{ts}"
    details = oci.core.models.CreateBootVolumeBackupDetails(
        boot_volume_id=boot_vol_id,
        display_name=name,
        type="INCREMENTAL",
    )
    resp = blockstorage_client.create_boot_volume_backup(details).data
    return {
        "domain": "oraclecloud",
        "resource_type": "boot_volume",
        "resource_id": instance_id,
        "backup_ocid": str(getattr(resp, "id", "")),
        "display_name": name,
        "cloud_native": True,
        "created_at": datetime.now(UTC).isoformat(),
    }


def create_autonomous_db_backup_sync(
    config: dict[str, Any], adb_id: str, display_name: str | None = None
) -> dict[str, Any]:
    """Create an OCI Autonomous Database backup via official DatabaseClient."""
    db_mod = importlib.import_module("oci.database")
    client = db_mod.DatabaseClient(config)
    ts = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    name = display_name or f"ha-adb-backup-{ts}"
    details = db_mod.models.CreateAutonomousDatabaseBackupDetails(
        autonomous_database_id=adb_id,
        display_name=name,
    )
    resp = client.create_autonomous_database_backup(details).data
    return {
        "domain": "oraclecloud",
        "resource_type": "autonomous_database",
        "resource_id": adb_id,
        "backup_ocid": str(getattr(resp, "id", "")),
        "display_name": name,
        "cloud_native": True,
        "created_at": datetime.now(UTC).isoformat(),
    }


def create_db_system_backup_sync(
    config: dict[str, Any], database_id: str, display_name: str | None = None
) -> dict[str, Any]:
    """Create an OCI Base DB System backup via official DatabaseClient."""
    db_mod = importlib.import_module("oci.database")
    client = db_mod.DatabaseClient(config)
    ts = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    name = display_name or f"ha-db-backup-{ts}"
    details = db_mod.models.CreateBackupDetails(
        database_id=database_id,
        display_name=name,
    )
    resp = client.create_backup(details).data
    return {
        "domain": "oraclecloud",
        "resource_type": "db_system",
        "resource_id": database_id,
        "backup_ocid": str(getattr(resp, "id", "")),
        "display_name": name,
        "cloud_native": True,
        "created_at": datetime.now(UTC).isoformat(),
    }


def create_mysql_backup_sync(
    config: dict[str, Any], db_system_id: str, display_name: str | None = None
) -> dict[str, Any]:
    """Create an OCI MySQL HeatWave backup via official DbBackupsClient."""
    mysql_mod = importlib.import_module("oci.mysql")
    client = mysql_mod.DbBackupsClient(config)
    ts = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    name = display_name or f"ha-mysql-backup-{ts}"
    details = mysql_mod.models.CreateBackupDetails(
        db_system_id=db_system_id,
        display_name=name,
        backup_type="INCREMENTAL",
    )
    resp = client.create_backup(details).data
    return {
        "domain": "oraclecloud",
        "resource_type": "mysql_heatwave",
        "resource_id": db_system_id,
        "backup_ocid": str(getattr(resp, "id", "")),
        "display_name": name,
        "cloud_native": True,
        "created_at": datetime.now(UTC).isoformat(),
    }


async def async_create_oci_backup(
    hass: Any,
    coordinator: Any,
    *,
    resource_type: str,
    resource_id: str,
    availability_domain: str = "",
    display_name: str | None = None,
) -> dict[str, Any]:
    """Dispatch a native OCI cloud backup in the executor and emit faserf_backup_created."""
    coordinator._ensure_clients()
    rtype = resource_type.strip().lower()
    if rtype in ("boot_volume", "instance", "os_management_hub"):
        info = await hass.async_add_executor_job(
            create_instance_boot_volume_backup_sync,
            coordinator.compute_client,
            coordinator.blockstorage_client,
            coordinator.compartment_id,
            availability_domain,
            resource_id,
            display_name,
        )
    elif rtype == "autonomous_database":
        info = await hass.async_add_executor_job(
            create_autonomous_db_backup_sync,
            coordinator.config,
            resource_id,
            display_name,
        )
    elif rtype == "db_system":
        info = await hass.async_add_executor_job(
            create_db_system_backup_sync,
            coordinator.config,
            resource_id,
            display_name,
        )
    elif rtype == "mysql_heatwave":
        info = await hass.async_add_executor_job(
            create_mysql_backup_sync,
            coordinator.config,
            resource_id,
            display_name,
        )
    else:
        raise ValueError(f"Unsupported OCI backup resource_type: {resource_type}")

    _emit_cloud_backup_event(hass, info)
    return info
