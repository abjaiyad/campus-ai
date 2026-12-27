# Changelog

## 1.5.0 — 2026-12-27

- Added React + TypeScript + Tailwind CSS frontend and FastAPI adapter.
- Introduced independent scrolling, persistent composer and header, responsive sidebar, light/dark/system themes, local conversation history, copy and text/JSON export.
- Preserved the legacy Streamlit UI, local NLP engine, pure-Python TF-IDF fallback, and 46 fictional FAQ answers.
- Added API, frontend and end-to-end tests. Original local release reports 148 passing tests; the user subsequently reported 10 passing manual checks.
- Publication preparation: removed machine-specific test paths; made setup restore both virtual environments using the frontend lockfile; added release documentation and MIT license. These portability changes were verified with all 148 automated tests passing in a fresh installation.

## 1.4.1 — NLP intelligence optimization

- Improved synonyms, phrase normalization, hybrid matching and fallback decisions.
- Recorded 87.88% development decision accuracy and 68.50% frozen agent-generated evaluation decision accuracy. Retained the known accuracy limitation.

## Earlier versions

- 1.4: classical NLP, TF-IDF, cosine similarity and fuzzy matching.
- 1.3.x: iterative Streamlit layout and scrolling improvements.
- 1.0–1.1: local keyword FAQ chatbot, 46 demonstration FAQs and automated tests.
