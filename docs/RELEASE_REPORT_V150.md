# Campus AI V1.5 Release Report

## A. Release decision

**PARTIAL PASS**

The implementation and all automated/browser checks passed. The release is
not marked full PASS because actual browser-menu zoom was not performed;
CSS zoom simulation was used and is documented as a limitation.

## B. Backup verification

- Backup location (historical path; project-parent redacted):
  `<project-parent>\college_faq_chatbot_v1.4.1_backup_20261227_195923`
- Project files in manifest: 44
- Manifest verification: PASS
- Backup recoverability: PASS
- FAQ hash before: `C560D86555B9FA308B42C0DC5B1CC80BAD2B946A52EF3214A96B0BF313545F2F`
- FAQ hash after: `C560D86555B9FA308B42C0DC5B1CC80BAD2B946A52EF3214A96B0BF313545F2F`
- FAQ entries: 46
- Stored answers: 46

The backup manifest was verified against every copied file.

## C. Implementation summary

### Created

- `backend/` FastAPI application, schemas, service, requirements and tests
- `frontend/` React TypeScript application, tests and Playwright suite
- `scripts/setup.ps1`
- `scripts/start.ps1`
- `scripts/test.ps1`
- `docs/ARCHITECTURE.md`
- `docs/API.md`
- `docs/USER_GUIDE.md`
- `docs/TEST_REPORT_V150.md`
- `docs/RELEASE_REPORT_V150.md`

### Modified

- `README.md`
- `.gitignore`

### Preserved

- `app.py`
- `chatbot.py`
- `nlp_engine.py`
- `nlp_normalizer.py`
- `data/faqs.json`
- `data/synonyms.json`
- `data/intent_phrases.json`
- Existing tests and evaluation datasets

### Features

- FastAPI health, chat, categories and version endpoints
- startup chatbot initialization and thread-safe request access
- local CORS for permitted frontend origins
- responsive React layout with persistent header/composer
- desktop sidebar and accessible mobile drawer
- welcome quick actions
- local conversation history, rename, delete and clear
- text and JSON export
- light, dark and system themes
- developer diagnostics
- stale-response rejection and request cancellation
- backend connection, timeout and invalid-response handling

## D. Automated testing

| Suite | Result |
| --- | --- |
| Existing Python/Streamlit tests | 115 PASS |
| FastAPI tests | 10 PASS |
| React/Vitest tests | 13 PASS |
| Chromium E2E | 5 PASS |
| Firefox E2E | 5 PASS |
| **Total** | **148 PASS** |

Additional checks:

- TypeScript strict checking: PASS
- ESLint: PASS
- Production build: PASS
- npm audit: 0 vulnerabilities
- Legacy Streamlit HTTP check: PASS

## E. NLP regression comparison

| Metric | Baseline | Final |
| --- | ---: | ---: |
| Development accuracy | 87.8788% | 87.8788% |
| Development incorrect-answer rate | 3.5714% | 3.5714% |
| Frozen decision accuracy | 68.5000% | 68.5000% |
| Frozen intent accuracy | 67.9348% | 67.9348% |
| Frozen incorrect-answer rate | 7.0652% | 7.0652% |

No unexplained NLP regression was observed. The existing engine source files
were not modified.

Backend modes:

- Current Python 3.14 legacy environment: `pure_python_fallback`
- Compatible Python 3.13 `backend\.venv`: `scikit_learn`

## F. UI verification

- Viewports: 1920x1080, 1440x900, 1366x768, 1280x720, 768x1024,
  390x844 and 360x800
- Engines: Chromium and Firefox
- Header visibility: PASS
- Composer visibility: PASS
- No unintended horizontal overflow: PASS
- Mobile drawer: PASS
- History and theme reload: PASS
- Backend offline and recovery: PASS
- Screenshots: `frontend/testing-artifacts/`

Zoom:

- CSS zoom simulation at 80%, 100%, 125% and 150%: PASS
- Actual browser-menu zoom shortcut: NOT TESTED

## G. Performance

Measured through `ChatbotService` with 20 representative requests:

- Engine initialization: 1766.263 ms
- Average response latency: 2.996 ms
- Median response latency: 2.566 ms
- P95 response latency: 3.465 ms
- Active backend: pure-Python fallback

These are actual local measurements, not guarantees.

Frontend build: PASS.

## H. Remaining limitations

- Actual browser-menu zoom was not tested.
- The current Python 3.14 legacy environment uses the pure-Python fallback;
  scikit-learn was successfully tested in the separate Python 3.13
  `backend\.venv`.
- Node.js was not on the system PATH; validation used a portable Node.js
  24.24.0 toolchain.
- WebKit was not installed.
- FastAPI test warnings are deprecation warnings from Starlette/FastAPI.
- The existing frozen evaluation remains 68.50% accuracy.

No known application bug was found by the completed checks.

## I. Startup instructions

FastAPI:

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn backend.main:app `
  --host 127.0.0.1 --port 8000
```

React frontend:

```powershell
cd frontend
npm run dev
```

Legacy Streamlit:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Complete tests:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\test.ps1
```

## J. Rollback instructions

1. Keep the current project directory unchanged.
2. Create a separate recovery directory.
3. Copy the verified files from:
   `<project-parent>\college_faq_chatbot_v1.4.1_backup_20261227_195923`
4. Verify the copied FAQ hash:
   `C560D86555B9FA308B42C0DC5B1CC80BAD2B946A52EF3214A96B0BF313545F2F`
5. Run the existing V1.4.1 tests and Streamlit app from the recovery directory.

Do not delete the current project to perform rollback.
