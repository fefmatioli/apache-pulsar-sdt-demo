import pulsar

from app import config, database
from app.models import SensorReading
from app.utils import create_client, get_logger, short_id

logger = get_logger("alerts")


def run() -> None:
    logger.info(config.summary())

    database.init_db()
    logger.info("Banco pronto em: %s", config.DATABASE_PATH)
    logger.info(
        "Limiares de alerta: temperatura >= %.0f°C OU umidade <= %.0f%%",
        config.ALERT_TEMPERATURE_THRESHOLD,
        config.ALERT_HUMIDITY_THRESHOLD,
    )

    client = None
    consumer = None
    processed = 0
    alerts_found = 0
    try:
        client = create_client(logger)

        consumer = client.subscribe(
            topic=config.TOPIC_NAME,
            subscription_name=config.ALERTS_SUBSCRIPTION,
            consumer_type=pulsar.ConsumerType.Exclusive,
            consumer_name="alerts-consumer",
            initial_position=pulsar.InitialPosition.Earliest,
        )
        logger.info(
            "Inscrito no tópico '%s' com subscription '%s'.",
            config.TOPIC_NAME,
            config.ALERTS_SUBSCRIPTION,
        )
        logger.info("Aguardando mensagens... (Ctrl+C para encerrar)")

        while True:
            try:
                msg = consumer.receive(timeout_millis=1000)
            except pulsar.Timeout:
                continue

            try:
                reading = SensorReading.from_bytes(msg.data())

                reason = reading.alert_reason(
                    config.ALERT_TEMPERATURE_THRESHOLD,
                    config.ALERT_HUMIDITY_THRESHOLD,
                )

                if reason is not None:
                    database.insert_alert(reading, reason)
                    alerts_found += 1
                    logger.warning(
                        "ALERTA! sensor=%s | T=%.1f°C | H=%.1f%% | %s | motivo: %s",
                        reading.sensor_id,
                        reading.temperature,
                        reading.humidity,
                        reading.timestamp,
                        reason,
                    )
                else:
                    logger.info(
                        "[%s] %s | normal (sem alerta)",
                        short_id(reading.event_id),
                        reading.sensor_id,
                    )

                consumer.acknowledge(msg)
                processed += 1

            except Exception as exc:  # noqa: BLE001
                logger.error("Falha ao processar mensagem (%s). Solicitando reentrega.", exc)
                consumer.negative_acknowledge(msg)

    except KeyboardInterrupt:
        logger.warning("Ctrl+C recebido. Encerrando consumidor de alertas...")
    except pulsar.ConnectError as exc:
        logger.error("Erro de conexão com o Pulsar: %s", exc)
    except Exception as exc:  # noqa: BLE001
        logger.error("Erro inesperado no consumidor de alertas: %s", exc)
    finally:
        logger.info(
            "Sessão encerrada. Avaliados: %d | Alertas detectados: %d",
            processed,
            alerts_found,
        )
        if consumer is not None:
            consumer.close()
            logger.info("Consumer fechado.")
        if client is not None:
            client.close()
            logger.info("Cliente Pulsar fechado.")


if __name__ == "__main__":
    run()
