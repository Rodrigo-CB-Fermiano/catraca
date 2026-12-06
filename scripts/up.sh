#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

docker compose up -d --build web

for _ in $(seq 1 60); do
  if curl -fsS http://localhost:8080/login >/dev/null 2>&1; then
    echo "Catraca pronto em http://localhost:8080"
    exit 0
  fi
  sleep 1
done

echo "Falha ao subir o Catraca. Logs:" >&2
docker compose logs web >&2
exit 1
