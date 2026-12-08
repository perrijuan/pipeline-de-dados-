# Airflow — ETL todo dia às 02h

A DAG `impacta_etl_diario` (arquivo `dags/etl_diario.py`) roda o pipeline inteiro todo dia às
02h de São Paulo. O contêiner que a executa está em [docker.md](docker.md).

## O que a DAG faz

```mermaid
flowchart LR
  b[buscar<br/>BigQuery ou lote informado<br/>+ validador] --> br[bronze<br/>Delta] --> p[prata<br/>limpa + contrato] --> o[ouro<br/>Parquet + Iceberg] --> c[conferir<br/>6 checagens]
```

| Tarefa | Roda | Se falhar |
|---|---|---|
| `buscar` | Sem `lote`: busca o recorte no BigQuery numa pasta temporária em `data/coletas/` e roda o validador. A pasta só vira lote definitivo se o validador aprovar. Com `lote`: só valida a pasta informada | Tenta de novo 1 vez, 15 min depois. Nada é gravado nas camadas |
| `bronze` | `etl/bronze/bronze.py` (versão Delta nova se os arquivos mudaram) | Para a DAG |
| `prata` | `etl/prata/prata.py` | Para a DAG |
| `ouro` | `etl/ouro/ouro.py` (só substitui a ouro se as checagens passam) | Para a DAG; a ouro anterior fica |
| `conferir` | `etl/ouro/conferir.py` (as seis checagens do case) | DAG fica vermelha |

Regras fixas da DAG:

| Regra | Valor |
|---|---|
| Horário | `0 2 * * *` no fuso `America/Sao_Paulo` |
| `catchup` | `False`: ao ligar, não recupera os dias passados |
| `max_active_runs` | `1`: nunca duas cargas ao mesmo tempo |
| Python das tarefas | `/home/airflow/etl-venv/bin/python`, rodando o código do clone montado |

## Passo 1 — subir e conferir

```bash
make airflow-up
make airflow-check
```

![make airflow-check](img/airflow/02_airflow_check.png)

- `No data found` na primeira lista: nenhum erro de import.
- `is_paused True`: a DAG está carregada, mas o agendamento das 02h ainda está **desligado**.

## Passo 2 — testar tudo agora, sem custo no BigQuery

```bash
make airflow-teste
```

Roda a DAG inteira no terminal com `lote = data/insercao` (dados já coletados). Execução real
de 04/12/2026, às 23:32 de São Paulo:

![make airflow-teste](img/airflow/03_airflow_teste.png)

| Tarefa | Terminou (UTC) | Resultado |
|---|---|---|
| buscar | 02:33:14 | lote informado validado |
| bronze | 02:33:16 | ok |
| prata | 02:33:47 | 9 tabelas, contrato ok |
| ouro | 02:34:29 | 16 etapas, ouro gravada |
| conferir | 02:34:36 | "Seis checagens sem falhas." |
| **DAG** | | `state=success`, 98,5 s, saída 0 |

## Passo 3 — o painel

Abra http://localhost:8080. O usuário é `admin` e a senha sai de `make airflow-senha`.

**Lista de DAGs.** O botão à direita liga ou desliga o agendamento. Agendamento `0 2 * * *`.
A última execução teve 5 tarefas verdes.

![lista de DAGs](img/airflow/04_lista_dags.png)

**Visão geral da DAG.** À esquerda, a grade com as 5 tarefas na ordem. Execução total: 1 min 31 s,
nenhuma tarefa falhada.

![visão geral](img/airflow/05_dag_visao_geral.png)

## Passo 4 — ligar o agendamento das 02h

Há dois jeitos:

- No painel, ligue o botão da DAG (Passo 3, primeira imagem). A partir daí ela roda todo dia
  às 02h.
- Ou clique em **Acionar** e escolha **Unpause**: roda agora e liga o agendamento.

![Acionar: Unpause, Drain, Keep paused](img/airflow/06_acionar_unpause.png)

| Opção ao acionar | Efeito |
|---|---|
| **Unpause** | Roda agora e liga o agendamento diário |
| **Drain** | Roda agora; termina as execuções em curso e volta a pausar |
| **Keep paused** | A execução espera até a DAG ser ligada |

## Passo 5 — rodar uma vez pelo painel

Em **Acionar**, campo `lote`:

- **vazio**: faz uma busca nova no BigQuery (consome cota);
- **com uma pasta** (ex.: `/home/luar/pipeline-de-dados-/data/insercao`): reprocessa essa pasta
  sem consultar o BigQuery.

![Acionar com o parâmetro lote](img/airflow/07_acionar_lote.png)

## Passo 6 — ver o resultado e os logs

Clique na execução e depois numa tarefa. A aba **Logs** mostra a saída do script, com as
barras de progresso e os `[PASS]`/`[FAIL]`.

![tarefa conferir com sucesso](img/airflow/08_tarefa_conferir.png)

## Mudar o horário

Edite `schedule` em `dags/etl_diario.py` e salve. O Airflow relê a pasta `dags/` sozinho, sem
reconstruir a imagem.

```python
schedule="0 2 * * *",   # minuto hora dia mês dia-da-semana; 02:00 todo dia
# "30 5 * * 1-5"         # exemplo: 05:30 de segunda a sexta
```

## Comandos

| Comando | Faz |
|---|---|
| `make airflow-up` | Constrói a imagem e sobe o contêiner |
| `make airflow-check` | Erros de import e lista de DAGs |
| `make airflow-teste` | Roda a DAG inteira agora, com `data/insercao` |
| `make airflow-senha` | Mostra a senha do `admin` |
| `make airflow-stop` / `make airflow-start` | Para / volta o contêiner (o estado fica) |
