# Seminário Apache Pulsar — Conteúdo dos Slides + Roteiro de Fala

> **Para o colega de equipe:** este documento tem TUDO que você precisa para
> montar os slides. Cada bloco abaixo é **um slide**. Em cada um você encontra:
> **(A) O que escrever na tela** (texto curto, em tópicos — não copie a fala) e
> **(B) Fala / roteiro** (o que dizer; vai nas *notas do apresentador*, não no slide).
> Mantenha os slides **limpos**: poucas palavras, fonte grande, 1 ideia por slide.
>
> Apresentação total: **~25 minutos** (≈18 slides + demo ao vivo de 5 min).

---

## Divisão sugerida da apresentação (critério avaliado: distribuição equilibrada)

Ajustem conforme o tamanho da equipe. Sugestão para **2 pessoas**:

- **Pessoa B (colega):** monta o deck + apresenta os slides **1 a 9** (introdução,
  arquitetura e conceitos). ~11 min.
- **Pessoa A (Fernanda):** apresenta os slides **10 a 18** + conduz a **demo ao
  vivo**. ~12 min + demo.

Para **3 pessoas**: B faz 1–7, A faz 8–14 + demo, C faz 15–18 e modera a discussão.

> A regra é simples: cada integrante deve **falar um tempo parecido**.

---

## SLIDE 1 — Capa  ⏱️ ~20s

**(A) Na tela:**
- Título: **Apache Pulsar — Mensageria e Streaming em Sistemas Distribuídos**
- Subtítulo: Disciplina de Sistemas Distribuídos e Tecnologias
- Nomes da equipe + data
- (Opcional) logo do Apache Pulsar

**(B) Fala:** "Bom dia/boa tarde. Nosso seminário é sobre o Apache Pulsar, uma
plataforma de mensageria e streaming usada para conectar componentes de sistemas
distribuídos. Vamos mostrar a teoria e, no final, uma demonstração prática rodando."

---

## SLIDE 2 — Agenda  ⏱️ ~30s

**(A) Na tela:**
- Motivação: por que mensageria?
- O que é o Apache Pulsar
- Arquitetura e conceitos centrais
- Pulsar vs. Kafka (comparação)
- Casos de uso
- Demonstração prática (ao vivo)
- Relação com Sistemas Distribuídos, limitações e discussão

**(B) Fala:** "Esta é a sequência: começamos pelo problema que a mensageria
resolve, vemos o que é o Pulsar e como ele funciona por dentro, comparamos com o
Kafka, mostramos casos de uso, fazemos a demo ao vivo e fechamos ligando tudo
aos conceitos de sistemas distribuídos."

---

## SLIDE 3 — Motivação: comunicação síncrona vs. assíncrona  ⏱️ ~1min30

**(A) Na tela:**
- Síncrono (REST): A chama B e **espera** a resposta → forte acoplamento
- Problema: e se B cair? e se houver 5 serviços interessados no mesmo dado?
- Assíncrono (mensageria): A **publica** um evento e segue → desacoplamento
- Pequeno diagrama: `A → [REST] → B` vs. `A → [Tópico] → B, C, D`

**(B) Fala:** "Imagine um serviço A que precisa avisar outros sobre um evento. No
modelo síncrono, com REST, A chama B diretamente e fica esperando a resposta —
se B estiver fora do ar, A trava ou falha. E se três serviços diferentes
quiserem o mesmo dado, A teria que chamar os três e conhecer todos eles. No
modelo assíncrono, A apenas publica o evento em um intermediário (o broker de
mensageria) e segue seu trabalho; quem tiver interesse consome no seu próprio
ritmo. É isso que chamamos de desacoplamento, e é o problema que o Pulsar
resolve."

---

## SLIDE 4 — O que é o Apache Pulsar  ⏱️ ~2min

**(A) Na tela:**
- Plataforma distribuída de **mensageria + streaming** de eventos (open source, Apache)
- Criada no **Yahoo!** (2016); projeto de topo da Apache desde **2018**
- Unifica dois modelos: **fila de mensagens** e **streaming de logs**
- Diferencial: **separa o processamento (brokers) do armazenamento (BookKeeper)**

**(B) Fala:** "O Apache Pulsar é uma plataforma open source para troca de
mensagens e streaming de eventos. Nasceu no Yahoo!, foi doado à Apache Software
Foundation e hoje é um projeto maduro, usado por empresas como Tencent e Yahoo!.
Ele tem duas características marcantes: primeiro, unifica em uma só ferramenta o
modelo de 'fila' (cada mensagem vai para um trabalhador) e o de 'streaming'
(várias aplicações leem o mesmo histórico de eventos); segundo, e isso é o mais
importante na arquitetura dele, ele separa quem atende as conexões — os brokers —
de quem guarda os dados — o Apache BookKeeper. Já já explicamos por que isso
importa."

---

## SLIDE 5 — Arquitetura geral (separação processamento/armazenamento)  ⏱️ ~2min

**(A) Na tela:**
- **Broker:** atende producers/consumers; é praticamente **sem estado** (stateless)
- **Apache BookKeeper (bookies):** guarda as mensagens em disco, replicadas
- **Metadados (ZooKeeper):** coordenação e descoberta
- Diagrama em camadas: `Clientes → Brokers → BookKeeper`
- Frase-chave: **escala processamento e armazenamento de forma independente**

**(B) Fala:** "Aqui está a arquitetura. Na camada de cima ficam os brokers: são
eles que recebem as publicações e entregam as mensagens aos consumidores. O
detalhe é que o broker não guarda as mensagens nele mesmo — ele é praticamente
sem estado. Quem guarda é a camada de baixo, o Apache BookKeeper, formado por
nós chamados 'bookies', que persistem as mensagens em disco e com réplicas. Há
ainda um componente de metadados, o ZooKeeper, para coordenação. Por que separar
assim? Porque processamento e armazenamento crescem por motivos diferentes: se
preciso de mais vazão, adiciono brokers; se preciso de mais espaço, adiciono
bookies. Cada camada escala sozinha, e como o broker é sem estado, ele se
recupera rápido de falhas."

---

## SLIDE 6 — Como o BookKeeper guarda (armazenamento por segmentos)  ⏱️ ~1min

**(A) Na tela:**
- Mensagens gravadas como **logs append-only** divididos em **segmentos**
- Segmentos espalhados/replicados entre vários bookies
- Benefícios: durabilidade, recuperação rápida, **escalabilidade elástica**
- (Opcional) menção a **tiered storage**: dados antigos → S3/armazenamento barato

**(B) Fala:** "Um detalhe interessante: o BookKeeper não guarda o tópico como um
arquivo único e gigante. Ele quebra o fluxo em segmentos, e esses segmentos são
distribuídos e replicados entre vários nós. Isso traz durabilidade — se um nó
cai, há cópias — e permite crescer adicionando máquinas sem reorganizar tudo.
O Pulsar também suporta 'tiered storage': mensagens antigas podem ser movidas
automaticamente para um armazenamento mais barato, como o Amazon S3."

---

## SLIDE 7 — Conceitos centrais: Topic, Producer, Consumer  ⏱️ ~1min30

**(A) Na tela:**
- **Topic (tópico):** o canal nomeado onde os eventos circulam
- **Producer:** publica mensagens no tópico
- **Consumer:** lê mensagens do tópico
- Tópico pode ser **persistent** (gravado em disco) ou non-persistent
- Pode ser **particionado** para escalar a vazão
- Diagrama: `Producer → [Topic] → Consumer`

**(B) Fala:** "Três conceitos formam a base. O tópico é o canal por onde os
eventos passam — tem um nome e é nele que tudo acontece. O producer é quem
publica mensagens no tópico. O consumer é quem lê. Importante: um tópico pode ser
'persistente', ou seja, as mensagens são gravadas em disco antes de confirmadas
— é o que garante que nada se perde. E, para aguentar muito volume, um tópico
pode ser dividido em partições."

---

## SLIDE 8 — Organização: Tenant / Namespace / Topic (multi-tenancy)  ⏱️ ~1min

**(A) Na tela:**
- Hierarquia: **tenant → namespace → topic**
- Ex.: `persistent://public/default/sensor-readings`
- **Multi-tenancy nativo:** vários times/clientes no mesmo cluster, isolados
- Políticas (retenção, cotas, segurança) aplicadas por namespace

**(B) Fala:** "O Pulsar organiza os tópicos em uma hierarquia: o tenant é o
locatário, geralmente uma equipe ou cliente; dentro dele há namespaces, que
agrupam tópicos com políticas em comum; e dentro do namespace ficam os tópicos.
Esse nome completo aparece assim — mostra o exemplo na tela. Isso dá ao Pulsar
multi-tenancy nativo: várias equipes compartilham o mesmo cluster de forma
isolada, cada uma com suas regras de retenção, cotas e segurança. É um recurso
que nem todo concorrente tem de forma tão integrada."

---

## SLIDE 9 — Subscriptions e seus tipos  ⏱️ ~2min  ⭐ (slide importante)

**(A) Na tela:**
- **Subscription:** o "cursor" (posição de leitura) de um consumidor sobre o tópico
- Cada subscription avança de forma **independente**
- Tipos:
  - **Exclusive** — 1 consumidor só
  - **Failover** — 1 ativo + reservas (assume se o ativo cair)
  - **Shared** — N consumidores dividem as mensagens (escala, sem ordem)
  - **Key_Shared** — distribui por chave (escala **mantendo ordem por chave**)

**(B) Fala:** "Este é um dos conceitos mais importantes. Uma subscription é como
um marcador de página: ela guarda até onde um consumidor já leu o tópico. E o
ponto-chave: cada subscription anda sozinha. Isso permite quatro comportamentos.
No Exclusive, só um consumidor lê. No Failover, há um principal e reservas que
assumem se ele cair. No Shared, vários consumidores dividem as mensagens entre si
— ótimo para escalar o processamento, mas sem garantir ordem. E no Key_Shared, a
distribuição é por chave: todas as mensagens de uma mesma chave vão sempre para o
mesmo consumidor, o que escala mantendo a ordem por chave. Guardem isso, porque
na nossa demo usamos a chave por sensor justamente pensando nisso."

---

## SLIDE 10 — Acknowledgment, Backlog, Persistência e Retenção  ⏱️ ~2min  ⭐

**(A) Na tela:**
- **Acknowledgment (ack):** consumidor confirma "processei com sucesso"
- Sem ack → mensagem fica **pendente** e pode ser **reentregue** (at-least-once)
- **Backlog:** mensagens ainda não confirmadas de uma subscription
- **Persistência:** tópico persistente grava em disco antes de confirmar
- **Retenção / TTL:** por quanto tempo guardar mensagens já lidas / expirar não lidas

**(B) Fala:** "Quando um consumidor termina de processar uma mensagem, ele envia
um acknowledgment, um 'ack', dizendo ao broker: pode considerar entregue. Se ele
não confirmar — porque caiu, por exemplo — a mensagem continua pendente e será
reentregue. Isso é a garantia 'at-least-once', ao menos uma vez. O conjunto de
mensagens pendentes de uma subscription chama-se backlog. Como o tópico é
persistente, essas mensagens ficam gravadas em disco esperando. Junto disso, há
políticas de retenção, que dizem por quanto tempo manter mensagens já lidas, e
TTL, que expira mensagens não lidas. Esse mecanismo de backlog é exatamente o que
vamos ver acontecendo na demonstração."

---

## SLIDE 11 — Pulsar vs. Apache Kafka  ⏱️ ~1min30

**(A) Na tela (tabela curta):**

| Aspecto | Apache Pulsar | Apache Kafka |
|---|---|---|
| Armazenamento | Separado (BookKeeper) | Acoplado ao broker |
| Modelos | Fila **e** streaming | Streaming (fila com adaptações) |
| Multi-tenancy | Nativo | Limitado |
| Geo-replicação | Integrada | Via ferramentas externas |
| Maturidade/ecossistema | Crescente | Muito grande |

**(B) Fala:** "A pergunta inevitável é: e o Kafka? São parecidos no propósito,
mas com filosofias diferentes. O grande diferencial do Pulsar é separar
armazenamento e processamento, enquanto no Kafka eles ficam juntos no broker. O
Pulsar também atende nativamente tanto fila quanto streaming, tem multi-tenancy e
geo-replicação integradas. Em troca, o Kafka tem um ecossistema mais antigo e
maior, com mais ferramentas e comunidade. Ou seja: não é 'um é melhor', é
'depende do cenário' — o que nos leva aos casos de uso."

---

## SLIDE 12 — Recursos avançados  ⏱️ ~1min

**(A) Na tela:**
- **Pulsar Functions:** processamento leve de eventos sem outro framework
- **Pulsar IO:** conectores prontos (bancos, filas, etc.)
- **Pulsar SQL:** consultar eventos com SQL (via Trino/Presto)
- **Geo-replicação:** replicar tópicos entre regiões/datacenters
- **Tiered storage:** mover dados antigos para armazenamento barato

**(B) Fala:** "Além do básico, o Pulsar traz um ecossistema: as Pulsar Functions
permitem processar eventos com pequenas funções, sem precisar de outro
framework; o Pulsar IO oferece conectores prontos para integrar com bancos e
outros sistemas; o Pulsar SQL deixa consultar os eventos com SQL; há
geo-replicação entre datacenters; e o tiered storage, que já citamos, para baratear
o armazenamento de longo prazo. Não vamos usar tudo isso na demo, mas é bom saber
da amplitude da plataforma."

---

## SLIDE 13 — Casos de uso reais  ⏱️ ~1min

**(A) Na tela:**
- Telemetria de **IoT** (sensores, dispositivos) ← é o nosso cenário
- **Microsserviços** orientados a eventos (event-driven)
- **Notificações** e fan-out (1 evento → vários serviços)
- **Análise em tempo real** e agregação de logs
- **Serviços financeiros** (alta confiabilidade)

**(B) Fala:** "Onde isso é usado de verdade? Telemetria de IoT, que é justamente o
cenário da nossa demonstração; arquiteturas de microsserviços que se comunicam por
eventos; sistemas de notificação, onde um evento precisa chegar a vários serviços
ao mesmo tempo; análise em tempo real e agregação de logs; e o setor financeiro,
que exige altíssima confiabilidade. Vamos justamente simular o caso de IoT."

---

## SLIDE 14 — Nossa demonstração: arquitetura  ⏱️ ~1min30

**(A) Na tela:**
- Título: **Monitoramento distribuído de sensores com Apache Pulsar**
- Diagrama (use o do README/arquitetura.md):
  `Sensores → Producer → Tópico sensor-readings → (Consumer Métricas / Consumer Alertas) → SQLite → Dashboard`
- Destaque: **2 consumidores independentes lendo o MESMO tópico** (subscriptions diferentes)

**(B) Fala:** "Agora a parte prática. Construímos uma demonstração de IoT:
sensores simulados publicam leituras de temperatura, umidade e pressão num único
tópico do Pulsar. Dois serviços independentes consomem esse mesmo fluxo: um
calcula métricas por sensor, o outro detecta situações críticas e gera alertas.
Os resultados vão para um banco local e aparecem num dashboard. O ponto que
queremos provar é este: o produtor não conhece os consumidores, e dois serviços
diferentes leem o mesmo tópico sem atrapalhar um ao outro."

---

## SLIDE 15 — DEMONSTRAÇÃO AO VIVO  ⏱️ ~5min  (Fernanda)

**(A) Na tela (slide-âncora, fica de fundo durante a demo):**
- Título grande: **Demonstração ao vivo**
- Lista curta do que observar:
  1. Producer publicando (NORMAL/ALERTA)
  2. Dois consumidores recebendo o mesmo fluxo
  3. Dashboard atualizando
  4. **Backlog** crescendo e sendo recuperado

**(B) Fala / roteiro completo:** seguir o arquivo **`docs/roteiro_demo.md`**
(passo a passo cronometrado de 5 min). Resumo da sequência:
1. Mostrar os 2 consumidores aguardando (desacoplamento temporal).
2. Rodar o producer → os 2 consumidores reagem ao mesmo tempo (pub/sub).
3. Mostrar o dashboard atualizado.
4. Parar um consumidor, publicar mais mensagens, mostrar o **backlog** crescer no
   `show_topic_stats.sh`, reiniciar o consumidor e ver o backlog zerar
   (tolerância a falhas).

> **Plano B:** se a execução falhar, usar prints/vídeo gravados antes — ver
> `docs/plano_b_demo.md`.

---

## SLIDE 16 — Relação com Sistemas Distribuídos  ⏱️ ~1min30

**(A) Na tela:**
- **Desacoplamento temporal** — consumidor offline? mensagens esperam no backlog
- **Desacoplamento espacial** — producer e consumer não se conhecem
- **Comunicação assíncrona** — ninguém fica bloqueado esperando
- **Tolerância a falhas** — persistência + ack ⇒ reprocessa sem perder
- **Escalabilidade** — mais consumidores sem mexer no producer
- **Orientação a eventos** — o estado é derivado dos eventos

**(B) Fala:** "Ligando à teoria da disciplina: a demo mostrou desacoplamento
temporal — os consumidores podiam estar desligados e as mensagens esperaram;
desacoplamento espacial — o produtor nunca soube quem consumia; comunicação
assíncrona — ninguém ficou travado esperando resposta; tolerância a falhas — ao
reiniciar o consumidor, nada se perdeu; escalabilidade — poderíamos adicionar um
terceiro consumidor sem tocar no produtor; e processamento orientado a eventos —
métricas e alertas são reações aos eventos."

---

## SLIDE 17 — Limitações e Conclusão  ⏱️ ~1min

**(A) Na tela:**
- Limitações da demo: **standalone** (não cluster), **SQLite** (não distribuído),
  sem TLS/autenticação/geo-replicação, dados simulados → **fim didático**
- Conclusão: Pulsar = mensageria + streaming com **separação compute/storage**,
  **multi-tenancy** e forte **desacoplamento**
- Quando usar: muitos consumidores, picos de carga, evolução independente

**(B) Fala:** "Sendo honestos sobre os limites: nossa demo roda em modo
standalone, num único processo, e usa SQLite — então ela ilustra os conceitos,
mas não é um ambiente de produção, que teria cluster, replicação, segurança e um
banco distribuído. Concluindo: o Apache Pulsar é uma plataforma de mensageria e
streaming cujos diferenciais são separar processamento de armazenamento, o
multi-tenancy nativo e o forte desacoplamento entre componentes — ideal quando há
muitos consumidores, picos de carga e necessidade de evoluir serviços de forma
independente."

---

## SLIDE 18 — Perguntas para discussão + Referências  ⏱️ ~1min

**(A) Na tela:**
- 2–3 perguntas para abrir o debate, por exemplo:
  - Quando o Pulsar é melhor que chamadas REST síncronas?
  - Que tipo de subscription preserva a ordem por sensor ao escalar?
  - Como o backlog contribui para a tolerância a falhas?
- Referências (rodapé):
  - pulsar.apache.org/docs (conceitos, mensageria, arquitetura)
  - bookkeeper.apache.org
  - Tanenbaum & Van Steen, *Distributed Systems*; Kleppmann, *DDIA*

**(B) Fala:** "Para encerrar, deixamos algumas perguntas para discutirmos juntos
[ler as da tela]. E nossas referências principais estão aqui. Obrigado(a)!
Abrimos para perguntas." (Banco completo de perguntas em `docs/perguntas_discussao.md`.)

---

## Dicas rápidas de design (para o colega que vai montar)

- **Pouco texto por slide.** Os tópicos acima já são curtos; coloque a "Fala" nas
  *notas do apresentador*, não no slide.
- **Fonte grande** (título ≥ 32pt, corpo ≥ 20pt). Pense em quem está no fundo da sala.
- **Use os diagramas** do `README.md` e do `docs/arquitetura.md` (são em Mermaid;
  dá para tirar print ou recriar com caixinhas e setas).
- **Paleta sóbria** e consistente; 1 cor de destaque para palavras-chave.
- **Numere os slides** e mantenha um rodapé discreto com o título do seminário.
- **Slides ⭐ (9 e 10)** são os mais conceituais — capriche neles.
- **Total:** ~18 slides + demo. Se passar de 25 min nos ensaios, encurte os
  slides 6, 12 e 13 (são os mais "extras").

---

## Referências bibliográficas

Lista pronta para o **slide 18 (Referências)** e para sustentar academicamente o
conteúdo de cada slide. Formatada em estilo ABNT (ajuste os "Acesso em" se
reapresentar em outra data).

### Documentação oficial (base dos slides 4–14)

- APACHE SOFTWARE FOUNDATION. **Apache Pulsar — Concepts and Architecture
  Overview**. Disponível em: <https://pulsar.apache.org/docs/concepts-overview/>.
  Acesso em: 21 jun. 2026.
- APACHE SOFTWARE FOUNDATION. **Apache Pulsar — Messaging (producers, consumers,
  subscriptions)**. Disponível em:
  <https://pulsar.apache.org/docs/concepts-messaging/>. Acesso em: 21 jun. 2026.
- APACHE SOFTWARE FOUNDATION. **Apache Pulsar — Architecture Overview (brokers,
  BookKeeper, metadados)**. Disponível em:
  <https://pulsar.apache.org/docs/concepts-architecture-overview/>.
  Acesso em: 21 jun. 2026.
- APACHE SOFTWARE FOUNDATION. **Apache Pulsar — Python Client Library**.
  Disponível em: <https://pulsar.apache.org/docs/client-libraries-python/>.
  Acesso em: 21 jun. 2026.
- APACHE SOFTWARE FOUNDATION. **Apache BookKeeper Documentation**. Disponível em:
  <https://bookkeeper.apache.org/>. Acesso em: 21 jun. 2026.

### Artigos e livros (fundamentação teórica — slides 3, 9–11, 16)

- EUGSTER, P. Th.; FELBER, P. A.; GUERRAOUI, R.; KERMARREC, A.-M. **The many
  faces of publish/subscribe**. ACM Computing Surveys, v. 35, n. 2, p. 114–131,
  2003. *(referência clássica do paradigma publish/subscribe — slides 3 e 9)*
- KREPS, J.; NARKHEDE, N.; RAO, J. **Kafka: a distributed messaging system for
  log processing**. In: Proceedings of the NetDB Workshop, 2011. *(base da
  comparação do slide 11)*
- TANENBAUM, A. S.; VAN STEEN, M. **Distributed Systems**. 3. ed.
  distributed-systems.net, 2017. *(desacoplamento, comunicação, tolerância a
  falhas — slides 3 e 16)*
- COULOURIS, G.; DOLLIMORE, J.; KINDBERG, T.; BLAIR, G. **Sistemas Distribuídos:
  Conceitos e Projeto**. 5. ed. Porto Alegre: Bookman, 2013. *(modelos de
  comunicação e middleware — slides 3 e 16)*
- KLEPPMANN, M. **Designing Data-Intensive Applications**. Sebastopol: O'Reilly
  Media, 2017. *(streaming, logs, sistemas orientados a eventos — slides 6, 10
  e 12)*

### Recurso histórico (slide 4 — origem do Pulsar)

- YAHOO ENGINEERING. **Open-sourcing Pulsar, Pub-sub Messaging at Scale**. 2016.
  *(anúncio da abertura do código do Pulsar pelo Yahoo!)*

> Dica para o slide de referências: não precisa caber tudo no slide. Coloque as
> 4–6 principais (documentação oficial do Pulsar + BookKeeper + Tanenbaum/Van
> Steen + Kleppmann + Eugster et al.) e mantenha a lista completa nas notas ou
> em um documento de apoio entregue à turma.
