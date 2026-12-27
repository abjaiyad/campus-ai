"""FastAPI application for Campus AI V1.5."""

from contextlib import asynccontextmanager
import logging
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.config import DEFAULT_CORS_ORIGINS
from backend.schemas import ChatRequest, ErrorResponse
from backend.services.chatbot_service import ChatbotService


LOGGER = logging.getLogger("campus_ai.backend")


def _cors_origins():
    """Read explicitly configured local CORS origins."""
    configured = os.getenv("CAMPUS_AI_CORS_ORIGINS")
    if configured is None:
        return list(DEFAULT_CORS_ORIGINS)
    return [
        origin.strip()
        for origin in configured.split(",")
        if origin.strip()
    ]


def create_app(service=None):
    """Create one API app, optionally with an isolated test service."""
    chatbot_service = service or ChatbotService()

    @asynccontextmanager
    async def lifespan(app):
        chatbot_service.initialize()
        yield

    app = FastAPI(
        title="Campus AI API",
        version="V1.5",
        lifespan=lifespan,
    )
    app.state.chatbot_service = chatbot_service
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_cors_origins(),
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )

    @app.get("/api/v1/health")
    async def health():
        return chatbot_service.health()

    @app.post("/api/v1/chat", response_model=None)
    async def chat(request: ChatRequest):
        try:
            return chatbot_service.chat(
                request.message,
                request.conversation_id,
            )
        except Exception as error:
            LOGGER.error(
                "Chat request failed",
                extra={"error_type": type(error).__name__},
            )
            return JSONResponse(
                status_code=500,
                content=ErrorResponse(
                    detail="The local chatbot could not process this request."
                ).model_dump(),
            )

    @app.get("/api/v1/categories")
    async def categories():
        try:
            return chatbot_service.categories()
        except Exception as error:
            LOGGER.error(
                "Categories request failed",
                extra={"error_type": type(error).__name__},
            )
            return JSONResponse(
                status_code=500,
                content=ErrorResponse(
                    detail="The FAQ categories are currently unavailable."
                ).model_dump(),
            )

    @app.get("/api/v1/version")
    async def version():
        return chatbot_service.version()

    return app


app = create_app()
