"""
producer.py
===========

PRODUCER (produtor) da demonstração.

Papel no Apache Pulsar:
    Um producer é o componente que PUBLICA mensagens em um tópico. Ele NÃO
    conhece os consumidores — apenas escreve no tópico. Esse é o coração do
    padrão publish/subscribe e do DESACOPLAMENTO ESPACIAL: o produtor não
    sabe (e não precisa saber) quem, quantos, ou se há consumidores.

O que este script faz:
    Simula um conjunto de sensores IoT que periodicamente emitem leituras
    (temperatura, umidade, pressão) e publica cada leitura, em JSON, no
    tópico configurado. A maioria das leituras é "normal"; algumas são
    propositalmente anômalas (temperatura alta / umidade baixa) para que o
    consumidor de alertas tenha o que detectar.

Uso:
    python -m app.producer --count 100 --rate 5 --sensors 5

Argumentos:
    --count    quantidade total de mensagens a publicar (padrão: 100)
    --rate     mensagens por segundo (padrão: 2)
    --sensors  quantidade de sensores simulados (padrão: 5)
"""

import argparse
import random
import time

import pulsar

from app import config
from app.models import SensorReading
from app.utils import create_client, format_reading, get_logger

logger = get_logger("producer")

# Locais fictícios atribuídos aos sensores (apenas para enriquecer os dados).
LOCATIONS = [
    "Sala de Servidores",
    "Galpão A",
    "Galpão B",
    "Estufa 1",
    "Câmara Fria",
    "Pátio Externo",
]


def parse_args() -> argparse.Namespace:
    """Define e interpreta os argumentos de linha de comando."""
    parser = argparse.ArgumentParser(
        description="Simula sensores IoT publicando leituras no Apache Pulsar."
    )
    parser.add_argument("--count", type=int, default=100, help="Total de mensagens (padrão: 100).")
    parser.add_argument("--rate", type=float, default=2.0, help="Mensagens por segundo (padrão: 2).")
    parser.add_argument("--sensors", type=int, default=5, help="Qtd. de sensores (padrão: 5).")
    return parser.parse_args()


def generate_reading(sensor_id: str, location: str) -> SensorReading:
    """
    Gera uma leitura simulada para um sensor.

    Distribuição (aproximada) para tornar a demo interessante:
        ~80% normais | ~12% temperatura alta | ~8% umidade baixa

    Os limiares de alerta vêm de app/config.py; aqui geramos valores que
    ficam ACIMA/ABAIXO deles propositalmente em parte dos casos.
    """
    roll = random.random()

    if roll < 0.12:
        # Evento de TEMPERATURA ALTA (vai disparar alerta no consumer_alerts).
        temperature = round(random.uniform(
            config.ALERT_TEMPERATURE_THRESHOLD, config.ALERT_TEMPERATURE_THRESHOLD + 15
        ), 1)
        humidity = round(random.uniform(30, 60), 1)
    elif roll < 0.20:
        # Evento de UMIDADE BAIXA (também dispara alerta).
        temperature = round(random.uniform(20, 45), 1)
        humidity = round(random.uniform(
            max(0, config.ALERT_HUMIDITY_THRESHOLD - 10), config.ALERT_HUMIDITY_THRESHOLD
        ), 1)
    else:
        # Evento NORMAL.
        temperature = round(random.uniform(18, 60), 1)
        humidity = round(random.uniform(30, 70), 1)

    pressure = round(random.uniform(990, 1030), 1)

    return SensorReading(
        sensor_id=sensor_id,
        temperature=temperature,
        humidity=humidity,
        pressure=pressure,
        location=location,
    )


def run(count: int, rate: float, sensors: int) -> None:
    """Publica `count` leituras simuladas no tópico, respeitando a taxa `rate`."""
    logger.info(config.summary())
    logger.info("Iniciando producer: count=%d, rate=%.1f msg/s, sensors=%d", count, rate, sensors)

    # Pré-define os identificadores e locais dos sensores (sensor-01, sensor-02, ...).
    sensor_ids = [f"sensor-{i:02d}" for i in range(1, sensors + 1)]
    sensor_locations = {sid: random.choice(LOCATIONS) for sid in sensor_ids}

    # Intervalo entre mensagens para respeitar a taxa desejada.
    interval = 1.0 / rate if rate > 0 else 0.0

    client = None
    producer = None
    sent = 0
    try:
        client = create_client(logger)

        # Cria o PRODUCER ligado ao tópico. O Pulsar cria o tópico
        # automaticamente na primeira publicação, se ele ainda não existir.
        producer = client.create_producer(
            topic=config.TOPIC_NAME,
            # Nome do producer (aparece nas estatísticas/pulsar-admin).
            producer_name="sensor-simulator",
        )
        logger.info("Producer pronto. Publicando no tópico: %s", config.TOPIC_NAME)

        for _ in range(count):
            sensor_id = random.choice(sensor_ids)
            reading = generate_reading(sensor_id, sensor_locations[sensor_id])

            # Sanidade: valida antes de publicar.
            reading.validate()

            is_alert = reading.alert_reason(
                config.ALERT_TEMPERATURE_THRESHOLD,
                config.ALERT_HUMIDITY_THRESHOLD,
            ) is not None

            # PUBLICAÇÃO.
            # - content        : payload em bytes (JSON serializado)
            # - partition_key  : usamos o sensor_id como CHAVE da mensagem.
            #                    Isso garante ORDENAÇÃO por sensor e permitiria,
            #                    com subscription Key_Shared, distribuir sensores
            #                    entre consumidores preservando a ordem por chave.
            # - properties     : metadados opcionais (não fazem parte do corpo).
            producer.send(
                content=reading.to_bytes(),
                partition_key=reading.sensor_id,
                properties={"event_id": reading.event_id, "sensor_id": reading.sensor_id},
            )

            sent += 1
            logger.info("(%d/%d) PUBLICADO -> %s", sent, count, format_reading(reading, is_alert=is_alert))

            if interval > 0:
                time.sleep(interval)

        # Garante que tudo que está em buffer foi efetivamente enviado.
        producer.flush()
        logger.info("Concluído: %d mensagens publicadas no tópico %s.", sent, config.TOPIC_NAME)

    except KeyboardInterrupt:
        logger.warning("Interrompido pelo usuário (Ctrl+C). Mensagens enviadas até aqui: %d.", sent)
    except pulsar.ConnectError as exc:
        logger.error("Erro de conexão com o Pulsar: %s", exc)
    except Exception as exc:  # noqa: BLE001
        logger.error("Erro inesperado no producer: %s", exc)
    finally:
        # FECHAMENTO ORDENADO dos recursos (boa prática em sistemas distribuídos).
        if producer is not None:
            producer.close()
            logger.info("Producer fechado.")
        if client is not None:
            client.close()
            logger.info("Cliente Pulsar fechado.")


def main() -> None:
    args = parse_args()
    run(count=args.count, rate=args.rate, sensors=args.sensors)


if __name__ == "__main__":
    main()
