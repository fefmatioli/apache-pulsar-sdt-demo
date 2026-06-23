from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class SensorReading:
    sensor_id: str
    temperature: float
    humidity: float
    pressure: float
    location: str
    timestamp: str = field(default_factory=_now_iso)
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def to_dict(self) -> dict:
        return asdict(self)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False)

    def to_bytes(self) -> bytes:
        return self.to_json().encode("utf-8")

    @classmethod
    def from_json(cls, raw: str) -> "SensorReading":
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
        return cls.from_json(raw.decode("utf-8"))

    def validate(self) -> None:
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
