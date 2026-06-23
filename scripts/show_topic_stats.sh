#!/usr/bin/env bash
set -euo pipefail

CONTAINER="${PULSAR_CONTAINER:-pulsar-standalone}"
TOPIC="${TOPIC_NAME:-persistent://public/default/sensor-readings}"

echo "==> Container: ${CONTAINER}"
echo "==> Tópico:    ${TOPIC}"
echo ""

echo "============================================================"
echo " ESTATÍSTICAS DO TÓPICO"
echo "============================================================"
docker exec "${CONTAINER}" bin/pulsar-admin topics stats "${TOPIC}"

echo ""
echo "============================================================"
echo " SUBSCRIPTIONS"
echo "============================================================"
docker exec "${CONTAINER}" bin/pulsar-admin topics subscriptions "${TOPIC}"
