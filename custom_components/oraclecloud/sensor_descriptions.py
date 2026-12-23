"""SensorEntityDescription catalogs for Oracle Cloud Infrastructure."""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, UnitOfDataRate, UnitOfInformation

SENSORS: tuple[SensorEntityDescription, ...] = (
    SensorEntityDescription(
        key="cpu_utilization",
        name="CPU Utilization",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:cpu-64-bit",
    ),
    SensorEntityDescription(
        key="memory_utilization",
        name="Memory Utilization",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key="disk_utilization",
        name="Disk Utilization",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:harddisk",
    ),
    SensorEntityDescription(
        key="network_bytes_in",
        name="Network In",
        native_unit_of_measurement=UnitOfInformation.MEGABYTES,
        device_class=SensorDeviceClass.DATA_SIZE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
    ),
    SensorEntityDescription(
        key="network_bytes_out",
        name="Network Out",
        native_unit_of_measurement=UnitOfInformation.MEGABYTES,
        device_class=SensorDeviceClass.DATA_SIZE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
    ),
    SensorEntityDescription(
        key="instance_state",
        name="Instance State",
        device_class=SensorDeviceClass.ENUM,
        options=[
            "RUNNING",
            "STOPPED",
            "STARTING",
            "STOPPING",
            "TERMINATED",
            "TERMINATING",
            "PROVISIONING",
        ],
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="memory_total",
        name="Total Memory",
        native_unit_of_measurement=UnitOfInformation.GIGABYTES,
        device_class=SensorDeviceClass.DATA_SIZE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="memory_used",
        name="Used Memory",
        native_unit_of_measurement=UnitOfInformation.GIGABYTES,
        device_class=SensorDeviceClass.DATA_SIZE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key="memory_free",
        name="Free Memory",
        native_unit_of_measurement=UnitOfInformation.GIGABYTES,
        device_class=SensorDeviceClass.DATA_SIZE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key="public_ip",
        name="Public IP",
        icon="mdi:ip-network",
    ),
    SensorEntityDescription(
        key="private_ip",
        name="Private IP",
        icon="mdi:ip-network-outline",
        entity_registry_enabled_default=False,
    ),
    # Advanced Metrics (Disabled by default)
    SensorEntityDescription(
        key="disk_bytes_read",
        name="Disk Read Bytes",
        native_unit_of_measurement=UnitOfInformation.MEGABYTES,
        device_class=SensorDeviceClass.DATA_SIZE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="disk_bytes_written",
        name="Disk Write Bytes",
        native_unit_of_measurement=UnitOfInformation.MEGABYTES,
        device_class=SensorDeviceClass.DATA_SIZE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="disk_iops_read",
        name="Disk Read IOPS",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:harddisk-arrow-down",
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="disk_iops_written",
        name="Disk Write IOPS",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:harddisk-arrow-up",
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="network_drop_in",
        name="Network In Drops",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:network-off-outline",
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="network_drop_out",
        name="Network Out Drops",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:network-off-outline",
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="network_error_in",
        name="Network In Errors",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:alert-circle-outline",
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="network_error_out",
        name="Network Out Errors",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:alert-circle-outline",
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="load_average",
        name="Load Average (1m)",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:speedometer",
        entity_registry_enabled_default=False,
    ),
    # Instance Metadata (Disabled by default)
    SensorEntityDescription(
        key="ocid",
        name="Instance OCID",
        icon="mdi:identifier",
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="fault_domain",
        name="Fault Domain",
        icon="mdi:server-network",
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="time_created",
        name="Created At",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="availability_domain",
        name="Availability Domain",
        icon="mdi:earth",
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="shape",
        name="Shape",
        icon="mdi:cpu-64-bit",
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="region",
        name="Region",
        icon="mdi:map-marker",
        entity_registry_enabled_default=False,
    ),
    # Throttling & Networking (Disabled by default)
    SensorEntityDescription(
        key="network_throttle_in",
        name="Network In Throttled Drops",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:gauge-low",
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="network_throttle_out",
        name="Network Out Throttled Drops",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:gauge-low",
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="vnic_conntrack_utilization",
        name="VNIC Conntrack Utilization",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:lan-pending",
        entity_registry_enabled_default=False,
    ),
)

ACCOUNT_SENSORS: tuple[SensorEntityDescription, ...] = (
    SensorEntityDescription(
        key="budget_actual",
        name="Monthly Spend",
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
    ),
    SensorEntityDescription(
        key="budget_forecast",
        name="Forecasted Spend",
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
    ),
    SensorEntityDescription(
        key="announcements_count",
        name="Active Announcements",
        icon="mdi:bullhorn",
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key="used_arm_ocpu",
        name="Used ARM OCPUs",
        icon="mdi:cpu-64-bit",
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key="used_arm_mem",
        name="Used ARM Memory",
        native_unit_of_measurement=UnitOfInformation.GIGABYTES,
        device_class=SensorDeviceClass.DATA_SIZE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key="limit_arm_ocpu",
        name="Remaining ARM OCPUs",
        icon="mdi:cpu-64-bit",
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key="limit_arm_mem",
        name="Remaining ARM Memory",
        native_unit_of_measurement=UnitOfInformation.GIGABYTES,
        device_class=SensorDeviceClass.DATA_SIZE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
)

VOLUME_SENSORS: tuple[SensorEntityDescription, ...] = (
    SensorEntityDescription(
        key="volume_size",
        name="Volume Size",
        native_unit_of_measurement=UnitOfInformation.GIGABYTES,
        device_class=SensorDeviceClass.DATA_SIZE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key="volume_state",
        name="Volume State",
        icon="mdi:database",
    ),
    SensorEntityDescription(
        key="volume_throttled_ios",
        name="Volume Throttled IOPS",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:database-alert-outline",
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="volume_read_throughput",
        name="Volume Read Throughput",
        native_unit_of_measurement=UnitOfDataRate.BYTES_PER_SECOND,
        device_class=SensorDeviceClass.DATA_RATE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="volume_write_throughput",
        name="Volume Write Throughput",
        native_unit_of_measurement=UnitOfDataRate.BYTES_PER_SECOND,
        device_class=SensorDeviceClass.DATA_RATE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
    ),
)

BUCKET_SENSORS: tuple[SensorEntityDescription, ...] = (
    SensorEntityDescription(
        key="bucket_size",
        name="Bucket Size",
        native_unit_of_measurement=UnitOfInformation.BYTES,
        device_class=SensorDeviceClass.DATA_SIZE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key="bucket_count",
        name="Object Count",
        icon="mdi:file-multiple",
        state_class=SensorStateClass.MEASUREMENT,
    ),
)
