# Conceitos do Apache Pulsar

Glossário acadêmico, em linguagem clara, dos conceitos que aparecem na
demonstração. Use este documento para sustentar a parte teórica do seminário.

---

## Apache Pulsar

Plataforma distribuída de **mensageria e streaming** de eventos, criada no
Yahoo! e hoje um projeto de alto nível da Apache Software Foundation. Combina
dois paradigmas: **filas de mensagens** (estilo RabbitMQ) e **streaming de logs**
(estilo Kafka). Sua característica arquitetural marcante é a **separação entre a
camada de serviço (brokers) e a camada de armazenamento (Apache BookKeeper)**,
o que favorece a escalabilidade independente de cada uma.

## Producer (produtor)

Componente que **publica** mensagens em um tópico. Não conhece os consumidores.
No projeto: `app/producer.py`, que simula sensores. Ao publicar, pode informar
uma **chave (key)**; aqui usamos `sensor_id` como chave.

## Consumer (consumidor)

Componente que **lê** mensagens de um tópico por meio de uma **subscription**.
Após processar, envia o **acknowledgment**. No projeto há dois consumidores
independentes: `consumer_metrics.py` e `consumer_alerts.py`.

## Topic (tópico)

Canal nomeado onde as mensagens são publicadas e a partir do qual são
consumidas. Nome completo: `persistent://<tenant>/<namespace>/<topic>`. O prefixo
`persistent` indica que as mensagens são **gravadas em disco** (durabilidade).
Existe também `non-persistent` (apenas em memória, sem durabilidade). No
projeto: `persistent://public/default/sensor-readings`.

> Tópicos podem ser **particionados** (divididos em várias partições para
> escalar a vazão). Nesta demo usamos um tópico **não particionado**, suficiente
> para fins didáticos.

## Subscription (assinatura)

Configuração nomeada que representa o **cursor** (posição de leitura) de um ou
mais consumidores sobre um tópico. **Cada subscription avança de forma
independente.** É o conceito que permite, no mesmo tópico, ter consumidores
diferentes recebendo todo o fluxo (fan-out) — como nesta demonstração.

## Broker

Processo do Pulsar que **atende** producers e consumers: recebe publicações,
entrega mensagens, controla acknowledgments e coordena as subscriptions. O
broker é, em geral, **stateless** quanto ao armazenamento — os dados ficam no
BookKeeper.

## Apache BookKeeper

Sistema de **armazenamento distribuído de logs** (append-only) usado pelo Pulsar
para **persistir** as mensagens de forma durável e replicada. Os nós de
armazenamento são chamados de **bookies**. A separação broker ↔ BookKeeper é o
que permite escalar processamento e armazenamento de forma independente.

## Tenant (locatário)

Unidade de mais alto nível de organização e **multi-tenancy** (isolamento entre
times/clientes). Permite políticas e autenticação por locatário. Padrão do
standalone: `public`.

## Namespace

Agrupamento lógico de tópicos **dentro de um tenant**, onde se aplicam políticas
(retenção, TTL, replicação, quotas). Padrão do standalone: `default`. Assim,
`public/default` é o tenant/namespace padrão.

## Acknowledgment (confirmação / "ack")

Sinal que o consumidor envia ao broker indicando que **processou** uma mensagem
com sucesso. Só após o ack a mensagem deixa de estar **pendente** naquela
subscription. Existe também o **negative acknowledgment** (`nack`), que pede a
**reentrega** da mensagem. Nesta demo, os consumidores fazem `ack` **somente após
salvar** no banco, e `nack` em caso de erro — garantindo **at-least-once**.

Tipos de ack:
- **Individual:** confirma uma mensagem por vez (usado aqui).
- **Cumulative:** confirma todas as mensagens até um certo ponto.

## Backlog

Conjunto de mensagens **ainda não confirmadas** por uma subscription. É um
contador-chave (`msgBacklog`): se o consumidor está parado/lento, o backlog
**cresce**; quando ele processa e confirma, o backlog **diminui**. O backlog é a
materialização do **desacoplamento temporal** e da **tolerância a falhas** —
mensagens esperam, persistidas, até serem consumidas.

## Retention (retenção)

Política que define por **quanto tempo** (ou até **qual tamanho**) as mensagens
**já confirmadas** continuam guardadas, permitindo que novas subscriptions ou
reprocessamentos leiam o histórico. Sem retenção configurada, mensagens
confirmadas por todas as subscriptions tornam-se elegíveis para remoção. Há
ainda o conceito de **TTL**, que expira mensagens não confirmadas após um prazo.

---

## Tipos de subscription

O comportamento de entrega depende do **tipo** da subscription:

| Tipo | Quantos consumidores ativos | Comportamento | Ordenação |
|---|---|---|---|
| **Exclusive** | 1 | Apenas um consumidor pode ler a subscription. Outros são rejeitados. | Total no tópico |
| **Failover** | 1 ativo + reservas | Um consumidor principal lê; se cair, um reserva assume. | Total no tópico |
| **Shared** | N | Mensagens distribuídas (round-robin) entre os consumidores. Escala o processamento. | **Não** garante ordem |
| **Key_Shared** | N | Distribui por **chave**: cada chave vai sempre para o mesmo consumidor. | Ordem **por chave** |

### Qual tipo usamos e por quê?

A demonstração usa **`Exclusive`** em ambas as subscriptions (`metrics-sub` e
`alerts-sub`). Justificativa didática:

- Cada subscription tem **um único consumidor**, então `Exclusive` é o modelo
  mais simples e direto de explicar.
- O ponto que queremos provar — **mesmo tópico, finalidades diferentes** — é
  obtido por **subscriptions distintas**, e não pelo tipo da subscription.

**Conexão com a chave (`sensor_id`):** publicamos cada mensagem com
`partition_key = sensor_id`. Isso já garante **ordenação por sensor**. Se mais
tarde quiséssemos **escalar** um consumidor para várias instâncias **mantendo a
ordem por sensor**, trocaríamos o tipo para **`Key_Shared`**: o Pulsar enviaria
todas as mensagens de um mesmo `sensor_id` sempre para a mesma instância,
preservando a ordem por chave e ainda assim distribuindo a carga. Esse é o elo
entre "usar `sensor_id` como key" e "como isso escalaria em produção".

---

## Referências rápidas

- Conceitos e arquitetura: https://pulsar.apache.org/docs/concepts-overview/
- Mensageria/subscriptions: https://pulsar.apache.org/docs/concepts-messaging/
- Cliente Python: https://pulsar.apache.org/docs/client-libraries-python/
- Apache BookKeeper: https://bookkeeper.apache.org/
