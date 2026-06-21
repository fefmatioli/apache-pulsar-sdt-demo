"""
database.py
===========

Camada de PERSISTÊNCIA em SQLite.

Por que SQLite?
    Para a demonstração, queremos persistir dados localmente sem subir mais
    um serviço. O SQLite é um banco em arquivo, simples e suficiente para
    fins didáticos. (Em produção usaríamos um banco distribuído — ver a
    seção de limitações no README.)

Concorrência:
    Nesta demo, vários PROCESSOS escrevem no mesmo arquivo .db ao mesmo tempo
    (consumer_metrics, consumer_alerts) e outro processo lê (dashboard).
    Para reduzir erros de "database is locked", habilitamos o modo WAL
    (Write-Ahead Logging) e um tempo de espera por locks (busy_timeout).

Tabelas (documentadas individualmente abaixo):
    - readings        : histórico bruto de TODAS as leituras recebidas.
    - sensor_metrics  : métricas agregadas por sensor (1 linha por sensor).
    - alerts          : apenas as leituras que dispararam alerta.
"""

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from app import config
from app.models import SensorReading


# ---------------------------------------------------------------------------
# Conexão
# ---------------------------------------------------------------------------
@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """
    Context manager que abre uma conexão SQLite configurada e a fecha ao final.

    Uso:
        with get_connection() as conn:
            conn.execute(...)
            conn.commit()
    """
    # Garante que a pasta data/ exista antes de criar o arquivo do banco.
    db_path: Path = config.DATABASE_PATH
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path), timeout=10.0)
    # Retorna linhas como objetos acessíveis por nome de coluna (row["col"]).
    conn.row_factory = sqlite3.Row
    # WAL melhora a concorrência entre leitores e escritores.
    conn.execute("PRAGMA journal_mode=WAL;")
    # Espera até 5s por um lock antes de falhar (evita erros transitórios).
    conn.execute("PRAGMA busy_timeout=5000;")
    try:
        yield conn
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Criação do schema
# ---------------------------------------------------------------------------
def init_db() -> None:
    """
    Cria as tabelas, caso ainda não existam. É seguro chamar várias vezes
    (todas as instruções usam IF NOT EXISTS).
    """
    with get_connection() as conn:
        # readings: log append-only de cada leitura recebida pelo consumer
        # de métricas. Serve para auditoria e para recomputar agregados.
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

        # sensor_metrics: "visão materializada" com 1 linha por sensor,
        # contendo contadores e médias. Atualizada pelo consumer de métricas.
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

        # alerts: apenas as leituras que violaram um limiar. Preenchida
        # pelo consumer de alertas (independente do de métricas).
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

        # Índices simples para acelerar as consultas mais comuns do dashboard.
        conn.execute("CREATE INDEX IF NOT EXISTS idx_readings_sensor ON readings(sensor_id);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_alerts_sensor ON alerts(sensor_id);")
        conn.commit()


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------------------
# Operações de escrita (usadas pelos consumers)
# ---------------------------------------------------------------------------
def insert_reading(reading: SensorReading) -> None:
    """Insere uma leitura bruta na tabela `readings`."""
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
    """
    Recalcula e grava as métricas agregadas do sensor da `reading`.

    Estratégia (simples e correta): após inserir a nova leitura em `readings`,
    recomputamos COUNT/AVG diretamente do banco para aquele sensor e gravamos
    o resultado em `sensor_metrics` (UPSERT). Assim as métricas ficam sempre
    consistentes com o histórico, mesmo após reinícios do consumidor.

    Retorna um dicionário com as métricas calculadas (para exibir no terminal).
    """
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

        # UPSERT: insere a linha do sensor ou atualiza se já existir.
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
    """Insere um alerta na tabela `alerts` com o motivo que o disparou."""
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


# ---------------------------------------------------------------------------
# Operações de leitura (usadas pelo dashboard)
# ---------------------------------------------------------------------------
def count_rows(table: str) -> int:
    """Conta as linhas de uma tabela (uso interno; nome de tabela controlado)."""
    if table not in {"readings", "sensor_metrics", "alerts"}:
        raise ValueError(f"Tabela não permitida: {table}")
    with get_connection() as conn:
        row = conn.execute(f"SELECT COUNT(*) AS n FROM {table};").fetchone()
        return int(row["n"])


if __name__ == "__main__":
    # Permite criar o banco manualmente:  python -m app.database
    init_db()
    print(f"Banco inicializado em: {config.DATABASE_PATH}")
