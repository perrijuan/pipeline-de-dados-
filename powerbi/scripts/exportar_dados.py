"""Adapta as views da ouro ao modelo importado do Power BI.

Uso: python powerbi/scripts/exportar_dados.py data/ouro app/dados powerbi/dados
Cada município-ano ocupa uma linha. As definições são colunas, pois
o ciclo Prodes muda dentro do ano civil e todas usam o mesmo denominador.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from tqdm import tqdm

OURO = Path(sys.argv[1])
GEO = Path(sys.argv[2])
DESTINO = Path(sys.argv[3])
DESTINO.mkdir(parents=True, exist_ok=True)

# Extensão fixa do mapa (graus). A mesma vale para o fundo e para os eixos dos gráficos de dispersão.
LON_MIN, LON_MAX, LAT_MIN, LAT_MAX = -74.2, -43.8, -18.2, 5.4
COD_COLUNA = {"A-área": "exposto_a_area", "A": "exposto_a", "B": "exposto_b", "A-Amz": "exposto_a_amz", "CPI-municipal": "exposto_cpi_municipal"}

ROTULOS = {
    "A-área": "A-área · ≥ 1 km² por 1.000 km²",
    "A": "A · ≥ 1 km² no último ciclo",
    "B": "B · ≥ 1 km² nos 3 últimos ciclos",
    "A-Amz": "A-Amz · só bioma Amazônia",
    "CPI-municipal": "CPI-municipal · acumulado desde 2010",
}

CPI_BASELINE = [
    (1, "CPI · gleba, desmate 2020 a 2023", 7.0, "CPI"),
    (2, "CPI · imóvel, desmate 2020 a 2023", 17.0, "CPI"),
    (3, "CPI · imóvel, desmate desde 2009", 36.0, "CPI"),
    (4, "MDCR · município, regra A-área", None, "MDCR"),
    (5, "Ouro · município, definição ativa", None, "Painel"),
]

CPI_DIFERENCAS = [
    (1, "Universo do crédito", "Crédito com recursos equalizados e de fundos constitucionais com município identificado no Sicor", "Apenas crédito rural subsidiado (equalizado)"),
    (2, "Unidade espacial", "Município da Amazônia Legal (todo o crédito do município entra quando o limite é superado)", "Imóvel rural (CAR) cruzado individualmente com polígonos"),
    (3, "Período", "Recorte agregado 2020 a 2023", "2020 a 2024 (com sub-recorte de desmate recente 2020 a 2023 em 17%)"),
    (4, "Definição de desmatamento", "Incremento anual do Prodes por município (A-área, A, B, A-Amz ou CPI-municipal)", "17% com desmate recente (2020–2023) e 36% acumulado desde 2009"),
    (5, "Agregação", "Classificação por município e ciclo Prodes, agregada por ano", "Cruzamento por imóvel individual"),
]


def salvar(df: pd.DataFrame, nome: str) -> None:
    df = df.reset_index(drop=True).copy()
    for c in df.columns:
        if pd.api.types.is_integer_dtype(df[c]):
            df[c] = df[c].astype("int64")
        elif pd.api.types.is_float_dtype(df[c]):
            df[c] = df[c].astype("float64")
        else:
            df[c] = df[c].astype("string").astype(object)
    caminho = DESTINO / f"{nome}.parquet"
    df.to_parquet(caminho, index=False, compression="snappy", engine="pyarrow")
    tqdm.write(f"{nome}.parquet: {len(df):,} linhas, {caminho.stat().st_size / 1024:,.0f} KB")


def mart(area: str, view: str, columns: list[str] | None = None) -> pd.DataFrame:
    return pd.read_parquet(OURO / "marts" / area / f"{view}.parquet", columns=columns)


def num(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    return df.astype(dict.fromkeys(cols, "float64"))


def fundo_mapa(geo: gpd.GeoDataFrame) -> None:
    largura = 1600
    altura = round(largura * (LAT_MAX - LAT_MIN) / (LON_MAX - LON_MIN))
    fig = plt.figure(figsize=(largura / 100, altura / 100), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(LON_MIN, LON_MAX)
    ax.set_ylim(LAT_MIN, LAT_MAX)
    ax.axis("off")
    fig.patch.set_facecolor("#EEF2EC")
    geo.plot(ax=ax, color="#FFFFFF", edgecolor="#C9D3C6", linewidth=0.35)
    geo.dissolve().boundary.plot(ax=ax, color="#8FA394", linewidth=0.9)
    fig.savefig(DESTINO / "mapa_fundo.png", dpi=100, facecolor=fig.get_facecolor())
    plt.close(fig)
    tqdm.write(f"mapa_fundo.png: {largura}x{altura}")


inicio = time.perf_counter()
etapas = tqdm(total=10, desc="Power BI · views Parquet", unit="etapa")

geo = gpd.read_file(GEO / "municipios.geojson")
geo["id_municipio"] = geo["id_municipio"].astype(str)
eq = geo.to_crs(5880)
cent = eq.centroid.to_crs(4326)
geo_attr = pd.DataFrame({
    "id_municipio": geo["id_municipio"],
    "lat": cent.y.round(5),
    "lon": cent.x.round(5),
})
etapas.update()

chave = ["id_municipio", "ano"]
m = mart("exposicao", "fato_municipio_ano", [
    *chave, "definicao", "ano_prodes_ref", "valor_nominal", "valor_exposto",
])
if m.duplicated([*chave, "definicao", "ano_prodes_ref"]).any():
    raise ValueError("Chave município, ano, ciclo e definição duplicada na ouro")
m = m.groupby([*chave, "definicao"], as_index=False)[["valor_nominal", "valor_exposto"]].sum()
base = m[m["definicao"] == "A-área"][chave + ["valor_nominal"]]
contratos_municipio_ano = pd.read_parquet(
    OURO / "credito_mun_ano.parquet",
    columns=[*chave, "contratos"],
    filters=[("total_finalidades", "==", True)],
)
base = base.merge(contratos_municipio_ano, on=chave, how="left", validate="one_to_one")
if base["contratos"].isna().any():
    raise ValueError("Contratos por município e ano ausentes na ouro")
exp = m.pivot(index=chave, columns="definicao", values="valor_exposto").rename(columns=COD_COLUNA)
vw = base.join(exp[list(COD_COLUNA.values())], on=chave, validate="one_to_one")
if vw[list(COD_COLUNA.values())].isna().any().any() or len(vw) != len(exp):
    raise ValueError("As definições não cobrem os mesmos pares município-ano")
vw = num(vw, ["valor_nominal", *COD_COLUNA.values()])
vw["contratos"] = vw["contratos"].astype("int64")
salvar(vw.sort_values(chave), "vw_municipio_ano")
etapas.update()

mun = mart("dim", "municipio", ["id_municipio", "nome_municipio", "sigla_uf", "area_municipio_km2"])
mun = mun.merge(geo_attr, on="id_municipio", how="left", validate="one_to_one")
mun = mun.rename(columns={"nome_municipio": "municipio", "sigla_uf": "uf", "area_municipio_km2": "area_km2"})
mun["area_km2"] = mun["area_km2"].astype(float)
mun["rotulo"] = mun["municipio"] + " (" + mun["uf"] + ")"
salvar(mun.sort_values("id_municipio"), "dim_municipio")
etapas.update()

anos = mart("dim", "ano", ["ano", "periodo"]).sort_values("ano")
anos["periodo"] = anos["periodo"].str.replace("-", "–")
salvar(anos, "dim_ano")
defs = mart("dim", "definicao", ["definicao", "descricao"]).rename(columns={"definicao": "codigo", "descricao": "regra"})
defs["nome"] = defs["codigo"].map(ROTULOS)
defs["ordem"] = defs["codigo"].map({codigo: ordem for ordem, codigo in enumerate(ROTULOS, 1)})
salvar(defs[["codigo", "nome", "regra", "ordem"]].sort_values("ordem"), "dim_definicao")
etapas.update()

r = mart("exposicao", "recortes")
r = num(r, ["valor_nominal", "valor_exposto"])
for dim in ("finalidade", "porte", "instituicao"):
    x = r[r["dimensao"] == dim][["definicao", "ano", "categoria", "valor_nominal", "valor_exposto"]]
    salvar(x.sort_values(["definicao", "ano", "categoria"]), f"vw_{dim}")
etapas.update()

h = pd.read_parquet(GEO / "prodes_h3.parquet", filters=[("res", "==", 3)])
h = h[h["ano_prodes"].between(2013, 2023)]
h = h.rename(columns={"ano_prodes": "ano", "area_celula_km2": "area_km2"})[
    ["h3_cell", "ano", "desmate_km2", "area_km2", "n_poligonos", "lat", "lon"]
]
salvar(h.sort_values(["ano", "h3_cell"]), "vw_prodes_h3")
etapas.update()

u = mart("cobertura", "uf_ano")
a = u.groupby("ano", as_index=False)[["mdcr_amazonia_legal", "ouro"]].sum()
a["perda_cobertura"] = a["mdcr_amazonia_legal"] - a["ouro"]
a["cobertura_ouro_pct"] = 100 * a["ouro"] / a["mdcr_amazonia_legal"]
contagem = pd.read_parquet(
    OURO / "cobertura.parquet",
    columns=["ano", "contratos_no_universo"],
    filters=[("dimensao", "==", "total")],
).rename(columns={"contratos_no_universo": "contratos_distintos"})
contratos_por_ano = contagem.loc[contagem["ano"].notna()].astype({"ano": "int64"})
total_distinto = contagem.loc[contagem["ano"].isna(), "contratos_distintos"].item()
if contratos_por_ano["contratos_distintos"].sum() != total_distinto:
    raise ValueError("A contagem distinta anual não soma o total do período")
a = a.merge(contratos_por_ano, on="ano", how="left", validate="one_to_one")
if a["contratos_distintos"].isna().any():
    raise ValueError("Contagem de contratos distintos ausente para um ano da MDCR")
salvar(a, "vw_conc_ano")
f = mart("cobertura", "fonte").sort_values(["perda_cobertura", "id_fonte_recurso"], ascending=[False, True]).head(8)
f["fonte"] = f["descricao"].str.split(" - ").str[0].str.title()
f["ordem"] = range(1, len(f) + 1)
salvar(f[["ordem", "id_fonte_recurso", "fonte", "ouro", "perda_cobertura", "cobertura_ouro_pct"]], "vw_conc_fonte")
salvar(u[["ano", "sigla_uf", "mdcr_amazonia_legal", "ouro", "cobertura_ouro_pct"]].sort_values(["ano", "sigla_uf"]), "vw_conc_uf_ano")
conc = OURO / "conciliacao"
e = pd.read_csv(conc / "exposicao.csv")
e = e[pd.to_numeric(e["ano"], errors="coerce").notna()].copy()
e["ano"] = e["ano"].astype(float).astype(int)
e["base"] = e["base"].map({"mdcr_amazonia_legal": "Crédito completo (MDCR)", "ouro": "Camada ouro"}).fillna(e["base"])
salvar(e[["base", "ano", "valor", "valor_exposto", "exposto_pct"]].sort_values(["base", "ano"]), "vw_conc_exposicao")
etapas.update()

salvar(pd.DataFrame(CPI_BASELINE, columns=["ordem", "referencia", "valor_pct", "grupo"]), "ref_cpi_baseline")
salvar(pd.DataFrame(CPI_DIFERENCAS, columns=["ordem", "dimensao", "este_painel", "referencia_cpi"]), "ref_cpi_diferencas")
etapas.update()

fundo_mapa(geo)
etapas.update()

# Conferência dos totais que o painel mostra (2013–2023)
tot = vw["valor_nominal"].sum()
for cod, coluna in COD_COLUNA.items():
    tqdm.write(f"exposição {cod}: {vw[coluna].sum() / tot * 100:.2f}%")
tqdm.write(f"crédito: R$ {tot / 1e9:.1f} bi · municípios: {vw['id_municipio'].nunique()}")
total_kb = sum(p.stat().st_size for p in DESTINO.glob("*.parquet")) / 1024
tqdm.write(f"views: {total_kb:,.0f} KB no total · {time.perf_counter() - inicio:.1f} s")
etapas.update()
etapas.close()
