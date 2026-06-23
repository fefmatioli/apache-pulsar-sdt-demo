#!/usr/bin/env bash
set -euo pipefail

echo "==> Encerrando os containers do Pulsar..."
docker compose down

echo ""
echo "==> Containers encerrados."
echo "    Para apagar também os volumes:  docker compose down -v"
