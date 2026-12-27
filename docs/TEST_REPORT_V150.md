# Campus AI V1.5 Test Report

## Summary

| Suite | Result | Count |
| --- | --- | ---: |
| Existing Python and Streamlit tests | PASS | 115 |
| FastAPI backend tests | PASS | 10 |
| React/Vitest tests | PASS | 13 |
| Playwright Chromium tests | PASS | 5 |
| Playwright Firefox tests | PASS | 5 |
| **Total actual tests** | **PASS** | **148** |

The existing 115-test suite was run with `unittest`. The FastAPI suite was run
with pytest. Frontend unit tests were run with Vitest and React Testing Library.

## Frontend quality checks

- TypeScript strict type checking: PASS
- ESLint: PASS
- Production Vite build: PASS
- npm audit: PASS, zero vulnerabilities

The frontend build produced a 247.50 kB JavaScript bundle and a 17.64 kB CSS
bundle before the final test artifact generation.

## Browser tests

Playwright ran the real FastAPI and Vite servers.

### Viewports

- 1920 x 1080
- 1440 x 900
- 1366 x 768
- 1280 x 720
- 768 x 1024
- 390 x 844
- 360 x 800

All viewports passed:

- welcome heading visibility
- persistent header visibility
- persistent composer visibility
- header/content/composer structural bounds
- no unintended horizontal overflow

### Browser engines

- Chromium: 5/5 PASS
- Firefox: 5/5 PASS

WebKit was not installed or tested.

### Interaction checks

- quick-action backend answers
- desktop conversation
- long conversation scrolling
- mobile drawer open and close
- history survives reload
- theme survives reload
- backend-offline error
- backend recovery
- no browser console errors
- no failed network requests in normal browser checks
- no third-party runtime requests

## Zoom testing

CSS zoom values of 80%, 100%, 125% and 150% were applied in a real Chromium
and Firefox browser and checked for heading visibility and horizontal
overflow. This is CSS zoom simulation, not an actual browser menu/shortcut
zoom test.

## Screenshots

Screenshots are stored in `frontend/testing-artifacts/`:

- `desktop-welcome.png`
- `desktop-conversation.png`
- `long-conversation.png`
- `light-theme.png`
- `mobile-welcome.png`
- `mobile-conversation.png`
- `mobile-sidebar.png`
- `backend-offline.png`

The screenshots were visually inspected. The desktop, mobile and offline
states are readable, the header/composer remain visible and no unintended
horizontal clipping was observed.

## Known limitations

- Actual browser-menu zoom was not performed; CSS zoom simulation was used.
- Scikit-learn backend mode was not tested in the current Python 3.14
  environment because it uses the pure-Python fallback. The compatible
  Python 3.13 `backend\.venv` loaded scikit-learn and reported
  `scikit_learn` as the active backend.
- Node.js was unavailable on the system PATH. Validation used a portable
  Node.js 24.24.0 toolchain.
