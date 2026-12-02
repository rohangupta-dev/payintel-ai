# PayIntel AI API image. Build: docker build -t payintel-ai .
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
WORKDIR /app

# Dependencies first (cached layer), then the code.
COPY pyproject.toml uv.lock README.md ./
COPY src ./src
RUN uv sync --frozen --no-dev

COPY data ./data
COPY evals ./evals
COPY config ./config

# Run as a non-root user.
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

# Build the search indexes (needs the API key at runtime), then serve the API.
CMD ["sh", "-c", "python -m payintel_ai.rag.ingest && uvicorn payintel_ai.api:app --host 0.0.0.0 --port 8000"]
