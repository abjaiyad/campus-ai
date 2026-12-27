# Public educational demo (optional)

The original v1.5.0 tag and local setup are unchanged. The optional deployment
branch runs the **same React client and Python FAQ engine** from a single
origin, with the built frontend served by FastAPI. There is no database or
paid AI API. User-entered text is sent to the host for processing; do not enter
personal data. Chat history remains in browser storage. The demo has a shared
60 chat requests/minute cap and 16 KiB request body cap, and a single worker.
These are modest safeguards, not production security or availability promises.

## Local hosted-mode check (Windows, installed environments)

```powershell
cd frontend
$env:VITE_PUBLIC_DEMO = "true"
npm.cmd run lint
npm.cmd run build
Remove-Item Env:VITE_PUBLIC_DEMO
cd ..
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -q
.\backend\.venv\Scripts\python.exe -m uvicorn backend.hosted:create_app_for_server --factory --host 127.0.0.1 --port 8080
```

Open http://127.0.0.1:8080 and send a demo question. Check
http://127.0.0.1:8080/healthz returns `{"ready":true}`. Stop with Ctrl+C. The
normal local scripts and Vite development proxy still work separately.

## Render Docker service

Push the reviewed deployment branch to your GitHub repository. In the Render
dashboard, create one Web Service connected to your repository, selecting the
deployment branch, Docker runtime, root-level Dockerfile and Free compute plan.
Set the HTTP health check path to `/healthz`. Do not add payment details or
paid features if you want to avoid usage charges. The Docker image builds React
with the hosted-demo privacy notice, installs the pinned backend requirements,
runs under a non-root user, and serves the app on the provider's assigned port.
No custom secret or domain is required.

After deployment succeeds, test the actual public HTTPS URL on another device
and check a FAQ answer, readiness, mobile layout, theme and local history.
Only then add the verified URL to the repository README. The original release
tag does not need to change.

Render's free instances may sleep after inactivity, have usage quotas and can
restart. See [free tier terms](https://render.com/docs/free). The Docker build
and real cloud runtime must be verified after the deployment; these are not
implied by the original 148 local test passes.
