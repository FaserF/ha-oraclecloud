"""OCI monitoring metric helper extracted from coordinator."""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from typing import Any

import oci

LOGGER = logging.getLogger(__name__)


def fetch_oci_metric(
    monitoring_client: Any,
    metric_name: str,
    instance_id: str,
    compartment_id: str,
) -> float | None:
    """Fetch the latest value for a specific metric from OCI Monitoring."""
    metric_names = [metric_name]
    if metric_name == "NetworkBytesIn":
        metric_names.append("NetworksBytesIn")
    elif metric_name == "NetworkBytesOut":
        metric_names.append("NetworksBytesOut")
    elif metric_name == "DiskUtilization":
        metric_names.extend(["FilesystemUtilization", "DiskUtilizationPercentage"])
    elif metric_name == "MemoryUtilization":
        metric_names.append("MemoryUtilizationPercentage")

    namespaces = [
        "oci_computeagent",
        "oci_compute_infrastructure",
        "oci_vmi_resource_utilization",
    ]
    if metric_name.startswith(("Network", "DiskBytes", "DiskIops", "Vnic", "Volume")):
        namespaces = [
            "oci_compute_infrastructure",
            "oci_computeagent",
            "oci_vmi_resource_utilization",
            "oci_vcn",
            "oci_blockstore",
        ]

    now = datetime.now(UTC)
    end_time_eff = now - timedelta(minutes=2)
    start_time_eff = now - timedelta(minutes=62)

    for namespace in namespaces:
        for name in metric_names:
            for interval in ("[1m]", "[5m]"):
                try:
                    details = oci.monitoring.models.SummarizeMetricsDataDetails(
                        namespace=namespace,
                        query=f'{name}{interval}{{resourceId="{instance_id}"}}.mean()',
                        start_time=start_time_eff,
                        end_time=end_time_eff,
                    )
                    stats = monitoring_client.summarize_metrics_data(
                        compartment_id, details
                    ).data
                    if stats and stats[0].aggregated_datapoints:
                        val = stats[0].aggregated_datapoints[-1].value
                        if val is not None:
                            return round(float(val), 2)
                except Exception as err:
                    LOGGER.debug(
                        "Failed to fetch metric %s (%s) from %s for %s: %s",
                        name, interval, namespace, instance_id, err,
                    )
    return None
