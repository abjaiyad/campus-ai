"""Optional same-origin public demo entry point; local API remains unchanged."""
from collections import deque
from pathlib import Path
from time import monotonic

from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.config import PROJECT_ROOT
from backend.main import create_app


MAX_CHAT_BODY = 16 * 1024
CHAT_REQUESTS_PER_MINUTE = 60


class DemoRequestLimits:
    """Small process-wide demo limits, not a production anti-abuse system."""

    def __init__(self, app, max_body=MAX_CHAT_BODY,
                 max_requests=CHAT_REQUESTS_PER_MINUTE):
        self.app = app
        self.max_body = max_body
        self.max_requests = max_requests
        self.times = deque()

    async def __call__(self, scope, receive, send):
        if (scope["type"] != "http"
                or scope["method"] != "POST"
                or scope["path"] != "/api/v1/chat"):
            await self.app(scope, receive, send)
            return

        now = monotonic()
        while self.times and self.times[0] <= now - 60:
            self.times.popleft()
        if len(self.times) >= self.max_requests:
            await JSONResponse(
                {"detail": "Demo chat is busy. Please retry in a minute."},
                status_code=429, headers={"Retry-After": "60"},
            )(scope, receive, send)
            return
        self.times.append(now)

        chunks = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            if len(chunks) + len(chunk) > self.max_body:
                await JSONResponse(
                    {"detail": "Message request is too large."},
                    status_code=413,
                )(scope, receive, send)
                return
            chunks.extend(chunk)
            if not message.get("more_body", False):
                break

        async def replay():
            nonlocal chunks
            if chunks is not None:
                body = bytes(chunks)
                chunks = None
                return {"type": "http.request", "body": body, "more_body": False}
            return await receive()

        await self.app(scope, replay, send)


def create_hosted_app(static_directory=None, service=None,
                      max_requests=CHAT_REQUESTS_PER_MINUTE):
    """Serve the same API and built React client at a single HTTPS origin."""
    frontend = Path(static_directory or PROJECT_ROOT / "frontend" / "dist")
    if not (frontend / "index.html").is_file():
        raise RuntimeError("Build the React frontend before starting hosted mode.")

    api = create_app(service)
    api.add_middleware(DemoRequestLimits, max_requests=max_requests)

    @api.get("/healthz", include_in_schema=False)
    async def readiness():
        health = api.state.chatbot_service.health()
        ready = health.knowledge_base_ready and health.faq_count == 46
        return JSONResponse({"ready": ready}, status_code=200 if ready else 503)

    # This must remain last so existing /api/v1/* routes take precedence.
    api.mount("/", StaticFiles(directory=frontend, html=True), name="frontend")
    return api


def create_app_for_server():
    return create_hosted_app()
