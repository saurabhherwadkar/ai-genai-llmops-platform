"""Unit tests for the AI Gateway."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from llmops_platform.gateway.router import AIGateway, RateLimiter
from llmops_platform.models.schemas import GatewayRequest


class TestRateLimiter:
    """Tests for the RateLimiter."""

    def test_allows_within_limit(self) -> None:
        """Test requests within limit are allowed."""
        limiter = RateLimiter(max_rpm=5)
        for _ in range(5):
            assert limiter.is_allowed() is True

    def test_blocks_over_limit(self) -> None:
        """Test requests over limit are blocked."""
        limiter = RateLimiter(max_rpm=2)
        assert limiter.is_allowed() is True
        assert limiter.is_allowed() is True
        assert limiter.is_allowed() is False


class TestAIGateway:
    """Tests for the AI Gateway."""

    @pytest.mark.asyncio
    @patch("llmops_platform.gateway.router.AIGateway._call_provider")
    async def test_route_success(self, mock_call) -> None:
        """Test successful routing."""
        from llmops_platform.models.schemas import GatewayResponse

        mock_call.return_value = GatewayResponse(
            content="Hello!", provider="anthropic", model="claude-sonnet-4-20250514",
            input_tokens=10, output_tokens=5,
        )

        gateway = AIGateway()
        request = GatewayRequest(prompt="Hi", tenant_id="test")
        response = await gateway.route(request)

        assert response.content == "Hello!"
        assert response.used_fallback is False

    @pytest.mark.asyncio
    @patch("llmops_platform.gateway.router.AIGateway._call_provider")
    async def test_route_fallback(self, mock_call) -> None:
        """Test fallback on primary failure."""
        from llmops_platform.models.schemas import GatewayResponse

        # First call fails, second succeeds
        mock_call.side_effect = [
            Exception("Primary down"),
            GatewayResponse(
                content="Fallback response", provider="openai", model="gpt-4o",
                input_tokens=10, output_tokens=5,
            ),
        ]

        gateway = AIGateway()
        request = GatewayRequest(prompt="Hi")
        response = await gateway.route(request)

        assert response.content == "Fallback response"
        assert response.used_fallback is True
