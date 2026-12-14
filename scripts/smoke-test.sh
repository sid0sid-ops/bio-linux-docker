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
'

echo "Checking host localhost endpoint http://127.0.0.1:${PORT}/files/..."
ready=0
for _ in $(seq 1 20); do
  if curl -fsS "http://127.0.0.1:${PORT}/files/" >/dev/null 2>&1; then
    ready=1
    break
  fi
  sleep 1
done
if [ "$ready" -ne 1 ]; then
  echo "Timed out waiting for http://127.0.0.1:${PORT}/files/" >&2
  exit 1
fi

echo "All smoke checks passed!"
