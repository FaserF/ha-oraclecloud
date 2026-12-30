"""Read-only OCI cost and usage summaries. No HA state or credentials in results."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

import oci.budget
import oci.usage_api


def error_code(exc: Exception) -> str:
    """Do not forward SDK messages, request bodies or identifiers to the UI."""
    status = getattr(exc, "status", None)
    return {
        400: "query", 401: "auth", 403: "denied", 404: "scope", 429: "limit",
    }.get(status, "failed")


def pages(method, *args):
    """Avoid displaying a truncated page as a complete period."""
    token = None
    for _ in range(100):
        response = method(*args, **({"page": token} if token else {}))
        data = response.data
        yield from (data if isinstance(data, list) else data.items)
        token = response.headers.get("opc-next-page")
        if not token:
            return
    raise ValueError("Excessive billing pagination")


def query(client, tenancy, start, end, groups, *, monthly=False, usage=False):
    request = oci.usage_api.models.RequestSummarizedUsagesDetails(
        tenant_id=tenancy,
        time_usage_started=start,
        time_usage_ended=end,
        granularity="MONTHLY" if monthly else "DAILY",
        query_type="USAGE" if usage else "COST",
        group_by=groups,
        is_aggregate_by_time=False,
    )
    for row in pages(client.request_summarized_usages, request):
        if not row.is_forecast and row.time_usage_started:
            yield row


def aggregate(rows, kind, names):
    """Preserve currency and SKU unit boundaries. Never infer missing charges."""
    totals = defaultdict(Decimal)
    for r in rows:
        date = r.time_usage_started.astimezone(timezone.utc).date().isoformat()
        amount = r.computed_amount
        if kind == "usage":
            amount = r.computed_quantity
            key = (r.service or "", r.sku_name or "", r.unit or "")
        elif kind == "resources":
            key = (r.currency or "", names.get(r.resource_id, ""))
        else:
            key = (r.currency or "", date if kind == "daily" else date[:7], r.service or "")
        if amount is not None:
            totals[key] += Decimal(str(amount))
    return [[*key, float(v)] for key, v in sorted(totals.items())]


def budgets(config):
    client = oci.budget.BudgetClient(config, timeout=(5, 20))
    result = []
    for budget in pages(client.list_budgets, config["tenancy"]):
        rules = []
        failure = None
        if budget.alert_rule_count:
            try:
                rules = [
                    [r.type, r.threshold_type, r.threshold]
                    for r in pages(client.list_alert_rules, budget.id)
                    if r.lifecycle_state != "DELETED"
                ]
            except Exception as exc:
                failure = error_code(exc)
        result.append({
            "name": budget.display_name, "amount": budget.amount,
            "actual": budget.actual_spend, "forecast": budget.forecasted_spend,
            "cycle": budget.reset_period, "rules": rules, "error": failure,
        })
    return result


def fetch(config: dict[str, Any], names: dict[str, str], now: datetime) -> dict:
    """Fetch independent series; one denied optional query must not hide others."""
    today = now.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    first = today.replace(day=1)
    oldest = (first.replace(year=first.year - 1) + timedelta(days=32)).replace(day=1)
    end = today + timedelta(days=1)
    report = {"day": today.date().isoformat(), "errors": {}}
    try:
        client = oci.usage_api.UsageapiClient(config, timeout=(5, 25))
        # The open month comes from daily rows; closed months use calendar bounds.
        requests = {
            "daily": (today - timedelta(days=61), end, ["service"]),
            "monthly": (oldest, first, ["service"]),
            "resources": (first, end, ["resourceId"]),
            "usage": (first, end, ["service", "skuName", "unit"]),
        }
        for kind, args in requests.items():
            try:
                rows = query(
                    client, config["tenancy"], *args,
                    monthly=kind == "monthly", usage=kind == "usage",
                )
                report[kind] = aggregate(rows, kind, names)
            except Exception as exc:
                report["errors"][kind] = error_code(exc)
    except Exception as exc:
        report["errors"]["cost"] = error_code(exc)
    try:
        report["budgets"] = budgets(config)
    except Exception as exc:
        report["errors"]["budgets"] = error_code(exc)
    return report


def inventory(data):
    """Use only existing coordinator data for configured-compartment inventory."""
    instances = data.get("instances", {})
    names = {}
    seen = set()
    counts: dict[str, Any] = {"amd": 0, "arm": 0, "cores": 0, "ram": 0}
    boot = []
    for key, record in instances.items():
        vm = record["instance"]
        name = vm.display_name or "OCI"
        display = name
        suffix = 1
        while display in seen:
            suffix += 1
            display = f"{name} ({suffix})"
        names[key] = display
        seen.add(display)
        shape = str(vm.shape).upper().split(".")
        if any(x.startswith("A") and x[1:].isdigit() for x in shape):
            counts["arm"] += 1
            counts["cores"] += getattr(vm.shape_config, "ocpus", 0) or 0
            counts["ram"] += getattr(vm.shape_config, "memory_in_gbs", 0) or 0
        elif any(x.startswith("E") and x[1:].isdigit() for x in shape):
            counts["amd"] += 1
        boot.append(record.get("boot_size_gb"))
    account = data.get("account", {})
    limits = account.get("limits", {})
    for key, metric in (("core", "used_arm_ocpu"), ("memory", "used_arm_mem")):
        ceiling = limits.get(f"standard-a1-{key}-count")
        used = account.get(metric)
        counts[key] = max(0, ceiling - used) if ceiling and used is not None else None
    volumes = [v.get("size_in_gbs") for v in account.get("volumes", [])]
    counts["boot"] = sum(boot) if boot and None not in boot else None
    counts["block"] = sum(volumes) if volumes and None not in volumes else None
    return names, counts
