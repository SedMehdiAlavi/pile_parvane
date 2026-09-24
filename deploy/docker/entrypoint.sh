#!/bin/sh
set -eu

if [ "${RUN_STARTUP_TASKS:-0}" = "1" ]; then
    echo "[startup] Applying database migrations..."
    python manage.py migrate --noinput

    echo "[startup] Synchronizing roles..."
    python manage.py sync_roles

    echo "[startup] Collecting static files inside the Docker volume..."
    python manage.py collectstatic --noinput
fi

exec "$@"
