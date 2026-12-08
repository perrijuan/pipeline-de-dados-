"""Valida o modelo físico contra o ETL e contra os Parquet reais do pipeline.

Três conferências, nesta ordem:
1. Cobertura: todo Parquet que o ETL grava em data/prata e data/ouro tem tabela no
   modelo, e toda tabela do modelo tem Parquet.
2. Estrutura: cada tabela tem as mesmas colunas do Parquet, na mesma ordem e com os
   mesmos tipos; a PK (ou UNIQUE) é a mesma chave que o ETL checa (TABELAS em
   etl/prata/prata.py e CONTRATO em etl/ouro/ouro.py, lidas do código-fonte).
3. Dados: carrega cada Parquet no DDL de modelagem/fisico.sql. Se uma chave duplicar,
   uma FK ficar órfã ou um CHECK falhar, o DuckDB recusa a carga.

Qualquer diferença termina com código 1.

Uso:  python -m modelagem.validar_modelo --dados data
"""
import argparse
import ast
import sys
from pathlib import Path

import duckdb
from tqdm import tqdm

AQUI = Path(__file__).parent
RAIZ = AQUI.parent

# Ordem de carga: dimensões antes dos fatos, por causa das FKs.
CARGA = [
    ("prata", "municipio"), ("prata", "empreendimento"), ("prata", "categoria_emitente"),
    ("prata", "instituicao"), ("prata", "fonte_recurso"), ("prata", "programa"),
    ("prata", "credito"), ("prata", "desmatamento"), ("prata", "desmatamento_bioma"),
    ("prata", "mdcr"),
    ("ouro", "definicao"), ("ouro", "ipca"), ("ouro", "dim_municipio"),
    ("ouro", "desmatamento_mun_ano"), ("ouro", "credito_ref"),
    ("ouro", "credito_mun_ano"), ("ouro", "exposicao"),
    ("ouro", "cobertura"), ("ouro", "recortes"), ("ouro", "sensibilidade"), ("ouro", "comparacao_cpi"),
]


def _dict_do_fonte(arquivo, nome):
    """Lê o dicionário `nome` de um script do ETL sem executá-lo."""
    for no in ast.walk(ast.parse(arquivo.read_text(encoding="utf-8"))):
        if isinstance(no, ast.Assign) and any(getattr(a, "id", None) == nome for a in no.targets):
            return no.value
    raise LookupError(f"{nome} não encontrado em {arquivo}")


def chaves_do_etl():
    """{(camada, tabela): {colunas da chave}} exatamente como o ETL declara."""
    chaves = {}
    tabelas = _dict_do_fonte(RAIZ / "etl/prata/prata.py", "TABELAS")
    for k, v in zip(tabelas.keys, tabelas.values):  # (SQL, chave, colunas, origem)
        chaves[("prata", ast.literal_eval(k))] = set(ast.literal_eval(v.elts[1]))
    contrato = _dict_do_fonte(RAIZ / "etl/ouro/ouro.py", "CONTRATO")
    for k, v in zip(contrato.keys, contrato.values):  # (chave, nulos)
        chaves[("ouro", ast.literal_eval(k))] = set(ast.literal_eval(v.elts[0]))
    return chaves


def chaves_do_modelo(con):
    """{(camada, tabela): {colunas}} da PK, ou da UNIQUE quando a tabela não tem PK."""
    linhas = con.execute("""SELECT schema_name, table_name, constraint_type, constraint_column_names
        FROM duckdb_constraints() WHERE constraint_type IN ('PRIMARY KEY', 'UNIQUE')
        ORDER BY constraint_type = 'UNIQUE'""").fetchall()
    chaves = {}
    for s, t, _, cols in linhas:
        chaves.setdefault((s, t), set(cols))
    return chaves


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dados", default="data", help="pasta com prata/ e ouro/")
    dados = Path(ap.parse_args().dados)

    con = duckdb.connect()
    con.execute((AQUI / "fisico.sql").read_text(encoding="utf-8"))
    erros = 0

    # 1. Cobertura: modelo e ETL têm as mesmas tabelas
    no_etl = {(c, p.stem) for c in ("prata", "ouro") for p in (dados / c).glob("*.parquet")}
    no_modelo = set(CARGA)
    for c, t in sorted(no_etl - no_modelo):
        erros += 1; tqdm.write(f"ERRO {c}.{t}: o ETL grava, mas não está no modelo")
    for c, t in sorted(no_modelo - no_etl):
        erros += 1; tqdm.write(f"ERRO {c}.{t}: está no modelo, mas o ETL não grava")

    # 2. Estrutura: colunas, ordem, tipos e chave
    etl, modelo = chaves_do_etl(), chaves_do_modelo(con)
    for camada, tabela in tqdm(sorted(no_etl & no_modelo), desc="estrutura vs ETL", unit="tabela"):
        arq = dados / camada / f"{tabela}.parquet"
        pq = [(c, t) for c, t, *_ in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{arq}')").fetchall()]
        ddl = con.execute("""SELECT column_name, data_type FROM information_schema.columns
            WHERE table_schema = ? AND table_name = ? ORDER BY ordinal_position""", [camada, tabela]).fetchall()
        if pq != ddl:
            erros += 1
            dif = [f"{a} ≠ {b}" for a, b in zip(pq, ddl) if a != b] or [f"{len(pq)} colunas no ETL, {len(ddl)} no modelo"]
            tqdm.write(f"ERRO {camada}.{tabela}: colunas diferentes do ETL: {'; '.join(map(str, dif[:3]))}")
        if etl.get((camada, tabela)) != modelo.get((camada, tabela)):
            erros += 1
            tqdm.write(f"ERRO {camada}.{tabela}: chave do ETL {sorted(etl.get((camada, tabela), []))} "
                       f"≠ chave do modelo {sorted(modelo.get((camada, tabela), []))}")

    # 3. Dados: PK, FK e CHECK nos Parquet reais
    barra = tqdm(CARGA, desc="carga no modelo físico", unit="tabela")
    for camada, tabela in barra:
        barra.set_postfix_str(f"{camada}.{tabela}")
        arq = dados / camada / f"{tabela}.parquet"
        try:
            con.execute(f"INSERT INTO {camada}.{tabela} BY NAME SELECT * FROM read_parquet('{arq}')")
            n = con.execute(f"SELECT count(*) FROM {camada}.{tabela}").fetchone()[0]
            tqdm.write(f"ok   {camada}.{tabela}: {n:,} linhas")
        except Exception as e:  # violação de PK, FK ou CHECK
            erros += 1
            tqdm.write(f"ERRO {camada}.{tabela}: {str(e).splitlines()[0][:200]}")
    tqdm.write(f"modelo físico igual ao ETL e válido nos dados ({len(CARGA)} tabelas)" if not erros
               else f"{erros} diferença(s) entre o modelo e o ETL/dados")
    sys.exit(1 if erros else 0)


if __name__ == "__main__":
    main()
