"""Painel interativo PS Impacta · Layout principal em Plotly Dash com textura geométrica e mapas separados.

- Cabeçalho com textura geométrica das folhas e logo extraído do PDF de referência
- Aba 1 com dois mapas lado a lado: Municípios (Sicor · principal) e Grade H3 (Prodes · desmatamento, não crédito)
- Leitura analítica auditável por regra + bloco experimental de IA (RAG) recolhido por padrão
"""
from __future__ import annotations

import json
import os
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import Dash, Input, Output, State, dcc, html, dash_table
import dash_bootstrap_components as dbc

import dados as d
import noticias
import graficos_gg as gg
import tema
from functools import lru_cache
try:
    import rag_gemini as rag
except Exception:
    rag = None

IMP_DARK = "#122517"
IMP_TEAL = "#00C2A8"
IMP_TEAL_DARK = "#008B78"
IMP_NAVY = "#0E3058"
IMP_MUTED = "#5A655D"
IMP_BORDER = "#DCE5D8"

app = Dash(
    __name__,
    external_stylesheets=[
        dbc.themes.BOOTSTRAP,
        "https://fonts.googleapis.com/css2?family=Red+Hat+Display:wght@600;700;900&family=Red+Hat+Text:wght@400;500;600;700&display=swap",
    ],
    title="Impacta · Crédito Rural e Desmatamento",
    suppress_callback_exceptions=True,
)
server = app.server


def _kpi_card(titulo: str, valor: str, subtitulo: str, cor_barra: str = IMP_TEAL, spark_fig=None):
    corpo = [
        html.Div(titulo, style={"fontSize": "10px", "fontWeight": "700", "color": "var(--impacta-muted)", "letterSpacing": "0.05em"}),
        html.Div(valor, style={"fontFamily": "'Red Hat Display', sans-serif", "fontSize": "22px", "fontWeight": "700", "color": "var(--impacta-heading)", "lineHeight": "1.15", "marginTop": "2px"}),
        html.Div(subtitulo, style={"fontSize": "11px", "color": "var(--impacta-muted)", "marginTop": "2px"}),
    ]
    if spark_fig is not None:
        corpo.append(dcc.Graph(figure=spark_fig, config={"displayModeBar": False}, style={"marginTop": "2px"}))
    return html.Div(
        [
            html.Div(corpo, className="flex-grow-1 p-2 px-3"),
            html.Div(style={"width": "8px", "backgroundColor": cor_barra, "borderRadius": "0 8px 8px 0"}),
        ],
        className="d-flex bg-white h-100",
        style={"border": "1px solid var(--impacta-border)", "borderRadius": "8px"},
    )


def _fig_sparkline(serie: pd.DataFrame):
    fig = go.Figure(
        go.Scatter(
            x=serie["ano"],
            y=serie["credito"] / 1e9,
            mode="lines",
            line=dict(color=IMP_TEAL_DARK, width=2),
            fill="tozeroy",
            fillcolor="rgba(0,194,168,0.14)",
            hovertemplate="%{x}: R$ %{y:.1f} bi<extra></extra>",
        )
    )
    fig.update_layout(
        height=32,
        margin=dict(l=0, r=0, t=2, b=2),
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def _fig_mapa_municipios(mun: pd.DataFrame, sel_id: str | None):
    """Plot 1: Mapa municipal do Sicor (unidade principal do crédito)."""
    fig = go.Figure()
    if not mun.empty:
        max_exp = max(float(mun["exposto"].max()), 1.0)
        sizes = 7.0 + 17.0 * np.sqrt(mun["exposto"] / max_exp)
        fig.add_trace(
            go.Scattermap(
                lat=mun["lat"],
                lon=mun["lon"],
                mode="markers",
                marker=dict(
                    size=sizes,
                    color=mun["taxa_exp_mun_pct"],
                    colorscale=[[0, "#D9EFEA"], [0.35, "#00C2A8"], [0.7, "#0E3058"], [1, "#122517"]],
                    cmin=0,
                    cmax=100,
                    opacity=0.92,
                ),
                customdata=np.stack(
                    [
                        mun["id_municipio"],
                        mun["nome_municipio"],
                        mun["sigla_uf"],
                        mun["exposto"].map(d.brl),
                        mun["valor_nominal"].map(d.brl),
                        mun["taxa_exp_mun_pct"].map(d.pct),
                        mun["participacao_exp_pct"].map(d.pct),
                    ],
                    axis=-1,
                ),
                hovertemplate=(
                    "<b>%{customdata[1]} (%{customdata[2]})</b><br>"
                    "Crédito exposto: %{customdata[3]}<br>"
                    "Crédito total no município: %{customdata[4]}<br>"
                    "Taxa exposta no município: %{customdata[5]}<br>"
                    "Participação no total exposto: %{customdata[6]}<extra></extra>"
                ),
                showlegend=False,
            )
        )
        sel_rows = mun[mun["id_municipio"] == sel_id] if sel_id else mun.head(1)
        if not sel_rows.empty:
            s = sel_rows.iloc[0]
            fig.add_trace(
                go.Scattermap(
                    lat=[s["lat"]],
                    lon=[s["lon"]],
                    mode="markers",
                    marker=dict(size=24, color=IMP_TEAL, opacity=0.95),
                    hoverinfo="skip",
                    showlegend=False,
                )
            )
    fig.update_layout(
        map=dict(style="carto-positron", uirevision="mapa", center=dict(lat=-6.2, lon=-57.8), zoom=3.55),
        height=430,
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def _fig_mapa_h3(mun: pd.DataFrame, metrica: str = "desmate", res_h3: int = 3, sel_id: str | None = None):
    """Plot 2: Grade H3 (Prodes) separada para desmatamento e intensidade territorial (não crédito)."""
    fig = go.Figure()
    if not mun.empty:
        import h3
        gdf = d.camada_h3_prodes(mun, res=res_h3).copy()
        m2 = mun.copy()
        m2["h3_cell"] = [h3.latlng_to_cell(lat, lon, res_h3) for lat, lon in zip(m2["lat"], m2["lon"])]
        m2["desmate_por_1000"] = m2["desmate_medio_km2"] / 10.0
        agg = (
            m2.groupby("h3_cell", as_index=False)
            .agg(
                desmate_por_1000=("desmate_por_1000", "mean"),
                n_municipios=("id_municipio", "count"),
            )
        )
        gdf = gdf.merge(agg, on="h3_cell", how="left").fillna(0.0)
        if not d.USANDO_MOCK and d._real.tem_prodes_h3():
            gdf = d._real.prodes_h3(int(res_h3))
        geojson_dict = json.loads(gdf[["h3_cell", "geometry"]].to_json())
        for i, feat in enumerate(geojson_dict["features"]):
            feat["id"] = gdf.iloc[i]["h3_cell"]

        cfg = {
            "desmate": ("desmate_km2", "Desmate médio (km²)", "%{z:.1f} km²"),
            "taxa_desmate": ("desmate_por_1000", "km² / 1.000 km²", "%{z:.2f}"),
            "n_mun": ("n_municipios", "Municípios na célula" if d.USANDO_MOCK else "Polígonos Prodes (2013 a 2023)", "%{z:.0f}"),
        }
        col, titulo_leg, fmt = cfg.get(metrica, cfg["desmate"])
        fig.add_trace(
            go.Choroplethmap(
                geojson=geojson_dict,
                locations=gdf["h3_cell"],
                z=gdf[col],
                colorscale=[[0, "#E6F7F4"], [0.45, "#00C2A8"], [0.78, "#0E3058"], [1, "#122517"]],
                marker_opacity=0.82,
                marker_line_width=0.9,
                marker_line_color="#FFFFFF",
                colorbar=dict(title=dict(text=titulo_leg, font=dict(size=10)), thickness=10, len=0.6, x=0.98),
                customdata=np.stack([gdf["n_municipios"], gdf["desmate_km2"], gdf["desmate_por_1000"]], axis=-1),
                hovertemplate=(
                    "<b>Hexágono H3 %{location}</b><br>"
                    f"{titulo_leg}: {fmt}<br>"
                    "Municípios na célula: %{customdata[0]:.0f}<br>"
                    "Desmate médio: %{customdata[1]:.1f} km² · Relativo: %{customdata[2]:.2f} km²/1.000 km²<extra></extra>"
                ),
            )
        )
        sel_rows = mun[mun["id_municipio"] == sel_id] if sel_id else mun.head(1)
        if not sel_rows.empty:
            s = sel_rows.iloc[0]
            fig.add_trace(
                go.Scattermap(
                    lat=[s["lat"]],
                    lon=[s["lon"]],
                    mode="markers",
                    marker=dict(size=14, color="#D9F99D", opacity=0.95),
                    hoverinfo="skip",
                    showlegend=False,
                )
            )
    fig.update_layout(
        map=dict(style="carto-positron", uirevision="mapa", center=dict(lat=-6.2, lon=-57.8), zoom=3.55),
        height=430,
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def _fig_mapa_periodo(mun: pd.DataFrame, max_exp: float):
    fig = go.Figure()
    if not mun.empty:
        sizes = 6.0 + 17.0 * np.sqrt(mun["exposto"] / max(max_exp, 1.0))
        fig.add_trace(
            go.Scattermap(
                lat=mun["lat"],
                lon=mun["lon"],
                mode="markers",
                marker=dict(
                    size=sizes,
                    color=mun["taxa_exp_mun_pct"],
                    colorscale=[[0, "#D9EFEA"], [0.35, "#00C2A8"], [0.7, "#0E3058"], [1, "#122517"]],
                    cmin=0,
                    cmax=100,
                    opacity=0.9,
                ),
                customdata=np.stack(
                    [mun["nome_municipio"], mun["sigla_uf"], mun["exposto"].map(d.brl), mun["taxa_exp_mun_pct"].map(d.pct)],
                    axis=-1,
                ),
                hovertemplate="<b>%{customdata[0]} (%{customdata[1]})</b><br>Exposto: %{customdata[2]}<br>Taxa no mun.: %{customdata[3]}<extra></extra>",
                showlegend=False,
            )
        )
    fig.update_layout(
        map=dict(style="carto-positron", uirevision="mapa", center=dict(lat=-6.2, lon=-57.8), zoom=3.6),
        height=340,
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def _fig_serie_anual(serie: pd.DataFrame):
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=serie["ano"],
            y=serie["credito"] / 1e9,
            name="Crédito total (R$ bi)",
            marker_color="#D7E6DF",
            yaxis="y",
            hovertemplate="%{x}: R$ %{y:.1f} bi<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=serie["ano"],
            y=serie["area"],
            name=d.DEFINICOES["area"]["curto"],
            mode="lines+markers",
            line=dict(color=IMP_TEAL_DARK, width=3),
            yaxis="y2",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=serie["ano"],
            y=serie["limiar"],
            name=d.DEFINICOES["limiar"]["curto"],
            mode="lines+markers",
            line=dict(color=IMP_NAVY, width=2.5, dash="dash"),
            yaxis="y2",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=serie["ano"],
            y=serie["sensibilidade"],
            name=d.DEFINICOES["sensibilidade"]["curto"],
            mode="lines+markers",
            line=dict(color="#6B7280", width=2, dash="dot"),
            yaxis="y2",
        )
    )
    fig.update_layout(
        height=310,
        margin=dict(l=45, r=45, t=20, b=35),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(size=11)),
        yaxis=dict(title="Crédito (R$ bi)", showgrid=True, gridcolor="#EEF2EF"),
        yaxis2=dict(title="Exposição (%)", overlaying="y", side="right", range=[0, 105], tickvals=[0, 25, 50, 75, 100], showgrid=False),
        xaxis=dict(dtick=1),
    )
    return fig


def _fig_dimensao(df_dim: pd.DataFrame):
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=df_dim["categoria"],
            x=df_dim["taxa_exp_pct"],
            name="Taxa exposta na categoria (%)",
            orientation="h",
            marker_color=IMP_TEAL_DARK,
            text=df_dim["taxa_exp_pct"].map(d.pct),
            textposition="outside",
        )
    )
    fig.add_trace(
        go.Bar(
            y=df_dim["categoria"],
            x=df_dim["participacao_exp_pct"],
            name="Participação no total exposto (%)",
            orientation="h",
            marker_color=IMP_NAVY,
            text=df_dim["participacao_exp_pct"].map(d.pct),
            textposition="outside",
        )
    )
    fig.update_layout(
        barmode="group",
        height=270,
        margin=dict(l=110, r=48, t=28, b=28),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(size=10.5)),
        xaxis=dict(range=[0, 108], showgrid=True, gridcolor="#EEF2EF"),
    )
    return fig


def _bloco_leitura_auditavel(mun: pd.DataFrame, df: pd.DataFrame, sel_id: str | None, definicao: str):
    if mun.empty or df.empty:
        return [html.P("Sem registros para os filtros selecionados.", className="small text-muted mb-0")]

    sel_rows = mun[mun["id_municipio"] == sel_id] if sel_id else mun.head(1)
    row = sel_rows.iloc[0] if not sel_rows.empty else mun.iloc[0]

    total_credito = df["valor_nominal"].sum()
    total_exposto = d.vexp(df, definicao).sum()
    taxa_geral = (total_exposto / total_credito * 100.0) if total_credito else 0.0

    t_fin = d.por_dimensao(df, "finalidade", definicao)
    max_fin_taxa = round(float(t_fin["taxa_exp_pct"].max()), 1)
    fins_emp = t_fin[t_fin["taxa_exp_pct"].round(1) == max_fin_taxa]["categoria"].tolist()
    fin_taxa_txt = " e ".join(fins_emp)
    fin_part = t_fin.sort_values("participacao_exp_pct", ascending=False).iloc[0]

    t_inst = d.por_dimensao(df, "tipo_instituicao", definicao)
    max_inst_taxa = round(float(t_inst["taxa_exp_pct"].max()), 1)
    insts_emp = t_inst[t_inst["taxa_exp_pct"].round(1) == max_inst_taxa]["categoria"].tolist()
    inst_taxa_txt = " e ".join(insts_emp)
    inst_part = t_inst.sort_values("participacao_exp_pct", ascending=False).iloc[0]

    regra = d.DEFINICOES[definicao]["regra"]

    return [
        html.Div(
            "LEITURA AUDITÁVEL · GERADA POR REGRA SOBRE A TABELA FILTRADA",
            className="fw-bold mb-2",
            style={"fontSize": "10px", "color": "var(--impacta-secondary)", "letterSpacing": "0.05em"},
        ),
        html.P(
            [
                html.Strong("1. Município selecionado: "),
                f"{row['nome_municipio']} ({row['sigla_uf']}) registrou {d.brl(row['exposto'])} em crédito exposto, "
                f"{d.pct(row['taxa_exp_mun_pct'])} do crédito total do município ({d.brl(row['valor_nominal'])}) e "
                f"{d.pct(row['participacao_exp_pct'])} de todo o crédito exposto ({d.brl(total_exposto)}). Regra: {regra}.",
            ],
            className="small mb-2",
            style={"lineHeight": "1.45"},
        ),
        html.P(
            [
                html.Strong("2. Taxa vs participação: "),
                f"Por finalidade, maior taxa em {fin_taxa_txt} ({d.pct(max_fin_taxa)}) e maior participação em {fin_part['categoria']} ({d.pct(fin_part['participacao_exp_pct'])}). "
                f"Por instituição, maior taxa em {inst_taxa_txt} ({d.pct(max_inst_taxa)}) e maior participação em {inst_part['categoria']} ({d.pct(inst_part['participacao_exp_pct'])}).",
            ],
            className="small mb-2",
            style={"lineHeight": "1.45"},
        ),
        html.P(
            [
                html.Strong("3. Agregado e cobertura: "),
                f"No recorte, {d.pct(taxa_geral)} do crédito atende à regra ativa. Na ouro real, a cobertura é de 43,8% em R$ frente à MDCR e 43,3% das parcelas do Sicor. Medida descritiva (não causal).",
            ],
            className="small text-muted mb-0",
            style={"lineHeight": "1.45"},
        ),
    ]


app.layout = html.Div(
    id="app-root",
    children=[
        dcc.Store(id="store-mun-sel", data=None),
        dcc.Store(id="store-h3-metrica", data="desmate"),
        dcc.Download(id="dl-pbi"),
        dcc.Download(id="dl-csv"),
        dcc.Download(id="dl-geojson"),
        html.Div(
            [
                html.Div(
                    [
                        html.Img(
                            src="/assets/impacta_logo.png",
                            style={"height": "40px", "marginRight": "16px", "filter": "drop-shadow(0 1px 2px rgba(0,0,0,0.45))"},
                        ),
                        html.Div(
                            [
                                html.Div(
                                    "CRÉDITO RURAL E DESMATAMENTO · AMAZÔNIA LEGAL",
                                    style={"fontFamily": "'Red Hat Display', sans-serif", "fontSize": "12.5px", "fontWeight": "700", "color": "#FFFFFF", "letterSpacing": "0.06em"},
                                ),
                                html.Div(
                                    "Protótipo analítico do case PS · Sicor, Prodes e MDCR (2013 a 2023)",
                                    style={"fontSize": "10.5px", "color": "#D9F9E6"},
                                ),
                            ]
                        ),
                    ],
                    className="d-flex align-items-center",
                ),
                html.Div(
                    [
                        html.Span(
                            "DADOS MOCK (OURO SINTÉTICA)" if d.USANDO_MOCK else "GITHUB ACTIONS · CAMADA OURO",
                            className="badge me-2 px-2 py-1",
                            style={"backgroundColor": "rgba(18,37,23,0.88)", "color": "#8EE0B0", "border": "1px solid #8EE0B0", "fontSize": "10.5px"},
                        ),
                        dbc.Switch(id="sw-dark", label="Modo escuro", value=False, persistence=True, className="me-3 d-inline-block", style={"color": "#fff", "fontSize": "11px"}),
                        dbc.Button("Gerar Power BI", id="btn-pbi", size="sm", outline=True, color="light", className="me-2", style={"fontSize": "11px", "backgroundColor": "rgba(18,37,23,0.6)"}),
                        dbc.Button("Exportar CSV", id="btn-csv", size="sm", outline=True, color="light", className="me-2", style={"fontSize": "11px", "backgroundColor": "rgba(18,37,23,0.6)"}),
                        dbc.Button("Exportar GeoJSON", id="btn-geojson", size="sm", style={"backgroundColor": IMP_TEAL, "color": IMP_DARK, "border": "none", "fontWeight": "700", "fontSize": "11px"}),
                    ],
                    className="d-flex align-items-center",
                ),
            ],
            className="d-flex justify-content-between align-items-center px-3 py-2 flex-wrap gap-2",
            style={
                "backgroundImage": "linear-gradient(90deg, rgba(13,43,26,0.82) 0%, rgba(18,37,23,0.58) 55%, rgba(13,43,26,0.78) 100%), url('/assets/header_texture.svg')",
                "backgroundRepeat": "repeat-x",
                "backgroundSize": "auto 100%",
                "borderBottom": f"3px solid {IMP_TEAL}",
            },
        ),
        html.Div(
            [
                html.Span("COBERTURA NA OURO REAL (REFERÊNCIA): 43,8% em R$ (R$ 192,6 bi de R$ 439,9 bi na MDCR) e 43,3% das parcelas ", className="fw-bold me-1", style={"color": "var(--impacta-secondary)"}),
                html.Span(
                    "do Sicor (recursos equalizados e fundos constitucionais). Valores nominais em R$. "
                    + ("Ambiente em dados mock até sua liberação da ouro real." if d.USANDO_MOCK else ""),
                    style={"color": "var(--impacta-text)"},
                ),
            ],
            className="px-3 py-1 border-bottom",
            style={"backgroundColor": "var(--impacta-info)", "fontSize": "11.5px"},
        ),
        dcc.Interval(id="tick-noticias", interval=30 * 60 * 1000, n_intervals=0),
        html.Div(id="barra-noticias"),
        html.Div(
            dcc.Tabs(
                id="tabs-principais",
                value="tab-mapa",
                children=[
                    dcc.Tab(label="1. Quanto e onde?", value="tab-mapa", style={"padding": "8px 14px", "fontWeight": "600", "fontSize": "12px"}, selected_style={"padding": "8px 14px", "fontWeight": "700", "fontSize": "12px", "borderTop": f"3px solid {IMP_TEAL}", "color": "var(--impacta-heading)"}),
                    dcc.Tab(label="2. Sobre qual crédito?", value="tab-nota", style={"padding": "8px 14px", "fontWeight": "600", "fontSize": "12px"}, selected_style={"padding": "8px 14px", "fontWeight": "700", "fontSize": "12px", "borderTop": f"3px solid {IMP_TEAL}", "color": "var(--impacta-heading)"}),
                    dcc.Tab(label="3. Quando e quem financia?", value="tab-scorecard", style={"padding": "8px 14px", "fontWeight": "600", "fontSize": "12px"}, selected_style={"padding": "8px 14px", "fontWeight": "700", "fontSize": "12px", "borderTop": f"3px solid {IMP_TEAL}", "color": "var(--impacta-heading)"}),
                    dcc.Tab(label="4. A fronteira mudou?", value="tab-espaco-temporal", style={"padding": "8px 14px", "fontWeight": "600", "fontSize": "12px"}, selected_style={"padding": "8px 14px", "fontWeight": "700", "fontSize": "12px", "borderTop": f"3px solid {IMP_TEAL}", "color": "var(--impacta-heading)"}),
                    dcc.Tab(label="5. Como se compara e o que significa?", value="tab-cpi", style={"padding": "8px 14px", "fontWeight": "600", "fontSize": "12px"}, selected_style={"padding": "8px 14px", "fontWeight": "700", "fontSize": "12px", "borderTop": f"3px solid {IMP_TEAL}", "color": "var(--impacta-heading)"}),
                ],
                colors={"border": IMP_BORDER, "primary": IMP_TEAL, "background": "#FFFFFF"},
            ),
            className="bg-white border-bottom px-2",
        ),
        html.Div(
            dbc.Row(
                [
                    dbc.Col(
                        [
                            html.Label("Período (ano)", className="small fw-semibold mb-1", style={"fontSize": "11px", "color": "var(--impacta-secondary)"}),
                            dcc.RangeSlider(
                                id="f-anos",
                                min=2013,
                                max=2023,
                                step=1,
                                value=[2013, 2023],
                                marks={2013: "13", 2016: "16", 2019: "19", 2020: "20", 2023: "23"},
                                tooltip={"placement": "bottom"},
                            ),
                        ],
                        lg=2,
                    ),
                    dbc.Col(
                        [
                            html.Label("Finalidade", className="small fw-semibold mb-1", style={"fontSize": "11px", "color": "var(--impacta-secondary)"}),
                            dcc.Dropdown(id="f-fin", options=d.FINALIDADES, value=[], multi=True, placeholder="Todas", style={"fontSize": "12px"}),
                        ],
                        lg=2,
                    ),
                    dbc.Col(
                        [
                            html.Label("Porte do produtor", className="small fw-semibold mb-1", style={"fontSize": "11px", "color": "var(--impacta-secondary)"}),
                            dcc.Dropdown(id="f-porte", options=d.PORTES, value=[], multi=True, placeholder="Todos", style={"fontSize": "12px"}),
                        ],
                        lg=2,
                    ),
                    dbc.Col(
                        [
                            html.Label("Tipo de instituição", className="small fw-semibold mb-1", style={"fontSize": "11px", "color": "var(--impacta-secondary)"}),
                            dcc.Dropdown(id="f-inst", options=d.INSTITUICOES, value=[], multi=True, placeholder="Todas", style={"fontSize": "12px"}),
                        ],
                        lg=2,
                    ),
                    dbc.Col(
                        [
                            html.Label("Definição de exposição", className="small fw-semibold mb-1", style={"fontSize": "11px", "color": "var(--impacta-secondary)"}),
                            dcc.Dropdown(
                                id="f-def",
                                options=[{"label": v["nome"], "value": k} for k, v in d.DEFINICOES.items()],
                                value="area",
                                clearable=False,
                                style={"fontSize": "12px"},
                            ),
                        ],
                        lg=4,
                    ),
                ],
                className="g-2 align-items-end",
            ),
            className="px-3 py-2 border-bottom",
            style={"backgroundColor": "var(--impacta-canvas)"},
        ),
        html.Div(
            "Finalidade, porte e instituição filtram os gráficos dos respectivos recortes. "
            "O mapa e os totais usam o período e a definição selecionados.",
            className="px-3 py-1 small text-muted",
        ) if not d.USANDO_MOCK else None,
        html.Div(id="conteudo-aba"),
        html.Div(
            "Fonte: elaboração analítica para o case (ambiente atual em "
            + ("dados mock no esquema da ouro" if d.USANDO_MOCK else "camada ouro")
            + "). (1) BANCO CENTRAL DO BRASIL. Sicor (br_bcb_sicor), via Base dos Dados. "
            "(2) INPE. Prodes municipal na Amazônia Legal, via Base dos Dados. "
            "(3) BANCO CENTRAL DO BRASIL. MDCR (2013 a 2023).",
            className="px-3 py-2 border-top bg-white",
            style={"fontSize": "10.5px", "color": "var(--impacta-muted)"},
        ),
    ],
    style={"backgroundColor": "var(--impacta-canvas)", "minHeight": "100vh", "fontFamily": "'Red Hat Text', Inter, sans-serif", "color": "var(--impacta-text)"},
)


@app.callback(
    Output("store-mun-sel", "data"),
    Input("mapa-principal", "clickData"),
    State("store-mun-sel", "data"),
    prevent_initial_call=True,
)
def selecionar_no_mapa(click_data, atual):
    if click_data and click_data.get("points"):
        cd = click_data["points"][0].get("customdata")
        if cd and len(cd) > 0:
            return str(cd[0])
    return atual


@app.callback(
    Output("conteudo-aba", "children"),
    Input("tabs-principais", "value"),
    Input("f-anos", "value"),
    Input("f-fin", "value"),
    Input("f-porte", "value"),
    Input("f-inst", "value"),
    Input("f-def", "value"),
    Input("store-mun-sel", "data"),
    Input("sw-dark", "value"),
    State("store-h3-metrica", "data"),
)
def renderizar_aba(aba, anos, fin, porte, inst, definicao, sel_id, escuro=False, metrica="desmate"):
    df = d.filtrar(anos, fin, porte, inst)
    mun = d.por_municipio(df, definicao)
    serie = d.por_ano(df)
    chave = (tuple(anos or []), tuple(fin or []), tuple(porte or []), tuple(inst or []), definicao)
    topo = _capitulo(aba, df, mun, definicao, fin, porte, inst)

    if aba == "tab-mapa":
        corpo = [_view_mapa(df, mun, serie, definicao, sel_id, metrica)]
    elif aba == "tab-espaco-temporal":
        df_todos_anos = d.filtrar([2013, 2023], fin, porte, inst)
        corpo = [_bloco_gg(["uf"], chave), _view_espaco_temporal(df_todos_anos, definicao)]
    elif aba == "tab-scorecard":
        corpo = [_bloco_gg(["credito", "exposicao"], chave), _view_scorecard(df, serie, definicao, fin, porte, inst)]
    elif aba == "tab-cpi":
        corpo = [_bloco_gg(["baseline"], chave), _view_cpi(df, mun, definicao)]
    elif not d.USANDO_MOCK:
        corpo = [_bloco_gg(["mdcr"], chave), _bloco_gg(["fonte", "cobertura_uf"], chave), _bloco_gg(["exp_bases"], chave), _view_nota()]
    else:
        corpo = [_view_nota()]

    if escuro:
        tema.aplicar(corpo)
    return html.Div([topo, *corpo])


@lru_cache(maxsize=64)
def _gg_fig(tipo: str, chave: tuple):
    anos, fin, porte, inst, definicao = chave
    if tipo == "uf":
        return gg.exposicao_por_uf(d.filtrar([2013, 2023], list(fin), list(porte), list(inst)), definicao)
    if tipo == "mdcr":
        return gg.mdcr_vs_ouro(d._real.conc_ano())
    if tipo == "fonte":
        return gg.perda_por_fonte(d._real.conc_fonte())
    if tipo == "cobertura_uf":
        return gg.cobertura_uf_mdcr(d._real.conc_uf_ano())
    if tipo == "exp_bases":
        return gg.exposicao_bases(d._real.conc_exposicao())
    df = d.filtrar(list(anos), list(fin), list(porte), list(inst))
    if tipo == "credito":
        return gg.credito_por_ano(df)
    if tipo == "exposicao":
        return gg.exposicao_por_ano(d.por_ano(df))
    return gg.baseline_case(d.exposicao_pct(df, definicao), definicao)


def _bloco_gg(tipos: list[str], chave: tuple):
    cols = []
    for t in tipos:
        try:
            cols.append(dbc.Col(html.Div(dcc.Graph(figure=_gg_fig(t, chave), config={"displaylogo": False}), className="gg-card"),
                                md=12 // len(tipos) if len(tipos) > 1 else 10))
        except Exception as exc:
            cols.append(dbc.Col(html.Div(f"Gráfico indisponível ({exc}).", className="small text-muted"), md=6))
    return html.Div(dbc.Row(cols, className="g-3 justify-content-center"), className="px-3 mb-3")

def _capitulo(aba, df, mun, definicao, fin, porte, inst):
    """Abre cada aba com a pergunta do case que ela responde e a resposta calculada no recorte filtrado."""
    regra = d.DEFINICOES[definicao]["curto"]
    taxa = d.exposicao_pct(df, definicao) if not df.empty else 0.0
    sufixo = " (dados mock)" if d.USANDO_MOCK else " (ouro real)"
    if df.empty:
        rot, perg, resp = "CAPÍTULO", "Sem dados neste recorte", "Ajuste os filtros para ver a resposta."
    elif aba == "tab-mapa":
        top10 = float(mun.head(10)["participacao_exp_pct"].sum())
        lider = mun.iloc[0]
        rot = "CAPÍTULO 1 · QUANTO E ONDE · PERGUNTA CENTRAL E ESPACIAIS 1 E 2"
        perg = "Quanto do crédito rural vai para municípios com desmatamento, e onde?"
        resp = (f"{d.pct(taxa)} do crédito do recorte ({d.brl(df['valor_nominal'].sum())}) foi para municípios com desmatamento recente ({regra}). "
                f"Os 10 municípios com mais crédito exposto concentram {d.pct(top10)} do total exposto; o primeiro é {lider['nome_municipio']} ({lider['sigla_uf']}){sufixo}.")
    elif aba == "tab-espaco-temporal":
        _, _, _, r = d.comparar_periodos(d.filtrar([2013, 2023], fin, porte, inst), definicao, p2=(2018, 2023))
        sentido = "subiu" if r["taxa_p2"] > r["taxa_p1"] else "caiu"
        rot = "CAPÍTULO 4 · A FRONTEIRA · PERGUNTAS ESPACIAIS 1, 3 E 4"
        perg = "Como o mapa muda entre 2013 a 2017 e 2018 a 2023, e quais municípios entraram ou saíram da exposição?"
        resp = (f"A parcela exposta {sentido} de {d.pct(r['taxa_p1'])} para {d.pct(r['taxa_p2'])}; "
                f"{r['n_entrou']} municípios entraram na exposição e {r['n_saiu']} saíram{sufixo}.")
    elif aba == "tab-scorecard":
        s = d.por_ano(df)
        a0, a1 = s.iloc[0], s.iloc[-1]
        t_fin = d.por_dimensao(df, "finalidade", definicao).sort_values("participacao_exp_pct", ascending=False).iloc[0]
        rot = "CAPÍTULO 3 · QUANDO E QUEM FINANCIA · PERGUNTAS TEMPORAIS 1, 2 E 3"
        perg = "Quanto crédito foi contratado por ano, que parcela foi exposta e isso mudou por finalidade, porte e instituição?"
        resp = (f"O crédito anual foi de {d.brl(a0['credito'])} em {int(a0['ano'])} para {d.brl(a1['credito'])} em {int(a1['ano'])} (nominal), "
                f"e a parcela exposta foi de {d.pct(a0[definicao])} para {d.pct(a1[definicao])}. "
                f"{t_fin['categoria']} responde por {d.pct(t_fin['participacao_exp_pct'])} do crédito exposto{sufixo}.")
    elif aba == "tab-cpi":
        rot = "CAPÍTULO 5 · COMO SE COMPARA E O QUE SIGNIFICA · BASELINE DO CASE"
        perg = "Como isso se compara ao baseline do case (CPI), e o que significa?"
        resp = (f"Este recorte dá {d.pct(taxa)}{sufixo}; na ouro real a regra de área dá 76,2% (73,8% na MDCR completa), contra 36%, 17% e 7% da CPI. "
                "A medida municipal é maior porque o município inteiro conta como exposto: é um teto territorial, não a responsabilidade do tomador, e não é diretamente comparável. O resultado mostra associação entre crédito e desmatamento, não causa.")
    else:
        rot = "CAPÍTULO 2 · SOBRE QUAL CRÉDITO · PERGUNTA TEMPORAL 4"
        perg = "Quanto do crédito das nove UFs a camada ouro enxerga em cada ano?"
        resp = ("Na conciliação com a MDCR, a ouro enxerga 43,8% do crédito em R$ no período, caindo de 62,1% em 2013 para 31,1% em 2023.")
        if not d.USANDO_MOCK:
            a = d._real.conc_ano(); a0, a1 = a.iloc[0], a.iloc[-1]
            tot = a["ouro"].sum() / a["mdcr_amazonia_legal"].sum() * 100
            perg = "Quanto do crédito rural que o Banco Central registra nas nove UFs a camada ouro consegue ver, em cada ano, e por quê?"
            resp = (f"Contra a MDCR do Banco Central, a ouro vê {d.pct(tot)} do crédito em R$ no período, de {d.pct(a0['cobertura_ouro_pct'])} em {int(a0['ano'])} "
                    f"para {d.pct(a1['cobertura_ouro_pct'])} em {int(a1['ano'])}. A queda vem das fontes de mercado (LCA, obrigatórios, livres), que o Sicor registra sem município; "
                    "as fontes equalizadas e os fundos constitucionais ficam perto de 100%. Mesmo assim a exposição quase não muda: 76,2% na ouro contra 73,8% no crédito completo.")
    return html.Div(
        html.Div([html.Div(rot, className="rotulo"), html.Div(perg, className="pergunta"), html.Div(resp, className="resposta")], className="capitulo"),
        className="px-3 pt-3",
    )


@app.callback(Output("barra-noticias", "children"), Input("tick-noticias", "n_intervals"))
def atualizar_barra_noticias(_):
    itens = noticias.noticias_do_dia(12)
    if not itens:
        return html.Div([html.Span("NOTÍCIAS · CRÉDITO RURAL", className="selo"), html.Span("Sem conexão com a fonte de notícias no momento.", className="aviso")], className="barra-noticias")
    faixa = []
    for it in itens:
        faixa.append(html.A(it["titulo"], href=it["link"], target="_blank", rel="noopener"))
        faixa.append(html.Span(f"{it['fonte']} · {it['data']}", className="meta"))
    return html.Div(
        [
            html.Span("NOTÍCIAS DO DIA · CRÉDITO RURAL", className="selo"),
            html.Div(html.Div(faixa, className="faixa"), className="trilho"),
            html.Span("Google Notícias · fonte externa, não auditada", className="aviso"),
        ],
        className="barra-noticias",
    )


def _view_mapa(df: pd.DataFrame, mun: pd.DataFrame, serie: pd.DataFrame, definicao: str, sel_id: str | None, metrica: str):
    ribbon = []
    sel_atual = sel_id if (sel_id and not mun.empty and sel_id in mun["id_municipio"].values) else (mun.iloc[0]["id_municipio"] if not mun.empty else None)
    for i in range(min(8, len(mun))):
        r = mun.iloc[i]
        ativo = r["id_municipio"] == sel_atual
        ribbon.append(
            html.Div(
                [
                    html.Span(
                        f"{i+1:02d}",
                        className="fw-bold me-2",
                        style={
                            "color": IMP_DARK if ativo else "var(--impacta-muted)",
                            "backgroundColor": IMP_TEAL if ativo else "transparent",
                            "padding": "2px 6px",
                            "borderRadius": "4px",
                            "fontSize": "11px",
                        },
                    ),
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Strong(r["nome_municipio"].replace("Município ", ""), style={"fontSize": "12px", "color": "var(--impacta-heading)"}),
                                    html.Span(f" {r['sigla_uf']}", className="badge ms-1", style={"fontSize": "9px", "backgroundColor": IMP_NAVY}),
                                ]
                            ),
                            html.Span(
                                f"{d.brl(r['exposto'])} ({d.pct(r['participacao_exp_pct'])})",
                                style={"fontSize": "10.5px", "color": "var(--impacta-link)", "fontWeight": "600"},
                            ),
                        ]
                    ),
                ],
                className="d-flex align-items-center px-3 py-2 border-end",
                style={"backgroundColor": "var(--impacta-highlight)" if ativo else "var(--impacta-surface)", "minWidth": "148px"},
            )
        )

    sel_row = mun[mun["id_municipio"] == sel_atual].iloc[0] if (sel_atual and not mun.empty) else None

    return html.Div(
        [
            html.Div(
                [
                    html.Div(
                        "RANKING R$ EXPOSTO",
                        className="px-3 py-2 fw-bold text-white d-flex align-items-center",
                        style={"backgroundColor": IMP_NAVY, "fontSize": "10px", "minWidth": "120px"},
                    ),
                    *ribbon,
                ],
                className="d-flex align-items-stretch border-bottom bg-white overflow-hidden",
            ),
            dbc.Row(
                [
                    dbc.Col(
                        html.Div(
                            [
                                html.Div(
                                    [
                                        html.Div("LEITURA ANALÍTICA · AUDITÁVEL", className="fw-bold", style={"fontFamily": "'Red Hat Display', sans-serif", "fontSize": "12.5px", "color": "var(--impacta-heading)"}),
                                        html.Span("BASEADA EM REGRAS", className="badge", style={"backgroundColor": "var(--impacta-label-bg)", "color": "var(--impacta-link)", "fontSize": "9px"}),
                                    ],
                                    className="d-flex justify-content-between align-items-center px-3 py-2 border-bottom",
                                ),
                                html.Div(
                                    [
                                        html.Div(
                                            [
                                                html.Strong(
                                                    f"{sel_row['rank']} {sel_row['nome_municipio']} ({sel_row['sigla_uf']})" if sel_row is not None else "Nenhum município",
                                                    style={"fontFamily": "'Red Hat Display', sans-serif", "fontSize": "14.5px", "color": "var(--impacta-heading)"},
                                                ),
                                                html.Span(
                                                    f"Faixa: {sel_row['faixa_neutra']}" if sel_row is not None else "",
                                                    className="badge",
                                                    style={"backgroundColor": IMP_NAVY, "fontSize": "9px"},
                                                ),
                                            ],
                                            className="d-flex justify-content-between align-items-center mb-2",
                                        ),
                                        html.Div(
                                            _bloco_leitura_auditavel(mun, df, sel_atual, definicao),
                                            className="p-3 rounded mb-2",
                                            style={"backgroundColor": "var(--impacta-canvas)", "border": "1px solid var(--impacta-border)"},
                                        ),
                                        html.Details(
                                            [
                                                html.Summary(
                                                    [
                                                        html.Span("Mini-relatório experimental com IA ", className="fw-bold", style={"fontSize": "11px", "color": "var(--impacta-heading)"}),
                                                        html.Span("TEXTO GERADO POR IA · NÃO AUDITADO", style={"backgroundColor": "#FEF3C7", "color": "#92400E", "border": "1px solid #F59E0B", "borderRadius": "999px", "padding": "1px 6px", "fontSize": "8.5px", "fontWeight": "700"}),
                                                    ],
                                                    style={"cursor": "pointer"},
                                                ),
                                                html.Div(
                                                    [
                                                        html.Div("Desligado por padrão e separado da leitura auditável. Usa apenas o JSON filtrado.", className="small text-muted mt-2 mb-2", style={"fontSize": "10.5px"}),
                                                        dbc.InputGroup(
                                                            [
                                                                dbc.Input(
                                                                    id="inp-pergunta-rag",
                                                                    type="text",
                                                                    value="Gere um mini-relatório executivo sobre este recorte.",
                                                                    size="sm",
                                                                    style={"fontSize": "11px"},
                                                                ),
                                                                dbc.Button("Gerar", id="btn-gemini-rag", size="sm", style={"backgroundColor": IMP_DARK, "border": "none", "fontSize": "11px"}),
                                                            ],
                                                            size="sm",
                                                        ),
                                                        dcc.Loading(html.Div(id="out-gemini-rag", className="small mt-2", style={"lineHeight": "1.45"}), type="dot", color=IMP_TEAL_DARK),
                                                    ]
                                                ),
                                            ],
                                            open=True,
                                            className="p-2 px-3 rounded bg-white",
                                            style={"border": "1px dashed var(--impacta-muted)"},
                                        ),
                                    ],
                                    className="p-3",
                                ),
                            ],
                            className="bg-white border-end h-100",
                        ),
                        lg=3,
                        className="pe-0",
                    ),
                    dbc.Col(
                        [
                            dbc.Row(
                                [
                                    dbc.Col(
                                        html.Div(
                                            [
                                                html.Div(
                                                    [
                                                        html.Span("MAPA 1 · MUNICÍPIOS (SICOR · PRINCIPAL)", className="fw-bold", style={"fontSize": "11px", "color": "var(--impacta-heading)"}),
                                                        html.Span("Tamanho = R$ exposto · Cor = % exposto", style={"fontSize": "10px", "color": "var(--impacta-muted)"}),
                                                    ],
                                                    className="d-flex justify-content-between align-items-center px-3 py-2 bg-white border-bottom",
                                                ),
                                                dcc.Graph(
                                                    id="mapa-principal",
                                                    figure=_fig_mapa_municipios(mun, sel_atual),
                                                    config={"displayModeBar": False},
                                                ),
                                            ],
                                            className="border-end bg-white",
                                        ),
                                        lg=6,
                                        className="pe-0",
                                    ),
                                    dbc.Col(
                                        html.Div(
                                            [
                                                html.Div(
                                                    [
                                                        html.Span("MAPA 2 · GRADE H3 (PRODES · DESMATAMENTO, NÃO CRÉDITO)", className="fw-bold", style={"fontSize": "10.5px", "color": "var(--impacta-secondary)"}),
                                                        dcc.Dropdown(
                                                            id="f-h3-metrica",
                                                            options=[
                                                                {"label": "Desmate médio (km²)", "value": "desmate"},
                                                                {"label": "Desmate / 1.000 km²", "value": "taxa_desmate"},
                                                                {"label": "Municípios na célula", "value": "n_mun"},
                                                            ],
                                                            value=metrica,
                                                            clearable=False,
                                                            style={"width": "175px", "fontSize": "11px"},
                                                        ),
                                                    ],
                                                    className="d-flex justify-content-between align-items-center px-3 py-1 bg-white border-bottom",
                                                ),
                                                dcc.Graph(
                                                    id="mapa-h3",
                                                    figure=_fig_mapa_h3(mun, metrica, 3, sel_atual),
                                                    config={"displayModeBar": False},
                                                ),
                                            ],
                                            className="bg-white",
                                        ),
                                        lg=6,
                                        className="ps-0",
                                    ),
                                ],
                                className="g-0",
                            ),
                            html.Div(
                                dbc.Row(
                                    [
                                        dbc.Col(_kpi_card("CRÉDITO NO RECORTE", d.brl(df["valor_nominal"].sum()), f"{len(mun)} municípios filtrados", IMP_DARK, _fig_sparkline(serie)), md=3),
                                        dbc.Col(_kpi_card("EXPOSTO · > 0,1% DA ÁREA", d.pct(d.exposicao_pct(df, "area")), "Definição proporcional à área", IMP_TEAL), md=3),
                                        dbc.Col(_kpi_card("EXPOSTO · > 1 KM² NO ANO", d.pct(d.exposicao_pct(df, "limiar")), "Limiar absoluto anual", IMP_NAVY), md=3),
                                        dbc.Col(_kpi_card("SENSIBILIDADE", d.pct(d.exposicao_pct(df, "sensibilidade")), d.DEFINICOES["sensibilidade"]["nome"], "#6B7280"), md=3),
                                    ],
                                    className="g-2 p-2",
                                ),
                                style={"backgroundColor": "var(--impacta-canvas)", "borderTop": "1px solid var(--impacta-border)"},
                            ),
                        ],
                        lg=9,
                        className="ps-0",
                    ),
                ],
                className="g-0",
            ),
        ]
    )


@app.callback(
    Output("mapa-h3", "figure"),
    Output("store-h3-metrica", "data"),
    Input("f-h3-metrica", "value"),
    State("f-anos", "value"),
    State("f-fin", "value"),
    State("f-porte", "value"),
    State("f-inst", "value"),
    State("f-def", "value"),
    State("sw-dark", "value"),
    State("store-mun-sel", "data"),
    prevent_initial_call=True,
)
def atualizar_mapa_h3(metrica, anos, fin, porte, inst, definicao, escuro, sel_id):
    df = d.filtrar(anos, fin, porte, inst)
    mun = d.por_municipio(df, definicao)
    metrica = metrica or "desmate"
    fig = _fig_mapa_h3(mun, metrica, 3, sel_id)
    return (tema.figura_escura(fig) if escuro else fig), metrica


@app.callback(
    Output("out-gemini-rag", "children"),
    Input("btn-gemini-rag", "n_clicks"),
    State("inp-pergunta-rag", "value"),
    State("f-anos", "value"),
    State("f-fin", "value"),
    State("f-porte", "value"),
    State("f-inst", "value"),
    State("f-def", "value"),
    Input("store-mun-sel", "data"),
    Input("out-gemini-rag", "id"),
)
def gerar_mini_relatorio_gemini(_, pergunta, anos, fin, porte, inst, definicao, sel_id, _id=None):
    """View do mini-relatório em cache: a mesma combinação de recorte e pergunta não chama a IA de novo."""
    return _rag_view(pergunta or "", tuple(anos or []), tuple(fin or []), tuple(porte or []), tuple(inst or []), definicao, sel_id)


@lru_cache(maxsize=64)
def _rag_view(pergunta, anos, fin, porte, inst, definicao, sel_id):
    return _gerar_mini_relatorio(None, pergunta or None, list(anos), list(fin), list(porte), list(inst), definicao, sel_id)


def _gerar_mini_relatorio(_, pergunta, anos, fin, porte, inst, definicao, sel_id, _id=None):
    if rag is None:
        return "Módulo RAG indisponível."
    df = d.filtrar(anos, fin, porte, inst)
    mun = d.por_municipio(df, definicao)
    sel_row = None
    if not mun.empty:
        s = mun[mun["id_municipio"] == sel_id] if sel_id else mun.head(1)
        sel_row = s.iloc[0] if not s.empty else mun.iloc[0]
    _, _, _, comp_res = d.comparar_periodos(d.filtrar([2013, 2023], fin, porte, inst), definicao)
    ctx = rag.montar_contexto_rag(sel_row, df, definicao, comp_res)
    itens, escopo = ([], "")
    if sel_row is not None:
        itens, escopo = noticias.noticias_do_municipio(str(sel_row["nome_municipio"]), str(sel_row["sigla_uf"]), 5)
    if itens:
        ctx_d = json.loads(ctx)
        ctx_d["noticias_externas_nao_auditadas"] = {
            "escopo": escopo,
            "itens": [{"titulo": i["titulo"], "fonte": i["fonte"], "data": i["data"]} for i in itens],
        }
        ctx = json.dumps(ctx_d, ensure_ascii=False)
    texto, origem = rag.consultar_gemini_rag(pergunta or "Resuma este recorte e o contexto recente do município.", ctx)
    fontes = []
    if itens:
        fontes = [
            html.Div(f"Notícias usadas como contexto externo · {escopo} · não auditadas", className="fw-bold mt-2", style={"fontSize": "10px", "color": "var(--impacta-muted)"}),
            html.Ul(
                [html.Li([html.A(i["titulo"], href=i["link"], target="_blank", rel="noopener"), f" ({i['fonte']}, {i['data']})"]) for i in itens],
                className="mb-0 ps-3", style={"fontSize": "10.5px"},
            ),
        ]
    return html.Div([html.Span(origem, className="badge mb-1", style={"backgroundColor": IMP_TEAL, "color": IMP_DARK, "fontSize": "9.5px"}), html.Div(texto, style={"whiteSpace": "pre-wrap"}), *fontes])


def _view_espaco_temporal(df: pd.DataFrame, definicao: str):
    m1, m2, comp, res = d.comparar_periodos(df, definicao, (2013, 2017), (2018, 2023))
    max_exp = max(float(m1["exposto"].max()) if not m1.empty else 1.0, float(m2["exposto"].max()) if not m2.empty else 1.0)
    delta_pp = res["taxa_p2"] - res["taxa_p1"]
    direcao = "cresceu" if delta_pp > 0.05 else ("caiu" if delta_pp < -0.05 else "ficou estável")
    sinal = "+" if delta_pp >= 0 else ""

    top_foco = comp.head(3)
    foco_txt = ", ".join(f"{r['nome_municipio']} ({r['sigla_uf']})" for _, r in top_foco.iterrows()) if not top_foco.empty else "sem municípios"

    tbl = comp[comp["movimento"].isin(["Entrou na exposição", "Saiu da exposição"]) | (comp.index < 10)].head(15).copy()
    tbl_view = pd.DataFrame(
        {
            "Município": tbl["nome_municipio"] + " (" + tbl["sigla_uf"] + ")",
            "Movimento": tbl["movimento"],
            "Exposto 2013–2017": tbl["exposto_p1"].map(d.brl),
            "Exposto 2018–2023": tbl["exposto_p2"].map(d.brl),
            "Variação R$": tbl["delta_exposto"].map(lambda x: ("+" if x >= 0 else "-") + d.brl(abs(x))),
            "Variação taxa (p.p.)": tbl["delta_taxa_pp"].map(lambda x: f"{x:+.1f} p.p.".replace(".", ",")),
        }
    )

    return html.Div(
        [
            dbc.Alert(
                [
                    html.Strong("Conclusão espaço-temporal (auditável): "),
                    f"Na regra ativa ({d.DEFINICOES[definicao]['nome']}), a parcela exposta {direcao} {sinal}{delta_pp:.1f} p.p. ".replace(".", ","),
                    f"entre 2013–2017 ({d.pct(res['taxa_p1'])}) e 2018–2023 ({d.pct(res['taxa_p2'])}). "
                    f"{res['n_entrou']} municípios entraram na faixa exposta (≥50%), {res['n_saiu']} saíram e {res['n_perm']} permaneceram expostos. "
                    f"Maior avanço em R$ exposto: {foco_txt}. Cobertura de 43,8% em R$ (43,3% das parcelas) na ouro real; leitura descritiva em valores nominais.",
                ],
                color="light",
                style={"borderLeft": f"4px solid {IMP_TEAL_DARK}", "border": "1px solid var(--impacta-border)", "fontSize": "12.5px"},
            ),
            dbc.Row(
                [
                    dbc.Col(_kpi_card("TAXA 2013–2017", d.pct(res["taxa_p1"]), f"Exposto: {d.brl(res['exp_p1'])}", IMP_NAVY), md=3),
                    dbc.Col(_kpi_card("TAXA 2018–2023", d.pct(res["taxa_p2"]), f"Exposto: {d.brl(res['exp_p2'])} ({sinal}{delta_pp:.1f} p.p.)".replace(".", ","), IMP_TEAL), md=3),
                    dbc.Col(_kpi_card("ENTRARAM NA EXPOSIÇÃO", str(res["n_entrou"]), "Municípios que cruzaram ≥50%", IMP_DARK), md=3),
                    dbc.Col(_kpi_card("SAÍRAM DA EXPOSIÇÃO", str(res["n_saiu"]), f"{res['n_perm']} permaneceram expostos", "#6B7280"), md=3),
                ],
                className="g-3 mb-3",
            ),
            dbc.Row(
                [
                    dbc.Col(
                        dbc.Card(
                            [
                                dbc.CardHeader("Mapa 2013 a 2017 · concentração municipal de R$ exposto", className="fw-bold bg-white", style={"fontSize": "13px", "color": "var(--impacta-heading)"}),
                                dbc.CardBody(dcc.Graph(figure=_fig_mapa_periodo(m1, max_exp), config={"displayModeBar": False}), className="p-0"),
                            ],
                            style={"borderColor": "var(--impacta-border)"},
                        ),
                        lg=6,
                    ),
                    dbc.Col(
                        dbc.Card(
                            [
                                dbc.CardHeader("Mapa 2018 a 2023 · deslocamento da fronteira (mesma escala)", className="fw-bold bg-white", style={"fontSize": "13px", "color": "var(--impacta-heading)"}),
                                dbc.CardBody(dcc.Graph(figure=_fig_mapa_periodo(m2, max_exp), config={"displayModeBar": False}), className="p-0"),
                            ],
                            style={"borderColor": "var(--impacta-border)"},
                        ),
                        lg=6,
                    ),
                ],
                className="g-3 mb-3",
            ),
            dbc.Card(
                [
                    dbc.CardHeader("Deslocamento da fronteira · municípios que entraram, saíram ou mais cresceram em R$ exposto", className="fw-bold bg-white", style={"fontSize": "13px", "color": "var(--impacta-heading)"}),
                    dbc.CardBody(
                        dash_table.DataTable(
                            data=tbl_view.to_dict("records"),
                            columns=[{"name": c, "id": c} for c in tbl_view.columns],
                            style_cell={"textAlign": "left", "fontSize": "12px", "padding": "7px", "fontFamily": "'Red Hat Text', sans-serif"},
                            style_header={"backgroundColor": IMP_DARK, "color": "#FFFFFF", "fontWeight": "700"},
                            page_size=10,
                        )
                    ),
                ],
                style={"borderColor": "var(--impacta-border)"},
            ),
        ],
        className="p-3",
    )


def _view_scorecard(df: pd.DataFrame, serie: pd.DataFrame, definicao: str, fin=None, porte=None, inst=None):
    t_fin = d.por_dimensao(df, "finalidade", definicao, categorias=fin)
    t_porte = d.por_dimensao(df, "porte", definicao, categorias=porte)
    t_inst = d.por_dimensao(df, "tipo_instituicao", definicao, categorias=inst)
    return html.Div(
        [
            dbc.Row(
                [
                    dbc.Col(_kpi_card("CRÉDITO TOTAL", d.brl(df["valor_nominal"].sum()), "Valores nominais no recorte", IMP_DARK), md=3),
                    dbc.Col(_kpi_card("EXPOSIÇÃO ATIVA", d.pct(d.exposicao_pct(df, definicao)), d.DEFINICOES[definicao]["nome"], IMP_TEAL), md=3),
                    dbc.Col(_kpi_card("COBERTURA NA OURO REAL", "43,8% em R$", "43,3% das parcelas do Sicor", IMP_NAVY), md=3),
                    dbc.Col(_kpi_card("CONTRATOS", f"{int(df['contratos'].sum()):,}".replace(",", "."), f"{df['id_municipio'].nunique()} municípios", "#6B7280"), md=3),
                ],
                className="g-3 mb-3",
            ),
            dbc.Row(
                [
                    dbc.Col(
                        dbc.Card(
                            [
                                dbc.CardHeader("Evolução anual do crédito e da parcela exposta (2013 a 2023)", className="fw-bold bg-white", style={"fontSize": "13px", "color": "var(--impacta-heading)"}),
                                dbc.CardBody(dcc.Graph(figure=_fig_serie_anual(serie), config={"displayModeBar": False}), className="p-2"),
                            ],
                            style={"borderColor": "var(--impacta-border)"},
                        ),
                        lg=6,
                    ),
                    dbc.Col(
                        dbc.Card(
                            [
                                dbc.CardHeader("Por finalidade · taxa exposta vs participação no total exposto", className="fw-bold bg-white", style={"fontSize": "13px", "color": "var(--impacta-heading)"}),
                                dbc.CardBody(dcc.Graph(figure=_fig_dimensao(t_fin), config={"displayModeBar": False}), className="p-2"),
                            ],
                            style={"borderColor": "var(--impacta-border)"},
                        ),
                        lg=6,
                    ),
                ],
                className="g-3 mb-3",
            ),
            dbc.Row(
                [
                    dbc.Col(
                        dbc.Card(
                            [
                                dbc.CardHeader("Por porte do produtor · taxa vs participação no total exposto", className="fw-bold bg-white", style={"fontSize": "13px", "color": "var(--impacta-heading)"}),
                                dbc.CardBody(dcc.Graph(figure=_fig_dimensao(t_porte), config={"displayModeBar": False}), className="p-2"),
                            ],
                            style={"borderColor": "var(--impacta-border)"},
                        ),
                        lg=6,
                    ),
                    dbc.Col(
                        dbc.Card(
                            [
                                dbc.CardHeader("Por tipo de instituição · taxa vs participação no total exposto", className="fw-bold bg-white", style={"fontSize": "13px", "color": "var(--impacta-heading)"}),
                                dbc.CardBody(dcc.Graph(figure=_fig_dimensao(t_inst), config={"displayModeBar": False}), className="p-2"),
                            ],
                            style={"borderColor": "var(--impacta-border)"},
                        ),
                        lg=6,
                    ),
                ],
                className="g-3",
            ),
        ],
        className="p-3",
    )


def _view_cpi(df: pd.DataFrame, mun: pd.DataFrame, definicao: str):
    df_20_23 = df[df["ano"].between(2020, 2023)]
    mun_20_23 = d.por_municipio(df_20_23, definicao)
    comp_rows = [
        {"Dimensão": "Universo do crédito", "Este painel (Sicor/ouro)": "Crédito com recursos equalizados e de fundos constitucionais (fontes de mercado ficam sem município no Sicor; 43,8% em R$ e 43,3% em parcelas)", "Referência CPI (17% e 36%)": "Apenas crédito rural subsidiado (equalizado)"},
        {"Dimensão": "Unidade espacial", "Este painel (Sicor/ouro)": "Município da Amazônia Legal (todo o crédito do município entra quando o limite é superado)", "Referência CPI (17% e 36%)": "Imóvel rural (CAR) cruzado individualmente com polígonos"},
        {"Dimensão": "Período", "Este painel (Sicor/ouro)": "Recorte agregado 2020 a 2023", "Referência CPI (17% e 36%)": "2020 a 2024 (com sub-recorte de desmate recente 2020 a 2023 em 17%)"},
        {"Dimensão": "Definição de desmatamento", "Este painel (Sicor/ouro)": "Incremento anual do Prodes (> 0,1% da área, > 0,5% da área ou > 1 km²)", "Referência CPI (17% e 36%)": "17% com desmate recente (2020–2023) e 36% acumulado desde 2009"},
        {"Dimensão": "Agregação", "Este painel (Sicor/ouro)": "Exposição municipal binária por ano (robustez MDCR completa: 73,8% vs 76,2% na ouro)", "Referência CPI (17% e 36%)": "Cruzamento por imóvel individual"},
    ]
    top_tbl = mun_20_23.head(15)[["rank", "nome_municipio", "sigla_uf", "exposto", "valor_nominal", "taxa_exp_mun_pct", "participacao_exp_pct"]].copy()
    top_tbl["exposto"] = top_tbl["exposto"].map(d.brl)
    top_tbl["valor_nominal"] = top_tbl["valor_nominal"].map(d.brl)
    top_tbl["taxa_exp_mun_pct"] = top_tbl["taxa_exp_mun_pct"].map(d.pct)
    top_tbl["participacao_exp_pct"] = top_tbl["participacao_exp_pct"].map(d.pct)
    top_tbl.columns = ["Rank", "Município", "UF", "Crédito exposto", "Crédito total mun.", "Taxa exposta mun.", "Partic. no total exposto"]

    return html.Div(
        [
            dbc.Alert(
                "Não diretamente comparável à CPI. A referência mais próxima de desmate recente é 17% (imóveis com desmate em 2020 a 2023), enquanto os 36% cobrem desmate acumulado desde 2009. Confronto restrito ao agregado 2020 a 2023.",
                color="light",
                style={"borderLeft": f"4px solid {IMP_NAVY}", "border": "1px solid var(--impacta-border)", "fontSize": "12.5px"},
            ),
            dbc.Row(
                [
                    dbc.Col(_kpi_card("AGREGADO 2020–2023 (> 0,1% ÁREA)", d.pct(d.exposicao_pct(df_20_23, "area")), "Definição proporcional", IMP_TEAL), md=3),
                    dbc.Col(_kpi_card("AGREGADO 2020–2023", d.pct(d.exposicao_pct(df_20_23, "sensibilidade")), d.DEFINICOES["sensibilidade"]["nome"], "#6B7280"), md=3),
                    dbc.Col(_kpi_card("CPI DESMATE RECENTE (IMÓVEL)", "17,0%", "Desmate 2020–2023 (mais próximo)", IMP_NAVY), md=3),
                    dbc.Col(_kpi_card("CPI ACUMULADO DESDE 2009", d.pct(d.CPI_PCT), "Contexto: crédito subsidiado", IMP_DARK), md=3),
                ],
                className="g-3 mb-3",
            ),
            dbc.Row(
                [
                    dbc.Col(
                        dbc.Card(
                            [
                                dbc.CardHeader("As 5 diferenças metodológicas frente à CPI (17% recente e 36% desde 2009)", className="fw-bold bg-white", style={"fontSize": "13px", "color": "var(--impacta-heading)"}),
                                dbc.CardBody(
                                    dash_table.DataTable(
                                        data=comp_rows,
                                        columns=[{"name": c, "id": c} for c in comp_rows[0].keys()],
                                        style_cell={"textAlign": "left", "whiteSpace": "normal", "fontSize": "12px", "padding": "8px", "fontFamily": "'Red Hat Text', sans-serif"},
                                        style_header={"backgroundColor": IMP_DARK, "color": "#FFFFFF", "fontWeight": "700"},
                                    )
                                ),
                            ],
                            style={"borderColor": "var(--impacta-border)"},
                        ),
                        lg=6,
                    ),
                    dbc.Col(
                        dbc.Card(
                            [
                                dbc.CardHeader(f"Top 15 municípios por R$ exposto · agregado 2020 a 2023 ({d.DEFINICOES[definicao]['nome']})", className="fw-bold bg-white", style={"fontSize": "13px", "color": "var(--impacta-heading)"}),
                                dbc.CardBody(
                                    dash_table.DataTable(
                                        data=top_tbl.to_dict("records"),
                                        columns=[{"name": c, "id": c} for c in top_tbl.columns],
                                        style_cell={"textAlign": "left", "fontSize": "11.5px", "padding": "6px", "fontFamily": "'Red Hat Text', sans-serif"},
                                        style_header={"backgroundColor": IMP_NAVY, "color": "#FFFFFF", "fontWeight": "700"},
                                        page_size=10,
                                    )
                                ),
                            ],
                            style={"borderColor": "var(--impacta-border)"},
                        ),
                        lg=6,
                    ),
                ],
                className="g-3",
            ),
        ],
        className="p-3",
    )


def _view_nota():
    texto = """
### Nota de leitura · Exposição do crédito rural ao desmatamento na Amazônia Legal

**1. Pergunta central**
Qual parcela do crédito rural contratado na Amazônia Legal chegou a municípios com desmatamento recente, como essa exposição evoluiu no tempo e no espaço (2013 a 2023), como se distribui por finalidade, porte do produtor e tipo de instituição, e como varia sob diferentes definições.

**2. O que o painel mede (e o que não mede)**
A unidade de cruzamento do Sicor com o Prodes é o **município-ano**. Quando um município supera o limiar no ano, todo o crédito contratado nele entra como exposto. A grade H3 ao lado agrega indicadores de desmatamento do Prodes em hexágonos (não crédito, pois o Sicor não tem coordenada). Trata-se de medida **descritiva**, não causal.

**3. Definições de exposição e sensibilidade**
- **Por área (desmate > 0,1% da área do município no ano):** normaliza o incremento anual pelo tamanho do município.
- **Sensibilidade (> 0,5% da área do município no ano):** critério mais exigente.
- **Limiar absoluto (> 1 km² no ano):** capta qualquer município com incremento acima de 1 km².

**4. Cobertura dos dados (43,8% em R$ e 43,3% em parcelas), universo e valores nominais**
Fontes: **Sicor (BCB) e Prodes municipal (INPE) via Base dos Dados, mais a MDCR (BCB), de 2013 a 2023**. Na ouro real, a cobertura é de **43,8% em R$** frente à MDCR na Amazônia Legal (R$ 192,6 bi de R$ 439,9 bi) e **43,3% das parcelas** do Sicor. O universo identificado corresponde a **crédito com recursos equalizados e de fundos constitucionais** (fontes de mercado ficam sem município no Sicor); porte e instituição valem apenas para esse universo. Como robustez, a mesma regra na MDCR completa dá **73,8%**, contra **76,2%** na ouro. Valores nominais em R$.

**5. Confronto com a referência da CPI (17% recente e 36% acumulado)**
As estimativas da CPI (**17%** para desmatamento recente 2020 a 2023 e **36%** acumulado desde 2009) **não são diretamente comparáveis** às taxas deste painel.

**6. Limitações: o que esta análise não permite afirmar**
- **Se o crédito foi o motivo do desmatamento.** Não dá para saber. O painel mostra que o crédito chegou a municípios que desmataram, não que um causou o outro.
- **Quem desmatou.** O cruzamento é por município: todo o crédito de um município que desmatou conta como exposto, inclusive o de quem não desmatou.
- **O retrato de todo o crédito rural.** A base cobre 43,8% do valor da MDCR; o crédito de mercado vem sem município e fica de fora.
- **Um número único.** A taxa depende da regra (76,2% por área, 92,2% com 1 km² absoluto); nenhum limiar é oficial.
- **Desmatamento legal ou ilegal.** O Prodes não faz essa separação.
- **Igualdade com a CPI.** A CPI mede por imóvel, no Brasil todo, de 2020 a 2024.
"""
    return html.Div(
        dbc.Card(dbc.CardBody(dcc.Markdown(texto, style={"lineHeight": "1.6", "fontSize": "13.5px"})), style={"borderColor": "var(--impacta-border)", "maxWidth": "960px", "margin": "0 auto"}),
        className="p-4",
    )


@app.callback(
    Output("dl-csv", "data"),
    Input("btn-csv", "n_clicks"),
    State("f-anos", "value"),
    State("f-fin", "value"),
    State("f-porte", "value"),
    State("f-inst", "value"),
    State("f-def", "value"),
    prevent_initial_call=True,
)
def exportar_csv(_, anos, fin, porte, inst, definicao):
    df = d.filtrar(anos, fin, porte, inst)
    mun = d.por_municipio(df, definicao)
    return dcc.send_data_frame(mun.to_csv, "ps_impacta_municipios_exposicao.csv", index=False)


@app.callback(
    Output("dl-geojson", "data"),
    Input("btn-geojson", "n_clicks"),
    State("f-anos", "value"),
    State("f-fin", "value"),
    State("f-porte", "value"),
    State("f-inst", "value"),
    State("f-def", "value"),
    prevent_initial_call=True,
)
def exportar_geojson(_, anos, fin, porte, inst, definicao):
    df = d.filtrar(anos, fin, porte, inst)
    mun = d.por_municipio(df, definicao)
    gdf = d.camada_h3_prodes(mun, res=3)
    return dict(content=gdf.to_json(), filename="ps_impacta_h3_prodes.geojson")


def _aquecer_views():
    """Pré-calcula as views da primeira tela (filtros padrão) ao subir o servidor."""
    try:
        for k in d.DEFINICOES:
            d.por_municipio(d.filtrar([2013, 2023]), k)
        noticias.noticias_do_dia(12)
        _rag_view("", (2013, 2023), (), (), (), "area", None)
    except Exception as exc:
        print("aquecimento falhou:", exc)


import threading
threading.Thread(target=_aquecer_views, daemon=True).start()


app.clientside_callback(
    """function (escuro) {
        document.documentElement.dataset.bsTheme = escuro ? "dark" : "light";
        return escuro ? "theme-dark" : "";
    }""",
    Output("app-root", "className"),
    Input("sw-dark", "value"),
)


@app.callback(
    Output("dl-pbi", "data"),
    Input("btn-pbi", "n_clicks"),
    State("f-anos", "value"),
    State("f-fin", "value"),
    State("f-porte", "value"),
    State("f-inst", "value"),
    State("f-def", "value"),
    prevent_initial_call=True,
)
def exportar_powerbi(_, anos, fin, porte, inst, definicao):
    import powerbi_export
    anos = anos or [d.ANOS[0], d.ANOS[-1]]
    pacote = powerbi_export.gerar_zip(anos, fin, porte, inst, definicao)
    return dcc.send_bytes(pacote, f"ps_impacta_powerbi_{anos[0]}_{anos[1]}.zip", type="application/zip")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8050"))
    app.run(host="0.0.0.0", port=port, debug=False)
