"""Cores dos gráficos Plotly no tema escuro do painel."""
from dash import dcc
from dash.development.base_component import Component
import plotly.graph_objects as go


FUNDO = "#14231D"
GRADE = "#31463C"
TEXTO = "#E7F3EB"
SUAVE = "#B7CBBE"
CORES = {
    "#122517": "#A8E0B4",
    "#0E3058": "#95BFFF",
    "#008B78": "#4CD7BF",
    "#5C7F66": "#ADCBB7",
    "#6B7280": "#C1CDDA",
    "#D7E6DF": "#617F73",
    "#B8C2BB": "#82958D",
}
CORES_MAPA = {
    "#D9EFEA": "#526D62",
    "#E6F7F4": "#526D62",
    "#00C2A8": "#038F81",
    "#0E3058": "#4DD8C0",
    "#122517": "#DBF7A4",
}


def _cor(cor):
    if isinstance(cor, str):
        return CORES.get(cor, cor)
    if isinstance(cor, (list, tuple)):
        return [_cor(valor) for valor in cor]
    return cor


def figura_escura(figura):
    """Cria uma cópia, preservando escalas, zoom inicial e dados da figura."""
    fig = go.Figure(figura)
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor=FUNDO,
        plot_bgcolor=FUNDO,
        font_color=TEXTO,
        title_font_color=TEXTO,
        hoverlabel=dict(bgcolor=FUNDO, bordercolor=GRADE, font_color=TEXTO),
    )
    fig.update_xaxes(gridcolor=GRADE, zerolinecolor=GRADE)
    fig.update_yaxes(gridcolor=GRADE, zerolinecolor=GRADE)
    fig.update_annotations(font_color=SUAVE)

    if fig.layout.map.style:
        fig.update_layout(map_style="carto-darkmatter", map_uirevision="mapa")

    for trace in fig.data:
        if trace.type in {"bar", "scatter"}:
            if trace.marker.color is not None:
                trace.marker.color = _cor(trace.marker.color)
            if trace.type == "scatter" and trace.line.color:
                trace.line.color = _cor(trace.line.color)
        if trace.type == "scattermap" and trace.marker.colorscale:
            trace.marker.colorscale = [
                (pos, CORES_MAPA.get(cor, cor)) for pos, cor in trace.marker.colorscale
            ]
        if trace.type == "choroplethmap":
            trace.colorscale = [(pos, CORES_MAPA.get(cor, cor)) for pos, cor in trace.colorscale]
            trace.marker.line.color = GRADE
        if trace.type == "heatmap":
            trace.colorscale = [(0, "#294439"), (1, "#16826C")]

    return fig


def aplicar(componentes):
    """Aplica o tema somente aos gráficos da aba renderizada."""
    if isinstance(componentes, dcc.Graph):
        componentes.figure = figura_escura(componentes.figure)
    elif isinstance(componentes, (list, tuple)):
        for componente in componentes:
            aplicar(componente)
    elif isinstance(componentes, Component):
        aplicar(getattr(componentes, "children", None))
