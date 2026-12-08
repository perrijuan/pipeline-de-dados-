# Databricks notebook source
# MAGIC %md
# MAGIC # Conciliar com a MDCR
# MAGIC Mesmo `etl/ouro/conciliar.py`: compara a MDCR (BCB) com a prata e a ouro, 9 UFs da Amazônia Legal, 2013-2023.
# MAGIC Lê `prata_mdcr`, `prata_fonte_recurso` e as tabelas `ouro_*`; grava cada resultado como tabela Delta `ouro_conciliacao_<nome>`.
# MAGIC Valores nominais em R$. Única diferença do DuckDB: `quantile_cont` vira `percentile`.

# COMMAND ----------

from config import preparar, rodar_sql

preparar(spark)

rodar_sql(spark, """
CREATE OR REPLACE TEMPORARY FUNCTION pct(a DOUBLE, b DOUBLE) RETURNS DOUBLE RETURN round(100.0 * a / nullif(b, 0), 2);

CREATE OR REPLACE TEMP VIEW mdcr AS
SELECT sigla_uf, id_municipio, ano, mes, id_fonte_recurso,
       (ano + (mes >= 8)::INT) - 1 AS ano_prodes_ref,
       valor_custeio VlCusteio, valor_investimento VlInvestimento,
       valor_comercializacao VlComercializacao, valor_industrializacao VlIndustrializacao, valor
FROM prata_mdcr WHERE ano BETWEEN 2013 AND 2023;
CREATE OR REPLACE TEMP VIEW dim AS SELECT * FROM ouro_dim_municipio;
CREATE OR REPLACE TEMP VIEW ouro AS SELECT * FROM ouro_credito_mun_ano WHERE total_finalidades;
CREATE OR REPLACE TEMP VIEW cob AS SELECT * FROM ouro_cobertura;
""")

# COMMAND ----------

# 1. UF x ano: MDCR (todos os municípios da UF e só os da Amazônia Legal) contra prata e ouro
rodar_sql(spark, """
CREATE OR REPLACE TEMP VIEW uf_ano AS
WITH m AS (
  SELECT m.sigla_uf, m.ano, sum(valor) AS mdcr_uf,
         coalesce(sum(valor) FILTER (WHERE d.id_municipio IS NOT NULL), 0) AS mdcr_amazonia_legal
  FROM mdcr m LEFT JOIN dim d USING (id_municipio) GROUP BY ALL
), o AS (SELECT sigla_uf, ano, sum(valor_nominal) AS ouro FROM ouro GROUP BY ALL),
p AS (SELECT categoria AS sigla_uf, ano, valor_9_ufs AS prata_uf, valor_no_universo, valor_sem_municipio
      FROM cob WHERE dimensao = 'UF' AND ano IS NOT NULL)
SELECT ano, sigla_uf, mdcr_uf, prata_uf, mdcr_uf - prata_uf AS dif_mdcr_prata,
       mdcr_amazonia_legal, ouro, mdcr_amazonia_legal - ouro AS perda_cobertura,
       pct(ouro, mdcr_amazonia_legal) AS cobertura_ouro_pct,
       valor_sem_municipio AS prata_sem_municipio,
       prata_uf - valor_sem_municipio - ouro AS prata_fora_amazonia_legal,
       mdcr_uf - mdcr_amazonia_legal AS mdcr_fora_amazonia_legal
FROM m FULL JOIN o USING (sigla_uf, ano) FULL JOIN p USING (sigla_uf, ano);
CREATE OR REPLACE TEMP VIEW ano AS
SELECT ano, sum(mdcr_uf) mdcr_uf, sum(prata_uf) prata_uf, sum(dif_mdcr_prata) dif_mdcr_prata,
       sum(mdcr_amazonia_legal) mdcr_amazonia_legal, sum(ouro) ouro, sum(perda_cobertura) perda_cobertura,
       pct(sum(ouro), sum(mdcr_amazonia_legal)) cobertura_ouro_pct
FROM uf_ano GROUP BY ROLLUP (ano);
CREATE OR REPLACE TEMP VIEW uf AS
SELECT sigla_uf, sum(mdcr_uf) mdcr_uf, sum(prata_uf) prata_uf, sum(dif_mdcr_prata) dif_mdcr_prata,
       sum(mdcr_amazonia_legal) mdcr_amazonia_legal, sum(ouro) ouro, sum(perda_cobertura) perda_cobertura,
       pct(sum(ouro), sum(mdcr_amazonia_legal)) cobertura_ouro_pct
FROM uf_ano GROUP BY ROLLUP (sigla_uf);
""")

# COMMAND ----------

# 2. Município x ano nos 773 municípios
rodar_sql(spark, """
CREATE OR REPLACE TEMP VIEW mun_ano AS
WITH m AS (SELECT id_municipio, ano, sum(valor) mdcr FROM mdcr GROUP BY ALL)
SELECT o.id_municipio, o.nome_municipio, o.sigla_uf, o.ano, coalesce(m.mdcr, 0) mdcr, o.valor_nominal ouro,
       coalesce(m.mdcr, 0) - o.valor_nominal AS perda_cobertura, pct(o.valor_nominal, m.mdcr) cobertura_pct
FROM ouro o LEFT JOIN m USING (id_municipio, ano);
CREATE OR REPLACE TEMP VIEW mun_resumo AS
SELECT count(*) celulas, count(*) FILTER (WHERE mdcr > 0) celulas_com_mdcr,
       count(*) FILTER (WHERE mdcr > 0 AND ouro = 0) celulas_mdcr_sem_ouro,
       count(*) FILTER (WHERE ouro > mdcr + 1) celulas_ouro_acima_mdcr,
       sum(ouro) FILTER (WHERE ouro > mdcr + 1) - sum(mdcr) FILTER (WHERE ouro > mdcr + 1) excesso_ouro,
       percentile(cobertura_pct, array(0.1, 0.25, 0.5, 0.75, 0.9)) FILTER (WHERE mdcr > 0) quantis_cobertura_pct
FROM mun_ano;
""")

# COMMAND ----------

# 3. Por fonte de recurso: MDCR nos municípios da Amazônia Legal contra a ouro
rodar_sql(spark, """
CREATE OR REPLACE TEMP VIEW fonte AS
WITH m AS (SELECT id_fonte_recurso, sum(valor) mdcr_amazonia_legal FROM mdcr JOIN dim USING (id_municipio) GROUP BY 1),
f AS (SELECT id_fonte_recurso, any_value(descricao) descricao FROM prata_fonte_recurso GROUP BY 1),
o AS (SELECT categoria AS descricao, valor_9_ufs prata_9_ufs, valor_no_universo ouro
      FROM cob WHERE dimensao = 'fonte' AND ano IS NULL)
SELECT id_fonte_recurso, descricao, mdcr_amazonia_legal, prata_9_ufs, ouro,
       mdcr_amazonia_legal - coalesce(ouro, 0) perda_cobertura, pct(ouro, mdcr_amazonia_legal) cobertura_ouro_pct
FROM m LEFT JOIN f USING (id_fonte_recurso) LEFT JOIN o USING (descricao);
""")

# COMMAND ----------

# 4. Exposição pela regra principal (A-área: >= 1 km2 por 1.000 km2 no último ciclo Prodes encerrado),
#    na ouro e no universo completo da MDCR
rodar_sql(spark, """
CREATE OR REPLACE TEMP VIEW desm AS SELECT id_municipio, ano_prodes, 1000.0 * incremento_1 / nullif(area_municipio_km2, 0) medida
FROM ouro_desmatamento_mun_ano;
CREATE OR REPLACE TEMP VIEW exposicao AS
WITH mdcr_al AS (SELECT id_municipio, ano, ano_prodes_ref, valor FROM mdcr JOIN dim USING (id_municipio)),
ref AS (SELECT id_municipio, ano, ano_prodes_ref, valor_nominal valor FROM ouro_credito_ref),
u AS (SELECT 'ouro' base, * FROM ref UNION ALL SELECT 'mdcr_amazonia_legal', * FROM mdcr_al)
SELECT base, ano, sum(valor) valor, sum(valor) FILTER (WHERE d.medida >= 1) valor_exposto,
       pct(sum(valor) FILTER (WHERE d.medida >= 1), sum(valor)) exposto_pct
FROM u LEFT JOIN desm d ON d.id_municipio = u.id_municipio AND d.ano_prodes = u.ano_prodes_ref
GROUP BY base, ROLLUP (ano);
""")

# COMMAND ----------

for nome in ["uf_ano", "ano", "uf", "mun_ano", "mun_resumo", "fonte", "exposicao"]:
    spark.sql(f"CREATE OR REPLACE TABLE ouro_conciliacao_{nome} AS SELECT * FROM {nome}")
    print(f"ouro_conciliacao_{nome}: {spark.table(f'ouro_conciliacao_{nome}').count()} linhas")
display(spark.sql("SELECT * FROM ouro_conciliacao_ano ORDER BY ano NULLS LAST"))
