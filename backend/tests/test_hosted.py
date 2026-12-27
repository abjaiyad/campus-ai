"""Smoke tests for deployment integration without modifying the engine tests."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from fastapi.testclient import TestClient

from backend.hosted import create_hosted_app
from backend.schemas import HealthResponse


class FakeService:
    def initialize(self):
        pass

    def health(self):
        return HealthResponse(
            status="healthy", application_version="V1.5",
            nlp_backend_mode="scikit_learn", knowledge_base_ready=True,
            faq_count=46,
        )

    def chat(self, message, conversation_id):
        return {"answer": "Demo answer", "conversation_id": conversation_id}


class HostedDemoTests(TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        static = Path(self.directory.name)
        (static / "index.html").write_text("<h1>Campus AI</h1>", encoding="utf-8")
        self.api = create_hosted_app(static, FakeService(), max_requests=2)
        self.client = TestClient(self.api)
        self.client.__enter__()
        self.addCleanup(self.directory.cleanup)
        self.addCleanup(self.client.__exit__, None, None, None)

    def test_serves_client_and_api(self):
        assert "Campus AI" in self.client.get("/").text
        assert self.client.get("/healthz").status_code == 200
        assert self.client.get("/api/v1/health").json()["faq_count"] == 46
        response = self.client.post("/api/v1/chat", json={
            "message": "How do I apply?", "conversation_id": "demo",
        })
        assert response.status_code == 200
        assert response.json()["answer"] == "Demo answer"

    def test_limited_body(self):
        response = self.client.post("/api/v1/chat", content=b"x" * 17000)
        assert response.status_code == 413

    def test_rate_limit(self):
        data = {"message": "What courses are offered?", "conversation_id": "demo"}
        assert self.client.post("/api/v1/chat", json=data).status_code == 200
        assert self.client.post("/api/v1/chat", json=data).status_code == 200
        assert self.client.post("/api/v1/chat", json=data).status_code == 429
