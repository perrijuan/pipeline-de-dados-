"""Inspeção rápida dos parquets da ouro usados pelo painel (apoio ao Power BI)."""
import sys
from pathlib import Path

import pandas as pd

D = Path(sys.argv[1])
for n in ["mapa_municipio", "recortes", "prodes_h3", "cobertura", "comparacao_cpi"]:
    x = pd.read_parquet(D / f"{n}.parquet")
    print("##", n, x.shape)
    print(x.dtypes.to_dict())
    print(x.head(2).to_dict("records"))
m = pd.read_parquet(D / "mapa_municipio.parquet")
print(m["definicao"].value_counts(dropna=False))
p = m.pivot_table(index=["id_municipio", "ano"], columns="definicao", values="valor_nominal", aggfunc="sum")
print("nominal igual entre defs:", float((p.max(axis=1) - p.min(axis=1)).abs().max()))
r = pd.read_parquet(D / "recortes.parquet")
print(r.groupby("dimensao")["categoria"].unique())
h = pd.read_parquet(D / "prodes_h3.parquet")
print(h["res"].value_counts(), h["ano_prodes"].min(), h["ano_prodes"].max())
