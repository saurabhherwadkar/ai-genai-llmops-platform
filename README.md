# AI GenAI LLMOps Platform

Production-grade LLMOps lifecycle management platform with AI Gateway, Prompt Registry, LLM-as-Judge evaluation, and token auditing.

## Key Learning Objectives

- Designing a multi-provider AI Gateway with automatic failover and provider abstraction for resilient LLM serving
- Implementing rate limiting and request throttling strategies to protect production LLM endpoints from abuse
- Building a version-controlled Prompt Registry with diff tracking and environment-based promotion workflows (dev, staging, prod)
- Applying LLM-as-Judge evaluation patterns to automatically score model outputs on correctness, safety, groundedness, and relevance
- Constructing token usage auditing pipelines with per-tenant cost attribution and budget alerting for financial governance
- Architecting CI/CD workflows for ML systems including automated quality gates before prompt or model deployment
- Designing infrastructure-as-code patterns for containerized LLMOps services using Docker and docker-compose
- Implementing structured logging and observability for distributed AI systems to enable debugging and performance monitoring
- Managing configuration across multiple environments using Pydantic Settings, YAML configs, and environment variables
- Applying software engineering best practices (testing, type safety, modular architecture) to production ML/AI platforms

## Table of Contents

1. [Overview](#overview)
2. [Project Structure](#project-structure)
3. [Deployment](#deployment)
4. [Configuration](#configuration)
5. [API Reference](#api-reference)
6. [Testing](#testing)

---

## End-to-End Flow

```mermaid
graph TD
    A[Client Request] --> B[AI Gateway]
    B --> C{Rate Limit OK?}
    C -->|No| D[429 Rate Limited]
    C -->|Yes| E[Primary Provider]
    E -->|Success| F[Response]
    E -->|Failure| G[Fallback Provider]
    G --> F
    F --> H[Token Auditor]
    H --> I[Cost Attribution]
    H --> J[Budget Check]
    J -->|Over Threshold| K[Alert]
    
    L[Prompt Management] --> M[Prompt Registry]
    M --> N[Version Control]
    M --> O[Environment Aliases]
    O --> O1[dev]
    O --> O2[staging]
    O --> O3[prod]
    N --> P[Diff Tracking]
    
    Q[Quality Check] --> R[LLM-as-Judge]
    R --> S[Correctness]
    R --> T[Safety]
    R --> U[Groundedness]
    R --> V[Relevance]
    S & T & U & V --> W[Overall Score]
```

---

## Overview

| Component | Description |
|-----------|-------------|
| AI Gateway | Multi-provider routing with fallback, rate limiting, cost tracking |
| Prompt Registry | Version-controlled prompts with diffs and environment promotion |
| LLM-as-Judge | Automated evaluation across correctness, safety, groundedness, relevance |
| Token Auditor | Usage tracking, cost attribution per tenant/feature, budget alerts |

---

## Project Structure

```
ai-genai-llmops-platform/
├── src/llmops_platform/
│   ├── api/router.py           # REST API endpoints
│   ├── config/settings.py      # Configuration management
│   ├── models/schemas.py       # Pydantic data models
│   ├── utils/logger.py         # Structured logging
│   ├── gateway/router.py       # AI Gateway with fallback
│   ├── prompts/registry.py     # Prompt version control
│   ├── evaluation/judge.py     # LLM-as-Judge pipeline
│   ├── auditing/tracker.py     # Token usage tracking
│   └── main.py                 # FastAPI entry point
├── tests/
├── config/
├── pyproject.toml
├── Dockerfile
└── docker-compose.yml
```

---

## Deployment

```bash
# Install
poetry install

# Configure
cp .env.example .env

# Run
poetry run python -m uvicorn llmops_platform.main:app --reload --port 8000

# Test
poetry run pytest

# Docker
docker-compose up --build
```

---

## Configuration

See `config/application.yaml` for all settings. Key environment variables:

| Variable | Description |
|----------|-------------|
| `ANTHROPIC_API_KEY` | Anthropic API key |
| `OPENAI_API_KEY` | OpenAI API key |
| `APP_ENV` | Environment (development/production) |

---

## API Reference

### Gateway
- `POST /api/v1/gateway/generate` — Route LLM request with fallback

### Prompts
- `POST /api/v1/prompts` — Create prompt
- `GET /api/v1/prompts` — List prompts
- `GET /api/v1/prompts/{name}?environment=dev` — Get prompt version
- `POST /api/v1/prompts/{name}/promote` — Promote between environments
- `GET /api/v1/prompts/{name}/diff` — Diff versions

### Evaluation
- `POST /api/v1/evaluation/judge` — Evaluate output with LLM-as-Judge

### Auditing
- `GET /api/v1/auditing/usage/{tenant_id}` — Tenant usage
- `GET /api/v1/auditing/features` — Feature breakdown
- `GET /api/v1/auditing/providers` — Provider breakdown
- `POST /api/v1/auditing/budget` — Set budget

---

## Testing

```bash
poetry run pytest --cov=src/llmops_platform --cov-report=term-missing
```
