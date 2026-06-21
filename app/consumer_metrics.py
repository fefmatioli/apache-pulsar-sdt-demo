"""
consumer_metrics.py
===================

CONSUMER de MÉTRICAS.

Papel no Apache Pulsar:
    Um consumer LÊ mensagens de um tópico através de uma SUBSCRIPTION.
    Este consumidor usa a subscription `metrics-sub`. Ele recebe TODAS as
    leituras publicadas no tópico e, para cada uma:
        1. persiste a leitura bruta (tabela `readings`);
        2. recalcula as métricas agregadas do sensor (tabela `sensor_metrics`);
        3. só então confirma a mensagem (ACKNOWLEDGE).

Por que confirmar (ack) só DEPOIS de salvar?
    O acknowledgment diz ao broker: "processei com sucesso, pode descartar/avançar".
    Se confirmássemos ANTES de salvar e o processo caísse no meio, a mensagem
    seria perdida. Confirmando DEPOIS, uma falha faz a mensagem permanecer no
    BACKLOG da subscription e ser reentregue — garantindo a semântica
    "at-least-once" (ao menos uma vez). Isso é tolerância a falhas na prática.

Tipo de subscription:
    Usamos `Exclusive` (um único consumidor ativo nesta subscription), que é
    o mais simples de explicar. Para ESCALAR mantendo a ordem por sensor,
    usaríamos `Key_Shared` (ver docs/conceitos_pulsar.md).

Execução:
    python -m app.consumer_metrics
    (encerre com Ctrl+C — o encerramento é limpo)
"""

import pulsar

from app import config, database
from app.models import SensorReading
from app.utils import create_client, get_logger, short_id

logger = get_logger("metrics")


def run() -> None:
    """Loop principal do consumidor de métricas."""
    logger.info(config.summary())

    # Garante que as tabelas existam antes de começar a consumir.
    database.init_db()
    logger.info("Banco pronto em: %s", config.DATABASE_PATH)

    client = None
    consumer = None
    processed = 0
    try:
        client = create_client(logger)

        # Cria/abre a SUBSCRIPTION de métricas sobre o tópico.
        #   - subscription_name      : identifica este "grupo de leitura".
        #   - subscription_type      : Exclusive = só este consumidor lê.
        #   - initial_position Earliest: ao assinar pela 1ª vez, começa do
        #     INÍCIO do tópico (assim o consumidor pega mensagens publicadas
        #     antes de ele existir — útil para demonstrar backlog).
        consumer = client.subscribe(
            topic=config.TOPIC_NAME,
            subscription_name=config.METRICS_SUBSCRIPTION,
            consumer_type=pulsar.ConsumerType.Exclusive,
            consumer_name="metrics-consumer",
            initial_position=pulsar.InitialPosition.Earliest,
        )
        logger.info(
            "Inscrito no tópico '%s' com a subscription '%s' (Exclusive).",
            config.TOPIC_NAME,
            config.METRICS_SUBSCRIPTION,
        )
        logger.info("Aguardando mensagens... (Ctrl+C para encerrar)")

        while True:
            # Espera por uma mensagem (com timeout para permitir checar Ctrl+C).
            try:
                msg = consumer.receive(timeout_millis=1000)
            except pulsar.Timeout:
                # Nenhuma mensagem nesse intervalo: volta a esperar.
                continue

            try:
                # Reconstrói a leitura a partir do payload JSON.
                reading = SensorReading.from_bytes(msg.data())

                # 1) Persiste a leitura bruta.
                database.insert_reading(reading)
                # 2) Recalcula e grava as métricas do sensor.
                metrics = database.update_sensor_metrics(reading)

                # 3) ACK: confirma o processamento bem-sucedido.
                consumer.acknowledge(msg)
                processed += 1

                logger.info(
                    "[%s] %s | processado e SALVO | total do sensor=%d | "
                    "média T=%.1f°C, média H=%.1f%% | ACK enviado",
                    short_id(reading.event_id),
                    reading.sensor_id,
                    metrics["total_events"],
                    metrics["avg_temperature"],
                    metrics["avg_humidity"],
                )

            except Exception as exc:  # noqa: BLE001
                # Falha ao processar: NÃO confirmamos. Usamos negative_acknowledge
                # para sinalizar ao broker que a mensagem deve ser reentregue.
                logger.error("Falha ao processar mensagem (%s). Solicitando reentrega.", exc)
                consumer.negative_acknowledge(msg)

    except KeyboardInterrupt:
        logger.warning("Ctrl+C recebido. Encerrando consumidor de métricas...")
    except pulsar.ConnectError as exc:
        logger.error("Erro de conexão com o Pulsar: %s", exc)
    except Exception as exc:  # noqa: BLE001
        logger.error("Erro inesperado no consumidor de métricas: %s", exc)
    finally:
        logger.info("Mensagens processadas nesta sessão: %d", processed)
        # Encerramento ordenado: fecha consumer e cliente.
        if consumer is not None:
            consumer.close()
            logger.info("Consumer fechado.")
        if client is not None:
            client.close()
            logger.info("Cliente Pulsar fechado.")


if __name__ == "__main__":
    run()
