"""Main application entry point for the LLMOps platform."""

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI

from llmops_platform.api.router import router
from llmops_platform.config.settings import get_settings
from llmops_platform.utils.logger import get_logger

load_dotenv()
logger = get_logger(__name__)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="LLMOps Platform API",
        description="AI Gateway, Prompt Registry, LLM-as-Judge, and Token Auditing",
        version="1.0.0",
    )
    app.include_router(router)

    @app.on_event("startup")
    async def on_startup() -> None:
        settings = get_settings()
        logger.info("application_started", host=settings.api.host, port=settings.api.port)

    return app


app = create_app()

if __name__ == "__main__":
    settings = get_settings()
    uvicorn.run("llmops_platform.main:app", host=settings.api.host, port=settings.api.port, reload=settings.api.reload)
