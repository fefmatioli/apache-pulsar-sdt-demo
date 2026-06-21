#!/usr/bin/env bash
# =====================================================================
# start.sh — Sobe o Apache Pulsar (standalone) via Docker Compose.
#
# Uso:
#   bash scripts/start.sh
#
# No Windows, rode dentro do Git Bash/WSL, ou use o comando equivalente
# em PowerShell:  docker compose up -d
# =====================================================================
set -euo pipefail

echo "==> Subindo o Apache Pulsar (modo standalone)..."
docker compose up -d

echo ""
echo "==> Pulsar iniciando. A PRIMEIRA inicialização pode levar ~30-60s."
echo "    (ZooKeeper + BookKeeper + Broker precisam ficar prontos.)"
echo ""
echo "==> Acompanhe a saúde do container com:"
echo "      docker compose ps"
echo "    Aguarde o STATUS aparecer como 'healthy'."
echo ""
echo "==> Para ver os logs do Pulsar:"
echo "      docker compose logs -f pulsar"
echo ""
echo "==> Próximo passo sugerido (em terminais separados):"
echo "      python -m app.consumer_metrics"
echo "      python -m app.consumer_alerts"
echo "      python -m app.producer --count 100 --rate 5 --sensors 5"
echo "      streamlit run app/dashboard.py"
