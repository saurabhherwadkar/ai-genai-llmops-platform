"""Unit tests for the Token Auditor."""

from datetime import datetime, timezone

import pytest

from llmops_platform.auditing.tracker import TokenAuditor
from llmops_platform.models.schemas import AuditRecord


@pytest.fixture
def auditor() -> TokenAuditor:
    """Create a fresh TokenAuditor."""
    return TokenAuditor()


@pytest.fixture
def sample_record() -> AuditRecord:
    """Create a sample audit record."""
    return AuditRecord(
        request_id="req-001",
        timestamp=datetime.now(timezone.utc),
        tenant_id="tenant-a",
        feature="chat",
        provider="anthropic",
        model="claude-sonnet-4-20250514",
        input_tokens=500,
        output_tokens=200,
        cost_usd=0.0045,
        latency_ms=350.0,
    )


class TestTokenAuditor:
    """Tests for Token Auditor functionality."""

    def test_record_usage(self, auditor: TokenAuditor, sample_record: AuditRecord) -> None:
        """Test recording a usage event."""
        auditor.record_usage(sample_record)
        assert len(auditor.get_all_records()) == 1

    def test_get_tenant_usage(self, auditor: TokenAuditor, sample_record: AuditRecord) -> None:
        """Test getting tenant usage summary."""
        auditor.record_usage(sample_record)
        usage = auditor.get_tenant_usage("tenant-a")
        assert usage["total_requests"] == 1
        assert usage["total_input_tokens"] == 500
        assert usage["total_output_tokens"] == 200
        assert usage["total_cost_usd"] == 0.0045

    def test_feature_breakdown(self, auditor: TokenAuditor) -> None:
        """Test getting cost breakdown by feature."""
        auditor.record_usage(AuditRecord(
            request_id="r1", tenant_id="t1", feature="chat",
            provider="anthropic", model="m1", input_tokens=100, output_tokens=50, cost_usd=0.001
        ))
        auditor.record_usage(AuditRecord(
            request_id="r2", tenant_id="t1", feature="search",
            provider="anthropic", model="m1", input_tokens=200, output_tokens=100, cost_usd=0.002
        ))
        breakdown = auditor.get_feature_breakdown("t1")
        assert "chat" in breakdown
        assert "search" in breakdown
        assert breakdown["chat"]["requests"] == 1
        assert breakdown["search"]["requests"] == 1

    def test_provider_breakdown(self, auditor: TokenAuditor) -> None:
        """Test provider breakdown."""
        auditor.record_usage(AuditRecord(
            request_id="r1", tenant_id="t1", feature="f1",
            provider="anthropic", model="m1", input_tokens=100, output_tokens=50, cost_usd=0.001
        ))
        auditor.record_usage(AuditRecord(
            request_id="r2", tenant_id="t1", feature="f1",
            provider="openai", model="m2", input_tokens=100, output_tokens=50, cost_usd=0.002
        ))
        breakdown = auditor.get_provider_breakdown()
        assert "anthropic" in breakdown
        assert "openai" in breakdown

    def test_budget_setting(self, auditor: TokenAuditor) -> None:
        """Test setting and checking budget."""
        auditor.set_budget("tenant-a", 10.0)
        auditor.record_usage(AuditRecord(
            request_id="r1", tenant_id="tenant-a", feature="f1",
            provider="anthropic", model="m1", input_tokens=100, output_tokens=50, cost_usd=5.0
        ))
        usage = auditor.get_tenant_usage("tenant-a")
        assert usage["budget_limit_usd"] == 10.0
        assert usage["budget_utilization"] == 0.5

    def test_empty_tenant_usage(self, auditor: TokenAuditor) -> None:
        """Test querying nonexistent tenant returns zeros."""
        usage = auditor.get_tenant_usage("nonexistent")
        assert usage["total_requests"] == 0
        assert usage["total_cost_usd"] == 0.0
