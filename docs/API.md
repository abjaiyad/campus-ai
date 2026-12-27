# Campus AI API

The API runs on `http://127.0.0.1:8000` by default. OpenAPI documentation is
available at `http://127.0.0.1:8000/docs`.

## GET `/api/v1/health`

Example response:

```json
{
  "status": "healthy",
  "application_version": "V1.5",
  "nlp_backend_mode": "pure_python_fallback",
  "knowledge_base_ready": true,
  "faq_count": 46
}
```

`status` can be `healthy`, `degraded` or `unavailable`.

## POST `/api/v1/chat`

Request:

```json
{
  "message": "How can I apply for admission?",
  "conversation_id": "local-conversation-id"
}
```

Validation:

- message: 1–2,000 characters, not whitespace-only
- conversation_id: 1–128 characters using letters, numbers, `.`, `_`, `:` or `-`
- malformed JSON and extra fields are rejected

Example response:

```json
{
  "message_id": "generated-unique-id",
  "conversation_id": "local-conversation-id",
  "answer": "The existing stored FAQ answer",
  "decision_type": "answer",
  "intent": "admission_process",
  "confidence_score": 1.0,
  "response_time_ms": 12.4
}
```

`decision_type` is mapped from the existing engine:

- `answer` — exact, rule or NLP direct answer
- `clarification` — multiple or near-tied possibilities
- `fallback` — unknown or unsupported question

Confidence is a lexical score, not a calibrated probability. It is `null` for
fallback responses.

## GET `/api/v1/categories`

Returns actual FAQ categories and supported quick-action questions:

```json
{
  "categories": [
    {
      "name": "Admission",
      "questions": ["How do I apply for admission?"]
    }
  ],
  "quick_actions": [
    {
      "id": "admission",
      "title": "Apply for admission",
      "question": "How do I apply for admission?"
    }
  ]
}
```

## GET `/api/v1/version`

Example response:

```json
{
  "frontend_version": "V1.5",
  "engine_version": "V1.4.1",
  "legacy_application": {
    "name": "Campus AI Streamlit",
    "version": "V1.4.1"
  }
}
```

## Error behavior

Invalid requests return HTTP 422. Unexpected internal failures return HTTP 500
with a generic browser-facing message. Internal stack traces are not returned.
