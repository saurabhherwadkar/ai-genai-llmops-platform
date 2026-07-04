"""
Token auditing and cost attribution tracker.

Tracks token usage per tenant and feature, calculates costs,
monitors budgets, and generates usage reports.
"""

from datetime import datetime, timezone

from llmops_platform.config.settings import get_settings
from llmops_platform.models.schemas import AuditRecord
from llmops_platform.utils.logger import get_logger

# Initialize logger
logger = get_logger(__name__)


class TokenAuditor:
    """
    Tracks token usage, calculates costs, and monitors budgets.

    Provides cost attribution per tenant and feature, budget alerts,
    and usage summary reporting.
    """

    def __init__(self) -> None:
        """Initialize the token auditor."""
        self._settings = get_settings()
        # In-memory storage (production uses database)
        self._records: list[AuditRecord] = []
        # Budget limits per tenant (tenant_id -> max_usd)
        self._budgets: dict[str, float] = {}

    def record_usage(self, audit: AuditRecord) -> None:
        """
        Record a token usage event.

        Args:
            audit: The audit record to store.
        """
        self._records.append(audit)
        logger.debug(
            "usage_recorded",
            tenant=audit.tenant_id,
            feature=audit.feature,
            cost=audit.cost_usd,
        )
        # Check budget alert
        self._check_budget_alert(audit.tenant_id)

    def set_budget(self, tenant_id: str, max_usd: float) -> None:
        """
        Set a budget limit for a tenant.

        Args:
            tenant_id: Tenant identifier.
            max_usd: Maximum spend in USD.
        """
        self._budgets[tenant_id] = max_usd
        logger.info("budget_set", tenant=tenant_id, max_usd=max_usd)

    def get_tenant_usage(self, tenant_id: str) -> dict:
        """
        Get usage summary for a specific tenant.

        Args:
            tenant_id: Tenant to query.

        Returns:
            Dictionary with total tokens, cost, and request count.
        """
        tenant_records = [r for r in self._records if r.tenant_id == tenant_id]
        total_input = sum(r.input_tokens for r in tenant_records)
        total_output = sum(r.output_tokens for r in tenant_records)
        total_cost = sum(r.cost_usd for r in tenant_records)

        return {
            "tenant_id": tenant_id,
            "total_requests": len(tenant_records),
            "total_input_tokens": total_input,
            "total_output_tokens": total_output,
            "total_cost_usd": round(total_cost, 6),
            "budget_limit_usd": self._budgets.get(tenant_id),
            "budget_utilization": round(total_cost / self._budgets[tenant_id], 3) if tenant_id in self._budgets else None,
        }

    def get_feature_breakdown(self, tenant_id: str | None = None) -> dict[str, dict]:
        """
        Get cost breakdown by feature.

        Args:
            tenant_id: Optional tenant filter.

        Returns:
            Dictionary mapping features to their usage stats.
        """
        records = self._records
        if tenant_id:
            records = [r for r in records if r.tenant_id == tenant_id]

        # Group by feature
        features: dict[str, dict] = {}
        for record in records:
            if record.feature not in features:
                features[record.feature] = {
                    "requests": 0, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0
                }
            features[record.feature]["requests"] += 1
            features[record.feature]["input_tokens"] += record.input_tokens
            features[record.feature]["output_tokens"] += record.output_tokens
            features[record.feature]["cost_usd"] += record.cost_usd

        # Round costs
        for f in features.values():
            f["cost_usd"] = round(f["cost_usd"], 6)

        return features

    def get_provider_breakdown(self) -> dict[str, dict]:
        """Get usage breakdown by provider."""
        providers: dict[str, dict] = {}
        for record in self._records:
            if record.provider not in providers:
                providers[record.provider] = {
                    "requests": 0, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0
                }
            providers[record.provider]["requests"] += 1
            providers[record.provider]["input_tokens"] += record.input_tokens
            providers[record.provider]["output_tokens"] += record.output_tokens
            providers[record.provider]["cost_usd"] += record.cost_usd

        for p in providers.values():
            p["cost_usd"] = round(p["cost_usd"], 6)

        return providers

    def _check_budget_alert(self, tenant_id: str) -> None:
        """Check if tenant has exceeded budget alert threshold."""
        if tenant_id not in self._budgets:
            return

        usage = self.get_tenant_usage(tenant_id)
        utilization = usage.get("budget_utilization")
        if utilization and utilization >= self._settings.auditing.budget_alert_threshold:
            logger.warning(
                "budget_alert",
                tenant=tenant_id,
                utilization=utilization,
                threshold=self._settings.auditing.budget_alert_threshold,
            )

    def get_all_records(self) -> list[AuditRecord]:
        """Return all audit records."""
        return self._records
