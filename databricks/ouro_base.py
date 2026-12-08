"""Monta a ouro em views temporárias: prata + IPCA + ouro.sql. Usado por 3_ouro e 4_conferir."""
import json
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from config import rodar_sql

PASTA = Path(__file__).resolve().parent
FONTES = (
    "credito", "municipio", "desmatamento", "desmatamento_bioma",
    "empreendimento", "categoria_emitente", "instituicao", "fonte_recurso",
)


def carregar_ipca(spark, arquivo=PASTA / "ipca_sgs_433.json"):
    """Mesmo carregar_ipca de etl/ouro/ouro.py: fator para levar cada mês a valores de jul/2024."""
    dados = {}
    for registro in json.loads(arquivo.read_text(encoding="utf-8")):
        data = datetime.strptime(registro["data"], "%d/%m/%Y")
        chave = (data.year, data.month)
        if chave in dados:
            raise ValueError(f"IPCA duplicado em {chave}")
        dados[chave] = Decimal(registro["valor"])
    meses = [(ano, mes) for ano in range(2013, 2025) for mes in range(1, 13) if (ano, mes) <= (2024, 7)]
    if set(dados) != set(meses):
        raise ValueError("O IPCA deve cobrir todos os meses de jan/2013 a jul/2024.")
    fator = Decimal(1)
    linhas = []
    for ano, mes in reversed(meses):
        taxa = dados[ano, mes]
        linhas.append((ano, mes, round(taxa, 4), round(fator, 12)))
        fator *= 1 + taxa / 100
    esquema = "ano SMALLINT, mes TINYINT, ipca_pct DECIMAL(8,4), fator_jul2024 DECIMAL(16,12)"
    spark.createDataFrame(linhas, esquema).createOrReplaceTempView("ipca")


def montar(spark):
    for nome in FONTES:
        spark.sql(f"CREATE OR REPLACE TEMP VIEW {nome} AS SELECT * FROM prata_{nome}")
    carregar_ipca(spark)
    rodar_sql(spark, (PASTA / "ouro.sql").read_text(encoding="utf-8"))
