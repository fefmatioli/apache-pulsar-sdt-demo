import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


def _get_str(name: str, default: str) -> str:
    return os.getenv(name, default)


def _get_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return float(raw)


PULSAR_URL: str = _get_str("PULSAR_URL", "pulsar://localhost:6650")

TOPIC_NAME: str = _get_str("TOPIC_NAME", "persistent://public/default/sensor-readings")

METRICS_SUBSCRIPTION: str = _get_str("METRICS_SUBSCRIPTION", "metrics-sub")
ALERTS_SUBSCRIPTION: str = _get_str("ALERTS_SUBSCRIPTION", "alerts-sub")

_DB_RELATIVE = _get_str("DATABASE_PATH", "data/pulsar_demo.db")
DATABASE_PATH: Path = (BASE_DIR / _DB_RELATIVE).resolve()

ALERT_TEMPERATURE_THRESHOLD: float = _get_float("ALERT_TEMPERATURE_THRESHOLD", 80.0)
ALERT_HUMIDITY_THRESHOLD: float = _get_float("ALERT_HUMIDITY_THRESHOLD", 20.0)


def summary() -> str:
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
    print(summary())
