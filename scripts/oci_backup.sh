#!/usr/bin/env bash
# Virtual Office Nightly Backup & Disk Guardrail Script (OCI)
set -euo pipefail

APP_DIR="/home/ubuntu/virtual-office-dashboard"
BACKUP_DIR="/home/ubuntu/backups/virtual-office"
DB_SRC="$APP_DIR/data/virtual_office.db"
TS="$(date -u +%Y-%m-%d_%H%M)"
TMP_DIR="$(mktemp -d)"

mkdir -p "$BACKUP_DIR"

cleanup() {
  rm -rf "$TMP_DIR"
}
trap cleanup EXIT

# 1. Online-safe SQLite backup using sqlite3 backup API
if [ -f "$DB_SRC" ]; then
  python3 - "$DB_SRC" "$TMP_DIR/virtual_office.db" <<'PY'
import sqlite3, sys
src = sqlite3.connect(sys.argv[1])
dst = sqlite3.connect(sys.argv[2])
with dst:
    src.backup(dst)
dst.close()
src.close()
PY
fi

# 2. Copy dashboard env if readable
if [ -f "$APP_DIR/.env" ]; then
  cp "$APP_DIR/.env" "$TMP_DIR/dashboard.env"
  chmod 600 "$TMP_DIR/dashboard.env"
fi

ARCHIVE="$BACKUP_DIR/vo_backup_${TS}.tar.gz"
tar -czf "$ARCHIVE" -C "$TMP_DIR" .
chmod 600 "$ARCHIVE"
echo "[$(date -u +%FT%TZ)] Backup written: $ARCHIVE ($(du -h "$ARCHIVE" | cut -f1))"

# 3. Retain 14 days of archives
find "$BACKUP_DIR" -name "vo_backup_*.tar.gz" -type f -mtime +14 -delete || true

# 4. Disk usage guardrail (>= 88%)
DISK_PCT=$(df --output=pcent / | tail -n 1 | tr -dc '0-9')
echo "[$(date -u +%FT%TZ)] OCI root disk usage: ${DISK_PCT}%"
if [ "${DISK_PCT:-0}" -ge 88 ]; then
  echo "[$(date -u +%FT%TZ)] WARNING: OCI disk >= 88%, triggering Weekly CEO Review alert"
  curl -sf -X POST http://127.0.0.1:5678/webhook/weekly-review > /dev/null || true
fi
