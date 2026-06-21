#!/usr/bin/env bash
# =====================================================================
# show_topic_stats.sh — Mostra estatísticas do tópico usando o
# 'pulsar-admin' que vem DENTRO do container do Pulsar.
#
# Uso:
#   bash scripts/show_topic_stats.sh
#
# O que ele exibe:
#   - estatísticas gerais do tópico (taxas, contadores);
#   - as subscriptions existentes e o BACKLOG (msgBacklog) de cada uma.
#
# O backlog é o número de mensagens ainda NÃO confirmadas (não "ack-ed")
# por uma subscription. É a métrica-chave para demonstrar tolerância a
# falhas: se um consumidor estiver parado, o backlog cresce; ao voltar,
# ele consome o backlog e o número volta a cair.
#
# Caso o comando falhe (container com outro nome, etc.), veja a
# "alternativa manual" no README.
# =====================================================================
set -euo pipefail

CONTAINER="${PULSAR_CONTAINER:-pulsar-standalone}"
TOPIC="${TOPIC_NAME:-persistent://public/default/sensor-readings}"

echo "==> Container: ${CONTAINER}"
echo "==> Tópico:    ${TOPIC}"
echo ""

echo "============================================================"
echo " ESTATÍSTICAS DO TÓPICO (stats)"
echo "============================================================"
docker exec "${CONTAINER}" bin/pulsar-admin topics stats "${TOPIC}"

echo ""
echo "============================================================"
echo " LISTA DE SUBSCRIPTIONS"
echo "============================================================"
docker exec "${CONTAINER}" bin/pulsar-admin topics subscriptions "${TOPIC}"

echo ""
echo "Dica: procure o campo 'msgBacklog' de cada subscription na saída"
echo "      de 'stats' acima — ele indica o backlog (mensagens pendentes)."
