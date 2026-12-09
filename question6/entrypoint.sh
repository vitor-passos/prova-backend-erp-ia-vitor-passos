#!/bin/sh
set -eu
python -m app.db.wait_for_db
if [ "${1:-}" = "uvicorn" ]; then
  alembic upgrade head
  python -m app.db.seed
fi
exec "$@"
