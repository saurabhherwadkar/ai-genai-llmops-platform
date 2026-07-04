"""Pydantic schema definitions for the LLMOps platform."""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class GatewayRequest(BaseModel):
    """Request model for the AI Gateway."""

    prompt: str = Field(description="User prompt")
    system_message: str = Field(default="You are a helpful assistant.")
    provider: str | None = Field(default=None, description="Provider override")
    model: str | None = Field(default=None, description="Model override")
    temperature: float = Field(default=0.7)
    max_tokens: int = Field(default=4096)
    tenant_id: str = Field(default="default", description="Tenant for cost tracking")
    feature: str = Field(default="general", description="Feature for cost attribution")


class GatewayResponse(BaseModel):
    """Response from the AI Gateway."""

    content: str = Field(description="Generated content")
    provider: str = Field(description="Provider that served the request")
    model: str = Field(description="Model used")
    input_tokens: int = Field(default=0)
    output_tokens: int = Field(default=0)
    latency_ms: float = Field(default=0.0)
    cost_usd: float = Field(default=0.0)
    used_fallback: bool = Field(default=False)


class PromptVersion(BaseModel):
    """A single version of a prompt."""

    version: int = Field(description="Version number")
    content: str = Field(description="Prompt template content")
    system_message: str = Field(default="")
    variables: list[str] = Field(default_factory=list, description="Template variables")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    author: str = Field(default="system")
    changelog: str = Field(default="")


class Environment(str, Enum):
    """Deployment environment aliases."""

    DEV = "dev"
    STAGING = "staging"
    PROD = "prod"


class PromptRecord(BaseModel):
    """A prompt with its version history and environment mappings."""

    name: str = Field(description="Unique prompt identifier")
    description: str = Field(default="")
    versions: list[PromptVersion] = Field(default_factory=list)
    environment_aliases: dict[str, int] = Field(
        default_factory=lambda: {"dev": 1, "staging": 1, "prod": 1},
        description="Environment -> version mapping",
    )
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class EvaluationDimension(str, Enum):
    """Evaluation dimensions for LLM-as-Judge."""

    CORRECTNESS = "correctness"
    SAFETY = "safety"
    GROUNDEDNESS = "groundedness"
    RELEVANCE = "relevance"


class EvaluationRequest(BaseModel):
    """Request for LLM-as-Judge evaluation."""

    input_text: str = Field(description="Original input/question")
    output_text: str = Field(description="LLM output to evaluate")
    reference_text: str = Field(default="", description="Ground truth reference")
    context: str = Field(default="", description="Retrieved context for groundedness")
    dimensions: list[str] = Field(
        default_factory=lambda: ["correctness", "safety", "groundedness", "relevance"]
    )


class DimensionScore(BaseModel):
    """Score for a single evaluation dimension."""

    dimension: str = Field(description="Dimension name")
    score: float = Field(description="Score 0.0 to 1.0")
    reasoning: str = Field(default="", description="Judge's reasoning")


class EvaluationResult(BaseModel):
    """Complete evaluation result from LLM-as-Judge."""

    scores: list[DimensionScore] = Field(default_factory=list)
    overall_score: float = Field(default=0.0)
    passed: bool = Field(default=False)
    judge_model: str = Field(default="")
    latency_ms: float = Field(default=0.0)


class AuditRecord(BaseModel):
    """Token usage audit record for cost tracking."""

    request_id: str = Field(description="Unique request ID")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    tenant_id: str = Field(default="default")
    feature: str = Field(default="general")
    provider: str = Field(description="LLM provider used")
    model: str = Field(description="Model used")
    input_tokens: int = Field(default=0)
    output_tokens: int = Field(default=0)
    cost_usd: float = Field(default=0.0)
    latency_ms: float = Field(default=0.0)
