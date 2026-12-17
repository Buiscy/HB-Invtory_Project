#!/bin/bash
# Start the hbntory API. Secrets live in .env, never in this file.
#   ./run.sh                 -> http://127.0.0.1:8000  (docs at /docs)
#   PORT=9000 ./run.sh       -> another port
cd "$(dirname "$0")" || exit 1

if [ ! -f .env ] && [ ! -f ../../.env ]; then
    echo "Missing .env in the project root (needs DATABASE_URL and JWT_SECRET)." >&2
    exit 1
fi

# Use the project's virtualenv if there is one
for venv in .venv ../../.venv; do
    if [ -f "$venv/bin/activate" ]; then
        source "$venv/bin/activate"
        break
    fi
done

exec uvicorn api:app --reload --host 127.0.0.1 --port "${PORT:-8000}"