# Databricks: rota alternativa do ETL

Esta pasta é uma **forma alternativa** de rodar o ETL do PS Impacta. A rota principal continua sendo o pipeline local (bronze, prata e ouro com DuckDB, orquestrado pelo Airflow). Aqui a mesma lógica roda em PySpark e Spark SQL no Databricks, com os dados enviados pelo Google Colab.

Os analistas podem alterar e usar estes notebooks à vontade. A única regra é manter `validar_insercao.py` igual a `automacao/validar_insercao.py`.

## O que tem aqui

| Arquivo | O que faz |
|---|---|
| `colab_insercao.ipynb` | Notebook do Google Colab: baixa o lote (Sicor, Prodes, IBGE e MDCR) com o código da inserção, valida, envia ao Volume e dispara o job. |
| `0_validar.py` | Roda `validar_insercao.py` (cópia sem alteração da validação original) sobre os arquivos do Volume. |
| `1_bronze.py` | Lê Parquet, CSV e JSON e grava 10 tabelas `bronze_*` (incluindo `bronze_bcb_mdcr`) com o arquivo de origem e o lote. |
| `2_prata.py` | Limpa e tipa pelo contrato, separa `quarentena_*` e reconcilia linhas e valores. Inclui `prata_mdcr`, uma linha por chave, com reconciliação do valor. |
| `3_ouro.py` | Grava as 13 tabelas `ouro_*` a partir de `ouro.sql` e `ouro_base.py`. |
| `3b_conciliar.py` | Mesmo `etl/ouro/conciliar.py`: compara MDCR, prata e ouro e grava 7 tabelas `ouro_conciliacao_*` (ano, uf, uf_ano, mun_ano, mun_resumo, fonte, exposicao). |
| `4_conferir.py` | Roda as seis checagens de `checagens.sql`, confere os anos de 2013 a 2023 e o total de R$ 445,20 bi. |
| `check.py` | Checks de unicidade, nulos, tipos, grão e reconciliação. Um `[FAIL]` para a etapa. |
| `config.py` | Catálogo, schema e Volume. Para usar outro catálogo, troque só aqui. |

Tudo fica salvo em Delta no Unity Catalog, no schema `workspace.ps_impacta`. Os arquivos brutos ficam no Volume `/Volumes/workspace/ps_impacta/insercao`.

## Guia visual (sem terminal)

Prefere o navegador ao CLI? O [guia visual do Databricks](../wiki-conhecimento/docs/etl/pipeline/databricks-guia-visual.md) mostra, tela por tela e com marcações numeradas, como achar o job, clicar em Run now, acompanhar as seis tarefas, ler a conferência e ver as tabelas no catálogo (execução real de 07/12/2026, 7 min, todas `Succeeded`).

## Guia rápido para analistas (CLI)

> **Credenciais**: cada analista usa as próprias. Nenhuma credencial vem no repositório nem é compartilhada. No Colab, o login do Google é o da sua conta (o notebook pede ao rodar), e você cadastra em Secrets (ícone de chave) o `GOOGLE_CLOUD_PROJECT`, com o seu projeto do Google Cloud, e o `DATABRICKS_TOKEN`, um token pessoal gerado em Settings, Developer, Access tokens no seu workspace. Sem elas, o notebook não baixa nem envia os dados.

1. **Login pelo CLI**: `databricks auth login --host https://<seu-workspace>.cloud.databricks.com` e use o perfil `impacta`.
2. **Código no workspace**: `databricks workspace import-dir databricks "/Users/<seu-email>/ps impacta/databricks" -p impacta`, e o mesmo para `insercao`, que a validação importa.
3. **Dados**: abra `colab_insercao.ipynb` no Colab (File, Open notebook, GitHub), cadastre os segredos `GOOGLE_CLOUD_PROJECT` e `DATABRICKS_TOKEN` e rode tudo. Ele baixa, valida, envia ao Volume e dispara o job. Do terminal, o equivalente é `databricks fs cp -r data/insercao dbfs:/Volumes/workspace/ps_impacta/insercao -p impacta`.
4. **Rodar**: abra o job `ps impacta - etl diario` (todo dia às 02h, horário de São Paulo) e clique em Run now. As tarefas rodam em ordem: `0_validar > 1_bronze > 2_prata > 3_ouro > 3b_conciliar > 4_conferir`.
5. **Ver o resultado**: em Catalog, `workspace`, `ps_impacta`, ou com SQL, por exemplo `SELECT * FROM workspace.ps_impacta.ouro_recortes` ou `ouro_conciliacao_ano`.

## Execução de referência (pelo CLI)

O teste usou o mesmo lote da execução local, e a ouro bateu com ela: 773 municípios, R$ 192,6 bi no universo, R$ 445,20 bi na prata e A-área com 76,19% exposto.

![Login](imagens/01_login.png)
![Pasta no workspace](imagens/02_workspace.png)
![Execução](imagens/03_execucao.png)
![Job diário](imagens/04_job.png)
![Resultados](imagens/05_resultados.png)
