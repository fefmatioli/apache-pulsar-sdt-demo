# Demonstração de Apache Pulsar em Sistemas Distribuídos

> Monitoramento distribuído de sensores com Apache Pulsar — seminário de Sistemas Distribuídos e Tecnologias.

---

## Objetivo

Demonstrar o Apache Pulsar como middleware de mensageria/streaming para comunicação assíncrona. Sensores IoT simulados publicam leituras em um tópico, e dois consumidores independentes processam o mesmo fluxo: um calcula métricas, outro detecta alertas.

---

## Arquitetura

```
Sensores simulados
  → Producer Python (app/producer.py)
    → Apache Pulsar (Docker standalone)
      → Tópico persistent://public/default/sensor-readings
        → Consumer de métricas (app/consumer_metrics.py · metrics-sub)
        → Consumer de alertas  (app/consumer_alerts.py · alerts-sub)
          → SQLite (data/pulsar_demo.db)
            → Dashboard Streamlit (app/dashboard.py)
```

```mermaid
flowchart LR
    subgraph PROD["Producer (Python)"]
        S["Sensores simulados<br/>sensor-01 ... sensor-05"]
    end

    subgraph PULSAR["Apache Pulsar (standalone)"]
        T["Tópico<br/>persistent://public/default/sensor-readings"]
    end

    CM["Consumer de Métricas<br/>subscription: metrics-sub"]
    CA["Consumer de Alertas<br/>subscription: alerts-sub"]
    DB[("SQLite<br/>data/pulsar_demo.db")]
    DASH["Dashboard<br/>Streamlit"]

    S -->|publish JSON · key = sensor_id| T
    T -->|cópia completa do fluxo| CM
    T -->|cópia completa do fluxo| CA
    CM -->|readings + sensor_metrics| DB
    CA -->|alerts| DB
    DB --> DASH
```

| Componente | Conceito |
|---|---|
| Producer | Publicação de eventos, publish/subscribe, chave por sensor |
| Tópico `persistent://...` | Canal de eventos + persistência (BookKeeper) |
| `metrics-sub` / `alerts-sub` | Subscriptions independentes → fan-out |
| Acknowledge | Entrega at-least-once |
| Backlog | Tolerância a falhas e desacoplamento temporal |
| SQLite + Dashboard | Estado derivado dos eventos |

---

## Conceitos demonstrados

- **Producer/Consumer** — publish/subscribe sobre um tópico persistente.
- **Subscriptions** — `metrics-sub` e `alerts-sub`, cada uma com seu cursor.
- **Acknowledgment** — confirmação após processar/salvar.
- **Backlog** — mensagens pendentes de uma subscription.
- **Comunicação assíncrona** — produtor e consumidores não se bloqueiam.
- **Desacoplamento** — temporal e espacial.

---

## Pré-requisitos

- Docker e Docker Compose
- Python 3.10+
- ~2–4 GB de memória para o container do Pulsar

---

## Instalação

```bash
cd apache-pulsar-sdt-demo

python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows (PowerShell):
# .venv\Scripts\Activate.ps1

pip install -r requirements.txt

# (Opcional) Configurar variáveis de ambiente
cp .env.example .env          # Windows: Copy-Item .env.example .env

# Subir o Pulsar (aguardar ~30-60s até 'healthy')
docker compose up -d
docker compose ps
```

---

## Comandos principais

```bash
# Pulsar
docker compose up -d
docker compose down

# Consumidores (cada um em seu terminal)
python -m app.consumer_metrics
python -m app.consumer_alerts

# Producer
python -m app.producer --count 100 --rate 5 --sensors 5

# Dashboard
python -m streamlit run app/dashboard.py

# Estatísticas do tópico
bash scripts/show_topic_stats.sh
```

---

## Roteiro rápido da demo

1. Subir o Pulsar: `docker compose up -d` (aguardar `healthy`).
2. Iniciar os consumidores.
3. Abrir o dashboard: `python -m streamlit run app/dashboard.py`.
4. Publicar mensagens: `python -m app.producer --count 100 --rate 5`.
5. Observar os terminais e o dashboard.

---

## Demonstrando backlog e tolerância a falhas

1. Inicie o Pulsar e os dois consumidores.
2. Pare um consumidor com `Ctrl+C`.
3. Publique mais mensagens:
   ```bash
   python -m app.producer --count 30 --rate 5
   ```
4. Veja o backlog crescendo:
   ```bash
   bash scripts/show_topic_stats.sh   # observe 'msgBacklog'
   ```
5. Reinicie o consumidor parado — ele processa as mensagens pendentes e o backlog volta a zero.

---

## Limitações

- Pulsar standalone (processo único), não um cluster real.
- SQLite em arquivo local, não um banco distribuído.
- Sem autenticação, TLS, geo-replicação ou Kubernetes.
- Dados simulados com limiares arbitrários.
- Uso estritamente educacional.

---

## Notas para Windows

- **Ativar o venv:** `.venv\Scripts\Activate.ps1`
  - Se bloqueado: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`
- **Scripts `.sh`:** rodar no Git Bash ou WSL.
- **Use `127.0.0.1`** em vez de `localhost` no `.env` (IPv6 causa timeout no Docker Desktop).
- **Docker Desktop + WSL2:** se reclamar de `wsl --version`, rodar `wsl --update` como admin.

---

## Solução de problemas

| Sintoma | Solução |
|---|---|
| Timeout / `ConnectError` (Windows) | Usar `pulsar://127.0.0.1:6650` no `.env`. Aguardar `healthy`. |
| `wsl --version` inválido | `wsl --update` como admin, reiniciar Docker Desktop. |
| `streamlit` não reconhecido | `python -m streamlit run app/dashboard.py` |
| Porta 6650/8080 ocupada | Encerrar processo concorrente ou ajustar docker-compose. |
| Dashboard vazio | Rodar consumidores + producer, clicar em Atualizar dados. |
| Backlog não aparece | Subir consumidores antes do producer. |

---

## Estrutura do projeto

```
apache-pulsar-sdt-demo/
├── README.md
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── models.py
│   ├── database.py
│   ├── producer.py
│   ├── consumer_metrics.py
│   ├── consumer_alerts.py
│   ├── dashboard.py
│   └── utils.py
├── scripts/
│   ├── start.sh
│   ├── stop.sh
│   ├── demo_publish.sh
│   └── show_topic_stats.sh
└── data/
    └── .gitkeep
```

---

## Referências

- Visão geral do Pulsar: https://pulsar.apache.org/docs/concepts-overview/
- Mensageria: https://pulsar.apache.org/docs/concepts-messaging/
- Arquitetura: https://pulsar.apache.org/docs/concepts-architecture-overview/
- Docker / Standalone: https://pulsar.apache.org/docs/getting-started-docker/
- Cliente Python: https://pulsar.apache.org/docs/client-libraries-python/
- Apache BookKeeper: https://bookkeeper.apache.org/
- TANENBAUM, A.; VAN STEEN, M. *Distributed Systems: Principles and Paradigms.*
- COULOURIS, G. et al. *Distributed Systems: Concepts and Design.*
- KLEPPMANN, M. *Designing Data-Intensive Applications.* O'Reilly, 2017.
