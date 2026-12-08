"""Ouro: conciliação da ouro com a MDCR (BCB), 9 UFs da Amazônia Legal, 2013-2023.
Entradas: data/prata/mdcr.parquet (MDCR tipada), data/prata/fonte_recurso.parquet e data/ouro/*.parquet.
Saídas: data/ouro/conciliacao/*.csv. Valores nominais em R$.
Uso: python etl/ouro/conciliar.py   (depois de etl/ouro/ouro.py)"""
import os, pathlib, duckdb
os.chdir(pathlib.Path(__file__).resolve().parents[2])  # caminhos relativos à raiz do repositório
S = pathlib.Path("data/ouro/conciliacao"); S.mkdir(parents=True, exist_ok=True)
c = duckdb.connect()
c.sql("""
CREATE TABLE mdcr AS
SELECT sigla_uf, id_municipio, ano, mes, id_fonte_recurso,
       (ano + (mes >= 8)::INT) - 1 AS ano_prodes_ref,
       valor_custeio VlCusteio, valor_investimento VlInvestimento,
       valor_comercializacao VlComercializacao, valor_industrializacao VlIndustrializacao, valor
FROM 'data/prata/mdcr.parquet' WHERE ano BETWEEN 2013 AND 2023;
CREATE TABLE dim AS SELECT * FROM 'data/ouro/dim_municipio.parquet';
CREATE TABLE ouro AS SELECT * FROM 'data/ouro/credito_mun_ano.parquet' WHERE total_finalidades;
CREATE TABLE cob AS SELECT * FROM 'data/ouro/cobertura.parquet';
CREATE MACRO pct(a, b) AS round(100.0 * a / nullif(b, 0), 2);
""")
# 1. UF x ano: MDCR (todos os municipios da UF e so os da Amazonia Legal) contra prata e ouro
c.sql("""
CREATE TABLE uf_ano AS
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
FROM m FULL JOIN o USING (sigla_uf, ano) FULL JOIN p USING (sigla_uf, ano) ORDER BY ano, sigla_uf;
CREATE TABLE ano AS
SELECT ano, sum(mdcr_uf) mdcr_uf, sum(prata_uf) prata_uf, sum(dif_mdcr_prata) dif_mdcr_prata,
       sum(mdcr_amazonia_legal) mdcr_amazonia_legal, sum(ouro) ouro, sum(perda_cobertura) perda_cobertura,
       pct(sum(ouro), sum(mdcr_amazonia_legal)) cobertura_ouro_pct
FROM uf_ano GROUP BY ROLLUP (ano) ORDER BY ano NULLS LAST;
CREATE TABLE uf AS
SELECT sigla_uf, sum(mdcr_uf) mdcr_uf, sum(prata_uf) prata_uf, sum(dif_mdcr_prata) dif_mdcr_prata,
       sum(mdcr_amazonia_legal) mdcr_amazonia_legal, sum(ouro) ouro, sum(perda_cobertura) perda_cobertura,
       pct(sum(ouro), sum(mdcr_amazonia_legal)) cobertura_ouro_pct
FROM uf_ano GROUP BY ROLLUP (sigla_uf) ORDER BY sigla_uf NULLS LAST;
""")
# 2. Municipio x ano nos 773 municipios
c.sql("""
CREATE TABLE mun_ano AS
WITH m AS (SELECT id_municipio, ano, sum(valor) mdcr FROM mdcr GROUP BY ALL)
SELECT o.id_municipio, o.nome_municipio, o.sigla_uf, o.ano, coalesce(m.mdcr, 0) mdcr, o.valor_nominal ouro,
       coalesce(m.mdcr, 0) - o.valor_nominal AS perda_cobertura, pct(o.valor_nominal, m.mdcr) cobertura_pct
FROM ouro o LEFT JOIN m USING (id_municipio, ano) ORDER BY o.sigla_uf, o.id_municipio, o.ano;
CREATE TABLE mun_resumo AS
SELECT count(*) celulas, count(*) FILTER (WHERE mdcr > 0) celulas_com_mdcr,
       count(*) FILTER (WHERE mdcr > 0 AND ouro = 0) celulas_mdcr_sem_ouro,
       count(*) FILTER (WHERE ouro > mdcr + 1) celulas_ouro_acima_mdcr,
       sum(ouro) FILTER (WHERE ouro > mdcr + 1) - sum(mdcr) FILTER (WHERE ouro > mdcr + 1) excesso_ouro,
       quantile_cont(cobertura_pct, [0.1, 0.25, 0.5, 0.75, 0.9]) FILTER (WHERE mdcr > 0) quantis_cobertura_pct
FROM mun_ano;
""")
# 3. Por fonte de recurso: MDCR nos municipios da Amazonia Legal contra a ouro
c.sql("""
CREATE TABLE fonte AS
WITH m AS (SELECT id_fonte_recurso, sum(valor) mdcr_amazonia_legal FROM mdcr JOIN dim USING (id_municipio) GROUP BY 1),
f AS (SELECT id_fonte_recurso, any_value(descricao) descricao FROM 'data/prata/fonte_recurso.parquet' GROUP BY 1),
o AS (SELECT categoria AS descricao, valor_9_ufs prata_9_ufs, valor_no_universo ouro
      FROM cob WHERE dimensao = 'fonte' AND ano IS NULL)
SELECT id_fonte_recurso, descricao, mdcr_amazonia_legal, prata_9_ufs, ouro,
       mdcr_amazonia_legal - coalesce(ouro, 0) perda_cobertura, pct(ouro, mdcr_amazonia_legal) cobertura_ouro_pct
FROM m LEFT JOIN f USING (id_fonte_recurso) LEFT JOIN o USING (descricao) ORDER BY mdcr_amazonia_legal DESC;
""")
# 4. Exposicao pela regra principal (A-area: >= 1 km2 por 1.000 km2 no ultimo ciclo Prodes encerrado),
#    na ouro reconstruida por este script (controle) e no universo completo da MDCR
c.sql("""
CREATE TABLE desm AS SELECT id_municipio, ano_prodes, 1000.0 * incremento_1 / nullif(area_municipio_km2, 0) medida
FROM 'data/ouro/desmatamento_mun_ano.parquet';
CREATE TABLE exposicao AS
WITH mdcr_al AS (SELECT id_municipio, ano, ano_prodes_ref, valor FROM mdcr JOIN dim USING (id_municipio)),
ref AS (SELECT id_municipio, ano, ano_prodes_ref, valor_nominal valor FROM 'data/ouro/credito_ref.parquet'),
u AS (SELECT 'ouro' base, * FROM ref UNION ALL SELECT 'mdcr_amazonia_legal', * FROM mdcr_al)
SELECT base, ano, sum(valor) valor, sum(valor) FILTER (WHERE d.medida >= 1) valor_exposto,
       pct(sum(valor) FILTER (WHERE d.medida >= 1), sum(valor)) exposto_pct
FROM u LEFT JOIN desm d ON d.id_municipio = u.id_municipio AND d.ano_prodes = u.ano_prodes_ref
GROUP BY base, ROLLUP (ano) ORDER BY base, ano NULLS LAST;
""")
for t in ["uf_ano", "ano", "uf", "mun_ano", "mun_resumo", "fonte", "exposicao"]:
    c.sql(f"COPY {t} TO '{S}/{t}.csv' (HEADER)")
print(c.sql("SELECT * FROM ano").show(max_width=400, max_rows=40))
print(c.sql("SELECT * FROM uf").show(max_width=400, max_rows=40))
print(c.sql("SELECT * FROM mun_resumo").show(max_width=400, max_rows=40))
print(c.sql("SELECT * FROM fonte LIMIT 15").show(max_width=400, max_rows=40))
print(c.sql("SELECT * FROM exposicao WHERE ano IS NULL OR ano IN (2013, 2023)").show(max_width=400, max_rows=40))
print(c.sql("SELECT max(abs(dif_mdcr_prata)) max_dif_uf_ano FROM uf_ano").fetchall())
