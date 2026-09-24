#!/bin/sh
set -u

command_name="${1:?management command is required}"
interval="${SCHEDULER_INTERVAL_SECONDS:-60}"

case "$interval" in
    ''|*[!0-9]*)
        echo "SCHEDULER_INTERVAL_SECONDS must be a positive integer." >&2
        exit 2
        ;;
esac

if [ "$interval" -lt 1 ]; then
    echo "SCHEDULER_INTERVAL_SECONDS must be at least 1." >&2
    exit 2
fi

while true; do
    if ! python manage.py "$command_name"; then
        echo "[$command_name] command failed; retrying in ${interval}s." >&2
    fi
    sleep "$interval"
done
