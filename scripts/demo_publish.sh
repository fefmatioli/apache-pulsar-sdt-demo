#!/usr/bin/env bash
set -euo pipefail

echo "==> Publicando 100 mensagens (5 msg/s, 5 sensores)..."
python -m app.producer --count 100 --rate 5 --sensors 5

echo ""
echo "==> Publicação concluída."
