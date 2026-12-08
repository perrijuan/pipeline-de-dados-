# Databricks notebook source
# MAGIC %md
# MAGIC # Conferir
# MAGIC Mesmo `etl/ouro/conferir.py`: remonta a ouro a partir da prata e roda as seis checagens de `checagens.sql`.
# MAGIC Cada linha devolvida é uma falha.

# COMMAND ----------

from config import preparar
from ouro_base import PASTA, montar

preparar(spark)
montar(spark)

falhas = [linha[0] for linha in spark.sql((PASTA / "checagens.sql").read_text(encoding="utf-8")).collect()]

# o Colab pode mandar menos anos sem a validação perceber: confere os anos e o total da conciliação
anos = {linha[0] for linha in spark.sql("SELECT DISTINCT ano_emissao FROM prata_credito").collect()}
faltam = sorted(set(range(2013, 2024)) - anos)
if faltam:
    falhas.append(f"anos faltando na prata_credito: {faltam}")
total_bi = float(spark.sql("SELECT sum(valor_parcela_brl) / 1e9 FROM prata_credito").first()[0] or 0)
if abs(total_bi - 445.20) > 0.05:  # R$ 445,20 bi da conciliação nas 9 UFs
    falhas.append(f"total da prata_credito R$ {total_bi:.2f} bi, esperado R$ 445,20 bi")
for falha in falhas[:20]:
    print(falha)
if falhas:
    raise RuntimeError(f"{len(falhas)} falhas nas checagens da ouro.")
print("Seis checagens sem falhas, anos 2013 a 2023 presentes e total de R$ 445,20 bi.")
