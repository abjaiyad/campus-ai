# Campus AI V1.5 Architecture

## Beginner-friendly overview

Campus AI has three main parts:

1. **React frontend** — displays the interface and stores history locally.
2. **FastAPI backend** — validates requests and adapts the existing chatbot.
3. **Existing Python chatbot** — performs all matching and returns stored FAQ
   answers.

The React frontend does not contain chatbot answers. It calls the local API,
and the API calls the existing `CollegeFAQChatbot`.

## Request flow

```mermaid
sequenceDiagram
    participant Student
    participant React
    participant FastAPI
    participant Chatbot
    participant JSON

    Student->>React: Types a question
    React->>FastAPI: POST /api/v1/chat
    FastAPI->>Chatbot: get_diagnostic_result(message)
    Chatbot->>JSON: Read existing FAQ facts
    Chatbot-->>FastAPI: Structured decision and answer
    FastAPI-->>React: Typed JSON response
    React-->>Student: Display message
```

## Backend

`backend/main.py` creates the FastAPI application and configures local CORS.
The application lifespan initializes `ChatbotService` once.

`backend/services/chatbot_service.py`:

- creates `CollegeFAQChatbot` with an absolute FAQ path
- initializes once at startup
- protects shared chatbot access with a lock
- maps existing decisions to `answer`, `clarification` or `fallback`
- builds categories from the actual knowledge base
- measures request latency

The service does not duplicate or modify NLP scoring.

## Frontend

`frontend/src/App.tsx` coordinates:

- health and category loading
- current conversation
- stale request rejection
- local conversation persistence
- export and settings

`AppContext` owns versioned conversation and preference state.

The main layout is a full-height CSS Grid:

```text
Application shell
├── Sidebar
└── Main application
    ├── Persistent header
    ├── Independently scrollable content
    └── Persistent composer and disclaimer
```

`min-height: 0` and `min-width: 0` allow nested content to scroll correctly.

## Local persistence

`localStorage` stores:

- schema version 1
- conversation IDs and titles
- timestamps
- messages
- theme preference
- diagnostics preference

Stored data is validated before use. Invalid JSON or unavailable storage falls
back safely.

Conversation history is UI persistence, not conversational memory. The
existing NLP engine does not receive previous questions as context.

## Legacy application

`app.py` remains a separate Streamlit frontend. It imports the same
`CollegeFAQChatbot` and can run independently at port 8501.

The V1.5 API and React frontend do not replace or delete the legacy app.

## Security and privacy

- CORS allows only explicitly configured local origins
- API request bodies are validated by Pydantic
- Browser-facing internal errors use generic messages
- Private conversation text is not logged
- No external fonts, analytics or AI services are used
- Frontend content uses plain text, never raw HTML
