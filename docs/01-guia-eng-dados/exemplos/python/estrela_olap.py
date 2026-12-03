# Esquema estrela e consultas OLAP do guia (Parte V). Rode: ~/Desktop/datalake/notebooks-analise/.venv/bin/python3 estrela_olap.py
import duckdb, time, os, glob
BQ="/home/luar/Desktop/datalake/Coleta bronze/datalake/bronze/bigquery"
tam=sum(os.path.getsize(f) for f in glob.glob(BQ+"/**/*.parquet", recursive=True))
print("bronze parquet MB:", round(tam/1e6,1))
c=duckdb.connect(); t=time.time()
c.sql(f"""
CREATE TABLE dim_municipio AS SELECT id_municipio, nome, sigla_uf, amazonia_legal FROM read_parquet('{BQ}/ibge/municipio.parquet');
CREATE TABLE fato_credito AS
WITH comp AS (SELECT id_referencia_bacen, numero_ordem, any_value(id_municipio) id_municipio
              FROM read_parquet('{BQ}/sicor/recurso_publico_complemento_operacao/*.parquet', union_by_name=true) GROUP BY ALL)
SELECT o.id_referencia_bacen, o.numero_ordem, o.ano_emissao ano, o.data_emissao, o.sigla_uf,
       c.id_municipio, o.id_empreendimento, o.id_fonte_recurso, o.id_programa, o.cnpj_basico_instituicao_financeira,
       o.valor_parcela_credito valor, o.area_financiada
FROM read_parquet('{BQ}/sicor/operacao/*.parquet', union_by_name=true) o LEFT JOIN comp c USING (id_referencia_bacen, numero_ordem);
CREATE TABLE fato_desmatamento AS
WITH m AS (SELECT id_municipio, ano, sum(desmatado) acum FROM read_parquet('{BQ}/prodes/municipio_bioma.parquet') GROUP BY ALL)
SELECT *, acum - lag(acum) OVER (PARTITION BY id_municipio ORDER BY ano) incremento FROM m;
""")
print("build s:", round(time.time()-t,1))
for tb in ["fato_credito","fato_desmatamento","dim_municipio"]:
    print(tb, c.execute(f"select count(*) from {tb}").fetchone()[0])
t=time.time()
print(c.execute("""
SELECT f.ano, m.sigla_uf, round(sum(f.valor)/1e9,2) valor_bi, grouping(f.ano, m.sigla_uf) nivel
FROM fato_credito f JOIN dim_municipio m USING (id_municipio)
WHERE m.amazonia_legal = 1 AND f.ano IN (2013, 2023)
GROUP BY ROLLUP (f.ano, m.sigla_uf) ORDER BY nivel, f.ano, m.sigla_uf
""").fetchall()[:6], "...")
print("rollup s:", round(time.time()-t,2))
c.execute("""
CREATE TABLE dim_tempo AS
SELECT d::DATE AS data, year(d) ano, month(d) mes,
       year(d) + CASE WHEN month(d) >= 8 THEN 1 ELSE 0 END AS ano_prodes
FROM generate_series(DATE '2013-01-01', DATE '2023-12-31', INTERVAL 1 DAY) t(d);
CREATE TABLE fato_exposicao AS
WITH cm AS (SELECT f.id_municipio, f.ano, sum(f.valor) credito
            FROM fato_credito f JOIN dim_municipio m USING (id_municipio)
            WHERE m.amazonia_legal = 1 GROUP BY ALL),
d AS (SELECT *, sum(incremento) OVER (PARTITION BY id_municipio ORDER BY ano
                 ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) inc_3a FROM fato_desmatamento)
SELECT cm.*, d.incremento inc_1a, d.inc_3a
FROM cm LEFT JOIN d ON d.id_municipio = cm.id_municipio AND d.ano = cm.ano - 1;
""")
Q = {
"cube": """SELECT m.sigla_uf, f.id_fonte_recurso, sum(f.valor)/1e9 valor_bi
FROM fato_credito f JOIN dim_municipio m USING (id_municipio)
WHERE f.ano = 2023 GROUP BY CUBE (m.sigla_uf, f.id_fonte_recurso)""",
"grouping_sets": """SELECT ano, sigla_uf, id_empreendimento, sum(valor) valor
FROM fato_credito GROUP BY GROUPING SETS ((ano), (ano, sigla_uf), (ano, id_empreendimento))""",
"pareto": """SELECT id_municipio, credito,
       sum(credito) OVER (ORDER BY credito DESC) / sum(credito) OVER () AS pct_acumulado
FROM fato_exposicao WHERE ano = 2023 QUALIFY pct_acumulado <= 0.5""",
"top_uf": """SELECT m.sigla_uf, e.id_municipio, e.credito,
       rank() OVER (PARTITION BY m.sigla_uf ORDER BY e.credito DESC) pos
FROM fato_exposicao e JOIN dim_municipio m USING (id_municipio)
WHERE e.ano = 2023 QUALIFY pos <= 3""",
"pivot": """PIVOT (SELECT ano, sigla_uf, valor FROM fato_credito WHERE ano IN (2013, 2023))
ON ano USING sum(valor) GROUP BY sigla_uf""",
"sensibilidade": """SELECT l.limiar,
       100 * sum(credito) FILTER (WHERE inc_1a >= l.limiar) / sum(credito) FILTER (WHERE inc_1a IS NOT NULL) pct
FROM fato_exposicao, (VALUES (0.1), (1), (5), (50)) l(limiar)
WHERE ano = 2023 GROUP BY l.limiar ORDER BY l.limiar""",
"ano_prodes": """SELECT t.ano_prodes, sum(f.valor)/1e9 valor_bi
FROM fato_credito f JOIN dim_tempo t ON t.data = f.data_emissao GROUP BY ALL ORDER BY 1""",
}
for k, q in Q.items():
    t = time.time(); r = c.execute(q).fetchall()
    print(k, len(r), "linhas", round(time.time()-t, 3), "s", r[:2] if k == "sensibilidade" else "")
print(c.execute("SELECT * FROM (" + Q["sensibilidade"] + ")").fetchall())
print("fato_exposicao", c.execute("select count(*) from fato_exposicao").fetchone()[0])
print("soma ano civil x ano prodes", c.execute("select (select sum(valor) from fato_credito), (select sum(f.valor) from fato_credito f join dim_tempo t on t.data=f.data_emissao)").fetchall())
