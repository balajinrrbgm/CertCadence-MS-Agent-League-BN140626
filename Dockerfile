# ── CertCadence — Hosted Agent container image ──────────────────────────────
# Packages the multi-agent orchestrator as a container suitable for Foundry
# Agent Service "Hosted Agents" (push to Azure Container Registry → deploy).
# Secrets are NOT baked in; supply Azure config via env / managed identity.

FROM python:3.12-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app/src \
    CERTCADENCE_PORT=8080

WORKDIR /app

# Install dependencies first for better layer caching.
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application.
COPY src ./src
COPY web ./web
COPY data ./data

# Run as a non-root user (security best practice).
RUN useradd --create-home --uid 10001 appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8080

# Lightweight container healthcheck against the capability endpoint.
HEALTHCHECK --interval=30s --timeout=4s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8080/api/health').status==200 else 1)"

CMD ["python", "-m", "certcadence"]
