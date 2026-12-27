# Campus AI v1.5.0

A free, locally running college FAQ assistant with a redesigned React interface and FastAPI backend. The original Python NLP engine and Streamlit frontend are retained.

## Highlights

- 46 fictional college FAQs, classical TF-IDF/cosine similarity, fuzzy matching, synonyms and confidence-based decisions.
- Responsive chat with independent scrolling, themes, local conversation history, suggested questions and export.
- 148 automated passes documented in the original local release; 10 subsequent user-reported manual passes.
- MIT-licensed source code.

## Limitations

This is an educational demo, not a live college information service or a generative AI chatbot. The frozen agent-generated evaluation had 68.50% decision accuracy. No independent human evaluation is claimed. Browser tests were originally run on Chromium and Firefox, not WebKit. The original report recorded simulated zoom checks; the owner later reported actual browser zoom checks.

Publication-only setup, test-path and documentation changes were verified through a fresh installation and 148 passing automated tests on Windows. See the README for setup and the full release reports for evidence.
