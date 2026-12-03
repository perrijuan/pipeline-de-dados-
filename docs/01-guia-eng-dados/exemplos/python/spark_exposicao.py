"""Parte VI.7 do guia: a mesma exposição de 2023 em PySpark (para comparar com o DuckDB).
Rode: PS_IMPACTA_BRONZE=... python spark_exposicao.py"""
import os
from pyspark.sql import SparkSession, Window, functions as F

BRONZE = os.environ.get("PS_IMPACTA_BRONZE", "/home/luar/Desktop/datalake/Coleta bronze/datalake/bronze")
BQ = f"{BRONZE}/bigquery"
spark = (SparkSession.builder.master("local[*]").appName("ps-impacta")
         .config("spark.sql.session.timeZone", "UTC").getOrCreate())
spark.sparkContext.setLogLevel("ERROR")

# 1) leitura: o glob vira uma lista de arquivos; mergeSchema faz o papel do union_by_name
op = spark.read.option("mergeSchema", "true").parquet(f"{BQ}/sicor/operacao/*.parquet")
comp = spark.read.option("mergeSchema", "true").parquet(f"{BQ}/sicor/recurso_publico_complemento_operacao/*.parquet")
mun = spark.read.parquet(f"{BQ}/ibge/municipio.parquet")
prodes = spark.read.parquet(f"{BQ}/prodes/municipio_bioma.parquet")

# 2) API DataFrame: dedup do complemento, LAG do Prodes, junção t-1
comp_u = comp.groupBy("id_referencia_bacen", "numero_ordem").agg(F.first("id_municipio").alias("id_municipio"))
w = Window.partitionBy("id_municipio").orderBy("ano")
desm = (prodes.groupBy("id_municipio", "ano").agg(F.sum("desmatado").alias("acum"))
        .withColumn("incremento", F.col("acum") - F.lag("acum").over(w)))
cred = (op.filter(F.col("ano_emissao") == 2023)
          .join(comp_u, ["id_referencia_bacen", "numero_ordem"], "left")
          .join(mun.filter("amazonia_legal = 1").select("id_municipio"), "id_municipio")
          .withColumn("ano_prodes", F.col("ano_emissao") - 1))
base = cred.join(desm.withColumnRenamed("ano", "ano_prodes"), ["id_municipio", "ano_prodes"], "left")
r = base.agg((100 * F.sum(F.when(F.col("incremento") >= 1, F.col("valor_parcela_credito")))
              / F.sum(F.when(F.col("incremento").isNotNull(), F.col("valor_parcela_credito")))).alias("pct")).first()
print(f"API DataFrame -> exposição 2023: {r.pct:.2f}%")

# 3) o mesmo em Spark SQL: o SQL do DuckDB roda quase igual
for nome, df in [("op", op), ("comp", comp), ("mun", mun), ("prodes", prodes)]:
    df.createOrReplaceTempView(nome)
print(spark.sql("""
WITH c AS (SELECT id_referencia_bacen, numero_ordem, first(id_municipio) id_municipio
           FROM comp GROUP BY id_referencia_bacen, numero_ordem),
m AS (SELECT id_municipio, ano, sum(desmatado) acum FROM prodes GROUP BY id_municipio, ano),
d AS (SELECT *, acum - lag(acum) OVER (PARTITION BY id_municipio ORDER BY ano) incremento FROM m)
SELECT round(100 * sum(CASE WHEN d.incremento >= 1 THEN o.valor_parcela_credito END)
           / sum(CASE WHEN d.incremento IS NOT NULL THEN o.valor_parcela_credito END), 2) pct_exposto
FROM op o JOIN c USING (id_referencia_bacen, numero_ordem)
JOIN mun mu ON mu.id_municipio = c.id_municipio AND mu.amazonia_legal = 1
LEFT JOIN d ON d.id_municipio = c.id_municipio AND d.ano = o.ano_emissao - 1
WHERE o.ano_emissao = 2023""").first())
spark.stop()
