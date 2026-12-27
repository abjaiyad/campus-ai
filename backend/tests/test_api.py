"""API tests using an isolated in-process FastAPI app."""

from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from backend.main import create_app
from backend.services.chatbot_service import ChatbotService
from chatbot import CollegeFAQChatbot


PROJECT_ROOT = __file__.rsplit("backend", 1)[0]
FAQ_PATH = PROJECT_ROOT + "data/faqs.json"


def make_client():
    chatbot = CollegeFAQChatbot(FAQ_PATH)
    service = ChatbotService(chatbot=chatbot)
    return TestClient(create_app(service))


def test_health_version_and_categories():
    with make_client() as client:
        health = client.get("/api/v1/health")
        assert health.status_code == 200
        assert health.json()["knowledge_base_ready"] is True
        assert health.json()["faq_count"] == 46

        version = client.get("/api/v1/version")
        assert version.status_code == 200
        assert version.json()["frontend_version"] == "V1.5"

        categories = client.get("/api/v1/categories")
        assert categories.status_code == 200
        assert categories.json()["categories"]
        assert categories.json()["quick_actions"]


def test_valid_chat_and_direct_engine_equivalence():
    chatbot = CollegeFAQChatbot(FAQ_PATH)
    service = ChatbotService(chatbot=chatbot)
    with TestClient(create_app(service)) as client:
        response = client.post(
            "/api/v1/chat",
            json={
                "message": "What are the course fees?",
                "conversation_id": "local-conversation-1",
            },
        )
        assert response.status_code == 200
        payload = response.json()
        direct = chatbot.get_diagnostic_result(
            "What are the course fees?"
        )
        assert payload["answer"] == direct.answer
        assert payload["intent"] == direct.selected_intent
        assert payload["decision_type"] == "answer"


def test_chat_decision_types_and_unicode():
    with make_client() as client:
        clarification = client.post(
            "/api/v1/chat",
            json={
                "message": "What is the admission and hostel process?",
                "conversation_id": "conversation-1",
            },
        )
        assert clarification.status_code == 200
        assert clarification.json()["decision_type"] == "clarification"

        fallback = client.post(
            "/api/v1/chat",
            json={
                "message": "Tell me about quantum banana technology",
                "conversation_id": "conversation-2",
            },
        )
        assert fallback.status_code == 200
        assert fallback.json()["decision_type"] == "fallback"
        assert fallback.json()["confidence_score"] is None

        unicode_request = client.post(
            "/api/v1/chat",
            json={
                "message": "How can I apply for admission? café",
                "conversation_id": "unicode-1",
            },
        )
        assert unicode_request.status_code == 200


def test_invalid_requests():
    with make_client() as client:
        for message in ["", "   ", "x" * 2001]:
            response = client.post(
                "/api/v1/chat",
                json={"message": message, "conversation_id": "valid-id"},
            )
            assert response.status_code == 422

        invalid_id = client.post(
            "/api/v1/chat",
            json={
                "message": "How do I apply?",
                "conversation_id": "invalid id",
            },
        )
        assert invalid_id.status_code == 422

        malformed = client.post(
            "/api/v1/chat",
            content="{bad",
            headers={"Content-Type": "application/json"},
        )
        assert malformed.status_code == 422


def test_cors_allowed_and_disallowed_origins():
    with make_client() as client:
        allowed = client.options(
            "/api/v1/chat",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "POST",
            },
        )
        assert allowed.status_code == 200
        assert allowed.headers["access-control-allow-origin"] == (
            "http://localhost:5173"
        )

        denied = client.options(
            "/api/v1/chat",
            headers={
                "Origin": "https://example.com",
                "Access-Control-Request-Method": "POST",
            },
        )
        assert "access-control-allow-origin" not in denied.headers


def test_concurrent_requests():
    with make_client() as client:
        def request(index):
            return client.post(
                "/api/v1/chat",
                json={
                    "message": "What are the course fees?",
                    "conversation_id": f"conversation-{index}",
                },
            )

        with ThreadPoolExecutor(max_workers=8) as executor:
            responses = list(executor.map(request, range(16)))
        assert all(response.status_code == 200 for response in responses)


def test_unavailable_engine_is_reported_safely():
    chatbot = CollegeFAQChatbot(FAQ_PATH)
    chatbot.nlp_engine = None
    service = ChatbotService(chatbot=chatbot)
    with TestClient(create_app(service)) as client:
        health = client.get("/api/v1/health")
        assert health.status_code == 200
        assert health.json()["status"] == "degraded"
        assert health.json()["nlp_backend_mode"] == "legacy_keywords"


def test_pure_python_fallback_mode_is_reported():
    chatbot = CollegeFAQChatbot(FAQ_PATH)
    chatbot.nlp_engine.degraded_mode = True
    service = ChatbotService(chatbot=chatbot)
    with TestClient(create_app(service)) as client:
        health = client.get("/api/v1/health")
        assert health.status_code == 200
        assert health.json()["nlp_backend_mode"] == (
            "pure_python_fallback"
        )


def test_safe_internal_error_response():
    class FailingChatService:
        def initialize(self):
            return None

        def chat(self, message, conversation_id):
            raise RuntimeError("private internal detail")

    with TestClient(create_app(FailingChatService())) as client:
        response = client.post(
            "/api/v1/chat",
            json={
                "message": "How do I apply?",
                "conversation_id": "safe-error",
            },
        )
        assert response.status_code == 500
        assert "private internal detail" not in response.text
        assert "could not process" in response.json()["detail"]


def test_initialization_failure_is_unavailable():
    def fail():
        raise RuntimeError("cannot initialize")

    service = ChatbotService(chatbot_factory=fail)
    with TestClient(create_app(service)) as client:
        health = client.get("/api/v1/health")
        assert health.status_code == 200
        assert health.json()["status"] == "unavailable"
