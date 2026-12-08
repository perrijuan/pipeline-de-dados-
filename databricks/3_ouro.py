# Databricks notebook source
# MAGIC %md
# MAGIC # Ouro
# MAGIC Mesmo `etl/ouro/ouro.py`: roda `ouro.sql` sobre a prata e grava cada saída como tabela Delta `ouro_<nome>`.
# MAGIC Depois confere chave única e nulos de cada saída, com o mesmo contrato. Se algo falhar, o notebook falha.

# COMMAND ----------

from check import checar, checar_nulos, falhou, resultados, unico
from config import preparar
from ouro_base import montar

preparar(spark)
montar(spark)

# Contrato de cada saída: chave (grão) e colunas que podem ter nulo.
# Coluna fora da lista: nulo proibido. "esperado": o nulo tem significado e só é contado.
SEM_DADO = "esperado"  # Prodes sem o ano de referência: a exposição vira "sem_dado"
INCREMENTOS = ["area_municipio_km2", "incremento_1", "incremento_3", "incremento_amazonia", "incremento_desde_2010"]
CONTRATO = {
    "definicao": (["definicao"], {}),
    "dim_municipio": (["id_municipio"], {}),
    "desmatamento_mun_ano": (["id_municipio", "ano_prodes"], dict.fromkeys(INCREMENTOS, SEM_DADO)),
    "credito_mun_ano": (["id_municipio", "ano", "total_finalidades", "finalidade"], {
        "finalidade": "esperado",  # NULL só na linha de total (conferido abaixo)
        "desmatamento_no_ano_km2": SEM_DADO, "desmatamento_amazonia_no_ano_km2": SEM_DADO}),
    "credito_ref": (["id_municipio", "ano", "ano_prodes_ref", "finalidade", "porte", "tipo_instituicao"],
                    dict.fromkeys(INCREMENTOS, SEM_DADO)),
    "exposicao": (["definicao", "id_municipio", "ano", "ano_prodes_ref", "finalidade", "porte", "tipo_instituicao"],
                  {"medida": SEM_DADO}),
    "cobertura": (["ano", "dimensao", "categoria"], {"ano": "esperado"}),  # ano NULL = período inteiro
    "recortes": (["definicao", "ano", "dimensao", "categoria"],
                 {"ano": "esperado", "exposto_entre_classificaveis_pct": "esperado"}),  # pct NULL: nada classificável
    "sensibilidade": (["definicao", "limiar"], {}),
    "comparacao_cpi": (["definicao"], {}),
    "ipca": (["ano", "mes"], {}),
    "mapa_municipio": (["definicao", "ano", "id_municipio"], {
        "ano": "esperado", "exposto_pct": "esperado", "cobertura_prodes_pct": "esperado"}),
    "concentracao": (["definicao", "id_municipio"], {}),
}

# COMMAND ----------

for nome in CONTRATO:
    spark.sql(f"CREATE OR REPLACE TABLE ouro_{nome} AS SELECT * FROM {nome}")
    print(f"ouro_{nome}: {spark.table(f'ouro_{nome}').count()} linhas")

# COMMAND ----------

resultados.clear()
for nome, (chave, nulos) in CONTRATO.items():
    tabela = f"ouro_{nome}"
    unico(spark, tabela, chave)
    checar_nulos(spark, tabela, {c: (None, nulos.get(c, "nunca"), "") for c in spark.table(tabela).columns})
checar(spark, "ouro_credito_mun_ano", "finalidade nula só na linha de total", "(finalidade IS NULL) = total_finalidades")
if falhou():
    raise RuntimeError("Falha nas checagens da camada ouro (veja os [FAIL] acima).")
print("Camada ouro gravada e checada.")
