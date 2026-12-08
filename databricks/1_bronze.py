# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze
# MAGIC Mesmo `etl/bronze/bronze.py`: copia a inserção (que o Colab enviou ao Volume) para tabelas Delta, sem limpar nada.
# MAGIC Se os arquivos de origem não mudaram, não cria versão nova.
# MAGIC Única diferença: o Delta do Databricks não aceita `#` nem espaço no nome da coluna, então a bronze já grava os nomes em snake_case.

# COMMAND ----------

import hashlib
import re
import unicodedata
from pathlib import Path

from pyspark.sql import functions as F

from config import INSERCAO, preparar

preparar(spark)

FONTES = {  # tabela Delta: (formato, arquivos na inserção, partição). {pasta} = bigquery (GCP) e oficial (reserva sem GCP)
    "sicor_operacao":         ("parquet", "{pasta}/sicor/operacao/*.parquet", ["ano_emissao"]),
    "sicor_complemento":      ("parquet", "{pasta}/sicor/recurso_publico_complemento_operacao/*.parquet", ["ano_emissao"]),
    "prodes_municipio_bioma": ("parquet", "{pasta}/prodes/municipio_bioma.parquet", None),
    "ibge_municipio":         ("parquet", "{pasta}/ibge/municipio.parquet", None),
    "bcb_empreendimento":     ("csv", "original/sicor/Empreendimento.csv", None),
    "bcb_categoria_emitente": ("csv", "original/sicor/CategoriaEmitente.csv", None),
    "bcb_instituicao":        ("csv", "original/sicor/SICOR_LISTA_IFS.csv", None),
    "bcb_fonte_recurso":      ("csv", "original/sicor/FonteRecursos.csv", None),
    "bcb_programa":           ("csv", "original/sicor/Programa.csv", None),
    "bcb_mdcr":               ("json", "original/mdcr/*.json", None),  # MDCR: JSON da API Olinda/BCB
}


def snake(nome):
    """'#CODIGO' -> 'codigo'; 'Descrição do Segmento' -> 'descricao_do_segmento' (a mesma função da etl/prata/prata.py)."""
    s = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode().lower()
    return ("_" if nome.startswith("_") else "") + re.sub(r"[^a-z0-9]+", "_", s).strip("_")


def arquivos(padrao):
    """Como em etl/bronze/bronze.py: GCP (bigquery/) e conversão dos sites oficiais (oficial/, insercao/oficial.py)."""
    pastas = ("bigquery", "oficial") if "{pasta}" in padrao else ("",)
    return sorted(a for p in pastas for a in Path(INSERCAO).glob(padrao.format(pasta=p)))


def impressao(padrao):
    """Muda só se algum arquivo de origem mudar (nome, tamanho, data)."""
    arqs = arquivos(padrao)
    return hashlib.sha256("".join(f"{a.name}{a.stat().st_size}" for a in arqs).encode()).hexdigest()[:16]


def ultima_versao(tabela):
    # só cargas nossas têm userMetadata (OPTIMIZE e VACUUM automáticos não têm)
    return spark.sql(f"DESCRIBE HISTORY {tabela}").where("userMetadata IS NOT NULL").first()


def ler(formato, caminho):
    if formato == "parquet":  # caminho = lista de arquivos (bigquery/ e oficial/)
        dados = spark.read.option("mergeSchema", True).parquet(*caminho)
    elif formato == "json":  # MDCR: cada arquivo é uma lista JSON
        dados = spark.read.option("multiLine", True).json(caminho)
    else:  # BCB: separador ';', latin-1 (windows-1252) e tudo como texto
        dados = spark.read.options(sep=";", header=True, encoding="windows-1252").csv(caminho)
    dados = dados.select("*", F.col("_metadata.file_path").alias("_arquivo"))
    return dados.toDF(*[snake(c) for c in dados.columns])

# COMMAND ----------

for nome, (formato, padrao, particao) in FONTES.items():
    tabela, lote = f"bronze_{nome}", impressao(padrao)
    if spark.catalog.tableExists(tabela) and ultima_versao(tabela)["userMetadata"] == lote:
        print(f"{nome}: sem mudança")
        continue
    caminho = [str(a) for a in arquivos(padrao)] if "{pasta}" in padrao else f"{INSERCAO}/{padrao}"
    escrita = (ler(formato, caminho).write.mode("overwrite")
               .option("overwriteSchema", True).option("userMetadata", lote))  # o lote fica no histórico do Delta
    if particao:
        escrita = escrita.partitionBy(*particao)
    escrita.saveAsTable(tabela)
    print(f"{nome}: versão {ultima_versao(tabela)['version']} ({spark.table(tabela).count()} linhas)")
