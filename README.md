# Demonstração de Apache Pulsar em Sistemas Distribuídos

> **Monitoramento distribuído de sensores com Apache Pulsar**
> Material de apoio para seminário da disciplina de *Sistemas Distribuídos e
> Tecnologias*.

---

## 1. Objetivo acadêmico

Este projeto demonstra o **Apache Pulsar** como **middleware de mensageria e
streaming** para **comunicação assíncrona** entre componentes de um sistema
distribuído. O cenário escolhido é o de **sensores IoT**: dispositivos simulados
publicam leituras (temperatura, umidade, pressão) em um **tópico** do Pulsar,
enquanto **dois serviços independentes** consomem o **mesmo** fluxo de eventos
para finalidades diferentes (calcular **métricas** e detectar **alertas**).

A ideia central a ser defendida na apresentação é o **desacoplamento**: o
produtor **não conhece** os consumidores, e novos consumidores podem ser
adicionados sem alterar o produtor. O Pulsar atua como ponto de integração que
torna o sistema modular, resiliente e evolutivo.

---

## 2. Arquitetura

```
Sensores simulados
  → Producer Python (app/producer.py)
    → Apache Pulsar (broker, Docker standalone)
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

**Relação componente ↔ conceito:**

| Componente | Conceito de Pulsar / Sistemas Distribuídos |
|---|---|
| Producer | Publicação de eventos, *publish/subscribe*, chave por sensor |
| Tópico `persistent://...` | Canal de eventos + **persistência** em disco (BookKeeper) |
| `metrics-sub` / `alerts-sub` | **Subscriptions** independentes → *fan-out* |
| Acknowledge nos consumidores | **Acknowledgment** → entrega *at-least-once* |
| Backlog por subscription | **Tolerância a falhas** e desacoplamento temporal |
| SQLite + Dashboard | Estado **derivado** dos eventos (visualização desacoplada) |

> Detalhes completos em [`docs/arquitetura.md`](docs/arquitetura.md).

---

## 3. Conceitos demonstrados

- **Producer** — publica leituras no tópico sem conhecer os consumidores.
- **Consumer** — lê o tópico por meio de uma subscription.
- **Topic** — canal único `persistent://public/default/sensor-readings`.
- **Subscription** — `metrics-sub` e `alerts-sub`, cada uma com seu cursor.
- **Acknowledgment** — confirmação enviada **após** processar/salvar.
- **Backlog** — mensagens pendentes (não confirmadas) de uma subscription.
- **Publish/Subscribe** — o mesmo evento alimenta vários serviços (*fan-out*).
- **Comunicação assíncrona** — produtor e consumidores não se bloqueiam.
- **Desacoplamento** — temporal (tempo) e espacial (localização).
- **Persistência de mensagens** — tópico durável (gravado em disco).

> Glossário acadêmico em [`docs/conceitos_pulsar.md`](docs/conceitos_pulsar.md).

---

## 4. Pré-requisitos

- **Docker** e **Docker Compose** (Docker Desktop no Windows/macOS).
- **Python 3.10+** e **pip**.
- Capacidade de criar um **ambiente virtual** (`venv`).
- Memória: reserve ~2–4 GB para o container do Pulsar (Docker Desktop →
  *Settings* → *Resources*).

> ⏳ **Tempo de inicialização do Pulsar:** a **primeira** subida do container
> leva tipicamente **30–60 segundos** (ZooKeeper + BookKeeper + Broker precisam
> ficar prontos). **Sempre** aguarde o status `healthy` antes de produzir/consumir:
> ```bash
> docker compose ps     # aguarde STATUS = healthy
> ```

---

## 5. Instalação

```bash
# 1) Entrar na pasta do projeto
cd apache-pulsar-sdt-demo

# 2) Criar o ambiente virtual
python -m venv .venv

# 3) Ativar o ambiente virtual
#    Linux/macOS:
source .venv/bin/activate
#    Windows (PowerShell):
#    .venv\Scripts\Activate.ps1

# 4) Instalar as dependências
pip install -r requirements.txt

# 5) (Opcional) Criar um arquivo .env a partir do exemplo
cp .env.example .env          # Windows: Copy-Item .env.example .env

# 6) Subir o Apache Pulsar (aguarde ~30-60s até ficar 'healthy')
docker compose up -d
docker compose ps
```

Depois disso, rode (em terminais separados): consumidores → producer → dashboard.

---

## 6. Comandos principais

> **Linux/macOS** abaixo. No **Windows**, os comandos Python/Docker são os
> mesmos; apenas a **ativação do venv** e a **cópia de arquivos** mudam (veja a
> seção 11 / notas de Windows). Os scripts `.sh` rodam em **Git Bash** ou **WSL**.

```bash
# Subir / parar o Pulsar
docker compose up -d            # ou: bash scripts/start.sh
docker compose down             # ou: bash scripts/stop.sh

# Consumidores (cada um em seu terminal)
python -m app.consumer_metrics
python -m app.consumer_alerts

# Producer (parâmetros bons para a demo)
python -m app.producer --count 100 --rate 5 --sensors 5
#   --count    total de mensagens (padrão 100)
#   --rate     mensagens por segundo (padrão 2)
#   --sensors  número de sensores (padrão 5)

# Dashboard
python -m streamlit run app/dashboard.py  # abre em http://localhost:8501

# Estatísticas do tópico (backlog, subscriptions)
bash scripts/show_topic_stats.sh

# Inspecionar a configuração efetiva
python -m app.config
```

---

## 7. Roteiro rápido da demonstração

1. **Iniciar o Pulsar:** `docker compose up -d` (aguardar `healthy`).
2. **Iniciar os consumidores:** `consumer_metrics` e `consumer_alerts`.
3. **Iniciar o dashboard:** `python -m streamlit run app/dashboard.py`.
4. **Publicar mensagens:** `python -m app.producer --count 100 --rate 5`.
5. **Observar:** terminais dos consumidores reagindo + dashboard atualizando.
6. **Consultar o tópico:** `bash scripts/show_topic_stats.sh`.

> Roteiro **cronometrado** (≈5 min), com o que falar em cada etapa, em
> [`docs/roteiro_demo.md`](docs/roteiro_demo.md).

---

## 8. Como demonstrar backlog e tolerância a falhas

O **backlog** é a melhor evidência visual de tolerância a falhas. Passo a passo:

1. **Inicie o Pulsar** e **os dois consumidores** (isso *cria* as subscriptions).
2. **Pare** um consumidor — por exemplo, o de métricas — com `Ctrl+C`.
3. **Publique** mais mensagens:
   ```bash
   python -m app.producer --count 30 --rate 5
   ```
4. **Mostre o backlog crescendo** (o `metrics-sub` acumula; o `alerts-sub`, que
   segue rodando, fica zerado):
   ```bash
   bash scripts/show_topic_stats.sh   # observe 'msgBacklog'
   ```
5. **Reinicie** o consumidor parado:
   ```bash
   python -m app.consumer_metrics
   ```
6. **Resultado:** ele **processa imediatamente** as mensagens pendentes e o
   backlog **volta a zero**.

**Por que isso acontece?** Uma mensagem só sai do backlog de uma subscription
**após o acknowledgment**. Como o tópico é **persistente**, as mensagens não
confirmadas ficam **gravadas em disco** e são **reentregues** quando o consumidor
volta. Isso entrega a semântica **at-least-once** (ao menos uma vez).

---

## 9. Limitações da demonstração

Deixe **explícito** na apresentação que esta é uma demo **didática**, não um
ambiente de produção:

- Usa **Pulsar standalone** (um único processo), **não** um cluster real com
  múltiplos brokers/bookies e replicação.
- Usa **SQLite** (banco em arquivo local), **não** um banco distribuído.
- **Não** implementa **autenticação**, **TLS**, **geo-replicação** nem
  **Kubernetes**.
- **Não** mede desempenho real (vazão/latência) sob carga.
- Os dados dos sensores são **simulados** e os limiares de alerta são arbitrários.
- Serve **estritamente** a fins **educacionais**.

---

## 10. Relação com Sistemas Distribuídos

| Conceito | Como aparece na prática |
|---|---|
| **Desacoplamento temporal** | Consumidores podem estar offline; mensagens esperam no backlog persistido. |
| **Desacoplamento espacial** | Producer e consumers só conhecem broker + tópico, não uns aos outros. |
| **Comunicação assíncrona** | O producer publica e segue; consumidores processam no seu ritmo. |
| **Tolerância a falhas** | `ack` após salvar + persistência ⇒ reprocessamento sem perda (*at-least-once*). |
| **Persistência** | Tópico `persistent://` grava no Apache BookKeeper. |
| **Escalabilidade por consumidores** | Mais subscriptions (fan-out) ou `Shared`/`Key_Shared` (work queue) sem mexer no producer. |
| **Processamento orientado a eventos** | Métricas e alertas reagem a eventos; o estado é derivado deles. |

---

## 11. Notas para Windows

- **Ativar o venv (PowerShell):**
  ```powershell
  .venv\Scripts\Activate.ps1
  ```
  Se a ativação for bloqueada por política de execução, rode uma vez:
  ```powershell
  Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
  ```
- **Copiar o .env:** `Copy-Item .env.example .env`
- **Scripts `.sh`:** rode-os no **Git Bash** ou no **WSL**. Alternativamente,
  use diretamente os comandos `docker compose ...` e `python -m app...` (que são
  idênticos no PowerShell).
- **`pulsar-client` no Windows:** há *wheels* oficiais para Windows
  (`win_amd64`) cobrindo Python **3.10 a 3.14** — em geral `pip install` funciona
  direto. Se, na sua combinação específica de versão/arquitetura, a instalação
  falhar por falta de *wheel*, as alternativas são: (a) usar uma versão de Python
  com *wheel* disponível; ou (b) rodar **toda** a parte Python dentro do **WSL2
  (Ubuntu)**. O Pulsar via Docker continua o mesmo nos dois casos.
- **Use `127.0.0.1` em vez de `localhost` (importante!):** no Windows, `localhost`
  resolve primeiro para IPv6 (`::1`), e o encaminhamento de porta do Docker
  Desktop não funciona bem por IPv6 — o *handshake* do Pulsar trava com timeout.
  Por isso o `.env` deste projeto já usa `PULSAR_URL=pulsar://127.0.0.1:6650`.
- **Docker Desktop precisa do WSL2 atualizado:** se o Docker reclamar de
  `wsl --version` inválido na primeira execução, rode (como administrador)
  `wsl --update` e reinicie o Docker Desktop.
- **Dashboard pelo módulo:** se `streamlit` não estiver no PATH, rode o dashboard
  com `python -m streamlit run app/dashboard.py` (funciona sempre).

---

## 12. Solução de problemas (rápida)

| Sintoma | Solução |
|---|---|
| Python não conecta / timeout `ConnectError` (Windows) | Use `pulsar://127.0.0.1:6650` no `.env` (não `localhost`) — problema de IPv6. Aguarde também `docker compose ps` mostrar `healthy`. |
| Docker reclama de `wsl --version` inválido | Rode `wsl --update` como administrador e reinicie o Docker Desktop. |
| `streamlit` não é reconhecido | Rode `python -m streamlit run app/dashboard.py`. |
| Porta 6650/8080 ocupada | Encerre o processo concorrente ou ajuste o mapeamento no `docker-compose.yml`. |
| Dashboard vazio | Rode consumidores + producer e clique em **Atualizar dados**. |
| Backlog não aparece / nada é consumido | Suba os consumidores **ANTES** do producer (a subscription precisa existir para reter as mensagens). |
| `show_topic_stats.sh` falha | Veja a *alternativa manual* abaixo. |

**Alternativa manual ao `show_topic_stats.sh`** (caso o script não funcione):
```bash
# Entrar no container e usar o pulsar-admin diretamente:
docker exec -it pulsar-standalone bin/pulsar-admin topics stats \
  persistent://public/default/sensor-readings

docker exec -it pulsar-standalone bin/pulsar-admin topics subscriptions \
  persistent://public/default/sensor-readings
```

---

## 13. Estrutura do projeto

```
apache-pulsar-sdt-demo/
├── README.md                 # este arquivo
├── docker-compose.yml        # Apache Pulsar (standalone)
├── requirements.txt          # dependências Python
├── .env.example              # variáveis de ambiente documentadas
├── app/
│   ├── __init__.py
│   ├── config.py             # configuração central (lida de .env)
│   ├── models.py             # modelo da leitura (dataclass + JSON)
│   ├── database.py           # camada SQLite (readings/sensor_metrics/alerts)
│   ├── producer.py           # simula sensores e publica no Pulsar
│   ├── consumer_metrics.py   # consome (metrics-sub) e calcula métricas
│   ├── consumer_alerts.py    # consome (alerts-sub) e detecta alertas
│   ├── dashboard.py          # dashboard Streamlit
│   └── utils.py              # logging + criação do cliente Pulsar
├── scripts/
│   ├── start.sh              # sobe o Pulsar
│   ├── stop.sh               # encerra o Pulsar
│   ├── demo_publish.sh       # publica um lote bom para apresentação
│   └── show_topic_stats.sh   # mostra stats/subscriptions/backlog
├── docs/
│   ├── arquitetura.md        # arquitetura + diagrama + decisões
│   ├── roteiro_demo.md       # roteiro cronometrado da demo (~5 min)
│   ├── conceitos_pulsar.md   # glossário acadêmico
│   ├── plano_b_demo.md       # contingência se a demo ao vivo falhar
│   └── perguntas_discussao.md# perguntas para debate em sala
└── data/
    └── .gitkeep              # o banco SQLite é criado aqui em tempo de execução
```

---

## 14. Referências

**Apache Pulsar (oficial)**
- Visão geral e conceitos: https://pulsar.apache.org/docs/concepts-overview/
- Mensageria (producers, consumers, subscriptions): https://pulsar.apache.org/docs/concepts-messaging/
- Arquitetura (broker, BookKeeper, ZooKeeper): https://pulsar.apache.org/docs/concepts-architecture-overview/
- Docker / Standalone: https://pulsar.apache.org/docs/getting-started-docker/
- Cliente Python: https://pulsar.apache.org/docs/client-libraries-python/
- Subscriptions e tipos (Exclusive/Failover/Shared/Key_Shared): https://pulsar.apache.org/docs/concepts-messaging/#subscriptions

**Apache BookKeeper**
- Site oficial: https://bookkeeper.apache.org/
- Conceitos: https://bookkeeper.apache.org/docs/getting-started/concepts

**Referências acadêmicas (sistemas distribuídos / publish-subscribe)**
- EUGSTER, P. et al. *The Many Faces of Publish/Subscribe.* ACM Computing
  Surveys, 2003.
- TANENBAUM, A.; VAN STEEN, M. *Distributed Systems: Principles and Paradigms.*
- COULOURIS, G. et al. *Distributed Systems: Concepts and Design.*
- KLEPPMANN, M. *Designing Data-Intensive Applications.* O'Reilly, 2017.

---

*Projeto desenvolvido como material de apoio para seminário acadêmico sobre
Apache Pulsar. Uso exclusivamente educacional.*
