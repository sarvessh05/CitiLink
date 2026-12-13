#!/bin/sh
# CitiLink Automated PostGIS Backup & Retention Script
# ====================================================

set -e

BACKUP_DIR="/backups"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="${BACKUP_DIR}/citilink_postgis_${TIMESTAMP}.sql.gz"
RETENTION_DAYS=7

mkdir -p "${BACKUP_DIR}"

echo "[CitiLink Backup] Starting PostGIS automated dump: ${BACKUP_FILE}..."

PGPASSWORD="${POSTGRES_PASSWORD}" pg_dump -h "${POSTGRES_HOST:-postgres}" -U "${POSTGRES_USER:-postgres}" -d "${POSTGRES_DB:-citilink}" | gzip > "${BACKUP_FILE}"

echo "[CitiLink Backup] PostGIS dump successfully created: $(ls -lh "${BACKUP_FILE}" | awk '{print $5}')"

# Retention prune: remove backups older than RETENTION_DAYS
echo "[CitiLink Backup] Cleaning backups older than ${RETENTION_DAYS} days..."
find "${BACKUP_DIR}" -type f -name "citilink_postgis_*.sql.gz" -mtime +${RETENTION_DAYS} -delete || true

echo "[CitiLink Backup] Complete."
