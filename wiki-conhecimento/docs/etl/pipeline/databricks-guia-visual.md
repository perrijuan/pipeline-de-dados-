> Guia **visual** do job do Databricks: as telas do workspace com marcações numeradas e uma execução real feita pelo botão **Run now** em 07/12/2026. É o mesmo formato do [guia visual do Airflow](airflow-guia-visual.md). O que cada notebook faz e o caminho pelo terminal estão em [databricks/README.md](../../../../databricks/README.md).

# Databricks em imagens

Use este guia com o Databricks aberto ao lado. Cada imagem tem números vermelhos; a tabela logo abaixo diz o que é cada um. Não precisa de terminal: tudo aqui é feito pelo navegador.

## 1. O que roda onde

| Peça | Onde fica |
|---|---|
| Código (6 notebooks) | `Workspace > Users > <seu e-mail> > ps impacta > databricks` |
| Dados brutos | Volume `/Volumes/workspace/ps_impacta/insercao` (enviados pelo Colab ou pelo CLI) |
| Tabelas | Unity Catalog, schema `workspace.ps_impacta` (Delta) |
| Máquina | **Serverless**: o Databricks liga e desliga sozinho, não há cluster para configurar |
| Agenda | todo dia às **02h**, horário de São Paulo, na nuvem (o seu computador pode estar desligado) |

## 2. O que o job faz

```text
0_validar ──► 1_bronze ──► 2_prata ──► 3_ouro ──► 3b_conciliar ──► 4_conferir
```

| Tarefa | O que faz |
|---|---|
| `0_validar` | confere se o lote no Volume está completo (mesmo validador do pipeline local) |
| `1_bronze` | copia os arquivos para 10 tabelas `bronze_*`, sem limpar nada |
| `2_prata` | limpa e tipa pelo contrato; linhas fora do contrato vão para `quarentena_*` |
| `3_ouro` | gera as 13 tabelas `ouro_*` |
| `3b_conciliar` | compara com a MDCR do BCB e grava 7 tabelas `ouro_conciliacao_*` |
| `4_conferir` | roda as seis checagens, confere os anos 2013 a 2023 e o total de R$ 445,20 bi |

Se uma tarefa falha, as seguintes **não rodam** e as tabelas anteriores continuam como estavam.

## 3. Entrar e achar o job

1. Abra o endereço do seu workspace (`https://<seu-workspace>.cloud.databricks.com`) e entre com a sua conta.
2. No menu lateral, clique em **Jobs & Pipelines**.
3. Digite `ps impacta` na busca.

![Lista de jobs filtrada por ps impacta, com três marcações](img/databricks/01-lista-de-jobs.png)

| Nº | O que é |
|---|---|
| 1 | **Jobs & Pipelines** no menu lateral |
| 2 | **Busca**: digite `ps impacta` para ver só o job do projeto |
| 3 | O job **ps impacta - etl diario**. Na mesma linha: tags `alternativo` e `ps_impacta`, gatilho `Scheduled` e os selos verdes das últimas execuções |

## 4. A tela do job

Clique no nome do job.

![Tela do job, com cinco marcações](img/databricks/02-tela-do-job.png)

| Nº | O que é |
|---|---|
| 1 | **Run now**: roda o job inteiro agora (seção 6) |
| 2 | **Grade de execuções**: uma coluna por execução, um quadrado por tarefa. Verde = sucesso, vermelho = falha |
| 3 | Aba **Tasks**: o desenho das seis tarefas (seção 5) |
| 4 | **Gatilho**: `At 02:00 AM (UTC-03:00 — America/Sao_Paulo)`, todo dia |
| 5 | **Pause**: pausa a rotina das 02h sem apagar o job (seção 9) |

No pé da tela fica a tabela de execuções: a de **By scheduler** (rotina das 02h) levou 8 min 2 s e a manual anterior, 6 min 25 s.

## 5. As tarefas

Clique na aba **Tasks**.

![Aba Tasks: as seis tarefas ligadas em linha](img/databricks/03-tarefas.png)

| Nº | O que é |
|---|---|
| 1 | **Grafo das tarefas**: `0_validar` → `1_bronze` → `2_prata` → `3_ouro` → `3b_conciliar` → `4_conferir`. Clique em uma caixa para ver o notebook e a máquina (Serverless) dela |

> Não clique em **Save task** se não mudou nada de propósito: esse botão grava a configuração da tarefa.

## 6. Rodar agora (Run now)

Clique em **Run now**. Não há janela de opções: o job começa na hora com o lote que já está no Volume. Para trazer dados novos, rode antes o `colab_insercao.ipynb` (ver [databricks/README.md](../../../../databricks/README.md)).

![Aviso Triggered run com o link View run](img/databricks/04-run-now.png)

| Nº | O que é |
|---|---|
| 1 | **Triggered run**: o número da execução que acabou de começar |
| 2 | **View run**: abre a execução. O aviso some em poucos segundos; se perder, use a aba **Runs** do job |

## 7. Acompanhar a execução

Clique em **View run** (ou na execução na aba **Runs**) e escolha a aba **List**.

![Execução concluída: seis tarefas Succeeded, duração 7m 0s](img/databricks/05-execucao-concluida.png)

| Nº | O que é |
|---|---|
| 2 | **Duration**: tempo total, **7 min 0 s** nesta execução |
| 3 | **Status**: `Succeeded` |
| 4 | **Repair run**: roda de novo só as tarefas que falharam (seção 10) |

A tabela à esquerda tem uma linha por tarefa, com estado, duração e de quem ela depende. Execução manual de 07/12/2026, das 21h16 às 21h23:

| Tarefa | Estado | Duração |
|---|---|---:|
| `0_validar` | Succeeded | 24 s |
| `1_bronze` | Succeeded | 25 s |
| `2_prata` | Succeeded | 2 min 30 s |
| `3_ouro` | Succeeded | 2 min 17 s |
| `3b_conciliar` | Succeeded | 41 s |
| `4_conferir` | Succeeded | 37 s |
| **Total** | Succeeded | **7 min 0 s** |

No painel da direita, em **Metrics**: 275 consultas, 67.824.593 linhas lidas e 3.640.822 linhas gravadas.

## 8. Ler o resultado da conferência

Na lista, clique em `4_conferir`. A saída do notebook aparece embaixo de cada célula.

![Saída da 4_conferir: seis checagens sem falhas, anos 2013 a 2023 e R$ 445,20 bi](img/databricks/06-saida-conferir.png)

| Nº | O que é |
|---|---|
| 1 | Linha final da conferência: **"Seis checagens sem falhas, anos 2013 a 2023 presentes e total de R$ 445,20 bi."** É o mesmo total da prata local |

Se essa linha não aparecer, a tarefa fica vermelha e mostra qual checagem falhou.

## 9. Ver as tabelas no catálogo

No menu lateral, **Catalog** > `workspace` > `ps_impacta`.

![Catálogo workspace.ps_impacta: 50 tabelas e 1 volume, filtro ouro](img/databricks/07-catalogo.png)

| Nº | O que é |
|---|---|
| 1 | O schema **ps_impacta**, onde o job grava tudo |
| 2 | **Filtro**: `ouro` mostra só as tabelas finais (`ouro_*` e `ouro_conciliacao_*`); `bronze` ou `prata` mostram as outras camadas |
| 3 | **Tables 50**: bronze, prata, quarentena, ouro e conciliação |
| 4 | **Volumes 1**: o Volume `insercao`, com os arquivos brutos |

Para consultar, abra **SQL Editor** e rode, por exemplo:

```sql
SELECT * FROM workspace.ps_impacta.ouro_conciliacao_exposicao;
SELECT * FROM workspace.ps_impacta.ouro_recortes;
```

Na captura, os nomes de outros schemas da conta foram trocados por `outro_schema`.

## 10. A rotina das 02h, pausar e quando algo falha

- A rotina já está **ligada**: a execução `By scheduler` da seção 4 foi feita por ela, na nuvem.
- Para pausar: na tela do job, botão **Pause** (nº 5 da seção 4). O mesmo botão religa a rotina.
- Para mudar o horário: no painel **Schedules & Triggers**, clique no gatilho e edite.

| Sintoma | O que fazer |
|---|---|
| `0_validar` vermelho | o lote no Volume está incompleto. Rode o `colab_insercao.ipynb` de novo e depois **Repair run** |
| `2_prata` ou `3_ouro` vermelho com `[FAIL]` | uma checagem barrou os dados. Abra a tarefa e leia a linha `[FAIL]`; as tabelas anteriores continuam válidas |
| `4_conferir` vermelho | o total ou os anos não bateram. Compare com `ouro_conciliacao_ano` antes de usar os números |
| Uma tarefa falhou por instabilidade | **Repair run** roda só ela e as seguintes, sem repetir as que deram certo |
| A cota da Free Edition acabou | espere o dia seguinte ou rode pelo Airflow local ([guia](airflow-guia-visual.md)) |

## Airflow ou Databricks

| | Airflow | Databricks |
|---|---|---|
| Onde roda | Docker no computador | nuvem |
| Duração medida | 1 min 38 s (lote já baixado) | 7 min 0 s |
| Saída | `data/ouro`, lida direto pelo Dash e pelo Power BI | Unity Catalog, precisa baixar |
| Agenda | 02h, com o computador ligado | 02h, na nuvem |

**Recomendação:** Airflow para o case. O Databricks é a alternativa de escala e bateu os mesmos números.

## Origem das capturas

Capturas de tela do workspace real do projeto em 07/12/2026, feitas pelo agente ml engineer no navegador Ego Lite, com as marcações numeradas desenhadas na própria página antes da captura (na imagem da seção 6, depois). Os e-mails da conta foram trocados por `voce@exemplo.com`. As durações e métricas são da execução manual `220712322211972`, conferida também pelo CLI (`databricks jobs list-runs`).
