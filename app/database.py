import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from app import config
from app.models import SensorReading


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    db_path: Path = config.DATABASE_PATH
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path), timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout=5000;")
    try:
        yield conn
    finally:
        conn.close()


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS readings (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id    TEXT NOT NULL,
                sensor_id   TEXT NOT NULL,
                timestamp   TEXT NOT NULL,
                temperature REAL NOT NULL,
                humidity    REAL NOT NULL,
                pressure    REAL NOT NULL,
                location    TEXT,
                created_at  TEXT NOT NULL
            );
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sensor_metrics (
                sensor_id        TEXT PRIMARY KEY,
                total_events     INTEGER NOT NULL,
                avg_temperature  REAL NOT NULL,
                avg_humidity     REAL NOT NULL,
                last_temperature REAL,
                last_humidity    REAL,
                last_pressure    REAL,
                last_timestamp   TEXT,
                updated_at       TEXT NOT NULL
            );
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS alerts (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id    TEXT NOT NULL,
                sensor_id   TEXT NOT NULL,
                timestamp   TEXT NOT NULL,
                temperature REAL NOT NULL,
                humidity    REAL NOT NULL,
                pressure    REAL NOT NULL,
                location    TEXT,
                reason      TEXT NOT NULL,
                created_at  TEXT NOT NULL
            );
            """
        )

        conn.execute("CREATE INDEX IF NOT EXISTS idx_readings_sensor ON readings(sensor_id);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_alerts_sensor ON alerts(sensor_id);")
        conn.commit()


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def insert_reading(reading: SensorReading) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO readings
                (event_id, sensor_id, timestamp, temperature, humidity,
                 pressure, location, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                reading.event_id,
                reading.sensor_id,
                reading.timestamp,
                reading.temperature,
                reading.humidity,
                reading.pressure,
                reading.location,
                _now_iso(),
            ),
        )
        conn.commit()


def update_sensor_metrics(reading: SensorReading) -> dict:
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT
                COUNT(*)          AS total_events,
                AVG(temperature)  AS avg_temperature,
                AVG(humidity)     AS avg_humidity
            FROM readings
            WHERE sensor_id = ?;
            """,
            (reading.sensor_id,),
        ).fetchone()

        metrics = {
            "sensor_id": reading.sensor_id,
            "total_events": int(row["total_events"]),
            "avg_temperature": float(row["avg_temperature"]),
            "avg_humidity": float(row["avg_humidity"]),
            "last_temperature": reading.temperature,
            "last_humidity": reading.humidity,
            "last_pressure": reading.pressure,
            "last_timestamp": reading.timestamp,
            "updated_at": _now_iso(),
        }

        conn.execute(
            """
            INSERT INTO sensor_metrics
                (sensor_id, total_events, avg_temperature, avg_humidity,
                 last_temperature, last_humidity, last_pressure,
                 last_timestamp, updated_at)
            VALUES (:sensor_id, :total_events, :avg_temperature, :avg_humidity,
                    :last_temperature, :last_humidity, :last_pressure,
                    :last_timestamp, :updated_at)
            ON CONFLICT(sensor_id) DO UPDATE SET
                total_events     = excluded.total_events,
                avg_temperature  = excluded.avg_temperature,
                avg_humidity     = excluded.avg_humidity,
                last_temperature = excluded.last_temperature,
                last_humidity    = excluded.last_humidity,
                last_pressure    = excluded.last_pressure,
                last_timestamp   = excluded.last_timestamp,
                updated_at       = excluded.updated_at;
            """,
            metrics,
        )
        conn.commit()
        return metrics


def insert_alert(reading: SensorReading, reason: str) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO alerts
                (event_id, sensor_id, timestamp, temperature, humidity,
                 pressure, location, reason, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                reading.event_id,
                reading.sensor_id,
                reading.timestamp,
                reading.temperature,
                reading.humidity,
                reading.pressure,
                reading.location,
                reason,
                _now_iso(),
            ),
        )
        conn.commit()


def count_rows(table: str) -> int:
    if table not in {"readings", "sensor_metrics", "alerts"}:
        raise ValueError(f"Tabela não permitida: {table}")
    with get_connection() as conn:
        row = conn.execute(f"SELECT COUNT(*) AS n FROM {table};").fetchone()
        return int(row["n"])


if __name__ == "__main__":
    init_db()
    print(f"Banco inicializado em: {config.DATABASE_PATH}")
