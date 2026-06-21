"""
models.py
=========

Modelo de dados de uma LEITURA DE SENSOR (`SensorReading`).

Usamos uma `dataclass` da biblioteca padrão (em vez de um ORM ou de Pydantic)
para manter a demonstração leve e fácil de explicar. A dataclass concentra:

  - a estrutura do evento que trafega pelo Pulsar;
  - a (de)serialização para JSON (formato em que a mensagem é publicada);
  - uma validação simples dos campos;
  - a regra de negócio que decide se a leitura é um "alerta".

Conceito de Sistemas Distribuídos:
    O producer e os consumers rodam em PROCESSOS diferentes (e poderiam estar
    em MÁQUINAS diferentes). Eles só conseguem se entender porque concordam
    em um CONTRATO de mensagem — aqui representado por esta dataclass + JSON.
    Esse contrato é o que permite o DESACOPLAMENTO entre os componentes.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone


def _now_iso() -> str:
    """Retorna o instante atual em ISO 8601 (UTC), ex.: 2026-06-21T12:34:56+00:00."""
    return datetime.now(timezone.utc).isoformat()


@dataclass
class SensorReading:
    """
    Representa uma única leitura emitida por um sensor IoT simulado.

    Campos:
        event_id    : identificador único do evento (UUID) — útil para
                      idempotência e rastreabilidade.
        sensor_id   : identificador do sensor (ex.: "sensor-01"). Também é
                      usado como CHAVE (key) da mensagem no Pulsar.
        timestamp   : data/hora da leitura em ISO 8601.
        temperature : temperatura em graus Celsius.
        humidity    : umidade relativa do ar (%).
        pressure    : pressão atmosférica (hPa).
        location    : descrição do local do sensor.
    """

    sensor_id: str
    temperature: float
    humidity: float
    pressure: float
    location: str
    timestamp: str = field(default_factory=_now_iso)
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # -- Serialização ------------------------------------------------------

    def to_dict(self) -> dict:
        """Converte a leitura para um dicionário Python."""
        return asdict(self)

    def to_json(self) -> str:
        """Serializa a leitura para uma string JSON (corpo da mensagem Pulsar)."""
        return json.dumps(self.to_dict(), ensure_ascii=False)

    def to_bytes(self) -> bytes:
        """
        Serializa para bytes (UTF-8).

        O Pulsar transporta o conteúdo das mensagens como bytes; por isso o
        producer envia `reading.to_bytes()` e o consumer faz o caminho inverso.
        """
        return self.to_json().encode("utf-8")

    # -- Desserialização ---------------------------------------------------

    @classmethod
    def from_json(cls, raw: str) -> "SensorReading":
        """Reconstrói uma leitura a partir de uma string JSON."""
        data = json.loads(raw)
        return cls(
            sensor_id=str(data["sensor_id"]),
            temperature=float(data["temperature"]),
            humidity=float(data["humidity"]),
            pressure=float(data["pressure"]),
            location=str(data["location"]),
            timestamp=str(data.get("timestamp", _now_iso())),
            event_id=str(data.get("event_id", str(uuid.uuid4()))),
        )

    @classmethod
    def from_bytes(cls, raw: bytes) -> "SensorReading":
        """Reconstrói uma leitura a partir do payload em bytes recebido do Pulsar."""
        return cls.from_json(raw.decode("utf-8"))

    # -- Validação e regra de negócio -------------------------------------

    def validate(self) -> None:
        """
        Validação simples e didática dos campos.

        Lança ValueError caso algo esteja claramente inconsistente. Em um
        sistema real, faríamos validações mais ricas (faixas físicas, etc.).
        """
        if not self.sensor_id:
            raise ValueError("sensor_id não pode ser vazio.")
        if not (-50.0 <= self.temperature <= 150.0):
            raise ValueError(f"temperatura fora de faixa plausível: {self.temperature}")
        if not (0.0 <= self.humidity <= 100.0):
            raise ValueError(f"umidade fora de faixa plausível: {self.humidity}")

    def alert_reason(
        self,
        temperature_threshold: float,
        humidity_threshold: float,
    ) -> str | None:
        """
        Retorna o MOTIVO do alerta, ou None se a leitura for considerada normal.

        Regras (configuráveis em app/config.py):
            - temperatura ALTA : temperature >= temperature_threshold
            - umidade   BAIXA  : humidity    <= humidity_threshold
        """
        reasons: list[str] = []
        if self.temperature >= temperature_threshold:
            reasons.append(
                f"temperatura alta ({self.temperature:.1f}°C >= {temperature_threshold:.0f}°C)"
            )
        if self.humidity <= humidity_threshold:
            reasons.append(
                f"umidade baixa ({self.humidity:.1f}% <= {humidity_threshold:.0f}%)"
            )
        return "; ".join(reasons) if reasons else None
