"""Carga da camada ouro REAL (somente leitura) a partir de app/dados/*.parquet, no formato que o painel usa.

A ouro do painel está em esquema estrela (automacao/estrela.py): fatos com chaves e medidas
(fato_municipio_ano, fato_recortes, fato_cobertura, fato_comparacao_cpi) e dimensões ligadas direto a
eles (dim_municipio, dim_ano, dim_definicao, dim_categoria). Cada leitura junta o fato às dimensões
de que precisa. Os parquets são gravados pela pipeline; o painel só lê.
Mapeamento das definições do painel para as da ouro:
  area -> A-área (desmate no ano > 1 km² por 1.000 km², principal)
  limiar -> A (desmate no ano > 1 km²)
  sensibilidade -> B (desmate > 1 km² em janela de 3 anos)
  amz -> A-Amz (só desmate no bioma Amazônia)
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

PASTA = Path(os.environ.get("PS_OURO_DADOS", Path(__file__).resolve().parent / "dados"))
MAPA_DEF = {"area": "A-área", "limiar": "A", "sensibilidade": "B", "amz": "A-Amz"}
DIM_OURO = {"finalidade": "finalidade", "porte": "porte", "tipo_instituicao": "instituição"}


def disponivel() -> bool:
    return (PASTA / "fato_municipio_ano.parquet").exists() and not os.environ.get("PS_MOCK")


def _ler(nome: str) -> pd.DataFrame:
    return pd.read_parquet(PASTA / f"{nome}.parquet")


@lru_cache(maxsize=1)
def _categoria() -> pd.DataFrame:
    return _ler("dim_categoria")


@lru_cache(maxsize=1)
def geo() -> gpd.GeoDataFrame:
    g = gpd.read_file(PASTA / "municipios.geojson")
    g["id_municipio"] = g["id_municipio"].astype(str)
    eq = g.to_crs(5880)
    g["area_municipio_km2"] = eq.area / 1e6
    c = eq.centroid.to_crs(4326)
    g["lat"], g["lon"] = c.y, c.x
    return g


@lru_cache(maxsize=1)
def mapa_municipio() -> pd.DataFrame:
    """Fato município–ano–definição junto à dimensão município (nome e UF), com valores originais."""
    mapa = _ler("fato_municipio_ano").merge(_ler("dim_municipio"), on="id_municipio", how="left")
    return mapa.astype({"ano": int, "id_municipio": str})


@lru_cache(maxsize=1)
def base_real() -> pd.DataFrame:
    m = mapa_municipio().astype({"valor_nominal": float, "valor_exposto": float, "contratos": float})
    chave = ["id_municipio", "nome_municipio", "sigla_uf", "ano"]
    ref = m[m["definicao"] == "A-área"][chave + ["valor_nominal", "contratos"]].drop_duplicates(chave)
    for k, dd in MAPA_DEF.items():
        x = m[m["definicao"] == dd][chave + ["valor_exposto"]].rename(columns={"valor_exposto": f"vexp_{k}"})
        ref = ref.merge(x, on=chave, how="left")
        ref[f"vexp_{k}"] = ref[f"vexp_{k}"].fillna(0.0)
        ref[f"exp_{k}"] = ref[f"vexp_{k}"] > 0
    g = geo()[["id_municipio", "lat", "lon", "area_municipio_km2"]]
    ref = ref.merge(g, on="id_municipio", how="left").dropna(subset=["lat"])
    ref["valor_real_jul2024"] = ref["valor_nominal"]
    ref["parcelas"] = ref["contratos"]
    ref["finalidade"] = ref["porte"] = ref["tipo_instituicao"] = "Todas"
    ref["incremento_1"] = np.nan  # Prodes por município entra com a grade H3 real
    ref["tem_amazonia"] = True
    return ref


@lru_cache(maxsize=1)
def recortes() -> pd.DataFrame:
    r = _ler("fato_recortes").merge(_categoria(), on="id_categoria", how="left")
    r["ano"] = r["ano"].astype(int)
    return r


def por_dimensao_real(anos: tuple[int, int], col_dim: str, definicao: str) -> pd.DataFrame:
    r = recortes()
    r = r[(r["dimensao"] == DIM_OURO[col_dim]) & (r["definicao"] == MAPA_DEF[definicao]) & r["ano"].between(*anos)]
    g = r.groupby("categoria", as_index=False).agg(valor_nominal=("valor_nominal", "sum"), exposto=("valor_exposto", "sum"))
    g = g.astype({"valor_nominal": float, "exposto": float})
    g["taxa_exp_pct"] = np.where(g["valor_nominal"] > 0, g["exposto"] / g["valor_nominal"] * 100.0, 0.0)
    tot = g["exposto"].sum()
    g["participacao_exp_pct"] = np.where(tot > 0, g["exposto"] / tot * 100.0, 0.0)
    return g.sort_values("exposto").reset_index(drop=True)


@lru_cache(maxsize=1)
def cobertura_anual() -> pd.DataFrame:
    c = _ler("fato_cobertura").merge(_categoria(), on="id_categoria", how="left")
    c = c[c["dimensao"] == "total"].copy()
    c["ano"] = c["ano"].astype(int)
    for k in ["valor_9_ufs", "valor_no_universo", "valor_sem_municipio"]:
        c[k] = c[k].astype(float)
    return c[["ano", "valor_9_ufs", "valor_no_universo", "valor_sem_municipio", "cobertura_pct"]].sort_values("ano")


@lru_cache(maxsize=1)
def cobertura_uf() -> pd.DataFrame:
    c = _ler("fato_cobertura").merge(_categoria(), on="id_categoria", how="left")
    c = c[c["dimensao"] == "UF"].copy()
    c["ano"] = c["ano"].astype(int)
    return c[["ano", "categoria", "cobertura_pct"]]


@lru_cache(maxsize=1)
def comparacao_cpi() -> pd.DataFrame:
    return _ler("fato_comparacao_cpi")


# ---- Conciliação com a MDCR (Banco Central), saída de conciliacao/conciliar.py ----
CONC = PASTA / "conciliacao"


def _csv(nome: str) -> pd.DataFrame:
    return pd.read_csv(CONC / nome, dtype={"id_fonte_recurso": str})


@lru_cache(maxsize=1)
def conc_ano() -> pd.DataFrame:
    a = _csv("ano.csv")
    a = a[pd.to_numeric(a["ano"], errors="coerce").notna()].copy()
    a["ano"] = a["ano"].astype(float).astype(int)
    return a.sort_values("ano")


@lru_cache(maxsize=1)
def conc_fonte() -> pd.DataFrame:
    return _csv("fonte.csv").sort_values("perda_cobertura", ascending=False)


@lru_cache(maxsize=1)
def conc_uf_ano() -> pd.DataFrame:
    return _csv("uf_ano.csv")


@lru_cache(maxsize=1)
def conc_exposicao() -> pd.DataFrame:
    return _csv("exposicao.csv")


@lru_cache(maxsize=8)
def prodes_h3(res: int, ano_ini: int = 2013, ano_fim: int = 2023) -> gpd.GeoDataFrame:
    """Grade H3 real do Prodes (polígonos de incremento do INPE): média anual por hexágono."""
    import h3
    from shapely.geometry import Polygon
    x = pd.read_parquet(PASTA / "prodes_h3.parquet")
    x = x[(x["res"] == res) & x["ano_prodes"].between(ano_ini, ano_fim)]
    n_anos = ano_fim - ano_ini + 1
    g = x.groupby("h3_cell", as_index=False).agg(desmate_km2=("desmate_km2", "sum"), n_municipios=("n_poligonos", "sum"), area=("area_celula_km2", "first"))
    g["desmate_km2"] = g["desmate_km2"] / n_anos
    g["desmate_por_1000"] = g["desmate_km2"] / g["area"] * 1000
    g["geometry"] = [Polygon([(lo, la) for la, lo in h3.cell_to_boundary(c)]) for c in g["h3_cell"]]
    return gpd.GeoDataFrame(g, geometry="geometry", crs=4326)


def tem_prodes_h3() -> bool:
    return (PASTA / "prodes_h3.parquet").exists()
