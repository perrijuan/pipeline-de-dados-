"""Gráficos interativos (Plotly) com estética de gramática de gráficos, no lugar das imagens plotnine."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

import dados as d

DARK, TEAL, NAVY, MUTED, CANVAS, CINZA = "#122517", "#00C2A8", "#0E3058", "#5C7F66", "#F9FBF3", "#B8C2BB"
FONTE = "Fonte: Sicor/BCB e Prodes/INPE via Base dos Dados (camada ouro" + (", mock)" if d.USANDO_MOCK else ")")


def _layout(fig: go.Figure, titulo: str, nota: str, y_titulo: str = "", altura: int = 360) -> go.Figure:
    fig.update_layout(
        title=dict(text=f"<b>{titulo}</b>", x=0.01, font=dict(size=15, color=DARK)),
        template="plotly_white", height=altura, plot_bgcolor=CANVAS, paper_bgcolor="white",
        font=dict(family="Red Hat Text, sans-serif", color=DARK), margin=dict(l=60, r=20, t=50, b=110),
        legend=dict(orientation="h", y=-0.15, yanchor="top", x=0), hovermode="x unified",
        annotations=[dict(text=f"{FONTE}. {nota}", xref="paper", yref="paper", x=0, y=-0.27, yanchor="top",
                          showarrow=False, font=dict(size=10, color=MUTED), xanchor="left")],
    )
    fig.update_layout(yaxis_title=y_titulo)
    fig.update_yaxes(gridcolor="#E3E8E1")
    fig.update_xaxes(gridcolor="#E3E8E1")
    return fig


def credito_por_ano(df: pd.DataFrame) -> go.Figure:
    s = df.groupby("ano", as_index=False).agg(nominal=("valor_nominal", "sum"), real=("valor_real_jul2024", "sum"))
    fig = go.Figure()
    fig.add_bar(x=s["ano"], y=s["nominal"] / 1e9, name="Nominal", marker_color=NAVY, hovertemplate="R$ %{y:.1f} bi")
    if not d.USANDO_MOCK:
        nota = "Valores nominais."
    else:
        fig.add_scatter(x=s["ano"], y=s["real"] / 1e9, name="Preços de jul/2024", mode="lines+markers", line=dict(color=TEAL, width=3), hovertemplate="R$ %{y:.1f} bi")
        nota = "Nominal e a preços de jul/2024."
    return _layout(fig, "Quanto crédito foi contratado por ano", nota, "R$ bilhões")


def exposicao_por_ano(serie: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    cores = [TEAL, NAVY, MUTED]
    for cor, k in zip(cores, ["area", "limiar", "sensibilidade"]):
        if k in serie.columns and k in d.DEFINICOES:
            fig.add_scatter(x=serie["ano"], y=serie[k], name=d.DEFINICOES[k]["curto"], mode="lines+markers", line=dict(color=cor, width=3), hovertemplate="%{y:.1f}%")
    fig.update_yaxes(range=[0, 100], ticksuffix="%")
    return _layout(fig, "Parcela do crédito em municípios com desmatamento recente", "Município-ano; leitura descritiva.", "% do crédito")


def exposicao_por_uf(df: pd.DataFrame, definicao: str) -> go.Figure:
    t = df.assign(exp=d.vexp(df, definicao).values, per=lambda x: x["ano"].map(lambda a: "2013 a 2017" if a <= 2017 else "2018 a 2023"))
    g = t.groupby(["sigla_uf", "per"], as_index=False).agg(v=("valor_nominal", "sum"), e=("exp", "sum"))
    g["taxa"] = g["e"] / g["v"] * 100
    fig = go.Figure()
    for per, cor in [("2013 a 2017", CINZA), ("2018 a 2023", TEAL)]:
        x = g[g["per"] == per].sort_values("sigla_uf")
        fig.add_bar(x=x["sigla_uf"], y=x["taxa"], name=per, marker_color=cor, hovertemplate="%{y:.1f}%")
    fig.update_yaxes(range=[0, 100], ticksuffix="%")
    fig.update_layout(barmode="group")
    return _layout(fig, "Parcela exposta por UF entre os dois períodos", f"Regra: {d.DEFINICOES[definicao]['curto']}.", "% do crédito da UF")


def baseline_case(taxa_recorte: float, definicao: str) -> go.Figure:
    linhas = [
        ("CPI · gleba, desmate 2020 a 2023", 7.0, CINZA),
        ("CPI · imóvel, desmate 2020 a 2023", 17.0, CINZA),
        ("CPI · imóvel, desmate desde 2009", 36.0, CINZA),
        ("MDCR completa · município, regra de área", 73.8, NAVY),
        ("Este recorte · município, " + d.DEFINICOES[definicao]["curto"], taxa_recorte, TEAL),
    ]
    fig = go.Figure(go.Bar(y=[l[0] for l in linhas], x=[l[1] for l in linhas], orientation="h", marker_color=[l[2] for l in linhas],
                           text=[f"{l[1]:.1f}%".replace(".", ",") for l in linhas], textposition="outside", hovertemplate="%{x:.1f}%<extra></extra>"))
    fig.update_xaxes(range=[0, 110], ticksuffix="%")
    fig.update_layout(hovermode="closest")
    return _layout(fig, "Baseline do case (CPI) frente ao painel", "Não diretamente comparável: CPI mede imóvel/gleba; o painel mede município-ano (teto territorial).", "", 380)


def cobertura_por_ano(cob: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_bar(x=cob["ano"], y=cob["valor_no_universo"] / 1e9, name="Na ouro (com município)", marker_color=TEAL, hovertemplate="R$ %{y:.1f} bi")
    fig.add_bar(x=cob["ano"], y=cob["valor_sem_municipio"] / 1e9, name="Fora da ouro (sem município no Sicor)", marker_color=CINZA, hovertemplate="R$ %{y:.1f} bi")
    fig.add_scatter(x=cob["ano"], y=cob["cobertura_pct"], name="Cobertura (% em R$)", yaxis="y2", mode="lines+markers+text",
                    text=[f"{v:.1f}%".replace(".", ",") for v in cob["cobertura_pct"]], textposition="top center", line=dict(color=DARK, width=3), hovertemplate="%{y:.1f}%")
    fig.update_layout(barmode="stack", yaxis2=dict(title="Cobertura (%)", overlaying="y", side="right", range=[0, 100],
                    tickvals=[0, 25, 50, 75, 100], ticksuffix="%", showgrid=False))
    return _layout(fig, "Quanto do crédito das nove UFs a camada ouro enxerga em cada ano", "Conciliação com a MDCR (todas as fontes de recurso).", "R$ bilhões", 420)


def cobertura_por_uf(c: pd.DataFrame) -> go.Figure:
    p = c.pivot_table(index="categoria", columns="ano", values="cobertura_pct")
    fig = go.Figure(go.Heatmap(z=p.values, x=p.columns, y=p.index, colorscale=[[0, "#FFFFFF"], [1, TEAL]], zmin=0, zmax=100,
                               text=p.round(0).values, texttemplate="%{text:.0f}", hovertemplate="%{y} %{x}: %{z:.1f}%<extra></extra>", colorbar=dict(ticksuffix="%")))
    fig.update_layout(hovermode="closest")
    return _layout(fig, "Cobertura da ouro por UF e ano", "% do valor da MDCR com município identificado.", "", 380)


def mdcr_vs_ouro(a: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_scatter(x=a["ano"], y=a["mdcr_amazonia_legal"] / 1e9, name="MDCR · Banco Central (todo o crédito)", mode="lines+markers", line=dict(color=NAVY, width=3), hovertemplate="R$ %{y:.1f} bi")
    fig.add_scatter(x=a["ano"], y=a["ouro"] / 1e9, name="Camada ouro", mode="lines+markers", line=dict(color=TEAL, width=3), fill="tozeroy", hovertemplate="R$ %{y:.1f} bi")
    fig.add_scatter(x=a["ano"], y=a["cobertura_ouro_pct"], name="Cobertura (% em R$)", yaxis="y2", mode="lines+markers+text", text=[f"{v:.1f}%".replace(".", ",") for v in a["cobertura_ouro_pct"]], textposition="top center", line=dict(color=DARK, dash="dot"), hovertemplate="%{y:.1f}%")
    fig.update_layout(yaxis2=dict(title="Cobertura (%)", overlaying="y", side="right", range=[0, 100],
                    tickvals=[0, 25, 50, 75, 100], ticksuffix="%", showgrid=False))
    return _layout(fig, "Prova 1 e 2 · Ouro contra a MDCR do Banco Central, ano a ano", "MDCR bate com o Sicor (prata) em 99,88%; municípios da Amazônia Legal.", "R$ bilhões", 420)


def perda_por_fonte(f: pd.DataFrame) -> go.Figure:
    f = f.head(8).iloc[::-1]
    rot = f["descricao"].str.split(" - ").str[0].str.title()
    fig = go.Figure()
    fig.add_bar(y=rot, x=f["ouro"] / 1e9, name="Na ouro", orientation="h", marker_color=TEAL, hovertemplate="R$ %{x:.1f} bi")
    fig.add_bar(y=rot, x=f["perda_cobertura"] / 1e9, name="Fora da ouro (sem município)", orientation="h", marker_color=CINZA, customdata=f["cobertura_ouro_pct"], hovertemplate="R$ %{x:.1f} bi · cobertura %{customdata:.1f}%")
    fig.update_layout(barmode="stack", hovermode="closest")
    return _layout(fig, "Prova 3 · Por que cai: a perda vem das fontes de mercado", "LCA, obrigatórios e recursos livres somam 99,9% da perda; equalizadas e fundos ficam perto de 100%.", "", 420)


def cobertura_uf_mdcr(u: pd.DataFrame) -> go.Figure:
    p = u.pivot_table(index="sigla_uf", columns="ano", values="cobertura_ouro_pct")
    fig = go.Figure(go.Heatmap(z=p.values, x=p.columns, y=p.index, colorscale=[[0, "#FFFFFF"], [1, TEAL]], zmin=0, zmax=100, text=p.round(0).values, texttemplate="%{text:.0f}", hovertemplate="%{y} %{x}: %{z:.1f}%<extra></extra>", colorbar=dict(ticksuffix="%")))
    fig.update_layout(hovermode="closest")
    return _layout(fig, "Prova 4 · Onde: cobertura por UF e ano", "% do crédito da MDCR que a ouro enxerga.", "", 380)


def exposicao_bases(e: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    nomes = {"mdcr_amazonia_legal": ("Crédito completo (MDCR)", NAVY), "ouro": ("Camada ouro", TEAL)}
    e = e[pd.to_numeric(e["ano"], errors="coerce").notna()].copy()
    e["ano"] = e["ano"].astype(float).astype(int)
    for b, x in e.groupby("base"):
        n, c = nomes.get(b, (b, MUTED))
        fig.add_scatter(x=x["ano"].astype(int), y=x["exposto_pct"], name=n, mode="lines+markers", line=dict(color=c, width=3), hovertemplate="%{y:.1f}%")
    fig.update_yaxes(range=[0, 100], ticksuffix="%")
    return _layout(fig, "Prova 5 · A resposta se mantém: exposição na ouro e no crédito completo", "Regra de área; período: 76,2% na ouro e 73,8% na MDCR completa.", "% exposto", 380)
