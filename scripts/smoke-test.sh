#!/usr/bin/env bash
set -euo pipefail

SERVICE="${1:-bio-linux}"
PORT="${BIO_LINUX_PORT:-3000}"

echo "Checking container status for service '${SERVICE}'..."
docker compose ps "$SERVICE"

echo "Checking installed tools inside '${SERVICE}'..."
docker compose exec -T "$SERVICE" bash -euo pipefail -c '
  command -v vmd >/dev/null
  command -v adt >/dev/null
  command -v pythonsh >/dev/null
  command -v micromamba >/dev/null
  micromamba --version
  curl -fsS http://127.0.0.1:3000/files/ >/dev/null
'

echo "Checking host localhost endpoint http://127.0.0.1:${PORT}/files/..."
curl -fsS "http://127.0.0.1:${PORT}/files/" >/dev/null

echo "All smoke checks passed!"
