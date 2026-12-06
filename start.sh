#!/bin/sh
set -e
alembic upgrade head
if [ "$SEED_DEMO" = "1" ]; then python -m app.seed; fi
if [ "$RUN_BACKGROUND" = "1" ]; then python -m app.background & fi
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
