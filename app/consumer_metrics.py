import pulsar

from app import config, database
from app.models import SensorReading
from app.utils import create_client, get_logger, short_id

logger = get_logger("metrics")


def run() -> None:
    logger.info(config.summary())

    database.init_db()
    logger.info("Banco pronto em: %s", config.DATABASE_PATH)

    client = None
    consumer = None
    processed = 0
    try:
        client = create_client(logger)

        consumer = client.subscribe(
            topic=config.TOPIC_NAME,
            subscription_name=config.METRICS_SUBSCRIPTION,
            consumer_type=pulsar.ConsumerType.Exclusive,
            consumer_name="metrics-consumer",
            initial_position=pulsar.InitialPosition.Earliest,
        )
        logger.info(
            "Inscrito no tópico '%s' com subscription '%s'.",
            config.TOPIC_NAME,
            config.METRICS_SUBSCRIPTION,
        )
        logger.info("Aguardando mensagens... (Ctrl+C para encerrar)")

        while True:
            try:
                msg = consumer.receive(timeout_millis=1000)
            except pulsar.Timeout:
                continue

            try:
                reading = SensorReading.from_bytes(msg.data())

                database.insert_reading(reading)
                metrics = database.update_sensor_metrics(reading)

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
        if consumer is not None:
            consumer.close()
            logger.info("Consumer fechado.")
        if client is not None:
            client.close()
            logger.info("Cliente Pulsar fechado.")


if __name__ == "__main__":
    run()
