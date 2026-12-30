"""Cached read-only lookup of attached OCI boot volume sizes."""

from __future__ import annotations

import logging
from time import monotonic
from typing import Any

_LOGGER = logging.getLogger(__name__)


class BootVolumeSizes:
    """Keep each coordinator's volume metadata isolated from other accounts."""

    def __init__(self) -> None:
        self._cache: dict[str, tuple[float, int | None]] = {}

    def get(self, compute: Any, storage: Any, instance: Any) -> int | None:
        """Resolve only the active boot attachment for this instance."""
        now = monotonic()
        expires, size = self._cache.get(instance.id, (0, None))
        if now < expires:
            return size
        try:
            size = self._lookup(compute, storage, instance)
        except Exception as err:
            # Missing storage permissions must not interrupt instance monitoring.
            _LOGGER.debug("Boot volume metadata unavailable (%s)", type(err).__name__)
            size = None
        self._cache[instance.id] = (now + (21600 if size else 900), size)
        return size

    @staticmethod
    def _lookup(compute: Any, storage: Any, instance: Any) -> int | None:
        page = None
        while True:
            response = compute.list_boot_volume_attachments(
                availability_domain=instance.availability_domain,
                compartment_id=instance.compartment_id,
                instance_id=instance.id,
                page=page,
            )
            for attachment in response.data:
                if (
                    attachment.instance_id == instance.id
                    and attachment.lifecycle_state == "ATTACHED"
                ):
                    volume = storage.get_boot_volume(attachment.boot_volume_id).data
                    size = volume.size_in_gbs
                    return int(size) if size and size > 0 else None
            page = response.headers.get("opc-next-page")
            if not page:
                return None
