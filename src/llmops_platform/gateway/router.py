"""
AI Gateway router providing multi-provider LLM access with fallback,
rate limiting, and cost tracking.
"""

import time
import uuid
from collections import deque
from datetime import datetime, timezone

import anthropic
import openai

from llmops_platform.config.settings import get_settings
from llmops_platform.models.schemas import AuditRecord, GatewayRequest, GatewayResponse
from llmops_platform.utils.logger import get_logger

# Initialize logger
logger = get_logger(__name__)


class RateLimiter:
    """Sliding window rate limiter for API requests."""

    def __init__(self, max_rpm: int = 60) -> None:
        """Initialize with max requests per minute."""
        self._max_rpm = max_rpm
        self._requests: deque = deque()

    def is_allowed(self) -> bool:
        """Check if a request is allowed under the rate limit."""
        now = time.time()
        # Remove requests older than 60 seconds
        while self._requests and self._requests[0] < now - 60:
            self._requests.popleft()
        # Check if under limit
        if len(self._requests) < self._max_rpm:
            self._requests.append(now)
            return True
        return False


class AIGateway:
    """
    Multi-provider AI Gateway with automatic fallback, rate limiting, and cost tracking.

    Routes requests to the primary provider and falls back to secondary
    on failure. Tracks token usage and costs per request.
    """

    def __init__(self) -> None:
        """Initialize the AI Gateway with provider clients and rate limiter."""
        self._settings = get_settings()
        self._rate_limiter = RateLimiter(max_rpm=self._settings.gateway.rate_limit_rpm)
        # Initialize provider clients
        self._anthropic = anthropic.AsyncAnthropic(
            api_key=self._settings.anthropic_api_key,
            timeout=self._settings.gateway.timeout_seconds,
        )
        self._openai = openai.AsyncOpenAI(
            api_key=self._settings.openai_api_key,
            timeout=self._settings.gateway.timeout_seconds,
        )
        # Audit records stored in memory (production would use a database)
        self._audit_log: list[AuditRecord] = []

    async def route(self, request: GatewayRequest) -> GatewayResponse:
        """
        Route a request through the gateway with fallback and rate limiting.

        Args:
            request: The gateway request to route.

        Returns:
            GatewayResponse with content and metadata.

        Raises:
            RuntimeError: If rate limit exceeded and no capacity available.
        """
        # Check rate limit
        if not self._rate_limiter.is_allowed():
            logger.warning("rate_limit_exceeded", tenant=request.tenant_id)
            raise RuntimeError("Rate limit exceeded. Please retry later.")

        # Determine provider and model
        provider = request.provider or self._settings.gateway.default_provider
        model = request.model or self._settings.gateway.default_model

        # Try primary provider
        start_time = time.time()
        try:
            response = await self._call_provider(provider, model, request)
            response.used_fallback = False
            logger.info("gateway_request_success", provider=provider, model=model)
        except Exception as e:
            # Fallback to secondary provider
            logger.warning("primary_provider_failed", provider=provider, error=str(e))
            fallback_provider = self._settings.gateway.fallback_provider
            fallback_model = self._settings.gateway.fallback_model
            response = await self._call_provider(fallback_provider, fallback_model, request)
            response.used_fallback = True
            provider = fallback_provider
            model = fallback_model

        # Calculate latency and cost
        response.latency_ms = round((time.time() - start_time) * 1000, 2)
        response.cost_usd = self._calculate_cost(provider, response.input_tokens, response.output_tokens)

        # Record audit entry
        audit = AuditRecord(
            request_id=str(uuid.uuid4())[:8],
            timestamp=datetime.now(timezone.utc),
            tenant_id=request.tenant_id,
            feature=request.feature,
            provider=provider,
            model=model,
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
            cost_usd=response.cost_usd,
            latency_ms=response.latency_ms,
        )
        self._audit_log.append(audit)

        return response

    async def _call_provider(
        self, provider: str, model: str, request: GatewayRequest
    ) -> GatewayResponse:
        """Call the specified LLM provider."""
        if provider == "anthropic":
            return await self._call_anthropic(model, request)
        elif provider == "openai":
            return await self._call_openai(model, request)
        else:
            raise ValueError(f"Unsupported provider: {provider}")

    async def _call_anthropic(self, model: str, request: GatewayRequest) -> GatewayResponse:
        """Call Anthropic Claude API."""
        message = await self._anthropic.messages.create(
            model=model,
            max_tokens=request.max_tokens,
            temperature=request.temperature,
            system=request.system_message,
            messages=[{"role": "user", "content": request.prompt}],
        )
        content = message.content[0].text if message.content else ""
        return GatewayResponse(
            content=content,
            provider="anthropic",
            model=model,
            input_tokens=message.usage.input_tokens,
            output_tokens=message.usage.output_tokens,
        )

    async def _call_openai(self, model: str, request: GatewayRequest) -> GatewayResponse:
        """Call OpenAI API."""
        completion = await self._openai.chat.completions.create(
            model=model,
            max_tokens=request.max_tokens,
            temperature=request.temperature,
            messages=[
                {"role": "system", "content": request.system_message},
                {"role": "user", "content": request.prompt},
            ],
        )
        content = completion.choices[0].message.content if completion.choices else ""
        input_tokens = completion.usage.prompt_tokens if completion.usage else 0
        output_tokens = completion.usage.completion_tokens if completion.usage else 0
        return GatewayResponse(
            content=content,
            provider="openai",
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )

    def _calculate_cost(self, provider: str, input_tokens: int, output_tokens: int) -> float:
        """Calculate cost in USD for the given token usage."""
        input_cost = self._settings.auditing.cost_per_input_token.get(provider, 0.0)
        output_cost = self._settings.auditing.cost_per_output_token.get(provider, 0.0)
        return round(input_tokens * input_cost + output_tokens * output_cost, 6)

    def get_audit_log(self) -> list[AuditRecord]:
        """Return all audit records."""
        return self._audit_log
