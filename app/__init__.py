"""
Pacote `app` da demonstração "Monitoramento distribuído de sensores com
Apache Pulsar".

Módulos:
    config            -> configurações centralizadas (lidas de .env)
    models            -> modelo de dados de uma leitura de sensor
    database          -> camada de persistência em SQLite
    utils             -> utilidades (logging, criação de cliente Pulsar, etc.)
    producer          -> simula sensores e publica leituras no Pulsar
    consumer_metrics  -> consome leituras e calcula métricas por sensor
    consumer_alerts   -> consome leituras e detecta situações críticas
    dashboard         -> dashboard Streamlit para visualizar os resultados
"""

__all__ = [
    "config",
    "models",
    "database",
    "utils",
]
