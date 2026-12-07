# Databricks notebook source
# MAGIC %md
# MAGIC # Validar a inserção
# MAGIC Roda `validar_insercao.py` (cópia sem alteração de `automacao/validar_insercao.py`) sobre os arquivos que o Colab enviou ao Volume.

# COMMAND ----------

# MAGIC %pip install -q tqdm

# COMMAND ----------

import os
import sys

from config import INSERCAO, preparar

preparar(spark)
os.environ["PS_IMPACTA_INSERCAO"] = INSERCAO
sys.path.insert(0, os.path.abspath(".."))  # pasta "ps impacta": a validação importa a lista ITENS de insercao/insercao.py

import validar_insercao

try:
    validar_insercao.main()
except SystemExit as erro:  # num notebook, SystemExit não falharia o job
    raise RuntimeError(erro)
