"""Thread-safe adapter around the existing Campus AI chatbot."""

import logging
from threading import RLock
import time
from uuid import uuid4

from backend.config import (
    ENGINE_VERSION,
    FAQ_PATH,
    FRONTEND_RELEASE_VERSION,
)
from backend.schemas import (
    CategoriesResponse,
    Category,
    ChatResponse,
    HealthResponse,
    QuickAction,
    VersionResponse,
)


LOGGER = logging.getLogger("campus_ai.backend")


class ChatbotService:
    """Initialize once and serialize access to the existing chatbot."""

    def __init__(self, chatbot=None, chatbot_factory=None):
        self._chatbot = chatbot
        self._chatbot_factory = chatbot_factory
        self._lock = RLock()
        self._initialization_error = None

    def initialize(self):
        """Create the chatbot once at application startup."""
        with self._lock:
            if self._chatbot is not None:
                return
            try:
                factory = self._chatbot_factory or self._default_factory
                self._chatbot = factory()
            except Exception as error:
                self._initialization_error = type(error).__name__
                LOGGER.error(
                    "Chatbot initialization failed",
                    extra={"error_type": type(error).__name__},
                )

    def _default_factory(self):
        """Create the existing chatbot with an absolute knowledge path."""
        from chatbot import CollegeFAQChatbot

        return CollegeFAQChatbot(FAQ_PATH)

    @property
    def is_initialized(self):
        """Return whether a chatbot instance is available."""
        return self._chatbot is not None

    def health(self):
        """Return API readiness without exposing internal errors."""
        with self._lock:
            if self._chatbot is None:
                return HealthResponse(
                    status="unavailable",
                    application_version=FRONTEND_RELEASE_VERSION,
                    nlp_backend_mode="unavailable",
                    knowledge_base_ready=False,
                    faq_count=0,
                )

            knowledge_ready = (
                self._chatbot.load_error is None
                and bool(self._chatbot.faqs)
            )
            nlp_engine = self._chatbot.nlp_engine
            if nlp_engine is None:
                backend_mode = "legacy_keywords"
                status = "degraded"
            elif nlp_engine.degraded_mode:
                backend_mode = "pure_python_fallback"
                status = "healthy"
            else:
                backend_mode = "scikit_learn"
                status = "healthy"

            if not knowledge_ready:
                status = "unavailable"
                backend_mode = "unavailable"

            return HealthResponse(
                status=status,
                application_version=FRONTEND_RELEASE_VERSION,
                nlp_backend_mode=backend_mode,
                knowledge_base_ready=knowledge_ready,
                faq_count=len(self._chatbot.faqs),
            )

    def chat(self, message, conversation_id):
        """Run one request through the existing chatbot."""
        started = time.perf_counter()
        with self._lock:
            if self._chatbot is None:
                raise RuntimeError("Chatbot service is not initialized")
            result = self._chatbot.get_diagnostic_result(message)

        elapsed_ms = (time.perf_counter() - started) * 1000
        decision_type = {
            "exact": "answer",
            "rule": "answer",
            "nlp": "answer",
            "clarification": "clarification",
            "fallback": "fallback",
        }.get(result.decision_type, "fallback")
        confidence = (
            float(result.best_score)
            if decision_type in {"answer", "clarification"}
            else None
        )

        return ChatResponse(
            message_id=str(uuid4()),
            conversation_id=conversation_id,
            answer=result.answer,
            decision_type=decision_type,
            intent=result.selected_intent,
            confidence_score=confidence,
            response_time_ms=round(elapsed_ms, 3),
        )

    def categories(self):
        """Build category and quick-action data from the FAQ JSON."""
        with self._lock:
            if self._chatbot is None:
                raise RuntimeError("Chatbot service is not initialized")
            faqs = list(self._chatbot.faqs)

        grouped = {}
        for faq in faqs:
            category = faq.get("category", "Other")
            grouped.setdefault(category, [])
            for example in faq.get("examples", []):
                if example not in grouped[category]:
                    grouped[category].append(example)

        categories = [
            Category(name=name, questions=questions)
            for name, questions in sorted(grouped.items())
        ]

        quick_action_intents = (
            ("admission", "Apply for admission", "admission_process"),
            ("courses", "Explore courses", "courses_available"),
            ("facilities", "Campus facilities", "campus_facilities"),
            ("career", "Career support", "placement_training"),
        )
        faq_by_intent = {faq["intent"]: faq for faq in faqs}
        quick_actions = []
        for action_id, title, intent in quick_action_intents:
            faq = faq_by_intent.get(intent)
            if faq and faq.get("examples"):
                quick_actions.append(
                    QuickAction(
                        id=action_id,
                        title=title,
                        question=faq["examples"][0],
                    )
                )

        return CategoriesResponse(
            categories=categories,
            quick_actions=quick_actions,
        )

    def version(self):
        """Return release and legacy application information."""
        return VersionResponse(
            frontend_version=FRONTEND_RELEASE_VERSION,
            engine_version=ENGINE_VERSION,
            legacy_application={
                "name": "Campus AI Streamlit",
                "version": "V1.4.1",
            },
        )
