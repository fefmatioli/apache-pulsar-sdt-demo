"""
config.py
=========

Configuração CENTRALIZADA da aplicação.

Todas as variáveis ajustáveis ficam aqui, lidas a partir de variáveis de
ambiente (com valores padrão sensatos). Isso evita "configuração espalhada"
pelo código e facilita explicar, na apresentação, que producer e consumers
compartilham o MESMO tópico e o MESMO broker — eles só se diferenciam pela
*subscription* que utilizam.

Usamos `python-dotenv` para carregar, opcionalmente, um arquivo `.env`.
Se o arquivo não existir, os valores padrão definidos abaixo são usados.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Caminho raiz do projeto (a pasta que contém este pacote `app`).
# Usamos para resolver caminhos relativos (ex.: pasta data/) de forma robusta,
# independentemente de onde o comando foi executado.
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent

# Carrega variáveis do arquivo .env (se existir) para o ambiente do processo.
load_dotenv(BASE_DIR / ".env")


def _get_str(name: str, default: str) -> str:
    """Lê uma variável de ambiente como string, com valor padrão."""
    return os.getenv(name, default)


def _get_float(name: str, default: float) -> float:
    """Lê uma variável de ambiente como float, com valor padrão."""
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return float(raw)


# ---------------------------------------------------------------------------
# Conexão com o Apache Pulsar
# ---------------------------------------------------------------------------
# URL do broker. O esquema pulsar:// usa o protocolo binário nativo (porta 6650).
PULSAR_URL: str = _get_str("PULSAR_URL", "pulsar://localhost:6650")

# ---------------------------------------------------------------------------
# Tópico e subscriptions
# ---------------------------------------------------------------------------
# Tópico único onde TODAS as leituras de sensores são publicadas.
# Formato: persistent://<tenant>/<namespace>/<topic>
TOPIC_NAME: str = _get_str("TOPIC_NAME", "persistent://public/default/sensor-readings")

# Cada consumidor usa uma subscription DIFERENTE sobre o MESMO tópico.
# É isso que permite que os dois consumidores recebam, cada um, uma cópia
# completa do fluxo de eventos (padrão publish/subscribe / fan-out).
METRICS_SUBSCRIPTION: str = _get_str("METRICS_SUBSCRIPTION", "metrics-sub")
ALERTS_SUBSCRIPTION: str = _get_str("ALERTS_SUBSCRIPTION", "alerts-sub")

# ---------------------------------------------------------------------------
# Banco de dados local (SQLite)
# ---------------------------------------------------------------------------
# Caminho relativo lido da configuração; resolvido em relação à raiz do projeto.
_DB_RELATIVE = _get_str("DATABASE_PATH", "data/pulsar_demo.db")
DATABASE_PATH: Path = (BASE_DIR / _DB_RELATIVE).resolve()

# ---------------------------------------------------------------------------
# Limiares de alerta (usados pelo consumer_alerts.py)
# ---------------------------------------------------------------------------
# Dispara alerta quando a temperatura é MAIOR OU IGUAL a este valor.
ALERT_TEMPERATURE_THRESHOLD: float = _get_float("ALERT_TEMPERATURE_THRESHOLD", 80.0)
# Dispara alerta quando a umidade é MENOR OU IGUAL a este valor.
ALERT_HUMIDITY_THRESHOLD: float = _get_float("ALERT_HUMIDITY_THRESHOLD", 20.0)


def summary() -> str:
    """Retorna um resumo legível da configuração atual (útil para logs)."""
    return (
        "Configuração atual:\n"
        f"  PULSAR_URL                  = {PULSAR_URL}\n"
        f"  TOPIC_NAME                  = {TOPIC_NAME}\n"
        f"  METRICS_SUBSCRIPTION        = {METRICS_SUBSCRIPTION}\n"
        f"  ALERTS_SUBSCRIPTION         = {ALERTS_SUBSCRIPTION}\n"
        f"  DATABASE_PATH               = {DATABASE_PATH}\n"
        f"  ALERT_TEMPERATURE_THRESHOLD = {ALERT_TEMPERATURE_THRESHOLD}\n"
        f"  ALERT_HUMIDITY_THRESHOLD    = {ALERT_HUMIDITY_THRESHOLD}"
    )


if __name__ == "__main__":
    # Permite inspecionar a configuração com:  python -m app.config
    print(summary())
