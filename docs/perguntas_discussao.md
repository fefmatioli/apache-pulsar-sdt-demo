# Perguntas para Discussão em Sala

Perguntas pensadas para **estimular o pensamento crítico** — não há respostas
"decoradas". Junto de cada pergunta há um **roteiro de discussão** (pontos que
você pode usar para conduzir o debate ou responder se a turma perguntar).

---

### 1. Em quais cenários o Apache Pulsar seria mais adequado do que chamadas REST síncronas?

**Roteiro:** quando há **muitos consumidores** para o mesmo evento (fan-out);
quando produtor e consumidor têm **ritmos diferentes** (amortecer picos com
backlog); quando se quer **desacoplar** times/serviços; quando é aceitável (ou
desejável) **processamento assíncrono**; ingestão de **streams** de alta vazão
(IoT, logs, telemetria). REST síncrono brilha quando se precisa de **resposta
imediata** e **acoplamento request/response** simples.

---

### 2. O que se ganha e o que se perde ao usar mensageria assíncrona?

**Roteiro:** *ganha-se* desacoplamento, resiliência a picos, tolerância a falhas
(backlog), escalabilidade por consumidores, evolução independente. *Perde-se*
simplicidade: surge **complexidade operacional** (mais um sistema para operar),
**consistência eventual** (o resultado não é instantâneo), necessidade de lidar
com **duplicações/idempotência** (at-least-once) e com **ordenação**, e o
**debugging** fica mais difícil (fluxo distribuído).

---

### 3. Por que separar broker e armazenamento (Pulsar/BookKeeper) pode favorecer a escalabilidade?

**Roteiro:** as duas camadas têm **gargalos diferentes**. Brokers escalam para
atender mais **conexões/throughput de serviço**; bookies escalam para mais
**capacidade/durabilidade de armazenamento**. Separando-os, escala-se cada um
**de forma independente**, brokers ficam quase **stateless** (rebalanceamento e
recuperação mais simples) e o armazenamento ganha **replicação** própria.

---

### 4. Qual tipo de subscription seria mais adequado para preservar a ordenação por sensor ao escalar?

**Roteiro:** **`Key_Shared`**. Usando `sensor_id` como **chave**, todas as
mensagens de um sensor vão sempre para a **mesma** instância consumidora,
preservando a **ordem por chave** e ainda **distribuindo a carga** entre várias
instâncias. `Shared` escalaria, mas **não** garantiria ordem; `Exclusive`
garante ordem total, mas **não** escala (um só consumidor).

---

### 5. Quando a complexidade operacional do Pulsar NÃO se justificaria?

**Roteiro:** sistemas **pequenos/simples**, baixo volume, poucos consumidores,
sem necessidade de assíncrono; quando uma fila gerenciada (SQS, etc.) ou até um
banco já resolve; quando a equipe **não tem maturidade** para operar
ZooKeeper/BookKeeper/brokers; quando o custo (infra + pessoas) supera o benefício.
"Use a ferramenta mais simples que resolve o problema."

---

### 6. Como o backlog contribui para a tolerância a falhas?

**Roteiro:** mensagens **não confirmadas** ficam **persistidas** e pendentes na
subscription. Se um consumidor cai, **nada se perde**: ao voltar, ele **reprocessa
o backlog**. O backlog também **absorve picos** (produtor mais rápido que o
consumidor). É a manifestação prática do **desacoplamento temporal** + **at-least-once**.

---

### 7. Qual a diferença entre vários consumidores na MESMA subscription e em subscriptions DIFERENTES?

**Roteiro:** **mesma** subscription (Shared/Key_Shared) = as mensagens são
**divididas** entre os consumidores (fila de trabalho, para **escalar** o
processamento; cada mensagem vai para **um**). **Subscriptions diferentes** =
**cada** subscription recebe **uma cópia completa** do fluxo (fan-out; é o caso
desta demo, com `metrics-sub` e `alerts-sub`).

---

### 8. Que cuidados seriam necessários para levar esta arquitetura para produção?

**Roteiro:** **cluster** real (múltiplos brokers/bookies, replicação, anti-afinidade),
**autenticação/autorização** e **TLS**; **monitoramento** (métricas, alertas,
dashboards), **dimensionamento** de retenção/TTL/quotas; **idempotência** e
tratamento de duplicações; **schema registry** para versionar o contrato das
mensagens; **dead-letter topics** para mensagens problemáticas; substituir o
**SQLite** por um banco adequado à carga; **backup/DR** e, possivelmente,
**geo-replicação**; automação de deploy (IaC/Kubernetes).

---

### Perguntas extras (bônus)

9. **Idempotência:** com entrega *at-least-once*, como evitar efeitos colaterais
   de mensagens duplicadas? (Ex.: usar `event_id` como chave de deduplicação.)

10. **Ordenação vs. paralelismo:** existe um trade-off inerente? Como `Key_Shared`
    tenta equilibrá-lo?

11. **Persistência:** que diferença prática faz um tópico `persistent` vs.
    `non-persistent` para tolerância a falhas?

12. **Streaming vs. fila:** por que o Pulsar consegue atender aos dois modelos, e
    quando você escolheria cada um?
