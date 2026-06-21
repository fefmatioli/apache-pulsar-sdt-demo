# Plano B — Contingência para a Demonstração

Demonstrações ao vivo falham por motivos banais: Wi-Fi, Docker que não sobe,
porta ocupada, projetor lento. Este plano garante que você **consiga apresentar
e defender a prática mesmo que nada rode na hora**.

> Regra de ouro: **prepare os artefatos abaixo na véspera**. Se tudo funcionar
> ao vivo, ótimo; se não, você simplesmente mostra o material gravado e narra.

---

## 1. O que salvar ANTES da apresentação

Capture estes itens com tudo funcionando e guarde em uma pasta `evidencias/`
(crie-a você mesma; ela não faz parte do repositório):

1. **Print do `docker compose ps`** mostrando o Pulsar `healthy`.
2. **Print/recorte do Terminal do producer** publicando, com linhas `NORMAL` e
   `ALERTA`.
3. **Print do consumer de métricas** com "processado e SALVO" e "ACK enviado".
4. **Print do consumer de alertas** com pelo menos uma linha **`ALERTA!`**.
5. **Print do dashboard** com cartões, gráficos e tabelas preenchidos.
6. **Print do `bash scripts/show_topic_stats.sh`** destacando o campo
   `msgBacklog` (idealmente um print com backlog > 0 e outro com backlog = 0,
   para ilustrar a recuperação).
7. **Cópia do banco** já populado: `data/pulsar_demo.db`. Assim você pode abrir
   só o **dashboard** (sem Pulsar) e ainda ter dados:
   ```bash
   python -m streamlit run app/dashboard.py
   ```

---

## 2. Gravar um vídeo/GIF curto (recomendado)

Um clipe de **60–90 segundos** cobre o roteiro inteiro e é à prova de falhas.

- **Windows:** Xbox Game Bar (`Win + G`) grava a tela; ou ShareX para GIF.
- **Linux:** `peek` (GIF) ou OBS Studio (vídeo).
- **macOS:** `Cmd + Shift + 5` (vídeo) ou Kap (GIF).

**Roteiro do clipe (siga `docs/roteiro_demo.md`):**
1. Mostrar os dois consumidores aguardando.
2. Rodar o producer e mostrar os três terminais reagindo juntos.
3. Mostrar o dashboard atualizado.
4. Parar um consumidor, publicar, mostrar o backlog crescendo e depois zerando.

Salve como `evidencias/demo.mp4` (ou `.gif`) e deixe aberto num player.

---

## 3. Como apresentar SEM rodar tudo ao vivo

Se o ambiente falhar, mantenha a narrativa:

1. Abra o **diagrama** (`docs/arquitetura.md`) e explique o fluxo.
2. Mostre os **prints/o vídeo** na ordem do roteiro, narrando cada conceito
   (producer → tópico → subscriptions → ack → backlog).
3. Abra os **arquivos-fonte** e aponte as linhas-chave:
   - `producer.py`: `producer.send(..., partition_key=reading.sensor_id)`.
   - `consumer_metrics.py`: `consumer.acknowledge(msg)` **depois** de salvar.
   - `consumer_alerts.py`: subscription **diferente** (`alerts-sub`).
4. Se possível, rode **apenas o dashboard** com o banco pré-populado (item 1.7).
   É leve e quase sempre funciona, mesmo sem Docker.

---

## 4. Comandos e resultados esperados (cola rápida)

| Comando | Resultado esperado |
|---|---|
| `docker compose up -d` | Container `pulsar-standalone` criado |
| `docker compose ps` | STATUS `healthy` após ~30–60s |
| `python -m app.consumer_metrics` | "Inscrito... metrics-sub" + "Aguardando mensagens..." |
| `python -m app.consumer_alerts` | "Inscrito... alerts-sub" + "Aguardando mensagens..." |
| `python -m app.producer --count 100 --rate 5` | 100 linhas "PUBLICADO", mistura NORMAL/ALERTA |
| `python -m streamlit run app/dashboard.py` | Abre em http://localhost:8501 com cartões/gráficos |
| `bash scripts/show_topic_stats.sh` | Stats do tópico + subscriptions + `msgBacklog` |

---

## 5. Problemas comuns e soluções rápidas

| Sintoma | Causa provável | Solução |
|---|---|---|
| `ConnectError`/timeout no Python | Pulsar ainda iniciando ou não subiu | `docker compose ps`; aguardar `healthy`; conferir porta 6650 |
| Porta 6650/8080 "in use" | Outro processo ocupando a porta | Encerrar o processo ou mudar o mapeamento no `docker-compose.yml` |
| `pip install pulsar-client` falha no Windows | Wheel indisponível p/ a versão do Python | Usar Python 3.10/3.11, ou rodar via **WSL2** (ver README) |
| Dashboard vazio | Nenhum consumidor rodou ainda | Rodar consumidores + producer e clicar em "Atualizar dados" |
| "database is locked" | Escrita concorrente intensa no SQLite | Já mitigado com WAL; reduzir `--rate`; é aceitável para a demo |
| Backlog não aparece | Subscription criada só depois do producer | Subir os consumidores **antes** do producer (cria a subscription) |
