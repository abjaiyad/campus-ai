# Hosted demo image. Local setup/start scripts and release tag are unchanged.
FROM node:24-bookworm-slim AS frontend-build
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
ENV VITE_PUBLIC_DEMO=true
RUN npm run build

FROM python:3.13-slim-bookworm AS runtime
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
    CAMPUS_AI_CORS_ORIGINS="" PORT=10000
WORKDIR /app
COPY backend/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt \
    && pip check \
    && useradd --create-home --uid 10001 campus
COPY backend/ ./backend/
COPY data/ ./data/
COPY chatbot.py nlp_engine.py nlp_normalizer.py ./
COPY --from=frontend-build /app/frontend/dist/ ./frontend/dist/
USER campus
EXPOSE 10000
CMD ["sh", "-c", "exec python -m uvicorn backend.hosted:create_app_for_server --factory --host 0.0.0.0 --port ${PORT:-10000} --workers 1 --limit-concurrency 32 --no-access-log"]
