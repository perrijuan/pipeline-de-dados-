# Databricks notebook source
# MAGIC %md
# MAGIC # Exportar para o painel
# MAGIC Última tarefa do job: grava as tabelas `ouro_*` que o painel lê como Parquet (um arquivo por tabela)
# MAGIC no volume `painel`. Depois `python -m automacao.painel_databricks` baixa a pasta, monta `dados/` e confere.
# MAGIC Nomes sem o prefixo `ouro_`, iguais aos de `app/dados`. A conciliação vai como `conciliacao_<nome>.parquet`
# MAGIC (o CSV é feito fora, com DuckDB, no mesmo formato da rota local).

# COMMAND ----------

import os
import shutil

from config import CATALOGO, SCHEMA, preparar

preparar(spark)
spark.sql(f"CREATE VOLUME IF NOT EXISTS {CATALOGO}.{SCHEMA}.painel")
PAINEL = f"/Volumes/{CATALOGO}/{SCHEMA}/painel"
TEMP = f"{PAINEL}/_spark"  # o Spark grava pasta com part-*.parquet; daqui sai um arquivo só

TABELAS = ["cobertura", "recortes", "sensibilidade", "comparacao_cpi", "definicao", "mapa_municipio", "concentracao"]
CONCILIACAO = ["ano", "exposicao", "fonte", "uf_ano"]

# COMMAND ----------

def exportar(tabela, nome):
    pasta = f"{TEMP}/{nome}"
    spark.table(tabela).coalesce(1).write.mode("overwrite").option("compression", "zstd").parquet(pasta)
    parte = next(f for f in sorted(os.listdir(pasta)) if f.startswith("part-") and f.endswith(".parquet"))
    shutil.copyfile(f"{pasta}/{parte}", f"{PAINEL}/{nome}.parquet")
    linhas = spark.read.parquet(f"{PAINEL}/{nome}.parquet").count()
    print(f"{nome}.parquet: {linhas} linhas")
    return linhas


tarefas = [(f"ouro_{t}", t) for t in TABELAS] + [(f"ouro_conciliacao_{t}", f"conciliacao_{t}") for t in CONCILIACAO]
vazias = [nome for tabela, nome in tarefas if exportar(tabela, nome) == 0]
if vazias:
    raise RuntimeError(f"tabelas vazias no painel: {vazias}")
print(f"{len(tarefas)} arquivos em {PAINEL}")
