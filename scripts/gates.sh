#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

docker compose build test web
docker compose run --rm test
