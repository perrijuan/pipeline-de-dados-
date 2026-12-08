"""Ouro do painel em esquema estrela: fatos no centro, dimensões em volta, nenhuma dimensão ligada a outra.

Uso:
    python -m automacao.estrela --origem build/planas --destino app/dados   # converte tabelas planas já gravadas

O passo Painel (automacao/painel.py, rota principal) e o download do Databricks
(automacao/painel_databricks.py, rota alternativa) chamam `gravar()` com as mesmas tabelas planas da
ouro (mapa_municipio, recortes, cobertura, definicao, sensibilidade, comparacao_cpi). Assim as duas
rotas entregam ao painel exatamente a mesma estrela.

    dim_municipio ─┐                 ┌─ dim_categoria
    dim_ano ───────┼─ fato_municipio_ano, fato_recortes, fato_cobertura,
    dim_definicao ─┘  fato_sensibilidade, fato_comparacao_cpi

Regras:
- os fatos guardam só chaves e medidas; nome do município, UF, regra e categoria ficam nas dimensões;
- as linhas de total (ano nulo) das tabelas planas saem: o total é a soma dos anos (a conferência abaixo
  prova que bate);
- antes de gravar, confere chave única, chave estrangeira sem órfão e que nenhuma soma mudou.
"""
from __future__ import annotations

import argparse
import pathlib
import sys

import duckdb
from tqdm import tqdm  # regra do pipeline: barra de progresso com tempo

PLANAS = ["mapa_municipio", "recortes", "cobertura", "definicao", "sensibilidade", "comparacao_cpi"]

SQL = """
CREATE OR REPLACE TEMP VIEW dim_municipio AS
SELECT DISTINCT id_municipio, nome_municipio, sigla_uf FROM mapa_municipio;

CREATE OR REPLACE TEMP VIEW dim_ano AS
SELECT range::SMALLINT AS ano,
       CASE WHEN range <= 2017 THEN '2013–2017' ELSE '2018–2023' END AS periodo,
       range >= 2020 AS janela_cpi            -- 2020–2023: período comparável ao da CPI
FROM range(2013, 2024);

-- a comparação com a CPI pode trazer referências externas (ex.: CPI-2020) que não são regras do projeto:
-- entram na dimensão com atributos nulos, para nenhum fato ficar sem par
CREATE OR REPLACE TEMP VIEW dim_definicao AS
SELECT * FROM definicao
UNION ALL BY NAME
SELECT DISTINCT definicao FROM comparacao_cpi WHERE definicao NOT IN (SELECT definicao FROM definicao);

CREATE OR REPLACE TEMP VIEW dim_categoria AS
SELECT row_number() OVER (ORDER BY dimensao, categoria)::INTEGER AS id_categoria, dimensao, categoria
FROM (SELECT dimensao, categoria FROM recortes UNION SELECT dimensao, categoria FROM cobertura);

CREATE OR REPLACE TEMP VIEW fato_municipio_ano AS
SELECT id_municipio, ano, definicao, contratos, valor_nominal, valor_exposto, valor_nao_exposto,
       valor_sem_dado, valor_fora_do_bioma, exposto_pct, cobertura_prodes_pct, status
FROM mapa_municipio WHERE ano IS NOT NULL;

CREATE OR REPLACE TEMP VIEW fato_recortes AS
SELECT r.definicao, r.ano, c.id_categoria, r.* EXCLUDE (definicao, ano, dimensao, categoria)
FROM recortes r JOIN dim_categoria c USING (dimensao, categoria) WHERE r.ano IS NOT NULL;

CREATE OR REPLACE TEMP VIEW fato_cobertura AS
SELECT b.ano, c.id_categoria, b.* EXCLUDE (ano, dimensao, categoria)
FROM cobertura b JOIN dim_categoria c USING (dimensao, categoria) WHERE b.ano IS NOT NULL;

CREATE OR REPLACE TEMP VIEW fato_sensibilidade AS SELECT * FROM sensibilidade;
CREATE OR REPLACE TEMP VIEW fato_comparacao_cpi AS SELECT * FROM comparacao_cpi;
"""

# tabela -> chave primária
ESTRELA = {
    "dim_municipio": ["id_municipio"],
    "dim_ano": ["ano"],
    "dim_definicao": ["definicao"],
    "dim_categoria": ["id_categoria"],
    "fato_municipio_ano": ["id_municipio", "ano", "definicao"],
    "fato_recortes": ["definicao", "ano", "id_categoria"],
    "fato_cobertura": ["ano", "id_categoria"],
    "fato_sensibilidade": ["definicao", "unidade", "limiar"],
    "fato_comparacao_cpi": ["definicao"],
}

# fato -> (coluna, dimensão): cada ligação vai do fato direto à dimensão
LIGACOES = {
    "fato_municipio_ano": [("id_municipio", "dim_municipio"), ("ano", "dim_ano"), ("definicao", "dim_definicao")],
    "fato_recortes": [("definicao", "dim_definicao"), ("ano", "dim_ano"), ("id_categoria", "dim_categoria")],
    "fato_cobertura": [("ano", "dim_ano"), ("id_categoria", "dim_categoria")],
    "fato_sensibilidade": [("definicao", "dim_definicao")],
    "fato_comparacao_cpi": [("definicao", "dim_definicao")],
}

# a soma de cada medida no fato tem de ser igual à das linhas anuais da tabela plana
SOMAS = {
    "fato_municipio_ano": ("mapa_municipio", ["contratos", "valor_nominal", "valor_exposto", "valor_sem_dado"]),
    "fato_recortes": ("recortes", ["parcelas", "valor_nominal", "valor_exposto"]),
    "fato_cobertura": ("cobertura", ["valor_9_ufs", "valor_no_universo", "valor_sem_municipio"]),
}


def conferir(con: duckdb.DuckDBPyConnection) -> list[str]:
    """Chave única, chave estrangeira sem órfão, somas iguais às da tabela plana e total = soma dos anos."""
    erros = []
    um = lambda q: con.sql(q).fetchall()[0][0]  # noqa: E731  (fetchall: não deixa resultado aberto na conexão)
    for t, pk in ESTRELA.items():
        cols = ", ".join(pk)
        if um(f"SELECT count(*) - count(DISTINCT ({cols})) FROM {t}"):
            erros.append(f"{t}: chave {pk} repetida")
        if um(f"SELECT count(*) FROM {t} WHERE " + " OR ".join(f"{c} IS NULL" for c in pk)):
            erros.append(f"{t}: chave {pk} com valor nulo")
    for f, lig in LIGACOES.items():
        for col, dim in lig:
            orfaos = um(f"SELECT count(*) FROM {f} x ANTI JOIN {dim} d USING ({col})")
            if orfaos:
                erros.append(f"{f}.{col}: {orfaos} linhas sem par em {dim}")
    for f, (plana, medidas) in SOMAS.items():
        for m in medidas:
            a = um(f"SELECT coalesce(sum({m}), 0) FROM {f}")
            b = um(f"SELECT coalesce(sum({m}), 0) FROM {plana} WHERE ano IS NOT NULL")
            if a != b:
                erros.append(f"{f}.{m}: soma {a} ≠ {b} na tabela plana")
    # a linha de total que saiu era mesmo a soma dos anos (nada se perde ao tirá-la)
    dif = um("""SELECT count(*) FROM (SELECT id_municipio, definicao, sum(valor_nominal) v FROM mapa_municipio
                WHERE ano IS NOT NULL GROUP BY ALL) a JOIN (SELECT id_municipio, definicao, valor_nominal v
                FROM mapa_municipio WHERE ano IS NULL) t USING (id_municipio, definicao) WHERE abs(a.v - t.v) > 0.05""")
    if dif:
        erros.append(f"mapa_municipio: {dif} totais por município diferentes da soma dos anos")
    return erros


def gravar(con: duckdb.DuckDBPyConnection, destino: pathlib.Path) -> None:
    """Cria a estrela a partir das relações planas já abertas em `con`, confere e grava em `destino`."""
    con.execute(SQL)
    erros = conferir(con)
    if erros:
        for e in erros:
            tqdm.write(f"  ERRO  {e}")
        sys.exit(f"estrela reprovada: {len(erros)} erro(s); {destino} não foi alterado")
    destino.mkdir(parents=True, exist_ok=True)
    for t, pk in tqdm(ESTRELA.items(), desc="Estrela", unit="tabela"):
        con.sql(f"SELECT * FROM {t} ORDER BY {', '.join(pk)}").write_parquet(str(destino / f"{t}.parquet"), compression="zstd")
    tqdm.write(f"estrela gravada em {destino}: {sum(t.startswith('dim_') for t in ESTRELA)} dimensões, "
               f"{sum(t.startswith('fato_') for t in ESTRELA)} fatos")


def abrir_planas(con: duckdb.DuckDBPyConnection, origem: pathlib.Path) -> None:
    for t in PLANAS:
        con.execute(f"CREATE OR REPLACE TEMP VIEW {t} AS SELECT * FROM '{(origem / f'{t}.parquet').as_posix()}'")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--origem", type=pathlib.Path, required=True, help="pasta com as tabelas planas")
    ap.add_argument("--destino", type=pathlib.Path, required=True, help="pasta onde gravar a estrela")
    a = ap.parse_args(argv)
    with duckdb.connect() as con:
        abrir_planas(con, a.origem)
        gravar(con, a.destino)
    return 0


if __name__ == "__main__":
    sys.exit(main())
