"""
Settings module for LLMOps platform configuration management.

Loads configuration from YAML files based on active environment
and supports environment variable overrides.
"""

import os
from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings


class GatewaySettings(BaseSettings):
    """AI Gateway configuration."""

    default_provider: str = Field(default="anthropic")
    default_model: str = Field(default="claude-sonnet-4-20250514")
    fallback_provider: str = Field(default="openai")
    fallback_model: str = Field(default="gpt-4o")
    rate_limit_rpm: int = Field(default=60)
    rate_limit_tpm: int = Field(default=100000)
    timeout_seconds: int = Field(default=60)


class PromptSettings(BaseSettings):
    """Prompt Registry configuration."""

    storage_backend: str = Field(default="file")
    prompts_dir: str = Field(default="data/prompts")
    default_environment: str = Field(default="dev")


class EvaluationSettings(BaseSettings):
    """LLM-as-Judge evaluation configuration."""

    judge_model: str = Field(default="claude-sonnet-4-20250514")
    judge_temperature: float = Field(default=0.1)
    dimensions: list[str] = Field(
        default_factory=lambda: ["correctness", "safety", "groundedness", "relevance"]
    )


class AuditingSettings(BaseSettings):
    """Token auditing configuration."""

    enabled: bool = Field(default=True)
    budget_alert_threshold: float = Field(default=0.8)
    cost_per_input_token: dict[str, float] = Field(
        default_factory=lambda: {"anthropic": 0.000003, "openai": 0.000005}
    )
    cost_per_output_token: dict[str, float] = Field(
        default_factory=lambda: {"anthropic": 0.000015, "openai": 0.000015}
    )


class APISettings(BaseSettings):
    """API server configuration."""

    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000)
    reload: bool = Field(default=False)


class LoggingSettings(BaseSettings):
    """Logging configuration."""

    level: str = Field(default="INFO")
    format: str = Field(default="json")
    file: str = Field(default="logs/app.log")


class Settings(BaseSettings):
    """Root application settings."""

    gateway: GatewaySettings = Field(default_factory=GatewaySettings)
    prompts: PromptSettings = Field(default_factory=PromptSettings)
    evaluation: EvaluationSettings = Field(default_factory=EvaluationSettings)
    auditing: AuditingSettings = Field(default_factory=AuditingSettings)
    api: APISettings = Field(default_factory=APISettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)
    anthropic_api_key: str = Field(default="")
    openai_api_key: str = Field(default="")

    model_config = {"env_prefix": "", "env_nested_delimiter": "__"}


def _load_yaml_config(env: str = "development") -> dict:
    """Load YAML config for the given environment."""
    config_dir = Path(__file__).parent.parent.parent.parent / "config"
    env_map = {"development": "dev", "production": "prod"}
    suffix = env_map.get(env, "")
    config_file = config_dir / f"application-{suffix}.yaml" if suffix else config_dir / "application.yaml"
    if not config_file.exists():
        config_file = config_dir / "application.yaml"
    if not config_file.exists():
        return {}
    with open(config_file, "r") as f:
        return yaml.safe_load(f) or {}


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Create and cache the application settings singleton."""
    env = os.getenv("APP_ENV", "development")
    cfg = _load_yaml_config(env)
    return Settings(
        gateway=GatewaySettings(**cfg.get("gateway", {})) if cfg.get("gateway") else GatewaySettings(),
        prompts=PromptSettings(**cfg.get("prompts", {})) if cfg.get("prompts") else PromptSettings(),
        evaluation=EvaluationSettings(**cfg.get("evaluation", {})) if cfg.get("evaluation") else EvaluationSettings(),
        auditing=AuditingSettings(**cfg.get("auditing", {})) if cfg.get("auditing") else AuditingSettings(),
        api=APISettings(**cfg.get("api", {})) if cfg.get("api") else APISettings(),
        logging=LoggingSettings(**cfg.get("logging", {})) if cfg.get("logging") else LoggingSettings(),
    )
