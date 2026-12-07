"""Camada de dados e regras auditáveis do painel PS Impacta (Dash + GeoPandas + H3).

Por padrão lê dados mock no esquema da camada ouro (app/mock_ouro/).
Para integrar a camada ouro real quando autorizado, basta apontar PS_OURO para a pasta real.
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
from shapely.geometry import Polygon

RAIZ = Path(__file__).resolve().parent
OURO = Path(os.environ.get("PS_OURO", RAIZ / "mock_ouro"))
import dados_real as _real
USANDO_MOCK = not (bool(os.environ.get("PS_OURO")) or _real.disponivel())

# Caixas geográficas estritamente internas ao território brasileiro da Amazônia Legal
# (evita qualquer centroide mock cair na Guiana, Venezuela, Colômbia, Peru ou Bolívia)
UF_BOX_BR = {
    "AC": (-10.2, -8.3, -72.2, -67.8),
    "AM": (-7.6, -1.8, -68.5, -58.0),
    "AP": (0.2, 2.0, -52.5, -50.8),
    "MA": (-6.5, -2.6, -46.8, -44.2),
    "MT": (-15.5, -9.5, -59.5, -52.5),
    "PA": (-8.5, -1.2, -56.0, -48.5),
    "RO": (-12.5, -9.2, -64.8, -61.0),
    "RR": (0.6, 3.2, -62.2, -59.8),
    "TO": (-12.2, -6.5, -49.5, -47.2),
}

FINALIDADES = ["Custeio", "Investimento", "Comercialização", "Industrialização"]
PORTES = ["pequeno", "medio", "grande", "outro"]
INSTITUICOES = ["publico", "privado", "cooperativa", "financeira"]
ANOS = list(range(2013, 2024))

DEFINICOES_REAL = {
    "area": {"nome": "A-área · desmate > 1 km² por 1.000 km²", "curto": "A-área", "regra": "desmatamento no ano superior a 1 km² por 1.000 km² de área do município (definição principal)"},
    "limiar": {"nome": "A · desmate > 1 km² no ano", "curto": "A", "regra": "desmatamento no ano superior a 1 km² no município"},
    "sensibilidade": {"nome": "B · desmate > 1 km² em 3 anos", "curto": "B", "regra": "desmatamento acima de 1 km² na janela dos 3 anos anteriores"},
    "amz": {"nome": "A-Amz · só bioma Amazônia", "curto": "A-Amz", "regra": "desmatamento no ano superior a 1 km² apenas no bioma Amazônia"},
}

DEFINICOES = {
    "area": {
        "nome": "Desmate > 0,1% da área",
        "curto": "> 0,1% da área",
        "regra": "desmatamento no ano superior a 0,1% da área do município (> 1 km² por 1.000 km²)",
    },
    "sensibilidade": {
        "nome": "Desmate > 0,5% da área",
        "curto": "> 0,5% da área",
        "regra": "teste de sensibilidade mais exigente: desmatamento no ano superior a 0,5% da área do município",
    },
    "limiar": {
        "nome": "Desmate > 1 km² no ano",
        "curto": "> 1 km² no ano",
        "regra": "limiar absoluto: desmatamento no ano superior a 1 km² no município",
    },
}

COBERTURA_PCT = 43.3
CPI_PCT = 36.0


def garantir_mock() -> None:
    """Gera parquet mock determinístico no esquema da ouro se ainda não existir."""
    ref_path = OURO / "credito_ref.parquet"
    if ref_path.exists():
        return
    OURO.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(42)

    municipios = []
    mun_id = 1100001
    for uf, (lat_min, lat_max, lon_min, lon_max) in UF_BOX_BR.items():
        n_uf = 26
        for i in range(1, n_uf + 1):
            area = float(np.clip(rng.lognormal(8.4, 1.0), 200, 120000))
            lat = float(rng.uniform(lat_min, lat_max))
            lon = float(rng.uniform(lon_min, lon_max))
            pressao = float(rng.beta(1.2, 2.8))
            municipios.append(
                {
                    "id_municipio": str(mun_id),
                    "nome_municipio": f"Município {uf}-{i:02d}",
                    "sigla_uf": uf,
                    "tem_amazonia": True,
                    "area_municipio_km2": round(area, 1),
                    "lat": round(lat, 4),
                    "lon": round(lon, 4),
                    "pressao": pressao,
                }
            )
            mun_id += 1

    rows = []
    for m in municipios:
        for ano in ANOS:
            inc1 = float(np.clip(rng.lognormal(np.log(0.4 + 12.0 * m["pressao"]), 0.95), 0.0, m["area_municipio_km2"] * 0.04))
            inc3 = round(inc1 * float(rng.uniform(2.2, 3.4)), 2)
            base_cred = float(rng.lognormal(16.2 + 0.5 * m["pressao"], 0.85)) * (1 + 0.045 * (ano - 2013))
            for fin in FINALIDADES:
                porte = PORTES[int(rng.integers(0, len(PORTES)))]
                inst = INSTITUICOES[int(rng.integers(0, len(INSTITUICOES)))]
                peso_fin = {"Custeio": 0.48, "Investimento": 0.34, "Comercialização": 0.11, "Industrialização": 0.07}[fin]
                val = base_cred * peso_fin * float(rng.uniform(0.7, 1.3))
                contratos = max(1, int(val / float(rng.uniform(180_000, 650_000))))
                rows.append(
                    {
                        "id_municipio": m["id_municipio"],
                        "ano": ano,
                        "ano_prodes_ref": ano,
                        "finalidade": fin,
                        "porte": porte,
                        "tipo_instituicao": inst,
                        "valor_nominal": round(val, 2),
                        "valor_real_jul2024": round(val * (1 + 0.05 * (2024 - ano)), 2),
                        "parcelas": int(contratos * rng.uniform(1.1, 1.6)),
                        "contratos": contratos,
                        "nome_municipio": m["nome_municipio"],
                        "sigla_uf": m["sigla_uf"],
                        "tem_amazonia": True,
                        "area_municipio_km2": m["area_municipio_km2"],
                        "incremento_1": round(inc1, 3),
                        "incremento_3": inc3,
                        "incremento_amazonia": round(inc1 * 0.92, 3),
                        "incremento_desde_2010": round(inc1 * float(rng.uniform(6, 12)), 2),
                        "lat": m["lat"],
                        "lon": m["lon"],
                    }
                )

    df = pd.DataFrame(rows)
    df.to_parquet(ref_path, index=False)


@lru_cache(maxsize=1)
def base() -> pd.DataFrame:
    if not USANDO_MOCK and _real.disponivel():
        return _real.base_real()
    garantir_mock()
    df = pd.read_parquet(OURO / "credito_ref.parquet")
    for c in ["valor_nominal", "valor_real_jul2024", "area_municipio_km2", "incremento_1"]:
        df[c] = df[c].astype(float)
    df["taxa_desmate_pct"] = (df["incremento_1"] / df["area_municipio_km2"]) * 100.0
    df["exp_area"] = df["taxa_desmate_pct"] > 0.1
    df["exp_sensibilidade"] = df["taxa_desmate_pct"] > 0.5
    df["exp_limiar"] = df["incremento_1"] > 1.0
    if "lat" not in df.columns or "lon" not in df.columns:
        rng = np.random.default_rng(42)
        coords = {}
        for mid, uf in df[["id_municipio", "sigla_uf"]].drop_duplicates().values:
            lat_min, lat_max, lon_min, lon_max = UF_BOX_BR.get(uf, (-8.0, -3.0, -60.0, -52.0))
            coords[mid] = (float(rng.uniform(lat_min, lat_max)), float(rng.uniform(lon_min, lon_max)))
        df["lat"] = df["id_municipio"].map(lambda x: coords[x][0])
        df["lon"] = df["id_municipio"].map(lambda x: coords[x][1])
    return df


def filtrar(anos=None, finalidade=None, porte=None, instituicao=None) -> pd.DataFrame:
    """View em cache por combinação de filtros (evita refiltrar a base a cada callback)."""
    return _filtrar_view(tuple(anos or []), tuple(finalidade or []), tuple(porte or []), tuple(instituicao or []))


@lru_cache(maxsize=128)
def _filtrar_view(anos, finalidade, porte, instituicao) -> pd.DataFrame:
    return _filtrar(list(anos), list(finalidade), list(porte), list(instituicao))


def _filtrar(anos=None, finalidade=None, porte=None, instituicao=None) -> pd.DataFrame:
    df = base()
    if anos:
        df = df[df["ano"].between(int(anos[0]), int(anos[1]))]
    if not USANDO_MOCK:
        # A ouro real não traz finalidade, porte e instituição por município: esses filtros valem só nos recortes.
        return df
    if finalidade:
        df = df[df["finalidade"].isin(finalidade)]
    if porte:
        df = df[df["porte"].isin(porte)]
    if instituicao:
        df = df[df["tipo_instituicao"].isin(instituicao)]
    return df


def exposicao_pct(df: pd.DataFrame, definicao: str) -> float:
    total = df["valor_nominal"].sum()
    if not total:
        return 0.0
    return float(vexp(df, definicao).sum() / total * 100.0)


def vexp(df: pd.DataFrame, definicao: str) -> pd.Series:
    """Crédito exposto por linha: valor exposto da ouro real, ou valor inteiro quando a linha do mock é exposta."""
    if f"vexp_{definicao}" in df.columns:
        return df[f"vexp_{definicao}"]
    return pd.Series(np.where(df[f"exp_{definicao}"], df["valor_nominal"], 0.0), index=df.index)


def por_municipio(df: pd.DataFrame, definicao: str) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(
            columns=[
                "id_municipio", "nome_municipio", "sigla_uf", "lat", "lon",
                "valor_nominal", "exposto", "contratos", "taxa_exp_mun_pct",
                "participacao_exp_pct", "faixa_neutra", "rank",
            ]
        )
    tmp = df.assign(exposto=vexp(df, definicao).values)
    mun = (
        tmp.groupby(["id_municipio", "nome_municipio", "sigla_uf", "lat", "lon"], as_index=False)
        .agg(
            valor_nominal=("valor_nominal", "sum"),
            exposto=("exposto", "sum"),
            contratos=("contratos", "sum"),
            desmate_medio_km2=("incremento_1", "mean"),
            area_km2=("area_municipio_km2", "first"),
        )
    )
    mun["taxa_exp_mun_pct"] = np.where(mun["valor_nominal"] > 0, mun["exposto"] / mun["valor_nominal"] * 100.0, 0.0)
    total_exp = mun["exposto"].sum()
    mun["participacao_exp_pct"] = np.where(total_exp > 0, mun["exposto"] / total_exp * 100.0, 0.0)
    mun["faixa_neutra"] = pd.cut(
        mun["taxa_exp_mun_pct"],
        bins=[-1, 0.01, 33.33, 66.66, 101],
        labels=["0% (não exposto)", "1% a 33%", "34% a 66%", "67% a 100%"],
    ).astype(str)
    mun = mun.sort_values(["exposto", "valor_nominal"], ascending=[False, False]).reset_index(drop=True)
    mun["rank"] = [f"#{i+1:02d}" for i in range(len(mun))]
    return mun


def camada_h3_prodes(mun: pd.DataFrame, res: int = 3) -> gpd.GeoDataFrame:
    """Agrega intensidade de desmatamento (Prodes) em hexágonos H3 via GeoPandas."""
    if mun.empty:
        return gpd.GeoDataFrame(columns=["h3_cell", "desmate_km2", "exposto", "geometry"], crs="EPSG:4326")
    tmp = mun.copy()
    tmp["h3_cell"] = [h3.latlng_to_cell(lat, lon, res) for lat, lon in zip(tmp["lat"], tmp["lon"])]
    agg = tmp.groupby("h3_cell", as_index=False).agg(
        desmate_km2=("desmate_medio_km2", "sum"),
        exposto=("exposto", "sum"),
        n_mun=("id_municipio", "count"),
    )
    polys = []
    for cell in agg["h3_cell"]:
        b = h3.cell_to_boundary(cell)
        ring = [(lon, lat) for lat, lon in b]
        ring.append(ring[0])
        polys.append(Polygon(ring))
    return gpd.GeoDataFrame(agg, geometry=polys, crs="EPSG:4326")


def por_dimensao(df: pd.DataFrame, col_dim: str, definicao: str) -> pd.DataFrame:
    """Retorna taxa de exposição dentro da categoria e participação no total exposto."""
    if df.empty:
        return pd.DataFrame(columns=["categoria", "valor_nominal", "exposto", "taxa_exp_pct", "participacao_exp_pct"])
    if not USANDO_MOCK:
        return _real.por_dimensao_real((int(df["ano"].min()), int(df["ano"].max())), col_dim, definicao)
    tmp = df.assign(exposto=vexp(df, definicao).values)
    g = tmp.groupby(col_dim, as_index=False).agg(valor_nominal=("valor_nominal", "sum"), exposto=("exposto", "sum"))
    g = g.rename(columns={col_dim: "categoria"})
    g["taxa_exp_pct"] = np.where(g["valor_nominal"] > 0, g["exposto"] / g["valor_nominal"] * 100.0, 0.0)
    tot_exp = g["exposto"].sum()
    g["participacao_exp_pct"] = np.where(tot_exp > 0, g["exposto"] / tot_exp * 100.0, 0.0)
    return g.sort_values("exposto", ascending=True).reset_index(drop=True)


def por_ano(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["ano", "credito", "area", "sensibilidade", "limiar", "amz"])
    rows = []
    for ano, g in df.groupby("ano"):
        rows.append(
            {
                "ano": int(ano),
                "credito": float(g["valor_nominal"].sum()),
                "area": exposicao_pct(g, "area"),
                "sensibilidade": exposicao_pct(g, "sensibilidade"),
                "limiar": exposicao_pct(g, "limiar"),
                "amz": exposicao_pct(g, "amz"),
            }
        )
    return pd.DataFrame(rows).sort_values("ano")


def brl(v: float) -> str:
    if v >= 1e9:
        return f"R$ {v/1e9:,.1f} bi".replace(",", "X").replace(".", ",").replace("X", ".")
    if v >= 1e6:
        return f"R$ {v/1e6:,.1f} mi".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {v:,.0f}".replace(",", ".")


def pct(v: float) -> str:
    return f"{v:.1f}%".replace(".", ",")


def comparar_periodos(df: pd.DataFrame, definicao: str, p1=(2013, 2017), p2=(2019, 2023)):
    """Compara 2013-2017 vs 2019-2023 por município e classifica entradas/saídas da exposição."""
    d1 = df[df["ano"].between(p1[0], p1[1])]
    d2 = df[df["ano"].between(p2[0], p2[1])]
    m1 = por_municipio(d1, definicao)
    m2 = por_municipio(d2, definicao)

    comp = pd.merge(
        m1[["id_municipio", "nome_municipio", "sigla_uf", "lat", "lon", "exposto", "valor_nominal", "taxa_exp_mun_pct"]],
        m2[["id_municipio", "nome_municipio", "sigla_uf", "lat", "lon", "exposto", "valor_nominal", "taxa_exp_mun_pct"]],
        on=["id_municipio", "nome_municipio", "sigla_uf", "lat", "lon"],
        how="outer",
        suffixes=("_p1", "_p2"),
    ).fillna(0.0)

    comp["delta_exposto"] = comp["exposto_p2"] - comp["exposto_p1"]
    comp["delta_taxa_pp"] = comp["taxa_exp_mun_pct_p2"] - comp["taxa_exp_mun_pct_p1"]

    def _status(r):
        e1 = r["taxa_exp_mun_pct_p1"] >= 50.0
        e2 = r["taxa_exp_mun_pct_p2"] >= 50.0
        if not e1 and e2:
            return "Entrou na exposição"
        if e1 and not e2:
            return "Saiu da exposição"
        if e1 and e2:
            return "Permaneceu exposto"
        return "Permaneceu abaixo de 50%"

    comp["movimento"] = comp.apply(_status, axis=1)
    comp = comp.sort_values("delta_exposto", ascending=False).reset_index(drop=True)
    resumo = {
        "taxa_p1": exposicao_pct(d1, definicao),
        "taxa_p2": exposicao_pct(d2, definicao),
        "exp_p1": float(vexp(d1, definicao).sum()) if not d1.empty else 0.0,
        "exp_p2": float(vexp(d2, definicao).sum()) if not d2.empty else 0.0,
        "n_entrou": int((comp["movimento"] == "Entrou na exposição").sum()),
        "n_saiu": int((comp["movimento"] == "Saiu da exposição").sum()),
        "n_perm": int((comp["movimento"] == "Permaneceu exposto").sum()),
    }
    return m1, m2, comp, resumo


if not USANDO_MOCK:
    DEFINICOES = DEFINICOES_REAL
