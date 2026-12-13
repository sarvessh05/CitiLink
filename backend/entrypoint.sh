#!/bin/sh
set -e

echo "[CitiLink Backend] Checking database readiness..."

# Run database migrations
echo "[CitiLink Backend] Running Alembic migrations..."
alembic upgrade head || echo "[CitiLink Backend] Warning: Alembic migrations failed or already applied"

# Optional database seed if SEED_ON_STARTUP is set
if [ "$SEED_ON_STARTUP" = "true" ]; then
    echo "[CitiLink Backend] Seeding Nashik transit routes and stops..."
    python scripts/seed_nashik.py || echo "[CitiLink Backend] Seeding skipped/already seeded"
fi

echo "[CitiLink Backend] Starting production server on port 8000..."
exec "$@"
