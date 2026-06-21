#!/usr/bin/env bash
# =====================================================================
# demo_publish.sh — Publica um lote de mensagens com parâmetros bons
# para apresentação (volume e ritmo confortáveis de acompanhar).
#
# Uso:
#   bash scripts/demo_publish.sh
#
# Parâmetros usados:
#   --count   100   -> 100 mensagens no total
#   --rate    5     -> 5 mensagens por segundo (≈ 20s de execução)
#   --sensors 5     -> 5 sensores simulados (sensor-01 .. sensor-05)
#
# Pré-requisito: o ambiente virtual Python deve estar ativado e as
# dependências instaladas (pip install -r requirements.txt).
# =====================================================================
set -euo pipefail

echo "==> Publicando 100 mensagens (5 msg/s, 5 sensores) no tópico do Pulsar..."
python -m app.producer --count 100 --rate 5 --sensors 5

echo ""
echo "==> Publicação concluída."
echo "    Veja os consumidores processando nos outros terminais e atualize o dashboard."
