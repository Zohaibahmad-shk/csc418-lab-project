#!/bin/sh
# LabNotes users-api entrypoint.
#
# The database password is never hardcoded in the image. Kubernetes
# injects it from a Secret into the DB_PASSWORD environment variable;
# this script builds the DATABASE_URL the application expects.
set -e

DB_HOST="${DB_HOST:-labnotes-db}"
DB_PORT="${DB_PORT:-5432}"
DB_USER="${DB_USER:-labnotes}"
DB_NAME="${DB_NAME:-labnotes}"
DB_PASSWORD="${DB_PASSWORD:-}"

if [ -z "$DB_PASSWORD" ]; then
  echo "DB_PASSWORD is not set (expected from the labnotes-db-secret Secret)"
  exit 1
fi

export DATABASE_URL="postgresql://${DB_USER}:${DB_PASSWORD}@${DB_HOST}:${DB_PORT}/${DB_NAME}"

# Wait until the database accepts TCP connections.
python - <<'PYEOF'
import os
import socket
import time

host = os.environ.get("DB_HOST", "labnotes-db")
port = int(os.environ.get("DB_PORT", "5432"))
for attempt in range(30):
    sock = socket.socket()
    sock.settimeout(2)
    if sock.connect_ex((host, port)) == 0:
        sock.close()
        break
    print(f"Waiting for database at {host}:{port} ... ({attempt + 1}/30)")
    time.sleep(2)
else:
    raise SystemExit("Database was not reachable in time")
PYEOF

# Create the tables and seed the default user once, before gunicorn forks
# its workers. Each worker calls create_app(), and two workers racing
# db.create_all() (and the zohaib seed insert) on a fresh database crash
# with a UniqueViolation (one wins, the other dies and gunicorn shuts the
# service down). After this one-shot init, the workers' create_all() is a
# no-op and the seed finds zohaib already there.
python -c "from app import create_app; create_app()"

# Start the application server (app factory, so gunicorn calls create_app()).
exec python -m gunicorn --bind 0.0.0.0:8002 --workers 2 "app:create_app()"
