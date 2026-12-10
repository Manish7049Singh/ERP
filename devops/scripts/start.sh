#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
docker compose up --build -d --wait
docker compose exec -T backend python -m scripts.database.create_test_users

echo "Frontend: http://localhost:3000"
echo "API docs: http://localhost:8000/docs"
