"""
utils.py
========

Utilidades compartilhadas entre producer e consumers:

  - `get_logger`     : configura um logger com saída legível no terminal
                       (importante para a apresentação: os logs CONTAM a
                       história do que está acontecendo no sistema).
  - `create_client`  : cria o cliente Pulsar tratando erros de conexão de
                       forma compreensível.
  - `format_reading` : formata uma leitura para impressão no terminal.

Centralizar isso evita repetição e mantém o código dos componentes enxuto.
"""

import logging
import sys

import pulsar

from app import config
from app.models import SensorReading


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
def get_logger(name: str) -> logging.Logger:
    """
    Retorna um logger configurado para imprimir mensagens claras no terminal.

    Formato: HH:MM:SS | NOME-DO-COMPONENTE | NÍVEL | mensagem
    """
    logger = logging.getLogger(name)
    if logger.handlers:
        # Evita adicionar múltiplos handlers se a função for chamada 2x.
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


# ---------------------------------------------------------------------------
# Cliente Pulsar
# ---------------------------------------------------------------------------
def create_client(logger: logging.Logger | None = None) -> pulsar.Client:
    """
    Cria e retorna um cliente Pulsar conectado a `config.PULSAR_URL`.

    O cliente é o objeto que gerencia a CONEXÃO de rede com o broker. A partir
    dele criamos producers e consumers. Sempre que possível, deve ser fechado
    ao final (client.close()) para liberar threads e sockets.

    Em caso de falha de conexão, lança uma exceção com mensagem amigável
    explicando as causas mais comuns (Pulsar não iniciado, porta errada, etc.).
    """
    log = logger or get_logger("utils")
    log.info("Conectando ao broker Pulsar em %s ...", config.PULSAR_URL)
    try:
        client = pulsar.Client(
            config.PULSAR_URL,
            # Tempo máximo (ms) para estabelecer a conexão antes de falhar.
            operation_timeout_seconds=15,
        )
        log.info("Conexão com o Pulsar estabelecida.")
        return client
    except Exception as exc:  # noqa: BLE001 (queremos capturar qualquer erro de conexão)
        log.error("Falha ao conectar ao Pulsar (%s): %s", config.PULSAR_URL, exc)
        log.error(
            "Verifique se: (1) o container subiu com 'docker compose up -d'; "
            "(2) o Pulsar terminou de iniciar (pode levar ~30-60s); "
            "(3) a porta 6650 está exposta e livre."
        )
        raise


# ---------------------------------------------------------------------------
# Formatação para o terminal
# ---------------------------------------------------------------------------
def short_id(event_id: str, length: int = 8) -> str:
    """Encurta um UUID para facilitar a leitura nos logs (apenas o prefixo)."""
    return event_id[:length]


def format_reading(reading: SensorReading, *, is_alert: bool = False) -> str:
    """
    Formata uma leitura em uma linha amigável para o terminal.

    Exemplo:
        [a1b2c3d4] sensor-03 | T=72.4°C | H=45.1% | NORMAL
    """
    status = "ALERTA " if is_alert else "NORMAL"
    return (
        f"[{short_id(reading.event_id)}] {reading.sensor_id} | "
        f"T={reading.temperature:5.1f}°C | H={reading.humidity:5.1f}% | {status}"
    )
