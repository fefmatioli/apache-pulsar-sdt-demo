# Roteiro da Demonstração (ao vivo)

Roteiro **passo a passo** para apresentar a parte prática em sala. A demonstração
ao vivo deve durar **no máximo ~5 minutos**. Tudo que vem antes (preparação) deve
estar **pronto antes** de você começar a falar.

> 💡 **Dica de ouro:** deixe o Pulsar **já no ar** e os terminais **já abertos**
> antes da apresentação. O Pulsar leva ~30–60s para iniciar; você não quer
> esperar isso na frente da turma. Veja também `docs/plano_b_demo.md`.

---

## Preparação (ANTES de apresentar — não conta no tempo)

1. Subir o Pulsar e esperar ficar `healthy`:
   ```bash
   docker compose up -d
   docker compose ps      # aguarde STATUS = healthy
   ```
2. Ativar o ambiente virtual e instalar dependências (se ainda não fez):
   ```bash
   pip install -r requirements.txt
   ```
3. (Opcional) Limpar dados de testes anteriores para começar do zero:
   ```bash
   # apaga o banco local; ele será recriado automaticamente
   rm -f data/pulsar_demo.db data/pulsar_demo.db-wal data/pulsar_demo.db-shm
   ```
4. Abrir **4 terminais** lado a lado (ou um terminal com 4 abas) e o navegador
   com o dashboard pronto para abrir.

---

## Layout sugerido da tela

```
+---------------------------+---------------------------+
| Terminal 1: METRICS       | Terminal 2: ALERTS        |
| python -m app.            | python -m app.            |
|   consumer_metrics        |   consumer_alerts         |
+---------------------------+---------------------------+
| Terminal 3: PRODUCER      | Terminal 4: STATS/admin   |
| python -m app.producer    | bash scripts/             |
|   --count 100 --rate 5    |   show_topic_stats.sh     |
+---------------------------+---------------------------+
| Navegador: python -m streamlit run app/dashboard.py  |
+------------------------------------------------------+
```

---

## Roteiro cronometrado (~5 min)

### ⏱️ 0:00–0:40 — Contexto e arquitetura (falar)
- "Vou demonstrar o Apache Pulsar como **middleware de mensageria** num cenário
  IoT: sensores publicam leituras e dois serviços independentes consomem o
  **mesmo** fluxo para finalidades diferentes."
- Mostre rapidamente o diagrama (`docs/arquitetura.md`).
- **Conceitos a citar:** producer, tópico, subscription, publish/subscribe.

### ⏱️ 0:40–1:20 — Subir os consumidores (executar)
- No **Terminal 1**:
  ```bash
  python -m app.consumer_metrics
  ```
- No **Terminal 2**:
  ```bash
  python -m app.consumer_alerts
  ```
- **O que aparece:** cada consumidor loga que se inscreveu no tópico com sua
  subscription (`metrics-sub` / `alerts-sub`) e fica "Aguardando mensagens...".
- **O que falar:** "Os dois já estão inscritos, mas **ainda não há producer**.
  Repare que eles esperam tranquilamente — isso é **desacoplamento temporal**."

### ⏱️ 1:20–2:30 — Publicar eventos (executar)
- No **Terminal 3**:
  ```bash
  python -m app.producer --count 100 --rate 5 --sensors 5
  ```
- **O que aparece:**
  - No Terminal 3 (producer): uma linha por mensagem publicada, marcada como
    `NORMAL` ou `ALERTA`.
  - No Terminal 1 (métricas): para cada mensagem, "processado e SALVO", com o
    total por sensor e as médias subindo, e "ACK enviado".
  - No Terminal 2 (alertas): a maioria como "normal" e, de vez em quando, uma
    linha em destaque **`ALERTA!`** com o motivo (temperatura alta / umidade baixa).
- **O que falar:**
  - "O producer **não conhece** os consumidores — só publica no tópico."
  - "**Os dois** consumidores recebem **as mesmas** mensagens, porque têm
    **subscriptions diferentes** (fan-out / publish-subscribe)."
  - "O ack só acontece **depois** de salvar — garantia de não perder dados."

### ⏱️ 2:30–3:30 — Dashboard (executar/mostrar)
- No **navegador** (dashboard já rodando): clique em **🔄 Atualizar dados**.
- **O que aparece:** cartões com total de leituras, sensores, alertas; gráficos
  de média de temperatura por sensor e de eventos por sensor; tabelas de
  leituras, métricas e alertas.
- **O que falar:** "Aqui está o **estado derivado** dos eventos. Métricas e
  alertas vieram de **dois serviços diferentes** consumindo o **mesmo** tópico."

### ⏱️ 3:30–4:30 — Backlog / tolerância a falhas (executar)
> Esta é a parte que mais impressiona — ver `docs/plano_b_demo.md` se faltar tempo.
- **Pare** o consumidor de métricas (Terminal 1) com `Ctrl+C`.
- Publique mais um lote (Terminal 3):
  ```bash
  python -m app.producer --count 30 --rate 5
  ```
- No **Terminal 4**, mostre o backlog crescendo:
  ```bash
  bash scripts/show_topic_stats.sh
  ```
  - **O que falar:** "O `metrics-sub` acumulou **backlog** — as mensagens estão
    **persistidas e pendentes**. O `alerts-sub`, que continua rodando, está com
    backlog zerado. Isso mostra que as subscriptions são **independentes**."
- **Reinicie** o consumidor de métricas (Terminal 1):
  ```bash
  python -m app.consumer_metrics
  ```
  - **O que aparece:** ele processa **imediatamente** as mensagens pendentes.
  - **O que falar:** "Ao voltar, ele **consome o backlog** e recupera o atraso.
    Nada se perdeu — **persistência + at-least-once = tolerância a falhas**."

### ⏱️ 4:30–5:00 — Fechamento (falar)
- Resuma: "Vimos **publish/subscribe**, **desacoplamento** temporal e espacial,
  **persistência**, **acknowledgment** e **backlog** — os pilares de um sistema
  distribuído orientado a eventos."
- Aponte para as **limitações** (standalone, SQLite — ver README) e abra para as
  **perguntas** (`docs/perguntas_discussao.md`).

---

## Conexão rápida: comando ↔ conceito

| Momento | Comando | Conceito demonstrado |
|---|---|---|
| Subir consumidores antes do producer | `consumer_metrics` / `consumer_alerts` | Desacoplamento temporal |
| Publicar mensagens | `producer --count ...` | Producer, publish, key por sensor |
| Dois logs recebendo tudo | (ambos os consumidores) | Fan-out / publish-subscribe |
| Dashboard | `python -m streamlit run app/dashboard.py` | Estado derivado de eventos |
| Parar consumidor + publicar | `Ctrl+C` + `producer` | Backlog, persistência |
| `show_topic_stats.sh` | `pulsar-admin topics stats` | Backlog (`msgBacklog`), subscriptions |
| Reiniciar consumidor | `consumer_metrics` | Reprocessamento, tolerância a falhas |
