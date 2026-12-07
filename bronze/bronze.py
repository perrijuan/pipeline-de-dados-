"""Bronze: copia a inserção para tabelas Delta Lake, sem limpar nada.
Delta dá ACID (cada carga grava tudo ou nada) e versões (dá para ler qualquer carga antiga).
Se os arquivos de origem não mudaram, não cria versão nova.
Uso: python bronze/bronze.py   (PS_IMPACTA_INSERCAO = entrada, padrão data/insercao; PS_IMPACTA_DELTA = saída, padrão data/bronze)"""
import os, hashlib, duckdb
from pathlib import Path
from deltalake import DeltaTable, write_deltalake, CommitProperties
from tqdm import tqdm  # barra de progresso com tempo

RAIZ = Path(__file__).resolve().parents[1]  # raiz do repositório
INSERCAO = os.environ.get("PS_IMPACTA_INSERCAO", str(RAIZ / "data/insercao"))
pq = "read_parquet('{}', union_by_name=true, filename=true)"
csv = "read_csv('{}', delim=';', encoding='windows-1252', all_varchar=true, strict_mode=false, filename=true)"  # BCB: latin-1 + travessão (0x96)

js = "read_json('{}', format='array', filename=true)"  # MDCR: JSON da API Olinda/BCB

FONTES = {  # tabela Delta: (leitor, arquivos na inserção, partição)
    "sicor_operacao":         (pq, "bigquery/sicor/operacao/*.parquet", ["ano_emissao"]),
    "sicor_complemento":      (pq, "bigquery/sicor/recurso_publico_complemento_operacao/*.parquet", ["ano_emissao"]),
    "prodes_municipio_bioma": (pq, "bigquery/prodes/municipio_bioma.parquet", None),
    "ibge_municipio":         (pq, "bigquery/ibge/municipio.parquet", None),
    "bcb_empreendimento":     (csv, "original/sicor/Empreendimento.csv", None),
    "bcb_categoria_emitente": (csv, "original/sicor/CategoriaEmitente.csv", None),
    "bcb_instituicao":        (csv, "original/sicor/SICOR_LISTA_IFS.csv", None),
    "bcb_fonte_recurso":      (csv, "original/sicor/FonteRecursos.csv", None),
    "bcb_programa":           (csv, "original/sicor/Programa.csv", None),
    "bcb_mdcr":               (js, "original/mdcr/*.json", None),
}

def impressao(padrao):  # muda só se algum arquivo de origem mudar (nome, tamanho, data)
    arqs = sorted(Path(INSERCAO).glob(padrao))
    return hashlib.sha256("".join(f"{a.name}{a.stat().st_size}{a.stat().st_mtime_ns}" for a in arqs).encode()).hexdigest()[:16]

ultimo_lote = lambda d: next(iter(DeltaTable(d).history(1))).get("lote")

def carregar(saida=None):
    saida, con, log = Path(saida or os.environ.get("PS_IMPACTA_DELTA", RAIZ / "data/bronze")), duckdb.connect(), {}
    for nome, (leitor, padrao, particao) in (barra := tqdm(FONTES.items(), unit="tabela")):
        barra.set_description(nome)
        destino, lote = saida / nome, impressao(padrao)
        if (destino / "_delta_log").exists() and ultimo_lote(destino) == lote:
            log[nome] = "sem mudança"
        else:
            dados = con.sql(f"SELECT * RENAME (filename AS _arquivo) FROM {leitor.format(f'{INSERCAO}/{padrao}')}").arrow().read_all()
            write_deltalake(destino, dados, mode="overwrite", schema_mode="overwrite", partition_by=particao,
                            commit_properties=CommitProperties(custom_metadata={"lote": lote}))
            log[nome] = f"versão {DeltaTable(destino).version()} ({dados.num_rows} linhas)"
        tqdm.write(f"{nome}: {log[nome]}")
    return saida, log

if __name__ == "__main__":
    carregar()
