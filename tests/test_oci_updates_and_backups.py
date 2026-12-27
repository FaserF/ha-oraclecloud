"""Tests for official OCI SDK update poller, entities, and cloud-native backups."""

from __future__ import annotations

import sys
import types
from unittest.mock import MagicMock

import pytest

# Ensure minimal stub oci package if oci isn't installed in test container
if "oci" not in sys.modules:
    oci_mod = types.ModuleType("oci")
    oci_mod.core = types.ModuleType("oci.core")
    oci_mod.core.models = types.ModuleType("oci.core.models")
    oci_mod.core.models.CreateBootVolumeBackupDetails = lambda **kw: types.SimpleNamespace(**kw)
    oci_mod.os_management_hub = types.ModuleType("oci.os_management_hub")
    oci_mod.os_management_hub.models = types.ModuleType("oci.os_management_hub.models")
    oci_mod.os_management_hub.models.InstallAllUpdatesOnManagedInstanceDetails = lambda **kw: types.SimpleNamespace(**kw)
    sys.modules["oci"] = oci_mod
    sys.modules["oci.core"] = oci_mod.core
    sys.modules["oci.core.models"] = oci_mod.core.models
    sys.modules["oci.os_management_hub"] = oci_mod.os_management_hub
    sys.modules["oci.os_management_hub.models"] = oci_mod.os_management_hub.models

from custom_components.oraclecloud.const import (  # noqa: E402
    CONF_ENABLE_COMPUTE_IMAGE_UPDATES,
    CONF_ENABLE_DATABASE_UPDATES,
    CONF_ENABLE_MYSQL_UPDATES,
    CONF_ENABLE_OKE_UPDATES,
    CONF_ENABLE_OS_UPDATES,
)
from custom_components.oraclecloud.coordinator_updates import OCIUpdatePoller  # noqa: E402
from custom_components.oraclecloud.oci_backups import (  # noqa: E402
    create_instance_boot_volume_backup_sync,
)
from custom_components.oraclecloud.update_entities import (  # noqa: E402
    OCIComputeImageUpdateEntity,
    OCIOSManagementUpdateEntity,
)


def test_compute_image_update_entity_is_not_installable() -> None:
    coord = MagicMock()
    coord.data = {
        "oci_updates": {
            "compute_images": {
                "inst1": {
                    "installed_version": "2026-10-01",
                    "latest_version": "2026-12-01",
                    "latest_image_name": "Oracle-Linux-9-2026.12",
                }
            }
        }
    }
    entry = MagicMock(entry_id="e1", title="Main", options={})
    ent = OCIComputeImageUpdateEntity(coord, entry, "inst1", "VM1")
    # UpdateEntityFeature.INSTALL is bit 1
    assert not (int(ent.supported_features) & 1)
    assert ent.extra_state_attributes["updatable_via_ha"] is False
    assert ent.extra_state_attributes["update_method"] == "oci_instance_replace"
    assert "Oracle-Linux-9-2026.12" in (ent.release_notes() or "")


def test_os_management_update_entity_exposes_security_and_backup() -> None:
    coord = MagicMock()
    coord.data = {
        "oci_updates": {
            "os_management_hub": {
                "inst1": {
                    "installed_version": "0-pending",
                    "latest_version": "5-updates",
                    "security_updates_available": 2,
                    "bug_updates_available": 3,
                    "is_reboot_required": True,
                }
            }
        }
    }
    entry = MagicMock(entry_id="e1", title="Main", options={})
    ent = OCIOSManagementUpdateEntity(coord, entry, "inst1", "VM1")
    from homeassistant.components.update import UpdateEntityFeature

    assert ent.supported_features & UpdateEntityFeature.INSTALL
    assert ent.supported_features & UpdateEntityFeature.BACKUP
    attrs = ent.extra_state_attributes
    assert attrs["oci_update_type"] == "os_management_hub"
    assert attrs["is_security_release"] is True
    assert attrs["security_updates_available"] == 2


def test_poller_respects_opt_out_and_boot_volume_backup() -> None:
    poller = OCIUpdatePoller({"region": "eu-frankfurt-1"}, "comp1")
    res = poller.poll_sync(
        options={
            CONF_ENABLE_OS_UPDATES: False,
            CONF_ENABLE_COMPUTE_IMAGE_UPDATES: False,
            CONF_ENABLE_DATABASE_UPDATES: False,
            CONF_ENABLE_MYSQL_UPDATES: False,
            CONF_ENABLE_OKE_UPDATES: False,
        },
        instances={},
        force=True,
    )
    assert res["os_management_hub"] == {}
    assert res["autonomous_databases"] == {}

    compute = MagicMock()
    compute.list_boot_volume_attachments.return_value = types.SimpleNamespace(
        data=[types.SimpleNamespace(boot_volume_id="bv-123")]
    )
    bs = MagicMock()
    bs.create_boot_volume_backup.return_value = types.SimpleNamespace(
        data=types.SimpleNamespace(id="bvb-999")
    )
    bk = create_instance_boot_volume_backup_sync(compute, bs, "comp1", "AD-1", "inst1")
    assert bk["cloud_native"] is True
    assert bk["backup_ocid"] == "bvb-999"
