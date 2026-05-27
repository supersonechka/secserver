#!/bin/sh
set -e

WORKERS="${API_WORKERS:-1}"
if [ "${ENVIRONMENT:-development}" = "production" ] && [ "$WORKERS" = "1" ]; then
  WORKERS=2
fi

exec uvicorn app.main:app --host 0.0.0.0 --port 8080 --workers "$WORKERS"
