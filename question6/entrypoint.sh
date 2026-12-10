#!/bin/sh
set -eu
python -m app.db.wait_for_db
# Só a API migra e cria o admin. O worker sobe depois dela e não disputa o Alembic.
if [ "${1:-}" = "uvicorn" ]; then
  alembic upgrade head
  python -m app.db.seed
fi
exec "$@"
