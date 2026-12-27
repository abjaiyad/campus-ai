"""Pydantic request and response schemas for the Campus AI API."""

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ChatRequest(BaseModel):
    """One local frontend chat request."""

    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=2000)
    conversation_id: str = Field(
        min_length=1,
        max_length=128,
        pattern=r"^[A-Za-z0-9._:-]+$",
    )

    @field_validator("message")
    @classmethod
    def reject_whitespace_only(cls, value):
        """Reject messages that contain no visible text."""
        if not value.strip():
            raise ValueError("message must contain visible text")
        return value


class ChatResponse(BaseModel):
    """A typed response mapped from the existing chatbot result."""

    message_id: str
    conversation_id: str
    answer: str
    decision_type: str
    intent: str | None
    confidence_score: float | None
    response_time_ms: float


class HealthResponse(BaseModel):
    """Current API and knowledge-base readiness."""

    status: str
    application_version: str
    nlp_backend_mode: str
    knowledge_base_ready: bool
    faq_count: int


class Category(BaseModel):
    """One FAQ category and its supported questions."""

    name: str
    questions: list[str]


class QuickAction(BaseModel):
    """A frontend quick action with a real FAQ question."""

    id: str
    title: str
    question: str


class CategoriesResponse(BaseModel):
    """Available categories and quick actions."""

    categories: list[Category]
    quick_actions: list[QuickAction]


class VersionResponse(BaseModel):
    """Release and engine version information."""

    frontend_version: str
    engine_version: str
    legacy_application: dict[str, str]


class ErrorResponse(BaseModel):
    """A safe browser-facing error payload."""

    detail: str
