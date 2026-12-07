"""Exporta a camada ouro do painel (app/dados) como views Parquet leves para o Power BI.

Uso: python powerbi/scripts/exportar_dados.py app/dados powerbi/dados

Mesmo recorte do Dash (app/dados_real.py): linhas com ano e municípios presentes no
GeoJSON. Valores nominais em R$. Sem IA e sem notícias.

Por que views em Parquet:
- vw_municipio_ano é larga: uma linha por município-ano com o exposto das 4 definições
  em colunas (8,5 mil linhas em vez de 34 mil no formato longo);
- tipos gravados no arquivo (sem conversão de texto na carga), compressão snappy e
  só as colunas que o relatório usa;
- a linha do tempo (dim_ano) filtra todas as views por relação, sem recálculo fora do modelo.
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

ORIGEM = Path(sys.argv[1])
DESTINO = Path(sys.argv[2])
DESTINO.mkdir(parents=True, exist_ok=True)
for antigo in DESTINO.glob("*.csv"):  # formato anterior, substituído pelo Parquet
    antigo.unlink()

# Extensão fixa do mapa (graus). A mesma vale para o fundo e para os eixos dos gráficos de dispersão.
LON_MIN, LON_MAX, LAT_MIN, LAT_MAX = -74.2, -43.8, -18.2, 5.4
COD_COLUNA = {"A-área": "exposto_a_area", "A": "exposto_a", "B": "exposto_b", "A-Amz": "exposto_a_amz"}

DEFINICOES = [
    ("A-área", "A-área · desmate > 1 km² por 1.000 km²", "Desmatamento no ano superior a 1 km² por 1.000 km² de área do município (definição principal)", 1),
    ("A", "A · desmate > 1 km² no ano", "Desmatamento no ano superior a 1 km² no município", 2),
    ("B", "B · desmate > 1 km² em 3 anos", "Desmatamento acima de 1 km² na janela dos 3 anos anteriores", 3),
    ("A-Amz", "A-Amz · só bioma Amazônia", "Desmatamento no ano superior a 1 km² apenas no bioma Amazônia", 4),
]

CPI_BASELINE = [
    (1, "CPI · gleba, desmate 2020 a 2023", 7.0, "CPI"),
    (2, "CPI · imóvel, desmate 2020 a 2023", 17.0, "CPI"),
    (3, "CPI · imóvel, desmate desde 2009", 36.0, "CPI"),
    (4, "MDCR completa · município, regra de área", 73.8, "MDCR"),
    (5, "Este recorte · município, definição ativa", None, "Painel"),
]

CPI_DIFERENCAS = [
    (1, "Universo do crédito", "Crédito com recursos equalizados e de fundos constitucionais (fontes de mercado ficam sem município no Sicor; 43,8% em R$ e 43,3% em parcelas)", "Apenas crédito rural subsidiado (equalizado)"),
    (2, "Unidade espacial", "Município da Amazônia Legal (todo o crédito do município entra quando o limite é superado)", "Imóvel rural (CAR) cruzado individualmente com polígonos"),
    (3, "Período", "Recorte agregado 2020 a 2023", "2020 a 2024 (com sub-recorte de desmate recente 2020 a 2023 em 17%)"),
    (4, "Definição de desmatamento", "Incremento anual do Prodes por município (A-área, A, B ou A-Amz)", "17% com desmate recente (2020–2023) e 36% acumulado desde 2009"),
    (5, "Agregação", "Exposição municipal binária por ano (robustez MDCR completa: 73,8% vs 76,2% na ouro)", "Cruzamento por imóvel individual"),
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


def num(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    for c in cols:
        df[c] = pd.to_numeric(df[c].astype(str), errors="coerce").astype(float)
    return df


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

geo = gpd.read_file(ORIGEM / "municipios.geojson")
geo["id_municipio"] = geo["id_municipio"].astype(str)
eq = geo.to_crs(5880)
cent = eq.centroid.to_crs(4326)
geo_attr = pd.DataFrame({
    "id_municipio": geo["id_municipio"],
    "lat": cent.y.round(5),
    "lon": cent.x.round(5),
    "area_km2": (eq.area / 1e6).round(2),
})
etapas.update()

m = pd.read_parquet(ORIGEM / "mapa_municipio.parquet")
m = m[m["ano"].notna()].copy()
m["ano"] = m["ano"].astype(int)
m["id_municipio"] = m["id_municipio"].astype(str)
m = num(m, ["valor_nominal", "valor_exposto"])
m = m[m["id_municipio"].isin(geo_attr["id_municipio"])]
chave = ["id_municipio", "ano"]
assert not m.duplicated(chave + ["definicao"]).any(), "chave duplicada na ouro"
base = m[m["definicao"] == "A-área"][chave + ["valor_nominal", "contratos"]]
exp = m.pivot_table(index=chave, columns="definicao", values="valor_exposto", aggfunc="sum").rename(columns=COD_COLUNA).reset_index()
vw = base.merge(exp, on=chave, how="left", validate="one_to_one")
for c in COD_COLUNA.values():
    vw[c] = vw[c].fillna(0.0)
salvar(vw.sort_values(chave), "vw_municipio_ano")
etapas.update()

mun = (
    m[["id_municipio", "nome_municipio", "sigla_uf"]].drop_duplicates("id_municipio")
    .merge(geo_attr, on="id_municipio", how="left")
    .rename(columns={"nome_municipio": "municipio", "sigla_uf": "uf"})
)
mun["rotulo"] = mun["municipio"] + " (" + mun["uf"] + ")"
salvar(mun.sort_values("id_municipio"), "dim_municipio")
etapas.update()

anos = pd.DataFrame({"ano": range(2013, 2024)})
anos["periodo"] = anos["ano"].map(lambda a: "2013–2017" if a <= 2017 else "2018–2023")
salvar(anos, "dim_ano")
salvar(pd.DataFrame(DEFINICOES, columns=["codigo", "nome", "regra", "ordem"]), "dim_definicao")
etapas.update()

r = pd.read_parquet(ORIGEM / "recortes.parquet")
r = r[r["ano"].notna()].copy()
r["ano"] = r["ano"].astype(int)
r = num(r, ["valor_nominal", "valor_exposto"])
for dim, nome in [("finalidade", "vw_finalidade"), ("porte", "vw_porte"), ("instituição", "vw_instituicao")]:
    x = r[r["dimensao"] == dim][["definicao", "ano", "categoria", "valor_nominal", "valor_exposto", "parcelas"]]
    salvar(x.sort_values(["definicao", "ano", "categoria"]), nome)
etapas.update()

h = pd.read_parquet(ORIGEM / "prodes_h3.parquet", filters=[("res", "==", 3)])
h = h[h["ano_prodes"].between(2013, 2023)]
h = h.rename(columns={"ano_prodes": "ano", "area_celula_km2": "area_km2"})[
    ["h3_cell", "ano", "desmate_km2", "area_km2", "n_poligonos", "lat", "lon"]
]
salvar(h.sort_values(["ano", "h3_cell"]), "vw_prodes_h3")
etapas.update()

conc = ORIGEM / "conciliacao"
a = pd.read_csv(conc / "ano.csv")
a = a[pd.to_numeric(a["ano"], errors="coerce").notna()].copy()
a["ano"] = a["ano"].astype(float).astype(int)
salvar(a[["ano", "mdcr_amazonia_legal", "ouro", "perda_cobertura", "cobertura_ouro_pct"]], "vw_conc_ano")
f = pd.read_csv(conc / "fonte.csv", dtype={"id_fonte_recurso": str}).sort_values("perda_cobertura", ascending=False).head(8)
f["fonte"] = f["descricao"].str.split(" - ").str[0].str.title()
f["ordem"] = range(1, len(f) + 1)
salvar(f[["ordem", "id_fonte_recurso", "fonte", "ouro", "perda_cobertura", "cobertura_ouro_pct"]], "vw_conc_fonte")
u = pd.read_csv(conc / "uf_ano.csv")
u = u[pd.to_numeric(u["ano"], errors="coerce").notna()].copy()
u["ano"] = u["ano"].astype(float).astype(int)
salvar(u[["ano", "sigla_uf", "mdcr_amazonia_legal", "ouro", "cobertura_ouro_pct"]], "vw_conc_uf_ano")
e = pd.read_csv(conc / "exposicao.csv")
e = e[pd.to_numeric(e["ano"], errors="coerce").notna()].copy()
e["ano"] = e["ano"].astype(float).astype(int)
e["base"] = e["base"].map({"mdcr_amazonia_legal": "Crédito completo (MDCR)", "ouro": "Camada ouro"}).fillna(e["base"])
salvar(e[["base", "ano", "valor", "valor_exposto", "exposto_pct"]], "vw_conc_exposicao")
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
