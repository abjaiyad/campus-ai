# Campus AI

**A free, local college FAQ assistant built with Python, classical NLP, FastAPI and React.**

![Version 1.5.0](https://img.shields.io/badge/version-1.5.0-blue)
![License MIT](https://img.shields.io/badge/license-MIT-green)

Campus AI makes it easier for students to find answers about admissions, courses, fees, attendance, scholarships, facilities, transportation and more. It retrieves an answer from a local knowledge base rather than generating new facts with an external language model. This project evolved from a simple Python/Streamlit learning project into a full-stack application.

> **Educational demo:** All 46 FAQ answers are fictional. Do not rely on them for real admission, financial or academic decisions.

![Campus AI V1.5 conversation showing attendance questions, sidebar and composer](screenshots/v1.5/desktop-conversation.webp)

*Actual V1.5 application screenshot supplied by the project author; cropped to the application viewport. [Screenshot directory](screenshots/README.md).*

## Features

- 46 local college FAQs with example questions, synonyms and intent phrases
- TF-IDF, cosine similarity, fuzzy matching and hybrid confidence-based scoring
- Clarification and fallback responses for ambiguous or unknown questions
- Separate React/TypeScript frontend and FastAPI API
- Responsive sidebar, persistent header and composer, conversation scrolling
- Dark, light and system themes; local history, copy and text/JSON export
- Optional developer diagnostics; graceful backend/network error handling
- Original Streamlit application and pure-Python TF-IDF fallback preserved
- No paid AI API, API key, cloud database or runtime analytics

## Architecture

```mermaid
flowchart TD
    Student[Student question] --> React[React + TypeScript frontend]
    React -->|POST /api/v1/chat| API[FastAPI]
    API --> Service[ChatbotService]
    Service --> Bot[CollegeFAQChatbot]
    Streamlit[Legacy Streamlit UI] --> Bot
    Bot --> Normalize[Normalize spelling, synonyms and phrases]
    Normalize --> Rank[TF-IDF, cosine similarity, fuzzy and rule evidence]
    FAQ[(46 fictional FAQs)] --> Rank
    Rank --> Decision{Confidence and ambiguity}
    Decision -->|Match| Answer[Stored FAQ answer]
    Decision -->|Ambiguous| Clarify[Ask for clarification]
    Decision -->|Unknown| Fallback[Fallback response]
    Answer --> Response[Display result in calling UI]
    Clarify --> Response
    Fallback --> Response
    React <--> Storage[(Browser localStorage)]
```

The API adapts the existing Python chatbot; the frontend is not the source of FAQ facts. Browser history is local UI persistence, not contextual chatbot memory. See [architecture documentation](docs/ARCHITECTURE.md).

## Technology stack

| Layer | Technologies |
| --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS, Lucide |
| API | Python, FastAPI, Pydantic, Uvicorn |
| NLP | scikit-learn TF-IDF/cosine similarity, RapidFuzz, local normalization and Python fallback |
| Knowledge base | JSON |
| Legacy UI | Streamlit |
| Testing | unittest, pytest, Vitest, React Testing Library, Playwright |

## Getting started

### Prerequisites

- Python 3.13 recommended (the original project also used Python 3.14 with fallback mode). Install a Python version compatible with the pinned dependencies.
- Node.js 24 with npm
- Git (optional, for cloning)

Python/npm packages and Playwright browser binaries require internet access during initial setup. Once installed, the regular chatbot runs locally.

### Windows (PowerShell)

Clone or extract this repository, then open PowerShell in the project root:

```powershell
git clone https://github.com/abjaiyad/campus-ai.git
cd campus-ai
```

If you downloaded the ZIP instead, skip the clone command and change to the extracted project folder.

```powershell
python --version
node --version
npm --version
powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1
```

The setup script creates both `backend\.venv` and `.venv`, installs the pinned Python packages, and uses the committed npm lockfile. It uses the Python executable on your PATH by default. If another compatible interpreter is installed, pass `-PythonExecutable "C:\path\to\python.exe"` to the setup script. No administrator permissions or Copilot subscription are required.

Once both local servers are running, open **http://127.0.0.1:5173** on your own computer. Stop the servers with Ctrl+C. This loopback address is not a public live demo. For optional public hosting, see [the hosting guide](docs/HOSTING.md).

<details>
<summary>Manual setup and separate terminals</summary>

From the project root:

```powershell
python -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cd frontend
npm ci
cd ..
```

Terminal 1 (project root):

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Terminal 2 (project root):

```powershell
cd frontend
npm run dev
```

On Linux/macOS, equivalent virtual environment executables are `backend/.venv/bin/python` and `.venv/bin/python`; use the same pip and uvicorn module commands, and run npm from the frontend directory. The PowerShell scripts target Windows. Cross-platform setup has not been fully rerun for this publication package.

</details>

### Local services

| Service | Address |
| --- | --- |
| React application | http://127.0.0.1:5173 |
| FastAPI | http://127.0.0.1:8000 |
| API health | http://127.0.0.1:8000/api/v1/health |
| Interactive API docs | http://127.0.0.1:8000/docs |
| Legacy Streamlit (start separately) | http://127.0.0.1:8501 |

Run the original UI separately using:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Swagger UI may load external documentation assets; the regular React chatbot does not need an external AI service.

## Example API request

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/chat -ContentType "application/json" -Body '{"message":"How can I apply for admission?","conversation_id":"demo"}'
```

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/v1/health` | Service and FAQ status |
| POST | `/api/v1/chat` | Ask a question |
| GET | `/api/v1/categories` | Categories and suggestions |
| GET | `/api/v1/version` | Component versions |

See [API documentation](docs/API.md) and the [user guide](docs/USER_GUIDE.md).

## Repository layout

```text
campus-ai/
├── app.py                     # Original Streamlit UI
├── chatbot.py                 # Chatbot controller
├── nlp_engine.py              # Local NLP ranking and confidence
├── nlp_normalizer.py          # Text normalization
├── data/                      # 46 FAQ answers, synonyms, phrases
├── backend/                   # FastAPI, service and API tests
├── frontend/                  # React, frontend and browser tests
├── tests/                     # Original Python / NLP / UI tests
├── evaluation/                # Datasets, evaluation scripts and results
├── screenshots/                # V1.5 and historical screenshot evidence
├── scripts/                   # Windows setup, start and test
├── docs/                      # Architecture, API and release reports
└── LICENSE                    # MIT
```

## Testing and evaluation

The original local V1.5 release report documented these results:

| Suite | Reported passing tests |
| --- | ---: |
| Python, NLP and Streamlit | 115 |
| FastAPI | 10 |
| React/Vitest | 13 |
| Playwright Chromium | 5 |
| Playwright Firefox | 5 |
| **Total** | **148** |

The original report also recorded successful lint, compilation and production-build checks. The author subsequently reported ten manual passes, including actual browser zoom at 80%, 100%, 125% and 150%, long conversations, restart, copy, export and themes. The latter are user-reported, not independently rerun.

**Publication verification:** the uploaded backup was integrity-checked, the preserved FAQ count and hash verified, and portable setup/test configuration and documentation prepared. A fresh local Windows installation on 27 December 2026 passed all 148 automated tests using Python 3.13.17 and Node.js 26.15.1. Dependency checks, ESLint, TypeScript compilation and the production build also passed.

Install Chromium and Firefox before running the complete suite:

```powershell
cd frontend
npx playwright install chromium firefox
cd ..
powershell -ExecutionPolicy Bypass -File .\scripts\test.ps1
```

Individual checks:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -q
cd frontend
npm test
npm run lint
npm run build
npm run e2e
```

Playwright starts the local backend and frontend when needed. The config locates the project's virtual environment instead of using a developer-specific path. Set `CAMPUS_AI_PYTHON` to a trusted Python executable path to override discovery.

Historical V1.4.1 results (unchanged by V1.5):

| Metric | Reported result |
| --- | ---: |
| Development decision accuracy (132 questions) | 87.88% |
| Frozen agent-generated decision accuracy (200 questions) | 68.50% |
| Development incorrect-answer rate | 3.57% |

The frozen assessment is a separate agent-generated dataset, not an independent human audit. Its score is below the original 85% target. Evaluation scripts comparing against older versions need a separately saved, trusted baseline directory (pass `--baseline-dir`); historical backups are not included in this repository.

See the [test report](docs/TEST_REPORT_V150.md), [release report](docs/RELEASE_REPORT_V150.md), [V1.4.1 evaluation report](V1.4.1_RELEASE_REPORT.md) and [publication review](docs/PUBLICATION_REVIEW.md).

## Privacy and limitations

- No real college information is provided. The chatbot retrieves predefined answers and is not a general-purpose generative AI.
- Browser history and exports may contain user-entered text. The application does not encrypt browser history.
- The backend does not persist conversations. Do not enter passwords or sensitive student records.
- The pure-Python fallback replaces the scikit-learn TF-IDF implementation when needed; RapidFuzz remains a dependency.
- The local development application is not intended for public internet exposure without further hardening.
- Package and browser availability and future vulnerability status are not guaranteed.

## Roadmap

- Improve frozen-set accuracy using a separate, independently labeled evaluation set.
- Add college-admin knowledge-base editing with validation.
- Expand accessibility and browser coverage, add reproducible CI.
- Explore multilingual FAQs and additional local deployment options.

## Author and license

Developed by **[Amad Bin Jaiyad](https://github.com/abjaiyad)** as a learning and portfolio project.

Licensed under [MIT](LICENSE). Third-party dependencies retain their respective licenses.

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md) · [Release notes](docs/RELEASE_NOTES_V150.md)
