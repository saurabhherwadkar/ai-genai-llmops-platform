"""
FastAPI router for the LLMOps platform endpoints.

Provides REST APIs for the AI Gateway, Prompt Registry,
LLM-as-Judge evaluation, and token auditing.
"""

from fastapi import APIRouter, HTTPException

from llmops_platform.auditing.tracker import TokenAuditor
from llmops_platform.evaluation.judge import LLMJudge
from llmops_platform.gateway.router import AIGateway
from llmops_platform.models.schemas import (
    EvaluationRequest,
    EvaluationResult,
    GatewayRequest,
    GatewayResponse,
    PromptRecord,
)
from llmops_platform.prompts.registry import PromptRegistry
from llmops_platform.utils.logger import get_logger

# Initialize logger
logger = get_logger(__name__)

# Create router
router = APIRouter(prefix="/api/v1", tags=["llmops"])

# Singleton instances
_gateway = AIGateway()
_prompts = PromptRegistry()
_judge = LLMJudge()
_auditor = TokenAuditor()


# === Gateway Endpoints ===
@router.post("/gateway/generate", response_model=GatewayResponse)
async def gateway_generate(request: GatewayRequest) -> GatewayResponse:
    """Route a generation request through the AI Gateway."""
    try:
        response = await _gateway.route(request)
        return response
    except RuntimeError as e:
        raise HTTPException(status_code=429, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


# === Prompt Registry Endpoints ===
@router.post("/prompts", response_model=PromptRecord)
async def create_prompt(name: str, content: str, description: str = "", system_message: str = "") -> PromptRecord:
    """Create a new prompt in the registry."""
    try:
        return _prompts.create_prompt(name=name, content=content, description=description, system_message=system_message)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.get("/prompts")
async def list_prompts() -> list[PromptRecord]:
    """List all prompts in the registry."""
    return _prompts.list_prompts()


@router.get("/prompts/{name}")
async def get_prompt(name: str, environment: str = "dev") -> dict:
    """Get a prompt version for the specified environment."""
    version = _prompts.get_prompt(name, environment)
    if not version:
        raise HTTPException(status_code=404, detail=f"Prompt '{name}' not found.")
    return version.model_dump()


@router.post("/prompts/{name}/promote")
async def promote_prompt(name: str, from_env: str, to_env: str) -> dict:
    """Promote a prompt version between environments."""
    try:
        version_num = _prompts.promote(name, from_env, to_env)
        return {"promoted": True, "version": version_num, "from": from_env, "to": to_env}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.get("/prompts/{name}/diff")
async def diff_prompt(name: str, version_a: int, version_b: int) -> dict:
    """Get diff between two prompt versions."""
    try:
        diff_text = _prompts.diff(name, version_a, version_b)
        return {"name": name, "version_a": version_a, "version_b": version_b, "diff": diff_text}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


# === Evaluation Endpoints ===
@router.post("/evaluation/judge", response_model=EvaluationResult)
async def evaluate_output(request: EvaluationRequest) -> EvaluationResult:
    """Evaluate an LLM output using LLM-as-Judge."""
    try:
        return await _judge.evaluate(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


# === Auditing Endpoints ===
@router.get("/auditing/usage/{tenant_id}")
async def get_tenant_usage(tenant_id: str) -> dict:
    """Get usage summary for a tenant."""
    return _auditor.get_tenant_usage(tenant_id)


@router.get("/auditing/features")
async def get_feature_breakdown(tenant_id: str | None = None) -> dict:
    """Get cost breakdown by feature."""
    return _auditor.get_feature_breakdown(tenant_id)


@router.get("/auditing/providers")
async def get_provider_breakdown() -> dict:
    """Get usage breakdown by provider."""
    return _auditor.get_provider_breakdown()


@router.post("/auditing/budget")
async def set_budget(tenant_id: str, max_usd: float) -> dict:
    """Set budget limit for a tenant."""
    _auditor.set_budget(tenant_id, max_usd)
    return {"tenant_id": tenant_id, "max_usd": max_usd}


# === Health ===
@router.get("/health")
async def health() -> dict:
    """Health check endpoint."""
    return {"status": "healthy", "service": "llmops-platform"}
