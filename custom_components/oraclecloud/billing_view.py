"""Admin-only account summaries cached independently from compute polling."""

from __future__ import annotations

import asyncio
import hashlib
import time
from datetime import datetime, timedelta, timezone

from aiohttp import web
from homeassistant.components.http import KEY_HASS_USER, HomeAssistantView
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store

from .billing import fetch, inventory
from .const import DOMAIN

INTERVAL = 12 * 3600


class BillingCache:
    """Serialize concurrent refreshes and persist only sanitized aggregate data."""

    def __init__(self, hass, coordinator, entry):
        self.hass = hass
        self.coord = coordinator
        self.lock = asyncio.Lock()
        self.store = Store(hass, 1, f"{DOMAIN}.billing.{entry.entry_id}", private=True)
        identity = [coordinator.config[k] for k in ("tenancy", "user", "region")]
        identity.append(coordinator.compartment_id)
        self.scope = hashlib.sha256("|".join(identity).encode()).hexdigest()
        self.cache = None
        self.active = True

    async def restore(self):
        saved = await self.store.async_load()
        if (
            isinstance(saved, dict)
            and saved.get("scope") == self.scope
            and isinstance(saved.get("report"), dict)
            and isinstance(saved.get("checked"), (int, float))
            and isinstance(saved.get("next"), (int, float))
        ):
            saved["next"] = min(saved["next"], (saved["checked"] // 86400 + 1) * 86400)
            self.cache = saved

    async def tick(self, _now):
        if self.active and self.cache and time.time() >= self.cache["next"]:
            await self.read(False)

    def stop(self):
        self.active = False

    async def read(self, force):
        async with self.lock:
            if not self.active:
                raise web.HTTPServiceUnavailable()
            now = time.time()
            names, stats = inventory(self.coord.data or {})
            cached = self.cache
            if not cached or now >= cached["next"] or (force and now - cached["checked"] >= 60):
                started = datetime.now(timezone.utc)
                report = await self.hass.async_add_executor_job(
                    fetch, dict(self.coord.config), names, started
                )
                if not self.active:
                    raise web.HTTPServiceUnavailable()
                now = time.time()
                retry = bool(report["errors"])
                last_good = {}
                previous = cached or {}
                old = previous.get("report", {})
                if old.get("day") == report.get("day") and not report["errors"].get("cost"):
                    for key, code in report["errors"].items():
                        if code in ("limit", "failed") and key in old:
                            report[key] = old[key]
                            last_good[key] = previous.get("stale", {}).get(
                                key, previous["checked"]
                            )
                midnight = (started.timestamp() // 86400 + 1) * 86400
                cached = {
                    "scope": self.scope, "report": report, "checked": now,
                    "next": min(midnight, now + (3600 if retry else INTERVAL)),
                    "stale": last_good,
                }
                self.cache = cached
                await self.store.async_save(cached)
            return {
                "report": cached["report"], "checked": cached["checked"],
                "stale": cached.get("stale", {}),
                "next": cached["next"], "inventory": stats if self.coord.data else None,
            }


class BillingView(HomeAssistantView):
    """Use POST because the explicit refresh may trigger a new OCI request."""

    url = "/api/oraclecloud/billing"
    name = "api:oraclecloud:billing"
    requires_auth = True

    async def post(self, request):
        if not request[KEY_HASS_USER].is_admin:
            raise web.HTTPForbidden()
        body = await request.json()
        if not isinstance(body, dict):
            raise web.HTTPBadRequest()
        hass = self.hass
        accounts = []
        for coord in list(hass.data.get(DOMAIN, {}).values()):
            cache = getattr(coord, "billing_cache", None)
            if cache and cache.active:
                result = await cache.read(body.get("refresh") is True)
                accounts.append({"name": coord.tenancy_name, **result})
        return web.json_response(accounts, headers={"Cache-Control": "no-store"})


async def setup_billing(hass, entry, coordinator):
    key = f"{DOMAIN}_billing_view"
    if key not in hass.data:
        view = BillingView()
        view.hass = hass
        hass.http.register_view(view)
        hass.data[key] = True
    cache = BillingCache(hass, coordinator, entry)
    coordinator.billing_cache = cache
    entry.async_on_unload(cache.stop)
    try:
        await cache.restore()
    except (OSError, ValueError):
        cache.cache = None
    entry.async_on_unload(async_track_time_interval(hass, cache.tick, timedelta(minutes=15)))
