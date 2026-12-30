"""Offline billing checks using OCI response models."""
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock, patch

from oci.budget.models import AlertRuleSummary, BudgetSummary
from oci.usage_api.models import UsageAggregation, UsageSummary

from custom_components.oraclecloud import billing


def response(data, page=None):
    return SimpleNamespace(data=data, headers={"opc-next-page": page} if page else {})


def test_billing_pages_and_scope():
    now = datetime(2026, 1, 2, 4, tzinfo=timezone.utc)
    rows = [
        UsageSummary(
            time_usage_started=now, resource_id=key, service="Compute", currency="USD",
            computed_amount=value, computed_quantity=1, sku_name="CPU", unit="hours",
        ) for key, value in [("one", 3), ("other", 0), ("one", -1)]
    ]
    api = Mock()
    api.request_summarized_usages.side_effect = [
        response(UsageAggregation(items=rows[:1]), "second"),
        response(UsageAggregation(items=rows[1:])),
        response(UsageAggregation(items=[])),
        response(UsageAggregation(items=rows)),
        response(UsageAggregation(items=rows)),
    ]
    budgets = Mock()
    budgets.list_budgets.return_value = response([
        BudgetSummary(id="b1", amount=50, actual_spend=12, alert_rule_count=1),
        BudgetSummary(id="b2", amount=25, actual_spend=0),
    ])
    budgets.list_alert_rules.return_value = response([
        AlertRuleSummary(type="ACTUAL", threshold_type="PERCENTAGE", threshold=80),
    ])
    with patch.object(billing.oci.usage_api, "UsageapiClient", return_value=api), patch.object(
        billing.oci.budget, "BudgetClient", return_value=budgets
    ):
        result = billing.fetch({"tenancy": "tenancy"}, {"one": "Test"}, now)
    assert not result["errors"], result["errors"]
    assert result["daily"] == [["USD", "2026-01-02", "Compute", 2]]
    assert result["resources"] == [["USD", "", 0], ["USD", "Test", 2]]
    assert result["usage"] == [["Compute", "CPU", "hours", 3]]
    assert len(result["budgets"]) == 2
    assert result["budgets"][0]["rules"] == [["ACTUAL", "PERCENTAGE", 80]]
    calls = api.request_summarized_usages.call_args_list
    assert calls[1].kwargs["page"] == "second"
    assert calls[2].args[0].time_usage_started.date().isoformat() == "2025-02-01"
    assert calls[2].args[0].time_usage_ended.date().isoformat() == "2026-01-01"


def test_denied_does_not_expose_exception():
    class Denied(Exception):
        status = 403

    with patch.object(billing.oci.usage_api, "UsageapiClient", side_effect=Denied("private")), patch.object(
        billing.oci.budget, "BudgetClient", side_effect=Denied("private")
    ):
        result = billing.fetch({}, {}, datetime.now(timezone.utc))
    assert result["errors"] == {"cost": "denied", "budgets": "denied"}
    assert "private" not in str(result)
