"""Valida o modelo físico contra os Parquet reais do pipeline.

Cria as tabelas de modelagem/fisico.sql num DuckDB em memória e carrega cada
Parquet da prata e da ouro. Se uma chave primária duplicar, uma FK ficar órfã ou
um CHECK falhar, o DuckDB recusa a carga e o script termina com erro.

Uso:  python -m modelagem.validar_modelo --dados data
"""
import argparse
import sys
from pathlib import Path

import duckdb
from tqdm import tqdm

AQUI = Path(__file__).parent

# Ordem de carga: dimensões antes dos fatos, por causa das FKs.
CARGA = [
    ("prata", "municipio"), ("prata", "empreendimento"), ("prata", "categoria_emitente"),
    ("prata", "instituicao"), ("prata", "fonte_recurso"), ("prata", "programa"),
    ("prata", "credito"), ("prata", "desmatamento"), ("prata", "desmatamento_bioma"),
    ("prata", "mdcr"),
    ("ouro", "definicao"), ("ouro", "ipca"), ("ouro", "dim_municipio"),
    ("ouro", "desmatamento_mun_ano"), ("ouro", "credito_ref"),
    ("ouro", "credito_mun_ano"), ("ouro", "exposicao"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dados", default="data", help="pasta com prata/ e ouro/")
    dados = Path(ap.parse_args().dados)

    con = duckdb.connect()
    con.execute((AQUI / "fisico.sql").read_text(encoding="utf-8"))
    erros = 0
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
    tqdm.write("modelo físico válido" if not erros else f"{erros} tabela(s) violam o modelo")
    sys.exit(1 if erros else 0)


if __name__ == "__main__":
    main()
