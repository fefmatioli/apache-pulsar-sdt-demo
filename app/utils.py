import logging
import sys

import pulsar

from app import config
from app.models import SensorReading


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    handler = logging.StreamHandler(sys.stdout)
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(name)-16s | %(levelname)-7s | %(message)s",
        datefmt="%H:%M:%S",
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.propagate = False
    return logger


def create_client(logger: logging.Logger | None = None) -> pulsar.Client:
    log = logger or get_logger("utils")
    log.info("Conectando ao broker Pulsar em %s ...", config.PULSAR_URL)
    try:
        client = pulsar.Client(
            config.PULSAR_URL,
            operation_timeout_seconds=15,
        )
        log.info("Conexão com o Pulsar estabelecida.")
        return client
    except Exception as exc:  # noqa: BLE001
        log.error("Falha ao conectar ao Pulsar (%s): %s", config.PULSAR_URL, exc)
        log.error(
            "Verifique se: (1) o container subiu com 'docker compose up -d'; "
            "(2) o Pulsar terminou de iniciar (pode levar ~30-60s); "
            "(3) a porta 6650 está exposta e livre."
        )
        raise


def short_id(event_id: str, length: int = 8) -> str:
    return event_id[:length]


def format_reading(reading: SensorReading, *, is_alert: bool = False) -> str:
    status = "ALERTA " if is_alert else "NORMAL"
    return (
        f"[{short_id(reading.event_id)}] {reading.sensor_id} | "
        f"T={reading.temperature:5.1f}°C | H={reading.humidity:5.1f}% | {status}"
    )
