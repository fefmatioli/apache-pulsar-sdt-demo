# Arquitetura da Demonstração

Este documento descreve a arquitetura do projeto **“Monitoramento distribuído
de sensores com Apache Pulsar”** e relaciona cada componente com conceitos de
sistemas distribuídos e do próprio Pulsar.

---

## 1. Visão geral

A demonstração simula um cenário de **Internet das Coisas (IoT)**: vários
sensores emitem leituras (temperatura, umidade, pressão) que são publicadas em
um único tópico do Apache Pulsar. Dois serviços independentes consomem esse
mesmo fluxo de eventos para finalidades diferentes — um calcula **métricas**,
outro detecta **alertas** — e gravam seus resultados em um banco SQLite, que é
exibido por um **dashboard**.

```mermaid
flowchart LR
    subgraph PROD["Producer (app/producer.py)"]
        S1["Sensores simulados<br/>sensor-01 ... sensor-05"]
    end

    subgraph PULSAR["Apache Pulsar (standalone, Docker)"]
        T["Tópico<br/>persistent://public/default/sensor-readings"]
    end

    subgraph CONS["Consumidores independentes"]
        CM["consumer_metrics.py<br/>subscription: metrics-sub"]
        CA["consumer_alerts.py<br/>subscription: alerts-sub"]
    end

    DB[("SQLite<br/>data/pulsar_demo.db")]
    DASH["Dashboard Streamlit<br/>app/dashboard.py"]

    S1 -->|publish JSON<br/>key = sensor_id| T
    T -->|fan-out| CM
    T -->|fan-out| CA
    CM -->|readings + sensor_metrics| DB
    CA -->|alerts| DB
    DB --> DASH
```

**Fluxo conceitual resumido:**

```
Sensores simulados
  → Producer Python
    → Apache Pulsar
      → Tópico persistent://public/default/sensor-readings
        → Consumer de métricas (metrics-sub)
        → Consumer de alertas  (alerts-sub)
          → SQLite
            → Dashboard Streamlit
```

---

## 2. Relação entre arquivos e conceitos do Pulsar

| Arquivo | Papel | Conceito de Pulsar |
|---|---|---|
| `docker-compose.yml` | Sobe o broker | **Broker**, **standalone** (broker + BookKeeper + ZooKeeper em um processo) |
| `app/config.py` | Configuração central | URL do broker, **tópico**, **subscriptions** |
| `app/models.py` | Contrato da mensagem | **Mensagem/payload**, serialização, **key** da mensagem |
| `app/producer.py` | Publica eventos | **Producer**, **publish**, **partition_key**, persistência |
| `app/consumer_metrics.py` | Consome p/ métricas | **Consumer**, **subscription** (`metrics-sub`), **acknowledgment** |
| `app/consumer_alerts.py` | Consome p/ alertas | **Consumer**, **subscription** (`alerts-sub`), processamento independente |
| `app/database.py` | Persiste resultados | Não é Pulsar — representa o “estado” derivado dos eventos |
| `app/dashboard.py` | Visualiza resultados | Camada de visualização desacoplada da ingestão |
| `scripts/show_topic_stats.sh` | Inspeção | **Backlog**, **subscriptions**, **stats** via `pulsar-admin` |

---

## 3. Por que DUAS subscriptions distintas?

No Pulsar, **cada subscription mantém seu próprio cursor** (posição de leitura)
sobre o tópico. Consequências:

- Com **duas subscriptions diferentes** (`metrics-sub` e `alerts-sub`), cada
  consumidor recebe uma **cópia completa e independente** de todas as mensagens.
  É o padrão **publish/subscribe (fan-out)**: o mesmo evento alimenta vários
  serviços. Se um consumidor estiver lento ou parado, isso **não afeta** o outro
  — cada um tem seu próprio backlog.

- Se, em vez disso, dois processos compartilhassem a **mesma subscription**, o
  Pulsar distribuiria (load-balancing) as mensagens entre eles — cada mensagem
  iria para **apenas um** dos consumidores. Esse é o padrão de **fila de
  trabalho (work queue)**, usado para escalar o processamento, e não para
  fan-out.

> Resumindo: **múltiplas subscriptions = mesmo dado para todos** (fan-out);
> **mesma subscription com vários consumidores = dividir o trabalho** (escala).

---

## 4. Por que o producer NÃO conhece os consumidores?

O `producer.py` apenas escreve no tópico. Ele **não importa**, **não referencia**
e **não sabe** quantos consumidores existem, nem quais são suas subscriptions.
Isso é o **desacoplamento** proporcionado pelo middleware de mensageria:

- **Desacoplamento espacial:** producer e consumers não trocam endereços entre
  si; ambos só conhecem o **broker** e o **nome do tópico**.
- **Desacoplamento temporal:** o producer pode publicar mesmo que nenhum
  consumidor esteja ativo. As mensagens ficam **persistidas** e serão entregues
  quando o consumidor assinar/voltar (ver demonstração de **backlog**).
- **Evolução independente:** podemos adicionar um terceiro consumidor (ex.: um
  arquivador, um detector de tendência) **sem alterar uma linha** do producer.

Essa propriedade é o argumento central da apresentação: **o Pulsar atua como
ponto de integração que permite construir sistemas distribuídos modulares e
evolutivos.**

---

## 5. Persistência e tolerância a falhas

O tópico é `persistent://...`, ou seja, as mensagens são **gravadas em disco**
pelo Apache BookKeeper antes de serem confirmadas ao producer. Combinando isso
com o fato de que uma mensagem só sai do backlog de uma subscription **após o
acknowledgment**, obtemos:

- mensagens **não se perdem** se um consumidor cair antes de confirmar;
- ao reiniciar, o consumidor **retoma do ponto pendente** (reprocessa o backlog);
- entrega com semântica **at-least-once** (ao menos uma vez).

Veja `docs/roteiro_demo.md` para o passo a passo de como demonstrar isso ao vivo.
