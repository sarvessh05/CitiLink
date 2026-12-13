# Multi-stage production Dockerfile for CitiLink FastAPI Backend
# ==============================================================

# Stage 1: Build & Dependency Wheel Cache
FROM python:3.11-slim as builder

WORKDIR /build

# Install compilation headers for PostGIS/Shapely/asyncpg
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    gcc \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir --prefix=/install -r requirements.txt

# Stage 2: Minimal Production Runtime
FROM python:3.11-slim as runner

WORKDIR /app

# Install runtime libpq and curl for container healthchecks
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy installed wheels and dependencies from builder stage
COPY --from=builder /install /usr/local

# Create non-root system user for security compliance
RUN groupadd -r citilink && useradd -r -g citilink -d /app -s /sbin/nologin citilink \
    && mkdir -p /app/media/passes /app/media/qr /app/logs \
    && chown -R citilink:citilink /app

# Copy application source code
COPY . /app

# Permissions for entrypoint
RUN chmod +x /app/entrypoint.sh \
    && chown -R citilink:citilink /app

USER citilink

EXPOSE 8000

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8000 \
    ENVIRONMENT=production

HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/api/v1/health || exit 1

ENTRYPOINT ["/app/entrypoint.sh"]
CMD ["gunicorn", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "app.main:app", "--bind", "0.0.0.0:8000", "--timeout", "60", "--access-logfile", "-", "--error-logfile", "-"]
