# Publication review — 27 December 2026

This report records a review of the uploaded Git archive and the preparation of a separate publication copy. The original upload was not modified.

## Evidence

- Original backup: `campus_ai_v1.5.0_backup_20261227_213452.zip` (823,927 bytes).
- Original archive SHA-256: `c99086ccf8e2464e5232d03b1eee2c3313c16a197b581de2cc8671457f48ec4c`.
- ZIP CRC integrity: all entries passed.
- FAQ entries: 46; unique intents: 46; all 46 answers start with “Demo information:”.
- Archived FAQ SHA-256 (LF): `90bfb05e7d3de26572cda22a99c166082d889d44b12f39bbbb4418121a07e89d`.
- Restoring CRLF line endings gives the original release-report FAQ hash: `c560d86555b9fa308b42c0dc5b1cc80bad2b946a52ef3214a96b0bf313545f2f`.
- All application, engine, FAQ and test-case sources preserved; changes are limited to repository documentation, local setup, portable historical evaluation defaults, browser test-runner configuration and organized screenshots.
- Review of common source secret patterns found no obvious credential match. Two email-like values are fictional demo addresses at the reserved `democollege.example` domain. This is not a comprehensive security audit.
- The original browser test runner used a hard-coded Windows user/Copilot session path and developer directory. The publication copy replaces those with paths derived from the repository and installed environments.
- Historical report paths are redacted. Historical screenshots are separated from V1.5. A real V1.5 conversation screenshot supplied by the author is cropped to remove the surrounding editor chrome.
- MIT license added with the author's explicit approval.
- All Python sources parsed with the Python AST, all JSON documents parsed, and all local README links resolved. A byte comparison confirmed preservation of 45 protected application, data, dependency and test-case files.

## Test status

The original reports record 148 passing automated tests. Additional manual results were supplied by the author.

This review environment has Python and Node but lacks required packages including RapidFuzz, Streamlit and pytest; its npm offline cache is incomplete. The attempted Python test import and offline npm installation could not proceed. The project owner subsequently completed a fresh Windows installation and supplied terminal evidence of all 148 automated tests passing, along with successful dependency checks, lint and production build. A comprehensive independent security audit has not been performed.

## Publication steps

Use a new clean extracted folder rather than publishing the previous local commit, which contained the personal path. The original working folder and backup should remain intact. Never force-push over an existing repository. Check remote refs before pushing, inspect the staged file list, use a GitHub no-reply commit email if preferred, then push and tag only after verification.

This project is a local educational demo. The publication is source code on GitHub; it is not a hosted chatbot.
