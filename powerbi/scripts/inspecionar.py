"""Inspeção rápida da estrela que o painel lê (apoio ao Power BI). Uso: python inspecionar.py app/dados"""
import sys
from pathlib import Path

import pandas as pd

D = Path(sys.argv[1])
for n in ["dim_municipio", "dim_ano", "dim_definicao", "dim_categoria", "fato_municipio_ano", "fato_recortes",
          "fato_cobertura", "fato_sensibilidade", "fato_comparacao_cpi", "prodes_h3"]:
    x = pd.read_parquet(D / f"{n}.parquet")
    print("##", n, x.shape)
    print(x.dtypes.to_dict())
    print(x.head(2).to_dict("records"))
m = pd.read_parquet(D / "fato_municipio_ano.parquet")
print(m["definicao"].value_counts(dropna=False))
p = m.pivot_table(index=["id_municipio", "ano"], columns="definicao", values="valor_nominal", aggfunc="sum")
print("nominal igual entre defs:", float((p.max(axis=1) - p.min(axis=1)).abs().max()))
c = pd.read_parquet(D / "dim_categoria.parquet")
print(c.groupby("dimensao")["categoria"].unique())
h = pd.read_parquet(D / "prodes_h3.parquet")
print(h["res"].value_counts(), h["ano_prodes"].min(), h["ano_prodes"].max())
