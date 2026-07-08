# ============================================================
# LingoFlow Backend — Dockerfile
# Multi-stage build targeting < 200MB final image
# ============================================================

# ── Stage 1: Dependency Builder ──────────────────────────────
FROM python:3.13-slim AS builder

WORKDIR /app

# Install uv (fast Python package manager)
RUN pip install --no-cache-dir uv==0.5.0

# Copy dependency spec first (Docker layer cache optimization)
COPY pyproject.toml .
COPY README.md .

# Install production dependencies only (no dev/test deps)
RUN uv sync --no-dev --frozen

# ── Stage 2: Runtime Image ────────────────────────────────────
FROM python:3.13-slim AS runtime

# Install runtime system deps only
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for security
RUN groupadd --gid 1001 lingoflow && \
    useradd --uid 1001 --gid lingoflow --shell /bin/bash --create-home lingoflow

WORKDIR /app

# Copy the virtual environment from builder
COPY --from=builder /app/.venv /app/.venv

# Copy application code
COPY app/ app/
COPY alembic/ alembic/
COPY alembic.ini .

# Set PATH to use the virtual environment
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH="/app" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Switch to non-root user
USER lingoflow

# Health check (Railway uses this)
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

EXPOSE 8000

# Start Uvicorn with production settings
CMD ["uvicorn", "app.main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--workers", "2", \
     "--loop", "uvloop", \
     "--log-level", "info", \
     "--no-access-log"]
