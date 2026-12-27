# Campus AI V1.5 User Guide

## Welcome

The welcome screen offers four quick actions:

- Apply for admission
- Explore courses
- Campus facilities
- Career support

Select a card to ask its supported question.

## Ask a question

Type in the composer at the bottom of the screen.

- Enter sends the message
- Shift+Enter creates a new line
- The send button is disabled for empty messages
- A request can be retried when a network error occurs

Campus AI returns a complete stored answer. It does not simulate token-by-token
AI streaming or show fake reasoning.

## Conversations

The sidebar lists local conversations. You can:

- start a new chat
- reopen a conversation
- rename a conversation
- delete one conversation
- clear all history in Settings

History remains in this browser only. Clearing browser data removes it.

## Export

When a conversation is open:

- the download button exports plain text
- the JSON button exports the conversation as JSON

## Theme and diagnostics

Open Settings to choose:

- light theme
- dark theme
- system theme
- developer diagnostics

Developer diagnostics are disabled by default. They show the actual intent,
decision type, lexical score and measured response time.

## Privacy

Conversation history is stored in browser localStorage. The FastAPI backend
does not store conversation history. Campus AI uses no external AI service,
analytics or cloud database.

The engine does not remember previous questions for answer generation.

## Demo limitation

The FAQ knowledge base contains fictional demonstration information. Verify
important details with official college sources before real use.
