"""Camada bronze em Delta Lake: copia a camada de inserção (arquivos como chegaram) para tabelas Delta,
sem limpar nada. Delta dá transação ACID (ou grava tudo, ou nada) e versões (time travel).
Idempotente: cada carga leva a impressão digital dos arquivos de origem; se nada mudou, não cria versão nova.
Uso: python bronze/bronze.py   (PS_IMPACTA_INSERCAO = pasta antiga da bronze; PS_IMPACTA_DELTA = saída)"""
import os, sys, hashlib, duckdb
from pathlib import Path
from deltalake import DeltaTable, write_deltalake, CommitProperties

INSERCAO = os.environ.get("PS_IMPACTA_INSERCAO", "/home/luar/Desktop/datalake/Coleta bronze/datalake/bronze")
csv = "read_csv('{}', delim=';', encoding='latin-1', all_varchar=true, strict_mode=false, filename=true)"
pq = "read_parquet('{}', union_by_name=true, filename=true)"

FONTES = {  # tabela Delta: (leitor, arquivos na inserção, partição)
    "sicor_operacao":       (pq, "bigquery/sicor/operacao/*.parquet", ["ano_emissao"]),
    "sicor_complemento":    (pq, "bigquery/sicor/recurso_publico_complemento_operacao/*.parquet", ["ano_emissao"]),
    "prodes_municipio_bioma": (pq, "bigquery/prodes/municipio_bioma.parquet", None),
    "ibge_municipio":       (pq, "bigquery/ibge/municipio.parquet", None),
    "bcb_empreendimento":   (csv, "original/sicor/Empreendimento.csv", None),
    "bcb_categoria_emitente": (csv, "original/sicor/CategoriaEmitente.csv", None),
    "bcb_instituicao":      (csv, "original/sicor/SICOR_LISTA_IFS.csv", None),
}

ultimo_lote = lambda d: next(iter(DeltaTable(d).history(1))).get("lote")  # lote da versão mais recente

def impressao(padrao):
    """Hash do nome, tamanho e data de cada arquivo de origem: muda só se a inserção mudar."""
    arqs = sorted(Path(INSERCAO).glob(padrao))
    return hashlib.sha256("".join(f"{a.name}{a.stat().st_size}{a.stat().st_mtime_ns}" for a in arqs).encode()).hexdigest()[:16]

def carregar(saida=None):
    saida = Path(saida or os.environ.get("PS_IMPACTA_DELTA", "data/bronze"))
    con, log = duckdb.connect(), {}
    for nome, (leitor, padrao, particao) in FONTES.items():
        destino, lote = saida / nome, impressao(padrao)
        if (destino / "_delta_log").exists() and ultimo_lote(destino) == lote:
            log[nome] = "sem mudança"; continue  # idempotente: mesma origem, nenhuma versão nova
        dados = con.sql(f"SELECT * RENAME (filename AS _arquivo) FROM {leitor.format(f'{INSERCAO}/{padrao}')}").arrow().read_all()
        write_deltalake(destino, dados, mode="overwrite", schema_mode="overwrite", partition_by=particao,
                        commit_properties=CommitProperties(custom_metadata={"lote": lote}))  # commit atômico
        log[nome] = f"versão {DeltaTable(destino).version()} ({dados.num_rows} linhas)"
    for nome, msg in log.items():
        print(f"{nome}: {msg}")
    return saida, log

if __name__ == "__main__":
    carregar()
