"""Official OCI SDK update polling (OS Management Hub, Compute Images, DBs, MySQL, OKE).

Strictly API/SDK-only (zero SSH). Throttled independently of 60s compute metrics polling,
with per-service capability caching so 403/404 or missing SDK submodules skip gracefully.
"""

from __future__ import annotations

import importlib
import logging
import time
from typing import Any

import oci

from .const import (
    CONF_ENABLE_COMPUTE_IMAGE_UPDATES,
    CONF_ENABLE_DATABASE_UPDATES,
    CONF_ENABLE_MYSQL_UPDATES,
    CONF_ENABLE_OKE_UPDATES,
    CONF_ENABLE_OS_UPDATES,
)

_LOGGER = logging.getLogger(__name__)
UPDATE_POLL_TTL_SECONDS = 900.0  # 15 minutes


def _is_unsupported_service_error(exc: Exception) -> bool:
    status = getattr(exc, "status", None)
    if status in (403, 404):
        return True
    msg = str(exc)
    return "NotAuthorizedOrNotFound" in msg or "status': 404" in msg or "status': 403" in msg


def _lazy_client(module_name: str, class_name: str, config: dict[str, Any]) -> Any | None:
    try:
        mod = importlib.import_module(module_name)
        cls = getattr(mod, class_name, None)
        if cls is None:
            return None
        return cls(config)
    except (ImportError, AttributeError) as err:
        _LOGGER.debug("OCI module %s.%s unavailable: %s", module_name, class_name, err)
        return None


def _list_data(fn: Any, **kwargs: Any) -> list[Any]:
    resp = fn(**kwargs)
    data = getattr(resp, "data", None)
    return list(data) if isinstance(data, (list, tuple)) else []


class OCIUpdatePoller:
    """Throttled official-OCI-SDK update discovery engine."""

    def __init__(self, config: dict[str, Any], compartment_id: str) -> None:
        self._config = config
        self._compartment_id = compartment_id
        self._unsupported: set[str] = set()
        self._last_poll_ts: float = 0.0
        self._cache: dict[str, Any] = {
            "os_management_hub": {},
            "compute_images": {},
            "autonomous_databases": {},
            "db_systems": {},
            "mysql_systems": {},
            "oke_clusters": {},
        }

    def _mark_unsupported(self, service: str, err: Exception) -> None:
        if service not in self._unsupported:
            self._unsupported.add(service)
            _LOGGER.info("Skipping OCI update source '%s' (unavailable or unauthorized): %s", service, err)

    def _poll_os_management_hub(self) -> dict[str, dict[str, Any]]:
        if "os_management_hub" in self._unsupported:
            return {}
        client = _lazy_client("oci.os_management_hub", "ManagedInstanceClient", self._config)
        if client is None:
            self._unsupported.add("os_management_hub")
            return {}
        out: dict[str, dict[str, Any]] = {}
        try:
            for inst in _list_data(client.list_managed_instances, compartment_id=self._compartment_id):
                inst_id = str(getattr(inst, "id", "") or "")
                if not inst_id:
                    continue
                sec = int(getattr(inst, "security_updates_available", 0) or 0)
                bug = int(getattr(inst, "bug_updates_available", 0) or 0)
                enh = int(getattr(inst, "enhancement_updates_available", 0) or 0)
                other = int(getattr(inst, "other_updates_available", 0) or 0)
                total = sec + bug + enh + other
                out[inst_id] = {
                    "id": inst_id,
                    "display_name": str(getattr(inst, "display_name", inst_id)),
                    "os_family": str(getattr(inst, "os_family", "") or ""),
                    "status": str(getattr(inst, "status", "") or ""),
                    "security_updates_available": sec,
                    "bug_updates_available": bug,
                    "enhancement_updates_available": enh,
                    "other_updates_available": other,
                    "total_updates_available": total,
                    "is_reboot_required": bool(getattr(inst, "is_reboot_required", False)),
                    "installed_version": "0-pending" if total else "up-to-date",
                    "latest_version": f"{total}-updates" if total else "up-to-date",
                }
        except Exception as err:
            if _is_unsupported_service_error(err):
                self._mark_unsupported("os_management_hub", err)
            else:
                _LOGGER.debug("OS Management Hub poll failed: %s", err)
        return out

    def _poll_compute_images(self, instances: dict[str, Any], compute_client: Any) -> dict[str, dict[str, Any]]:
        if compute_client is None or "compute_images" in self._unsupported:
            return {}
        out: dict[str, dict[str, Any]] = {}
        newest_cache: dict[tuple[str, str], Any] = {}
        try:
            for inst_id, info in instances.items():
                if not isinstance(info, dict):
                    continue
                os_name = str(info.get("os_name") or "").strip()
                os_ver = str(info.get("os_version") or "").strip()
                inst_img_time = str(info.get("image_time_created") or "")
                if not os_name:
                    continue
                key = (os_name, os_ver)
                if key not in newest_cache:
                    imgs = _list_data(
                        compute_client.list_images,
                        compartment_id=self._compartment_id,
                        operating_system=os_name,
                        operating_system_version=os_ver or None,
                        sort_by="TIMECREATED",
                        sort_order="DESC",
                        limit=1,
                    )
                    newest_cache[key] = imgs[0] if imgs else None
                latest = newest_cache[key]
                if latest is None:
                    continue
                lat_time = str(getattr(latest, "time_created", "") or "")
                lat_name = str(getattr(latest, "display_name", "") or lat_time[:10])
                out[inst_id] = {
                    "id": inst_id,
                    "display_name": str(info.get("display_name") or inst_id),
                    "installed_image_id": str(info.get("image_id") or ""),
                    "installed_version": inst_img_time[:10] or str(info.get("image_id") or "")[:12],
                    "latest_image_id": str(getattr(latest, "id", "") or ""),
                    "latest_image_name": lat_name,
                    "latest_version": lat_time[:10] if lat_time > inst_img_time else (inst_img_time[:10] or lat_time[:10]),
                    "update_available": bool(lat_time and inst_img_time and lat_time > inst_img_time),
                }
        except Exception as err:
            if _is_unsupported_service_error(err):
                self._mark_unsupported("compute_images", err)
            else:
                _LOGGER.debug("Compute image check failed: %s", err)
        return out

    def _poll_databases(self) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
        if "database" in self._unsupported:
            return {}, {}
        client = _lazy_client("oci.database", "DatabaseClient", self._config)
        if client is None:
            self._unsupported.add("database")
            return {}, {}
        adb_out: dict[str, dict[str, Any]] = {}
        dbsys_out: dict[str, dict[str, Any]] = {}
        try:
            for adb in _list_data(client.list_autonomous_databases, compartment_id=self._compartment_id):
                adb_id = str(getattr(adb, "id", "") or "")
                cur_ver = str(getattr(adb, "db_version", "") or "")
                upgrades = [str(v) for v in (getattr(adb, "available_upgrade_versions", None) or [])]
                adb_out[adb_id] = {
                    "id": adb_id,
                    "display_name": str(getattr(adb, "display_name", adb_id)),
                    "installed_version": cur_ver,
                    "latest_version": upgrades[-1] if upgrades else cur_ver,
                    "available_upgrade_versions": upgrades,
                    "compartment_id": str(getattr(adb, "compartment_id", self._compartment_id)),
                }
            for dbs in _list_data(client.list_db_systems, compartment_id=self._compartment_id):
                ds_id = str(getattr(dbs, "id", "") or "")
                cur_ver = str(getattr(dbs, "version", "") or "")
                homes = _list_data(
                    client.list_db_homes,
                    compartment_id=self._compartment_id,
                    db_system_id=ds_id,
                )
                latest_patch = cur_ver
                patch_id = ""
                if homes:
                    home_id = str(getattr(homes[0], "id", "") or "")
                    if not cur_ver:
                        cur_ver = str(getattr(homes[0], "db_version", "") or "")
                        latest_patch = cur_ver
                    try:
                        patches = _list_data(client.list_db_home_patches, db_home_id=home_id)
                        if patches:
                            patch_id = str(getattr(patches[0], "id", "") or "")
                            latest_patch = str(getattr(patches[0], "version", "") or cur_ver)
                    except Exception as p_err:
                        _LOGGER.debug("DB home patch query failed for %s: %s", home_id, p_err)
                dbsys_out[ds_id] = {
                    "id": ds_id,
                    "display_name": str(getattr(dbs, "display_name", ds_id)),
                    "installed_version": cur_ver,
                    "latest_version": latest_patch,
                    "patch_id": patch_id,
                    "db_home_id": str(getattr(homes[0], "id", "") or "") if homes else "",
                }
        except Exception as err:
            if _is_unsupported_service_error(err):
                self._mark_unsupported("database", err)
            else:
                _LOGGER.debug("OCI Database poll failed: %s", err)
        return adb_out, dbsys_out

    def _poll_mysql(self) -> dict[str, dict[str, Any]]:
        if "mysql" in self._unsupported:
            return {}
        db_client = _lazy_client("oci.mysql", "DbSystemClient", self._config)
        meta_client = _lazy_client("oci.mysql", "MysqlaasClient", self._config)
        if db_client is None:
            self._unsupported.add("mysql")
            return {}
        out: dict[str, dict[str, Any]] = {}
        try:
            latest_by_family: dict[str, str] = {}
            if meta_client is not None:
                for fam in _list_data(meta_client.list_versions, compartment_id=self._compartment_id):
                    fam_name = str(getattr(fam, "version_family", "") or "")
                    vers = [str(getattr(v, "version", "")) for v in (getattr(fam, "versions", None) or [])]
                    if fam_name and vers:
                        latest_by_family[fam_name] = vers[-1]
            for sys_obj in _list_data(db_client.list_db_systems, compartment_id=self._compartment_id):
                sys_id = str(getattr(sys_obj, "id", "") or "")
                cur = str(getattr(sys_obj, "mysql_version", "") or "")
                fam_key = ".".join(cur.split(".")[:2]) if cur else ""
                latest = latest_by_family.get(fam_key, cur)
                maint = getattr(sys_obj, "maintenance", None)
                out[sys_id] = {
                    "id": sys_id,
                    "display_name": str(getattr(sys_obj, "display_name", sys_id)),
                    "installed_version": cur,
                    "latest_version": latest,
                    "next_maintenance_window": str(getattr(maint, "window_start_time", "") or ""),
                }
        except Exception as err:
            if _is_unsupported_service_error(err):
                self._mark_unsupported("mysql", err)
            else:
                _LOGGER.debug("OCI MySQL poll failed: %s", err)
        return out

    def _poll_oke(self) -> dict[str, dict[str, Any]]:
        if "oke" in self._unsupported:
            return {}
        client = _lazy_client("oci.container_engine", "ContainerEngineClient", self._config)
        if client is None:
            self._unsupported.add("oke")
            return {}
        out: dict[str, dict[str, Any]] = {}
        try:
            for cl in _list_data(client.list_clusters, compartment_id=self._compartment_id):
                cl_id = str(getattr(cl, "id", "") or "")
                cur = str(getattr(cl, "kubernetes_version", "") or "")
                upgrades = [str(v) for v in (getattr(cl, "available_kubernetes_upgrades", None) or [])]
                pools = _list_data(client.list_node_pools, compartment_id=self._compartment_id, cluster_id=cl_id)
                out[cl_id] = {
                    "id": cl_id,
                    "display_name": str(getattr(cl, "name", cl_id)),
                    "installed_version": cur,
                    "latest_version": upgrades[-1] if upgrades else cur,
                    "available_kubernetes_upgrades": upgrades,
                    "node_pools": [
                        {
                            "id": str(getattr(p, "id", "") or ""),
                            "name": str(getattr(p, "name", "") or ""),
                            "kubernetes_version": str(getattr(p, "kubernetes_version", "") or ""),
                        }
                        for p in pools
                    ],
                }
        except Exception as err:
            if _is_unsupported_service_error(err):
                self._mark_unsupported("oke", err)
            else:
                _LOGGER.debug("OCI OKE poll failed: %s", err)
        return out

    def poll_sync(
        self,
        *,
        options: dict[str, Any],
        instances: dict[str, Any],
        compute_client: Any = None,
        announcements: list[dict[str, Any]] | None = None,
        force: bool = False,
    ) -> dict[str, Any]:
        """Run throttled synchronous OCI update discovery (call via executor)."""
        now = time.monotonic()
        if not force and self._last_poll_ts > 0 and (now - self._last_poll_ts) < UPDATE_POLL_TTL_SECONDS:
            return dict(self._cache)
        self._last_poll_ts = now
        data: dict[str, Any] = {
            "os_management_hub": self._poll_os_management_hub() if options.get(CONF_ENABLE_OS_UPDATES, True) else {},
            "compute_images": self._poll_compute_images(instances, compute_client) if options.get(CONF_ENABLE_COMPUTE_IMAGE_UPDATES, True) else {},
            "autonomous_databases": {},
            "db_systems": {},
            "mysql_systems": self._poll_mysql() if options.get(CONF_ENABLE_MYSQL_UPDATES, True) else {},
            "oke_clusters": self._poll_oke() if options.get(CONF_ENABLE_OKE_UPDATES, True) else {},
        }
        if options.get(CONF_ENABLE_DATABASE_UPDATES, True):
            adb, dbsys = self._poll_databases()
            data["autonomous_databases"] = adb
            data["db_systems"] = dbsys

        next_maint = ""
        for ann in announcements or []:
            summary = str(ann.get("summary") or "")
            if "maintenance" in summary.lower():
                next_maint = summary[:160]
                break
        data["next_maintenance_window"] = next_maint
        data["unsupported_services"] = sorted(self._unsupported)
        self._cache = data
        return dict(data)


def poll_updates_for_coordinator(
    poller: OCIUpdatePoller,
    options: dict[str, Any],
    results: dict[str, Any],
    image_cache: dict[str, Any],
    compute_client: Any,
    announcements: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build instance metadata from coordinator results and run throttled update poll."""
    inst_meta = {
        iid: {
            "display_name": getattr(d["instance"], "display_name", iid),
            "image_id": getattr(d["instance"], "image_id", ""),
            "os_name": (image_cache.get(getattr(d["instance"], "image_id", ""), {}) or {}).get("os", ""),
            "os_version": (image_cache.get(getattr(d["instance"], "image_id", ""), {}) or {}).get("os_version", ""),
        }
        for iid, d in results.items()
    }
    return poller.poll_sync(
        options=options,
        instances=inst_meta,
        compute_client=compute_client,
        announcements=announcements,
    )


def install_os_updates_sync(config: dict[str, Any], managed_instance_id: str) -> str:
    """Trigger OS Management Hub update install via official oci SDK (zero SSH)."""
    client = _lazy_client("oci.os_management_hub", "ManagedInstanceClient", config)
    if client is None:
        raise RuntimeError("oci.os_management_hub SDK module is not available")
    resp = client.install_all_updates_on_managed_instance(
        managed_instance_id=managed_instance_id,
        install_all_updates_on_managed_instance_details=oci.os_management_hub.models.InstallAllUpdatesOnManagedInstanceDetails(
            update_types=["SECURITY", "BUGFIX", "ENHANCEMENT", "OTHER"]
        ),
    )
    return str(getattr(resp, "headers", {}).get("opc-work-request-id", "submitted"))
