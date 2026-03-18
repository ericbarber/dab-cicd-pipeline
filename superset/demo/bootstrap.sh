#!/bin/sh
set -eu

: "${POSTGRES_HOST:?POSTGRES_HOST is required}"
: "${POSTGRES_PORT:=5432}"
: "${POSTGRES_DB:=pipeline}"
: "${POSTGRES_USER:=pipeline}"
: "${POSTGRES_PASSWORD:?POSTGRES_PASSWORD is required}"
: "${SUPERSET_ADMIN_USER:=admin}"
: "${SUPERSET_ADMIN_PASSWORD:?SUPERSET_ADMIN_PASSWORD is required}"
: "${SUPERSET_ADMIN_FIRSTNAME:=Superset}"
: "${SUPERSET_ADMIN_LASTNAME:=Admin}"
: "${SUPERSET_ADMIN_EMAIL:=admin@example.com}"
: "${SUPERSET_SECRET_KEY:?SUPERSET_SECRET_KEY is required}"
: "${SUPERSET_PORT:=8088}"

export SUPERSET_METADATA_DB_URI="postgresql+psycopg2://${POSTGRES_USER}:${POSTGRES_PASSWORD}@${POSTGRES_HOST}:${POSTGRES_PORT}/${POSTGRES_DB}"
export SUPERSET_ANALYTICS_DB_URI="${SUPERSET_ANALYTICS_DB_URI:-$SUPERSET_METADATA_DB_URI}"
export SUPERSET_CONFIG_PATH="/app/pythonpath/superset_config.py"

python - <<'PY'
import os
import socket
import time

host = os.environ["POSTGRES_HOST"]
port = int(os.environ.get("POSTGRES_PORT", "5432"))
for _ in range(60):
    try:
        with socket.create_connection((host, port), timeout=2):
            break
    except OSError:
        time.sleep(2)
else:
    raise SystemExit("postgres did not become reachable")
PY

superset db upgrade
superset fab create-admin \
  --username "$SUPERSET_ADMIN_USER" \
  --firstname "$SUPERSET_ADMIN_FIRSTNAME" \
  --lastname "$SUPERSET_ADMIN_LASTNAME" \
  --email "$SUPERSET_ADMIN_EMAIL" \
  --password "$SUPERSET_ADMIN_PASSWORD" || true
superset init
superset set-database-uri -d PostgreSQL -u "$SUPERSET_ANALYTICS_DB_URI"
superset import-directory -o -f /app/superset_bigeye_v2
exec superset run -h 0.0.0.0 -p "$SUPERSET_PORT"
