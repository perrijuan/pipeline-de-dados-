"""Exemplos do guia de engenharia de dados — PS Impacta.

Rode no Fedora:
  ~/Desktop/datalake/notebooks-analise/.venv/bin/python3 exemplos.py [ANO] [LIMIAR_KM2]
Lê só a camada bronze (Parquet da Base dos Dados) e não grava nada.
"""
import sys
import duckdb

BQ = "/home/luar/Desktop/datalake/Coleta bronze/datalake/bronze/bigquery"
ANO = int(sys.argv[1]) if len(sys.argv) > 1 else 2023
LIMIAR = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0

con = duckdb.connect()

# Visões: nada é copiado, o DuckDB lê os Parquet sob demanda.
con.sql(f"""
CREATE VIEW op AS SELECT * FROM read_parquet('{BQ}/sicor/operacao/*.parquet', union_by_name=true);
CREATE VIEW comp AS SELECT * FROM read_parquet('{BQ}/sicor/recurso_publico_complemento_operacao/*.parquet', union_by_name=true);
CREATE VIEW mun AS SELECT * FROM read_parquet('{BQ}/ibge/municipio.parquet');
CREATE VIEW prodes AS SELECT * FROM read_parquet('{BQ}/prodes/municipio_bioma.parquet');
""")

print(f"== 1. Chave: id_referencia_bacen sozinho NÃO é único ({ANO})")
print(con.sql(f"""
SELECT count(*) AS linhas,
       count(DISTINCT id_referencia_bacen) AS refs,
       count(DISTINCT (id_referencia_bacen, numero_ordem)) AS ref_ordem
FROM op WHERE ano_emissao = {ANO}
"""))

print("== 2. Duplicidade no complemento (risco de multiplicar valor no JOIN)")
print(con.sql(f"""
SELECT count(*) AS linhas, count(DISTINCT (id_referencia_bacen, numero_ordem)) AS chaves
FROM comp WHERE ano_emissao = {ANO}
"""))

print("== 3. Cobertura de município: quanto do valor ganha id_municipio")
con.sql(f"""
CREATE TEMP TABLE credito AS
WITH c AS (  -- deduplica antes do join
  SELECT id_referencia_bacen, numero_ordem, any_value(id_municipio) AS id_municipio
  FROM comp WHERE ano_emissao = {ANO}
  GROUP BY ALL
)
SELECT o.ano_emissao AS ano, o.sigla_uf, o.valor_parcela_credito AS valor, c.id_municipio
FROM op o LEFT JOIN c USING (id_referencia_bacen, numero_ordem)
WHERE o.ano_emissao = {ANO}
""")
print(con.sql("""
SELECT round(sum(valor)/1e9, 2) AS valor_bi,
       round(100 * sum(valor) FILTER (WHERE id_municipio IS NOT NULL) / sum(valor), 2) AS pct_com_municipio
FROM credito
"""))

print("== 4. Prodes: 'desmatado' é ACUMULADO; incremento = diferença anual por município")
con.sql("""
CREATE TEMP TABLE desm AS
WITH m AS (  -- soma os biomas do município ANTES do LAG
  SELECT id_municipio, ano, sum(desmatado) AS acum FROM prodes GROUP BY ALL
)
SELECT id_municipio, ano, acum,
       acum - lag(acum) OVER (PARTITION BY id_municipio ORDER BY ano) AS incremento
FROM m
""")
print(con.sql("""
SELECT count(*) FILTER (WHERE incremento < 0) AS incrementos_negativos,
       count(*) FILTER (WHERE incremento IS NULL) AS sem_ano_anterior
FROM desm
"""))

print(f"== 5. Exposição (janela 1 ano, limiar {LIMIAR} km²) na Amazônia Legal")
print(con.sql(f"""
SELECT
  round(sum(c.valor)/1e9, 2) AS valor_al_bi,
  round(100 * sum(c.valor) FILTER (WHERE d.incremento >= {LIMIAR}) /
        sum(c.valor) FILTER (WHERE d.incremento IS NOT NULL), 2) AS pct_exposto,
  round(sum(c.valor) FILTER (WHERE d.incremento IS NULL)/1e9, 2) AS valor_sem_prodes_bi
FROM credito c
JOIN mun m ON m.id_municipio = c.id_municipio AND m.amazonia_legal = 1
LEFT JOIN desm d ON d.id_municipio = c.id_municipio AND d.ano = c.ano - 1
"""))
