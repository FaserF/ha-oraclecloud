"""DataUpdateCoordinator for Oracle Cloud Infrastructure."""

from __future__ import annotations

import warnings
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from typing import Any

import oci
import oci.announcements_service
import oci.budget
import oci.core
import oci.exceptions
import oci.identity
import oci.limits
import oci.monitoring
import oci.object_storage
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)

try:
    from homeassistant.helpers.update_coordinator import UpdateFailedUnreachable
except ImportError:  # HA < 2026.12
    UpdateFailedUnreachable = UpdateFailed  # type: ignore[misc,assignment]

from .boot_volume import BootVolumeSizes
from .const import (
    CONF_COMPARTMENT,
    CONF_FINGERPRINT,
    CONF_KEY_CONTENT,
    CONF_REGION,
    CONF_TENANCY,
    CONF_USER,
    DOMAIN,
    LOGGER,
)
from .coordinator_metrics import fetch_oci_metric

warnings.filterwarnings(
    "ignore",
    category=FutureWarning,
    module="urllib3",
    message=".*strict.*",
)

class OCIUpdateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Class to manage fetching OCI data for all instances."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=60),
        )
        self.config = {
            "tenancy": entry.data[CONF_TENANCY],
            "user": entry.data[CONF_USER],
            "fingerprint": entry.data[CONF_FINGERPRINT],
            "region": entry.data[CONF_REGION],
            "key_content": entry.data[CONF_KEY_CONTENT],
        }
        self.compartment_id = (
            entry.data.get(CONF_COMPARTMENT) or entry.data[CONF_TENANCY]
        )
        self.tenancy_name = entry.title
        self.compute_client: oci.core.ComputeClient | None = None
        self.monitoring_client: oci.monitoring.MonitoringClient | None = None
        self.network_client: oci.core.VirtualNetworkClient | None = None
        self.boot_sizes = BootVolumeSizes()
        self.image_cache: dict[str, dict[str, str]] = {}
        self.budget_client: oci.budget.BudgetClient | None = None
        self.limits_client: oci.limits.LimitsClient | None = None
        self.announcements_client: (
            oci.announcements_service.AnnouncementClient | None
        ) = None
        self.blockstorage_client: oci.core.BlockstorageClient | None = None
        self.object_storage_client: oci.object_storage.ObjectStorageClient | None = None
        self.identity_client: oci.identity.IdentityClient | None = None
        self.username: str = entry.data[CONF_USER]
        self._entry = entry
        from .coordinator_updates import OCIUpdatePoller

        self._update_poller = OCIUpdatePoller(self.config, self.compartment_id)

    def _ensure_clients(self) -> None:
        """Ensure OCI clients are initialized. Must be called from the executor."""
        if self.compute_client is None:
            self.compute_client = oci.core.ComputeClient(self.config)
        if self.monitoring_client is None:
            self.monitoring_client = oci.monitoring.MonitoringClient(self.config)
        if self.network_client is None:
            self.network_client = oci.core.VirtualNetworkClient(self.config)
        if self.budget_client is None:
            self.budget_client = oci.budget.BudgetClient(self.config)
        if self.limits_client is None:
            self.limits_client = oci.limits.LimitsClient(self.config)
        if self.announcements_client is None:
            self.announcements_client = oci.announcements_service.AnnouncementClient(
                self.config
            )
        if self.blockstorage_client is None:
            self.blockstorage_client = oci.core.BlockstorageClient(self.config)
        if self.object_storage_client is None:
            self.object_storage_client = oci.object_storage.ObjectStorageClient(
                self.config
            )
        if self.identity_client is None:
            self.identity_client = oci.identity.IdentityClient(self.config)

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch data from OCI for all instances."""
        try:
            return await self.hass.async_add_executor_job(self._fetch_all_oci_data)
        except ConfigEntryAuthFailed:
            raise
        except oci.exceptions.ServiceError as err:
            if (
                err.status in (401, 403)
                or "NotAuthenticated" in str(err)
                or "NotAuthorized" in str(err)
            ):
                raise ConfigEntryAuthFailed(
                    f"Authentication failed with OCI API (status {err.status}): {err.message}"
                ) from err
            raise UpdateFailedUnreachable(f"Error communicating with OCI API: {type(err).__name__}: {err}") from err
        except Exception as err:
            if isinstance(err, oci.exceptions.ServiceError) or (
                hasattr(err, "status") and err.status in (401, 403)
            ):
                raise ConfigEntryAuthFailed(
                    f"Authentication failed with OCI API: {err}"
                ) from err
            raise UpdateFailed(f"Error communicating with OCI API: {err}") from err

    def _fetch_all_oci_data(self) -> dict[str, Any]:
        """Fetch data for all instances in the compartment."""
        try:
            return self._fetch_all_oci_data_internal()
        except oci.exceptions.ServiceError as err:
            if (
                err.status in (401, 403)
                or "NotAuthenticated" in str(err)
                or "NotAuthorized" in str(err)
            ):
                raise ConfigEntryAuthFailed(
                    f"Authentication failed with OCI API (status {err.status}): {err.message}"
                ) from err
            raise

    def _fetch_all_oci_data_internal(self) -> dict[str, Any]:
        """Fetch data for all instances in the compartment."""
        self._ensure_clients()

        if self.identity_client and self.username == self.config["user"]:
            try:
                user = self.identity_client.get_user(self.config["user"]).data
                if user.name:
                    self.username = user.name
            except Exception as err:
                LOGGER.debug("Could not fetch OCI username: %s", err)
        assert self.compute_client is not None
        assert self.network_client is not None

        instances = self.compute_client.list_instances(
            compartment_id=self.compartment_id
        ).data

        results: dict[str, dict[str, Any]] = {}
        for instance in instances:
            if instance.lifecycle_state == "TERMINATED":
                continue

            instance_id = instance.id

            os_name = None
            os_version = None
            image_id = getattr(instance.source_details, "image_id", None) or getattr(
                instance, "image_id", None
            )
            if image_id:
                if image_id not in self.image_cache:
                    try:
                        image = self.compute_client.get_image(image_id).data
                        self.image_cache[image_id] = {
                            "os_name": image.operating_system,
                            "os_version": image.operating_system_version,
                        }
                    except Exception as err:
                        LOGGER.debug("Could not fetch OCI image %s: %s", image_id, err)

                if image_id in self.image_cache:
                    os_name = self.image_cache[image_id]["os_name"]
                    os_version = self.image_cache[image_id]["os_version"]

            vnics = self.compute_client.list_vnic_attachments(
                compartment_id=instance.compartment_id, instance_id=instance_id
            ).data
            public_ip = None
            private_ip = None
            mac_address = None
            vnic_id = None
            if vnics:
                try:
                    vnic = self.network_client.get_vnic(vnics[0].vnic_id).data
                    public_ip = vnic.public_ip
                    private_ip = vnic.private_ip
                    mac_address = vnic.mac_address
                    vnic_id = vnic.id
                except Exception:
                    vnic_id = None

            # Get Metrics concurrently to speed up collection
            end_time = datetime.now(UTC)
            start_time = end_time - timedelta(minutes=10)

            metric_defs = {
                "cpu": ("CpuUtilization", instance_id),
                "mem": ("MemoryUtilization", instance_id),
                "disk": ("DiskUtilization", instance_id),
                "net_in": ("NetworkBytesIn", instance_id),
                "net_out": ("NetworkBytesOut", instance_id),
                "net_throttle_in": ("VnicIngressDropsThrottle", vnic_id)
                if vnic_id
                else None,
                "net_throttle_out": ("VnicEgressDropsThrottle", vnic_id)
                if vnic_id
                else None,
                "vnic_conntrack": ("VnicConntrackUtilPercent", vnic_id)
                if vnic_id
                else None,
                "disk_read_bytes": ("DiskBytesRead", instance_id),
                "disk_write_bytes": ("DiskBytesWritten", instance_id),
                "disk_read_iops": ("DiskIopsRead", instance_id),
                "disk_write_iops": ("DiskIopsWritten", instance_id),
                "net_drop_in": ("NetworkDropIn", instance_id),
                "net_drop_out": ("NetworkDropOut", instance_id),
                "net_err_in": ("NetworkErrorIn", instance_id),
                "net_err_out": ("NetworkErrorOut", instance_id),
                "load_avg": ("LoadAverage", instance_id),
            }

            metrics_res: dict[str, Any] = {}
            with ThreadPoolExecutor(max_workers=8) as executor:
                future_to_key = {
                    executor.submit(
                        self._get_metric,
                        metric_name,
                        target_id,
                        start_time,
                        end_time,
                        instance.compartment_id,
                    ): key
                    for key, val in metric_defs.items()
                    if val is not None
                    for metric_name, target_id in [val]
                }
                for future in future_to_key:
                    k = future_to_key[future]
                    try:
                        metrics_res[k] = future.result()
                    except Exception:
                        metrics_res[k] = None

            results[instance_id] = {
                "instance": instance,
                "public_ip": public_ip,
                "private_ip": private_ip,
                "mac_address": mac_address,
                "vnic_id": vnic_id,
                "os_name": os_name,
                "os_version": os_version,
                "cpu_utilization": metrics_res.get("cpu"),
                "memory_utilization": metrics_res.get("mem"),
                "disk_utilization": metrics_res.get("disk"),
                "boot_size_gb": self.boot_sizes.get(
                    self.compute_client, self.blockstorage_client, instance
                ),
                "network_bytes_in": metrics_res.get("net_in"),
                "network_bytes_out": metrics_res.get("net_out"),
                "disk_bytes_read": metrics_res.get("disk_read_bytes"),
                "disk_bytes_written": metrics_res.get("disk_write_bytes"),
                "disk_iops_read": metrics_res.get("disk_read_iops"),
                "disk_iops_written": metrics_res.get("disk_write_iops"),
                "network_drop_in": metrics_res.get("net_drop_in"),
                "network_drop_out": metrics_res.get("net_drop_out"),
                "network_error_in": metrics_res.get("net_err_in"),
                "network_error_out": metrics_res.get("net_err_out"),
                "load_average": metrics_res.get("load_avg"),
                "network_throttle_in": metrics_res.get("net_throttle_in"),
                "network_throttle_out": metrics_res.get("net_throttle_out"),
                "vnic_conntrack_utilization": metrics_res.get("vnic_conntrack"),
            }

        # Fetch Account-Wide Metrics (Budgets, Limits, Announcements, Object Storage) concurrently
        account_data: dict[str, Any] = {}

        def _fetch_budget() -> dict[str, Any] | None:
            if not self.budget_client:
                return None
            try:
                budgets = self.budget_client.list_budgets(self.config["tenancy"]).data
                if budgets:
                    b = budgets[0]
                    return {
                        "amount": b.amount,
                        "actual_spend": b.actual_spend,
                        "forecasted_spend": b.forecasted_spend,
                        "alert_rule_count": b.alert_rule_count,
                    }
            except Exception as err:
                LOGGER.debug("Failed to fetch budgets: %s", err)
            return None

        def _fetch_limits() -> dict[str, float]:
            if not self.limits_client or not self.identity_client:
                return {}
            try:
                ads = self.identity_client.list_availability_domains(
                    self.config["tenancy"]
                ).data
                relevant_limits = {
                    "standard-a1-memory-count": 0.0,
                    "standard-a1-core-count": 0.0,
                }
                for ad in ads:
                    try:
                        limits = self.limits_client.list_limit_values(
                            compartment_id=self.config["tenancy"],
                            service_name="compute",
                            availability_domain=ad.name,
                        ).data
                        for limit in limits:
                            if limit.name == "standard-a1-memory-count":
                                relevant_limits["standard-a1-memory-count"] += float(
                                    limit.value
                                )
                            elif limit.name == "standard-a1-core-count":
                                relevant_limits["standard-a1-core-count"] += float(
                                    limit.value
                                )
                    except Exception as err:
                        LOGGER.debug(
                            "Failed to fetch limits for AD %s: %s", ad.name, err
                        )

                if relevant_limits["standard-a1-core-count"] == 0:
                    limits = self.limits_client.list_limit_values(
                        compartment_id=self.config["tenancy"],
                        service_name="compute",
                    ).data
                    for limit in limits:
                        if limit.name == "standard-a1-memory-count":
                            relevant_limits["standard-a1-memory-count"] = float(
                                limit.value
                            )
                        elif limit.name == "standard-a1-core-count":
                            relevant_limits["standard-a1-core-count"] = float(
                                limit.value
                            )

                return relevant_limits
            except Exception as err:
                LOGGER.debug("Failed to fetch limits: %s", err)
                return {}

        def _fetch_announcements() -> tuple[int, list[dict[str, Any]]]:
            if not self.announcements_client:
                return 0, []
            try:
                announcements = self.announcements_client.list_announcements(
                    compartment_id=self.config["tenancy"],
                    lifecycle_state="ACTIVE",
                ).data
                details = [
                    {
                        "title": a.summary,
                        "type": a.announcement_type,
                        "time": a.time_one_value.isoformat()
                        if a.time_one_value
                        else None,
                        "reference_ticket": a.reference_ticket_number,
                    }
                    for a in announcements.items
                ]
                return len(announcements.items), details
            except Exception as err:
                LOGGER.debug("Failed to fetch announcements: %s", err)
                return 0, []

        def _fetch_buckets() -> list[dict[str, Any]]:
            if not self.object_storage_client:
                return []
            try:
                namespace = self.object_storage_client.get_namespace().data
                buckets = self.object_storage_client.list_buckets(
                    namespace, self.compartment_id
                ).data
                res = []
                for bucket in buckets:
                    try:
                        b_details = self.object_storage_client.get_bucket(
                            namespace, bucket.name
                        ).data
                        res.append(
                            {
                                "name": bucket.name,
                                "size": b_details.approximate_size,
                                "count": b_details.approximate_count,
                            }
                        )
                    except Exception as err:
                        LOGGER.debug("Could not fetch OCI bucket %s: %s", bucket.name, err)
                return res
            except Exception as err:
                LOGGER.debug("Failed to fetch buckets: %s", err)
                return []

        def _fetch_volumes() -> list[dict[str, Any]]:
            if not self.blockstorage_client:
                return []
            try:
                vols = self.blockstorage_client.list_volumes(
                    compartment_id=self.compartment_id
                ).data
                res = []
                for vol in vols:
                    if vol.lifecycle_state == "TERMINATED":
                        continue
                    now_utc = datetime.now(UTC)
                    start_metric = now_utc - timedelta(minutes=10)
                    throttled_ios = self._get_metric("VolumeThrottledIOs", vol.id, start_metric, now_utc, vol.compartment_id)
                    read_throughput = self._get_metric("VolumeReadThroughput", vol.id, start_metric, now_utc, vol.compartment_id)
                    write_throughput = self._get_metric("VolumeWriteThroughput", vol.id, start_metric, now_utc, vol.compartment_id)
                    res.append(
                        {
                            "id": vol.id,
                            "display_name": vol.display_name,
                            "size_in_gbs": vol.size_in_gbs,
                            "lifecycle_state": vol.lifecycle_state,
                            "volume_throttled_ios": throttled_ios,
                            "volume_read_throughput": read_throughput,
                            "volume_write_throughput": write_throughput,
                        }
                    )
                return res
            except Exception as err:
                LOGGER.debug("Failed to fetch volumes: %s", err)
                return []

        with ThreadPoolExecutor(max_workers=5) as acc_exec:
            future_budget = acc_exec.submit(_fetch_budget)
            future_limits = acc_exec.submit(_fetch_limits)
            future_announcements = acc_exec.submit(_fetch_announcements)
            future_buckets = acc_exec.submit(_fetch_buckets)
            future_volumes = acc_exec.submit(_fetch_volumes)

            budget_res = future_budget.result()
            if budget_res:
                account_data["budget"] = budget_res

            account_data["limits"] = future_limits.result()

            ann_count, ann_details = future_announcements.result()
            account_data["announcements"] = ann_count
            account_data["announcement_details"] = ann_details

            account_data["buckets"] = future_buckets.result()
            account_data["volumes"] = future_volumes.result()

        arm_cfgs = [
            d["instance"].shape_config for d in results.values()
            if d["instance"].shape and "a1" in d["instance"].shape.lower() and getattr(d["instance"], "shape_config", None)
        ]
        account_data["used_arm_ocpu"] = sum(c.ocpus for c in arm_cfgs)
        account_data["used_arm_mem"] = sum(c.memory_in_gbs for c in arm_cfgs)
        from .coordinator_updates import poll_updates_for_coordinator

        oci_updates = poll_updates_for_coordinator(
            self._update_poller, dict(self._entry.options or {}), results,
            self.image_cache, self.compute_client, account_data.get("announcement_details") or [],
        )
        return {"instances": results, "account": account_data, "oci_updates": oci_updates}

    def _get_metric(
        self, metric_name: str, instance_id: str, start_time: datetime, end_time: datetime, compartment_id: str,
    ) -> float | None:
        """Fetch a specific metric from OCI Monitoring."""
        self._ensure_clients()
        assert self.monitoring_client is not None
        return fetch_oci_metric(self.monitoring_client, metric_name, instance_id, compartment_id)
