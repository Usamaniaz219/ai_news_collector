# ─── Stage: Build ────────────────────────────────────────────────────────────
# Use slim image to keep the final layer small
FROM python:3.11-slim

# Prevents Python from writing .pyc files and enables unbuffered stdout/stderr
# (critical for Render log streaming)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# ─── System dependencies ──────────────────────────────────────────────────────
# Install only the C libraries that psycopg2-binary and other packages need at
# runtime. Keep the list minimal to reduce image size.
RUN apt-get update && apt-get install -y --no-install-recommends \
        gcc \
        libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# ─── Install uv & project dependencies ───────────────────────────────────────
# Copy dependency manifest first so Docker can cache this layer independently
# of source-code changes.
COPY pyproject.toml ./

RUN pip install --no-cache-dir uv \
    && uv pip install --system --no-cache -r pyproject.toml

# Install FastAPI + Uvicorn (web server — not in pyproject.toml yet)
RUN pip install --no-cache-dir fastapi uvicorn[standard]

# Install Playwright Chromium browser and necessary OS dependencies
RUN playwright install --with-deps chromium

# ─── Copy application source ──────────────────────────────────────────────────
COPY main.py ./
COPY app/ ./app/

# ─── Runtime configuration ───────────────────────────────────────────────────
# Environment variables are injected at runtime by Render (or docker run -e).
# Do NOT hardcode secrets here.
ENV PORT=8000

# Expose the port for local testing (Render ignores EXPOSE but it documents intent)
EXPOSE 8000

# ─── Entrypoint ──────────────────────────────────────────────────────────────
# Render sets $PORT dynamically. We use shell form so variable substitution works.
CMD uvicorn main:app --host 0.0.0.0 --port $PORT
