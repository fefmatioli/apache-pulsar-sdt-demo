"""
dashboard.py
============

DASHBOARD em Streamlit para visualizar, em tempo de apresentação, os dados
que os consumidores gravaram no SQLite.

Importante: o dashboard NÃO se conecta ao Pulsar. Ele apenas LÊ o banco
SQLite alimentado pelos consumidores. Isso reforça uma ideia de arquitetura
orientada a eventos: o Pulsar desacopla a INGESTÃO (producer -> consumers)
da VISUALIZAÇÃO (consumers -> banco -> dashboard).

Como executar:
    streamlit run app/dashboard.py

O dashboard funciona mesmo sem dados (mostra uma mensagem amigável) e possui
um botão de atualização para recarregar os números durante a demo.
"""

import sqlite3

import pandas as pd
import streamlit as st

from app import config


# ---------------------------------------------------------------------------
# Acesso aos dados
# ---------------------------------------------------------------------------
def load_table(query: str) -> pd.DataFrame:
    """
    Executa uma consulta e devolve um DataFrame. Se o banco ainda não existir
    (nenhum consumidor rodou), devolve um DataFrame vazio em vez de quebrar.
    """
    db_path = config.DATABASE_PATH
    if not db_path.exists():
        return pd.DataFrame()
    try:
        with sqlite3.connect(str(db_path)) as conn:
            return pd.read_sql_query(query, conn)
    except Exception:  # noqa: BLE001 (tabela pode ainda não existir)
        return pd.DataFrame()


# ---------------------------------------------------------------------------
# Página
# ---------------------------------------------------------------------------
st.set_page_config(page_title="Pulsar • Monitoramento de Sensores", page_icon="📡", layout="wide")

st.title("📡 Monitoramento Distribuído de Sensores com Apache Pulsar")
st.caption(
    "Dashboard de apoio à demonstração — lê o SQLite alimentado pelos "
    "consumidores (métricas e alertas)."
)

# Barra lateral: informações e botão de atualização.
with st.sidebar:
    st.header("⚙️ Sobre a demo")
    st.markdown(
        f"""
        - **Tópico:** `{config.TOPIC_NAME.split('/')[-1]}`
        - **Subscriptions:** `{config.METRICS_SUBSCRIPTION}`, `{config.ALERTS_SUBSCRIPTION}`
        - **Banco:** `{config.DATABASE_PATH.name}`
        - **Alerta T:** ≥ {config.ALERT_TEMPERATURE_THRESHOLD:.0f}°C
        - **Alerta H:** ≤ {config.ALERT_HUMIDITY_THRESHOLD:.0f}%
        """
    )
    if st.button("🔄 Atualizar dados", use_container_width=True):
        st.rerun()
    st.caption("Clique para recarregar após publicar novas mensagens.")

# Carrega os dados (sempre frescos a cada execução/rerun).
readings = load_table("SELECT * FROM readings ORDER BY id DESC")
metrics = load_table("SELECT * FROM sensor_metrics ORDER BY sensor_id ASC")
alerts = load_table("SELECT * FROM alerts ORDER BY id DESC")

# Caso ainda não exista nenhum dado, orienta a estudante de forma amigável.
if readings.empty and metrics.empty and alerts.empty:
    st.info(
        "Nenhum dado ainda. 👀\n\n"
        "1. Suba o Pulsar (`docker compose up -d`).\n"
        "2. Rode os consumidores (`python -m app.consumer_metrics` e "
        "`python -m app.consumer_alerts`).\n"
        "3. Publique mensagens (`python -m app.producer --count 100 --rate 5`).\n"
        "4. Clique em **Atualizar dados** na barra lateral."
    )
    st.stop()

# ---------------------------------------------------------------------------
# Cartões de métricas (KPIs)
# ---------------------------------------------------------------------------
total_readings = len(readings)
total_sensors = readings["sensor_id"].nunique() if not readings.empty else 0
total_alerts = len(alerts)
last_update = metrics["updated_at"].max() if not metrics.empty else "—"

col1, col2, col3, col4 = st.columns(4)
col1.metric("📥 Leituras recebidas", f"{total_readings}")
col2.metric("🛰️ Sensores ativos", f"{total_sensors}")
col3.metric("🚨 Alertas detectados", f"{total_alerts}")
col4.metric("🕒 Última atualização", str(last_update)[11:19] if last_update != "—" else "—")

st.divider()

# ---------------------------------------------------------------------------
# Gráficos
# ---------------------------------------------------------------------------
g1, g2 = st.columns(2)

with g1:
    st.subheader("🌡️ Média de temperatura por sensor")
    if not metrics.empty:
        chart_df = metrics.set_index("sensor_id")[["avg_temperature"]]
        st.bar_chart(chart_df, height=300)
    else:
        st.write("Sem métricas ainda.")

with g2:
    st.subheader("📊 Quantidade de eventos por sensor")
    if not metrics.empty:
        chart_df = metrics.set_index("sensor_id")[["total_events"]]
        st.bar_chart(chart_df, height=300)
    else:
        st.write("Sem métricas ainda.")

st.divider()

# ---------------------------------------------------------------------------
# Tabelas
# ---------------------------------------------------------------------------
st.subheader("🧾 Métricas por sensor")
if not metrics.empty:
    st.dataframe(
        metrics[
            [
                "sensor_id",
                "total_events",
                "avg_temperature",
                "avg_humidity",
                "last_temperature",
                "last_humidity",
                "last_timestamp",
            ]
        ],
        use_container_width=True,
        hide_index=True,
    )
else:
    st.write("Sem métricas ainda.")

c1, c2 = st.columns(2)

with c1:
    st.subheader("📥 Últimas leituras")
    if not readings.empty:
        st.dataframe(
            readings[["sensor_id", "timestamp", "temperature", "humidity", "pressure", "location"]].head(15),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.write("Sem leituras ainda.")

with c2:
    st.subheader("🚨 Alertas recentes")
    if not alerts.empty:
        st.dataframe(
            alerts[["sensor_id", "timestamp", "temperature", "humidity", "reason"]].head(15),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.success("Nenhum alerta registrado até o momento. ✅")
