#!/usr/bin/env bash
set -euo pipefail

echo "==> Subindo o Apache Pulsar (modo standalone)..."
docker compose up -d

echo ""
echo "==> Pulsar iniciando. A primeira inicialização pode levar ~30-60s."
echo ""
echo "    Acompanhe com:  docker compose ps"
echo "    Aguarde o STATUS aparecer como 'healthy'."
