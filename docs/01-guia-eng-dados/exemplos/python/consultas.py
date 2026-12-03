"""Exemplos de consultas DuckDB para o case (Sicor x Prodes x IBGE).

Uso (na pasta do guia):
    python exemplos/python/consultas.py            # roda todos os exemplos
    python exemplos/python/consultas.py 3 7        # roda só o 3 e o 7
    python exemplos/python/consultas.py --lista    # mostra os títulos

Defina PS_IMPACTA_BRONZE se a camada bronze não estiver em ../Coleta bronze/datalake/bronze
(relativo à pasta pai do guia). Cada exemplo tem: PERGUNTA, SQL e CUIDADO.
"""
import os
import sys
from pathlib import Path

import duckdb

AQUI = Path(__file__).resolve()
BRONZE = Path(os.environ.get(
    "PS_IMPACTA_BRONZE",
    AQUI.parents[3] / "Coleta bronze/datalake/bronze",
)).expanduser()
BQ = BRONZE / "bigquery"
ORIG = BRONZE / "original"
if not BQ.exists():
    sys.exit(f"Camada bronze não encontrada em {BQ}. Defina PS_IMPACTA_BRONZE.")

con = duckdb.connect()  # em memória


def sql(q, **kw):
    return con.sql(q.format(BQ=BQ, ORIG=ORIG, **kw)).df()


def mostrar(df):
    import pandas as pd
    with pd.option_context("display.width", 200, "display.max_columns", 30,
                           "display.float_format", "{:,.2f}".format):
        print(df.to_string(index=False))


# Views base (leitura direta de Parquet; nada é copiado)
sql("""CREATE OR REPLACE VIEW operacao AS
       SELECT * FROM read_parquet('{BQ}/sicor/operacao/*.parquet', union_by_name=true)
       WHERE ano_emissao BETWEEN 2013 AND 2023""")
sql("""CREATE OR REPLACE VIEW complemento AS
       SELECT * FROM read_parquet('{BQ}/sicor/recurso_publico_complemento_operacao/*.parquet', union_by_name=true)""")
sql("""CREATE OR REPLACE VIEW ibge AS
       SELECT id_municipio, nome, sigla_uf, amazonia_legal FROM read_parquet('{BQ}/ibge/municipio.parquet')""")
sql("""CREATE OR REPLACE VIEW prodes AS SELECT * FROM read_parquet('{BQ}/prodes/municipio_bioma.parquet')""")
sql("""CREATE OR REPLACE VIEW credito AS
       SELECT o.ano_emissao AS ano, o.sigla_uf, o.valor_parcela_credito AS valor,
              o.id_instrumento_credito, c.id_municipio, i.amazonia_legal
       FROM operacao o
       LEFT JOIN complemento c USING (id_referencia_bacen, numero_ordem, ano_emissao)
       LEFT JOIN ibge i ON i.id_municipio = c.id_municipio
       WHERE try_cast(o.id_instrumento_credito AS INTEGER) IS DISTINCT FROM 99""")


def ex1():
    """Esquema e volume. PERGUNTA: o que há em cada arquivo? CUIDADO: tipos (códigos são texto!)."""
    mostrar(sql("DESCRIBE SELECT * FROM '{BQ}/sicor/recurso_publico_complemento_operacao/2023.parquet'")[["column_name", "column_type"]])
    mostrar(sql("SELECT ano_emissao AS ano, count(*) AS linhas, round(sum(valor_parcela_credito)/1e9,2) AS bi FROM operacao GROUP BY 1 ORDER BY 1"))


def ex2():
    """Unicidade da chave. PERGUNTA: (ano, ref_bacen, ordem) é única no complemento?
    CUIDADO: se não for, o JOIN multiplica o valor (fan-out)."""
    mostrar(sql("""SELECT count(*) AS linhas,
                          count(DISTINCT (ano_emissao, id_referencia_bacen, numero_ordem)) AS chaves
                   FROM complemento"""))
    mostrar(sql("""SELECT count(*) AS linhas_operacao,
                          count(DISTINCT (ano_emissao, id_referencia_bacen, numero_ordem)) AS chaves_operacao
                   FROM operacao"""))
    print("Nota: a mesma ref_bacen pode ter várias parcelas (numero_ordem) — por isso a chave é composta.")


def ex3():
    """Fan-out. PERGUNTA: o valor total muda depois do JOIN? CUIDADO: deve ser IGUAL."""
    mostrar(sql("""
        SELECT (SELECT sum(valor_parcela_credito) FROM operacao WHERE try_cast(id_instrumento_credito AS INTEGER) IS DISTINCT FROM 99) AS antes,
               (SELECT sum(valor) FROM credito) AS depois"""))


def ex4():
    """Cobertura de município. PERGUNTA: que fatia do valor tem município na Amazônia Legal?
    CUIDADO: o município só existe para recursos públicos; reporte a perda ao lado do resultado."""
    mostrar(sql("""SELECT ano, round(sum(valor)/1e9,2) AS total_bi,
                          round(100*sum(valor) FILTER (WHERE amazonia_legal=1)/sum(valor),1) AS pct_localizado
                   FROM credito GROUP BY 1 ORDER BY 1"""))


def ex5():
    """Prodes acumulado -> incremento. PERGUNTA: quanto desmatou em Alta Floresta D'Oeste por ano?
    CUIDADO: 'desmatado' na Base dos Dados é ACUMULADO; o INPE original traz 'incrementoAAAA'. Confira os dois."""
    bd = sql("""SELECT ano, round(desmatado - lag(desmatado) OVER (PARTITION BY id_municipio, bioma ORDER BY ano), 1) AS inc_bd
                FROM prodes WHERE id_municipio='1100015' ORDER BY ano""")
    inpe = con.sql(f"""SELECT * FROM read_csv('{ORIG}/prodes/prodes_municipal.txt', header=true, all_varchar=true)
                       WHERE CodIbge='1100015'""").df()
    inpe = inpe.melt(id_vars=[], value_vars=[c for c in inpe.columns if c.startswith("incremento")],
                     var_name="col", value_name="inc_inpe")
    inpe["ano"] = inpe["col"].str[-4:].astype(int)
    inpe["inc_inpe"] = inpe["inc_inpe"].astype(float)
    mostrar(bd.merge(inpe[["ano", "inc_inpe"]], on="ano", how="left").dropna())


def ex6():
    """Exposição (janela de 1 ano). PERGUNTA: % do valor em município com >= LIMIAR km² no ano anterior?
    CUIDADO: ausência de dado Prodes != zero; avalie só o 'classificável'."""
    limiar = float(os.environ.get("LIMIAR_KM2", 1))
    mostrar(sql(f"""
    WITH inc AS (
      SELECT ano, id_municipio, bioma,
             desmatado - lag(desmatado) OVER (PARTITION BY id_municipio, bioma ORDER BY ano) AS inc
      FROM prodes),
    mun AS (SELECT ano, id_municipio, sum(inc) AS inc FROM inc GROUP BY 1, 2)
    SELECT c.ano,
           round(100*sum(c.valor) FILTER (WHERE m.inc >= {limiar}) / sum(c.valor) FILTER (WHERE m.inc IS NOT NULL), 1) AS pct_exposto
    FROM credito c JOIN mun m ON m.id_municipio=c.id_municipio AND m.ano=c.ano-1
    WHERE c.amazonia_legal=1
    GROUP BY 1 ORDER BY 1"""))


def ex7():
    """Sensibilidade ao limiar. PERGUNTA: o resultado é robusto à definição? CUIDADO: 1 km² satura (~90%)."""
    linhas = []
    for lim in (0.1, 1, 5, 10, 25, 50):
        os.environ["LIMIAR_KM2"] = str(lim)
        r = sql(f"""
        WITH inc AS (SELECT ano, id_municipio, bioma,
                            desmatado - lag(desmatado) OVER (PARTITION BY id_municipio, bioma ORDER BY ano) AS inc FROM prodes),
        mun AS (SELECT ano, id_municipio, sum(inc) AS inc FROM inc GROUP BY 1, 2)
        SELECT {lim} AS limiar_km2,
               round(100*sum(c.valor) FILTER (WHERE m.inc >= {lim}) / sum(c.valor) FILTER (WHERE m.inc IS NOT NULL),1) AS pct_2023
        FROM credito c JOIN mun m ON m.id_municipio=c.id_municipio AND m.ano=c.ano-1
        WHERE c.amazonia_legal=1 AND c.ano=2023""")
        linhas.append(r)
    import pandas as pd
    mostrar(pd.concat(linhas))


def ex8():
    """Reconciliação com a fonte original (2023). PERGUNTA: a Base dos Dados bate com o arquivo do BCB?
    CUIDADO: o original é CSV ';' em latin-1 dentro de .gz; valor em VL_PARC_CREDITO com ponto decimal."""
    orig = con.sql(f"""
        SELECT CD_ESTADO AS uf, round(sum(try_cast(VL_PARC_CREDITO AS DOUBLE))/1e9,3) AS bi_original
        FROM read_csv('{ORIG}/sicor/operacao_2023.gz', delim=';', header=true, all_varchar=true, encoding='latin-1', compression='gzip')
        WHERE CD_ESTADO IN ('AC','AM','AP','MA','MT','PA','RO','RR','TO') GROUP BY 1""").df()
    bd = sql("SELECT sigla_uf AS uf, round(sum(valor_parcela_credito)/1e9,3) AS bi_basedosdados FROM operacao WHERE ano_emissao=2023 GROUP BY 1")
    m = orig.merge(bd, on="uf")
    m["dif_pct"] = 100 * (m["bi_basedosdados"] / m["bi_original"] - 1)
    mostrar(m.sort_values("uf"))


EXEMPLOS = {1: ex1, 2: ex2, 3: ex3, 4: ex4, 5: ex5, 6: ex6, 7: ex7, 8: ex8}

if __name__ == "__main__":
    args = sys.argv[1:]
    if "--lista" in args:
        for n, f in EXEMPLOS.items():
            print(n, f.__doc__.strip().splitlines()[0])
        sys.exit()
    escolhidos = [int(a) for a in args] or list(EXEMPLOS)
    for n in escolhidos:
        print(f"\n=== Exemplo {n}: {EXEMPLOS[n].__doc__.strip().splitlines()[0]}")
        print("   " + " ".join(EXEMPLOS[n].__doc__.strip().splitlines()[1:]).strip())
        EXEMPLOS[n]()
