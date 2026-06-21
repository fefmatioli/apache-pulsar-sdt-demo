#!/usr/bin/env bash
# =====================================================================
# stop.sh — Encerra os containers do Apache Pulsar.
#
# Uso:
#   bash scripts/stop.sh
#
# Observação: este script NÃO apaga os volumes do Pulsar nem o banco
# SQLite local. As mensagens persistidas e os dados em data/ permanecem.
# =====================================================================
set -euo pipefail

echo "==> Encerrando os containers do Pulsar..."
docker compose down

echo ""
echo "==> Containers encerrados."
echo "    Os dados locais em ./data (banco SQLite) foram PRESERVADOS."
echo "    Os volumes do Pulsar (mensagens persistidas) também foram PRESERVADOS."
echo ""
echo "    Para apagar TAMBÉM os volumes do Pulsar (recomeçar do zero):"
echo "      docker compose down -v"
