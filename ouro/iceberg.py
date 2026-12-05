"""Publica as saídas da ouro em Apache Iceberg (PyIceberg + catálogo SQLite local), depois das checagens.
DuckDB faz as contas; aqui só se grava. Tabela sem mudança não gera snapshot novo (como o "sem mudança" da bronze Delta).
Catálogo: <pasta>/catalogo.db; dados: <pasta>/warehouse; namespace "ouro" (ouro.recortes, ouro.exposicao, ...)."""
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import pyarrow.parquet as pq
from pyiceberg.catalog.sql import SqlCatalog
from tqdm import tqdm

PASTA = Path(__file__).resolve().parent
DICIONARIO = json.loads((PASTA / "dicionario.json").read_text(encoding="utf-8"))  # a mesma fonte do ouro.md


def catalogo(pasta):
    pasta.mkdir(parents=True, exist_ok=True)
    cat = SqlCatalog("ps_impacta", uri=f"sqlite:///{pasta}/catalogo.db", warehouse=f"file://{pasta}/warehouse")
    cat.create_namespace_if_not_exists("ouro")
    return cat


def impressao(arq):  # muda só se as linhas ou os valores mudarem
    with duckdb.connect() as con:
        return "{}-{}".format(*con.execute(f"SELECT count(*), sum(hash(t)) FROM '{arq}' t").fetchone())


def publicar(saida, pasta, chaves):
    """Grava cada <saida>/<nome>.parquet em ouro.<nome>. chaves: nome -> colunas do grão. Devolve o que aconteceu por tabela."""
    cat, log = catalogo(pasta), {}
    commit = subprocess.run(["git", "-C", str(PASTA), "rev-parse", "--short", "HEAD"],
                            capture_output=True, text=True).stdout.strip() or "sem-git"
    for nome, chave in (barra := tqdm(chaves.items(), desc="Iceberg", unit="tabela")):
        barra.set_postfix_str(nome)
        arq, ident = saida / f"{nome}.parquet", f"ouro.{nome}"
        dados, marca = pq.read_table(arq), impressao(arq)
        tabela = cat.create_table_if_not_exists(ident, schema=dados.schema)
        if tabela.properties.get("ps_impacta.impressao") == marca:
            log[nome] = "sem mudança"
            continue
        with tabela.update_schema() as esquema:  # coluna nova na ouro entra sem recriar a tabela
            esquema.union_by_name(dados.schema)
        with tabela.update_schema() as esquema:
            for coluna in dados.column_names:
                if coluna in DICIONARIO["colunas"]:
                    esquema.update_column(coluna, doc=DICIONARIO["colunas"][coluna])
        grava = "append" if tabela.current_snapshot() is None else "overwrite"  # tabela vazia: nada a apagar
        with tabela.transaction() as tx:  # dados e impressão no mesmo commit
            getattr(tx, grava)(dados, snapshot_properties={
                "ps_impacta.commit": commit, "ps_impacta.impressao": marca,
                "ps_impacta.executado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "ps_impacta.ipca_base": "2024-07"})
            tx.set_properties({
                "comment": DICIONARIO["tabelas"][nome], "ps_impacta.chave": ", ".join(chave),
                "ps_impacta.fonte": "prata", "ps_impacta.definicao_principal": "A-área",
                "ps_impacta.impressao": marca})
        log[nome] = f"snapshot {cat.load_table(ident).current_snapshot().snapshot_id} ({dados.num_rows} linhas)"
    for nome, oque in log.items():
        tqdm.write(f"iceberg ouro.{nome}: {oque}")
    return log
