"""Gera o projeto Power BI (PBIP: modelo TMDL + relatório PBIR) do painel PS Impacta.

Uso: python powerbi/scripts/gerar_pbip.py <pasta powerbi> <PastaDados como o Windows a vê>

Relatório analítico com o visual do Dash (app/app.py): páginas Espacial, Temporal, Recortes e
Cobertura e CPI, sem IA, sem notícias e sem textos longos. Os dados vêm das views Parquet de powerbi/dados (exportar_dados.py).
"""
from __future__ import annotations

import json
import shutil
import sys
import uuid
from pathlib import Path

from tqdm import tqdm

RAIZ = Path(sys.argv[1])
PASTA_DADOS_WIN = sys.argv[2].replace("/", "\\")  # aceita //servidor/... ou C:/...
NOME = "PS Impacta"
SM = RAIZ / f"{NOME}.SemanticModel"
RP = RAIZ / f"{NOME}.Report"
NS = uuid.UUID("6f1d7c1e-3c43-4f0e-9a7e-5b1f0c2d9a11")

DARK, TEAL, TEAL_DARK, NAVY, CANVAS = "#122517", "#00C2A8", "#008B78", "#0E3058", "#F9FBF3"
TEXT, MUTED, BORDER, CINZA = "#333333", "#5A655D", "#DCE5D8", "#B8C2BB"
LON = (-74.2, -43.8)
LAT = (-18.2, 5.4)
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"
V_VISUAL, V_PAGE, V_REPORT = "2.4.0", "2.0.0", "3.0.0"


def gid(*partes) -> str:
    return str(uuid.uuid5(NS, "/".join(map(str, partes))))


def escrever(caminho: Path, texto: str) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(texto, encoding="utf-8", newline="\n")


def escrever_json(caminho: Path, obj) -> None:
    escrever(caminho, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


# ----------------------------------------------------------------------------- modelo
TABELAS = {
    "vw_municipio_ano": [("id_municipio", "string"), ("ano", "int64"), ("valor_nominal", "double"), ("contratos", "int64"),
                         ("exposto_a_area", "double"), ("exposto_a", "double"), ("exposto_b", "double"), ("exposto_a_amz", "double"), ("exposto_cpi_municipal", "double")],
    "dim_municipio": [("id_municipio", "string"), ("municipio", "string"), ("uf", "string"), ("lat", "double"), ("lon", "double"), ("area_km2", "double"), ("rotulo", "string")],
    "dim_ano": [("ano", "int64"), ("periodo", "string")],
    "dim_definicao": [("codigo", "string"), ("nome", "string"), ("regra", "string"), ("ordem", "int64")],
    "vw_finalidade": [("definicao", "string"), ("ano", "int64"), ("categoria", "string"), ("valor_nominal", "double"), ("valor_exposto", "double")],
    "vw_porte": [("definicao", "string"), ("ano", "int64"), ("categoria", "string"), ("valor_nominal", "double"), ("valor_exposto", "double")],
    "vw_instituicao": [("definicao", "string"), ("ano", "int64"), ("categoria", "string"), ("valor_nominal", "double"), ("valor_exposto", "double")],
    "vw_prodes_h3": [("h3_cell", "string"), ("ano", "int64"), ("desmate_km2", "double"), ("area_km2", "double"), ("n_poligonos", "int64"), ("lat", "double"), ("lon", "double")],
    "vw_conc_ano": [("ano", "int64"), ("mdcr_amazonia_legal", "double"), ("ouro", "double"), ("perda_cobertura", "double"), ("cobertura_ouro_pct", "double"), ("contratos_distintos", "int64")],
    "vw_conc_fonte": [("ordem", "int64"), ("id_fonte_recurso", "string"), ("fonte", "string"), ("ouro", "double"), ("perda_cobertura", "double"), ("cobertura_ouro_pct", "double")],
    "vw_conc_uf_ano": [("ano", "int64"), ("sigla_uf", "string"), ("mdcr_amazonia_legal", "double"), ("ouro", "double"), ("cobertura_ouro_pct", "double")],
    "vw_conc_exposicao": [("base", "string"), ("ano", "int64"), ("valor", "double"), ("valor_exposto", "double"), ("exposto_pct", "double")],
    "ref_cpi_baseline": [("ordem", "int64"), ("referencia", "string"), ("valor_pct", "double"), ("grupo", "string")],
    "ref_cpi_diferencas": [("ordem", "int64"), ("dimensao", "string"), ("este_painel", "string"), ("referencia_cpi", "string")],
}
ORDENAR_POR = {("dim_definicao", "nome"): "ordem", ("vw_conc_fonte", "fonte"): "ordem", ("ref_cpi_baseline", "referencia"): "ordem", ("ref_cpi_diferencas", "dimensao"): "ordem"}
OCULTAS = {("vw_municipio_ano", "id_municipio"), ("vw_municipio_ano", "ano"), ("vw_finalidade", "ano"), ("vw_porte", "ano"), ("vw_instituicao", "ano"), ("vw_prodes_h3", "ano")}
RELACOES = [
    ("vw_municipio_ano", "id_municipio", "dim_municipio", "id_municipio"),
    ("vw_municipio_ano", "ano", "dim_ano", "ano"),
    ("vw_finalidade", "ano", "dim_ano", "ano"),
    ("vw_porte", "ano", "dim_ano", "ano"),
    ("vw_instituicao", "ano", "dim_ano", "ano"),
    ("vw_prodes_h3", "ano", "dim_ano", "ano"),
    ("vw_conc_ano", "ano", "dim_ano", "ano"),
    ("vw_conc_uf_ano", "ano", "dim_ano", "ano"),
    ("vw_conc_exposicao", "ano", "dim_ano", "ano"),
]
M_TIPO = {"string": "type text", "int64": "Int64.Type", "double": "type number"}

F = "vw_municipio_ano"
BRL = 'IF ( {v} >= 1e9, "R$ " & FORMAT ( {v} / 1e9, "#,0.0" ) & " bi", "R$ " & FORMAT ( {v} / 1e6, "#,0.0" ) & " mi" )'


def rec_medidas(prefixo: str, tabela: str) -> list[tuple[str, str, str]]:
    return [
        (f"{prefixo} crédito", f'VAR d = [Def] RETURN CALCULATE ( SUM ( {tabela}[valor_nominal] ), {tabela}[definicao] = d )', "#,0"),
        (f"{prefixo} exposto", f'VAR d = [Def] RETURN CALCULATE ( SUM ( {tabela}[valor_exposto] ), {tabela}[definicao] = d )', "#,0"),
        (f"{prefixo} taxa", f"DIVIDE ( [{prefixo} exposto], [{prefixo} crédito] )", "0.0%"),
        (f"{prefixo} participação", f"DIVIDE ( [{prefixo} exposto], CALCULATE ( [{prefixo} exposto], ALLSELECTED ( {tabela}[categoria] ) ) )", "0.0%"),
    ]


MEDIDAS: list[tuple[str, str, str]] = [
    ("Def", 'SELECTEDVALUE ( dim_definicao[codigo], "A-área" )', ""),
    ("Def nome", "LOOKUPVALUE ( dim_definicao[nome], dim_definicao[codigo], [Def] )", ""),
    ("Def regra", "LOOKUPVALUE ( dim_definicao[regra], dim_definicao[codigo], [Def] )", ""),
    ("Crédito", f"SUM ( {F}[valor_nominal] )", '"R$" #,0'),
    ("Exposto", f'SWITCH ( [Def], "A", SUM ( {F}[exposto_a] ), "B", SUM ( {F}[exposto_b] ), "A-Amz", SUM ( {F}[exposto_a_amz] ), "CPI-municipal", SUM ( {F}[exposto_cpi_municipal] ), SUM ( {F}[exposto_a_area] ) )', '"R$" #,0'),
    ("% exposto", "DIVIDE ( [Exposto], [Crédito] )", "0.0%"),
    ("% A-área", f"DIVIDE ( SUM ( {F}[exposto_a_area] ), [Crédito] )", "0.0%"),
    ("% A", f"DIVIDE ( SUM ( {F}[exposto_a] ), [Crédito] )", "0.0%"),
    ("% B", f"DIVIDE ( SUM ( {F}[exposto_b] ), [Crédito] )", "0.0%"),
    ("% A-Amz", f"DIVIDE ( SUM ( {F}[exposto_a_amz] ), [Crédito] )", "0.0%"),
    ("% CPI-municipal", f"DIVIDE ( SUM ( {F}[exposto_cpi_municipal] ), [Crédito] )", "0.0%"),
    ("Contratos", "SUM ( vw_conc_ano[contratos_distintos] )", "#,0"),
    ("Municípios", f"DISTINCTCOUNT ( {F}[id_municipio] )", "#,0"),
    ("Crédito (R$ bi)", "DIVIDE ( [Crédito], 1e9 )", "#,0.0"),
    ("Exposto (R$ mi)", "DIVIDE ( [Exposto], 1e6 )", "#,0.0"),
    ("Participação", "DIVIDE ( [Exposto], CALCULATE ( [Exposto], ALLSELECTED ( dim_municipio ) ) )", "0.0%"),
    ("Rank", 'IF ( ISINSCOPE ( dim_municipio[rotulo] ), "#" & FORMAT ( RANKX ( ALLSELECTED ( dim_municipio[rotulo] ), [Exposto],, DESC, Dense ), "00" ) )', ""),
    ("Faixa", 'VAR t = [% exposto] RETURN SWITCH ( TRUE (), ISBLANK ( t ), BLANK (), t < 0.0001, "0% (não exposto)", t <= 0.3333, "1% a 33%", t <= 0.6666, "34% a 66%", "67% a 100%" )', ""),
    ("Cor faixa", f'VAR t = [% exposto] RETURN SWITCH ( TRUE (), t < 0.0001, "{CINZA}", t <= 0.3333, "#9BE3D6", t <= 0.6666, "#00A08A", "{DARK}" )', ""),
    ("Lon", "IF ( [Crédito] > 0, AVERAGE ( dim_municipio[lon] ) )", "0.000"),
    ("Lat", "IF ( [Crédito] > 0, AVERAGE ( dim_municipio[lat] ) )", "0.000"),
    ("Anos selecionados", "COUNTROWS ( VALUES ( dim_ano[ano] ) )", "0"),
    ("Desmate médio (km²)", "DIVIDE ( SUM ( vw_prodes_h3[desmate_km2] ), [Anos selecionados] )", "#,0.0"),
    ("Desmate por 1.000 km²", "DIVIDE ( [Desmate médio (km²)], AVERAGE ( vw_prodes_h3[area_km2] ) ) * 1000", "#,0.00"),
    ("Lon H3", "AVERAGE ( vw_prodes_h3[lon] )", "0.000"),
    ("Lat H3", "AVERAGE ( vw_prodes_h3[lat] )", "0.000"),
    ("Cor desmate", 'VAR v = [Desmate médio (km²)] RETURN SWITCH ( TRUE (), v < 5, "#E6F7F4", v < 25, "#9BE3D6", v < 75, "#00C2A8", v < 150, "#008B78", "#0E3058" )', ""),
    # períodos (aba 4)
    ("Crédito P1", 'CALCULATE ( [Crédito], REMOVEFILTERS ( dim_ano ), dim_ano[periodo] = "2013–2017" )', '"R$" #,0'),
    ("Exposto P1", 'CALCULATE ( [Exposto], REMOVEFILTERS ( dim_ano ), dim_ano[periodo] = "2013–2017" )', '"R$" #,0'),
    ("Crédito P2", 'CALCULATE ( [Crédito], REMOVEFILTERS ( dim_ano ), dim_ano[periodo] = "2018–2023" )', '"R$" #,0'),
    ("Exposto P2", 'CALCULATE ( [Exposto], REMOVEFILTERS ( dim_ano ), dim_ano[periodo] = "2018–2023" )', '"R$" #,0'),
    ("Taxa 2013–2017", "DIVIDE ( [Exposto P1], [Crédito P1] )", "0.0%"),
    ("Taxa 2018–2023", "DIVIDE ( [Exposto P2], [Crédito P2] )", "0.0%"),
    ("Exposto 2013–2017 (R$ mi)", "DIVIDE ( [Exposto P1], 1e6 )", "#,0.0"),
    ("Exposto 2018–2023 (R$ mi)", "DIVIDE ( [Exposto P2], 1e6 )", "#,0.0"),
    ("Variação (R$ mi)", "DIVIDE ( [Exposto P2] - [Exposto P1], 1e6 )", "+#,0.0;-#,0.0;0.0"),
    ("Variação taxa (p.p.)", "IF ( [Crédito P1] + [Crédito P2] > 0, ( COALESCE ( [Taxa 2018–2023], 0 ) - COALESCE ( [Taxa 2013–2017], 0 ) ) * 100 )", "+0.0;-0.0;0.0"),
    ("Movimento", 'VAR e1 = COALESCE ( [Taxa 2013–2017], 0 ) >= 0.5 VAR e2 = COALESCE ( [Taxa 2018–2023], 0 ) >= 0.5 RETURN IF ( HASONEVALUE ( dim_municipio[id_municipio] ) && [Crédito P1] + [Crédito P2] > 0, SWITCH ( TRUE (), NOT e1 && e2, "Entrou na exposição", e1 && NOT e2, "Saiu da exposição", e1 && e2, "Permaneceu exposto", "Permaneceu abaixo de 50%" ) )', ""),
    ("Entraram", "SUMX ( VALUES ( dim_municipio[id_municipio] ), IF ( COALESCE ( [Taxa 2013–2017], 0 ) < 0.5 && COALESCE ( [Taxa 2018–2023], 0 ) >= 0.5, 1, 0 ) )", "0"),
    ("Saíram", "SUMX ( VALUES ( dim_municipio[id_municipio] ), IF ( COALESCE ( [Taxa 2013–2017], 0 ) >= 0.5 && COALESCE ( [Taxa 2018–2023], 0 ) < 0.5 && [Crédito P1] + [Crédito P2] > 0, 1, 0 ) )", "0"),
    ("Permaneceram", "SUMX ( VALUES ( dim_municipio[id_municipio] ), IF ( COALESCE ( [Taxa 2013–2017], 0 ) >= 0.5 && COALESCE ( [Taxa 2018–2023], 0 ) >= 0.5, 1, 0 ) )", "0"),
    ("Lon P1", "IF ( [Crédito P1] > 0, AVERAGE ( dim_municipio[lon] ) )", "0.000"),
    ("Lat P1", "IF ( [Crédito P1] > 0, AVERAGE ( dim_municipio[lat] ) )", "0.000"),
    ("Lon P2", "IF ( [Crédito P2] > 0, AVERAGE ( dim_municipio[lon] ) )", "0.000"),
    ("Lat P2", "IF ( [Crédito P2] > 0, AVERAGE ( dim_municipio[lat] ) )", "0.000"),
    ("Cor P1", f'VAR v = [Exposto P1] RETURN SWITCH ( TRUE (), v <= 0, "{CINZA}", v < 5e7, "#9BE3D6", v < 2.5e8, "#00C2A8", v < 1e9, "#008B78", "{DARK}" )', ""),
    ("Cor P2", f'VAR v = [Exposto P2] RETURN SWITCH ( TRUE (), v <= 0, "{CINZA}", v < 5e7, "#9BE3D6", v < 2.5e8, "#00C2A8", v < 1e9, "#008B78", "{DARK}" )', ""),
    # 2020–2023 (aba 5)
    ("Crédito 2020–2023", "CALCULATE ( [Crédito], REMOVEFILTERS ( dim_ano ), dim_ano[ano] >= 2020 )", '"R$" #,0'),
    ("Exposto 2020–2023", "CALCULATE ( [Exposto], REMOVEFILTERS ( dim_ano ), dim_ano[ano] >= 2020 )", '"R$" #,0'),
    ("Crédito 2020–2023 (R$ mi)", "DIVIDE ( [Crédito 2020–2023], 1e6 )", "#,0.0"),
    ("Exposto 2020–2023 (R$ mi)", "DIVIDE ( [Exposto 2020–2023], 1e6 )", "#,0.0"),
    ("Taxa 2020–2023", "DIVIDE ( [Exposto 2020–2023], [Crédito 2020–2023] )", "0.0%"),
    ("Participação 2020–2023", "DIVIDE ( [Exposto 2020–2023], CALCULATE ( [Exposto 2020–2023], ALLSELECTED ( dim_municipio ) ) )", "0.0%"),
    ("Rank 2020–2023", 'IF ( ISINSCOPE ( dim_municipio[rotulo] ), "#" & FORMAT ( RANKX ( ALLSELECTED ( dim_municipio[rotulo] ), [Exposto 2020–2023],, DESC, Dense ), "00" ) )', ""),
    ("% A-área 2020–2023", "CALCULATE ( [% A-área], REMOVEFILTERS ( dim_ano ), dim_ano[ano] >= 2020 )", "0.0%"),
    ("% B 2020–2023", "CALCULATE ( [% B], REMOVEFILTERS ( dim_ano ), dim_ano[ano] >= 2020 )", "0.0%"),
    ("CPI recente", "0.17", "0.0%"),
    ("CPI desde 2009", "0.36", "0.0%"),
    ("Baseline", 'SWITCH ( SELECTEDVALUE ( ref_cpi_baseline[grupo] ), "Painel", [Taxa 2020–2023], "MDCR", CALCULATE ( [% exposto nas bases], REMOVEFILTERS ( dim_ano ), dim_ano[ano] >= 2020, vw_conc_exposicao[base] = "Crédito completo (MDCR)" ), DIVIDE ( SUM ( ref_cpi_baseline[valor_pct] ), 100 ) )', "0.0%"),
    ("Cor baseline", f'SWITCH ( SELECTEDVALUE ( ref_cpi_baseline[grupo] ), "Painel", "{TEAL}", "MDCR", "{NAVY}", "{CINZA}" )', ""),
    # conciliação MDCR (aba 2)
    ("MDCR (R$ bi)", "DIVIDE ( SUM ( vw_conc_ano[mdcr_amazonia_legal] ), 1e9 )", "#,0.0"),
    ("Ouro (R$ bi)", "DIVIDE ( SUM ( vw_conc_ano[ouro] ), 1e9 )", "#,0.0"),
    ("Cobertura (% em R$)", "DIVIDE ( SUM ( vw_conc_ano[ouro] ), SUM ( vw_conc_ano[mdcr_amazonia_legal] ) )", "0.0%"),
    ("Cobertura ouro", "[Cobertura (% em R$)]", "0.0%"),
    ("Na ouro (R$ bi)", "DIVIDE ( SUM ( vw_conc_fonte[ouro] ), 1e9 )", "#,0.0"),
    ("Fora da ouro (R$ bi)", "DIVIDE ( SUM ( vw_conc_fonte[perda_cobertura] ), 1e9 )", "#,0.0"),
    ("Cobertura UF", "DIVIDE ( SUM ( vw_conc_uf_ano[ouro] ), SUM ( vw_conc_uf_ano[mdcr_amazonia_legal] ) )", "0%"),
    ("Cor cobertura UF", 'VAR v = [Cobertura UF] RETURN SWITCH ( TRUE (), v < 0.2, "#F2FBF9", v < 0.4, "#C8F0E9", v < 0.6, "#8EE3D5", v < 0.8, "#3FD1BC", "#00C2A8" )', ""),
    ("% exposto nas bases", "DIVIDE ( SUM ( vw_conc_exposicao[valor_exposto] ), SUM ( vw_conc_exposicao[valor] ) )", "0.0%"),
    ("Exposição ouro (período)", 'CALCULATE ( [% exposto nas bases], REMOVEFILTERS ( vw_conc_exposicao ), vw_conc_exposicao[base] = "Camada ouro" )', "0.0%"),
    ("Exposição MDCR (período)", 'CALCULATE ( [% exposto nas bases], REMOVEFILTERS ( vw_conc_exposicao ), vw_conc_exposicao[base] = "Crédito completo (MDCR)" )', "0.0%"),
    *rec_medidas("Finalidade", "vw_finalidade"),
    *rec_medidas("Porte", "vw_porte"),
    *rec_medidas("Instituição", "vw_instituicao"),
    # textos dos cartões
    ("Texto crédito", 'IF ( [Crédito] > 0, "R$ " & FORMAT ( [Crédito] / 1e9, "#,0.0" ) & " bi", "—" )', ""),
    ("Texto municípios", 'FORMAT ( [Municípios], "#,0" ) & " municípios filtrados"', ""),
    ("Texto contratos", 'FORMAT ( [Contratos], "#,0" )', ""),
    ("Texto municípios contratos", 'FORMAT ( [Municípios], "#,0" ) & " municípios"', ""),
    ("Texto cobertura", 'FORMAT ( [Cobertura ouro], "0.0%" ) & " em R$"', ""),
    ("Texto P1", '"Exposto: R$ " & FORMAT ( [Exposto P1] / 1e9, "#,0.0" ) & " bi"', ""),
    ("Texto P2", 'VAR d = ( [Taxa 2018–2023] - [Taxa 2013–2017] ) * 100 RETURN "Exposto: R$ " & FORMAT ( [Exposto P2] / 1e9, "#,0.0" ) & " bi (" & IF ( d >= 0, "+", "" ) & FORMAT ( d, "0.0" ) & " p.p.)"', ""),
    ("Texto permaneceram", 'FORMAT ( [Permaneceram], "0" ) & " permaneceram expostos"', ""),
    ("Título top 15", '"Top 15 municípios por R$ exposto · agregado 2020 a 2023 (" & [Def nome] & ")"', ""),
    ("Título UF", '"Parcela exposta por UF entre os dois períodos · regra " & [Def]', ""),
]


def q(nome: str) -> str:
    return nome if nome.replace("_", "").isalnum() and nome.isascii() else "'" + nome.replace("'", "''") + "'"


def tmdl_tabela(nome: str, colunas) -> str:
    linhas = [f"table {nome}", f"\tlineageTag: {gid('t', nome)}", ""]
    for c, tipo in colunas:
        linhas += [f"\tcolumn {q(c)}", f"\t\tdataType: {tipo}"]
        if (nome, c) in OCULTAS:
            linhas.append("\t\tisHidden")
        if tipo == "double":
            linhas.append("\t\tformatString: #,0.00")
        linhas += [f"\t\tlineageTag: {gid('c', nome, c)}", "\t\tsummarizeBy: none", f"\t\tsourceColumn: {c}"]
        if (nome, c) in ORDENAR_POR:
            linhas.append(f"\t\tsortByColumn: {ORDENAR_POR[(nome, c)]}")
        linhas += ["", "\t\tannotation SummarizationSetBy = User", ""]
    tipos = ", ".join(f'{{"{c}", {M_TIPO[t]}}}' for c, t in colunas)
    linhas += [
        f"\tpartition {nome} = m",
        "\t\tmode: import",
        "\t\tsource =",
        "\t\t\t\tlet",
        f'\t\t\t\t    Fonte = Parquet.Document(File.Contents(PastaDados & "{nome}.parquet")),',
        "\t\t\t\t    Colunas = Table.SelectColumns(Fonte, {" + ", ".join(f'"{c}"' for c, _ in colunas) + "}),",
        f"\t\t\t\t    Tipos = Table.TransformColumnTypes(Colunas, {{{tipos}}})",
        "\t\t\t\tin",
        "\t\t\t\t    Tipos",
        "",
        "\tannotation PBI_ResultType = Table",
        "",
    ]
    return "\n".join(linhas)


def tmdl_medidas() -> str:
    linhas = ["table Medidas", f"\tlineageTag: {gid('t', 'Medidas')}", ""]
    for nome, expr, fmt in MEDIDAS:
        corpo = [l.rstrip() for l in expr.strip().splitlines() if l.strip()]
        if len(corpo) == 1:
            linhas.append(f"\tmeasure {q(nome)} = {corpo[0]}")
        else:
            linhas.append(f"\tmeasure {q(nome)} =")
            linhas += [f"\t\t\t{l}" for l in corpo]
        if fmt:
            linhas.append(f"\t\tformatString: {fmt}")
        linhas += [f"\t\tlineageTag: {gid('m', nome)}", ""]
    linhas += [
        "\tcolumn x",
        "\t\tdataType: int64",
        "\t\tisHidden",
        f"\t\tlineageTag: {gid('c', 'Medidas', 'x')}",
        "\t\tsummarizeBy: none",
        "\t\tsourceColumn: x",
        "",
        "\t\tannotation SummarizationSetBy = User",
        "",
        "\tpartition Medidas = m",
        "\t\tmode: import",
        "\t\tsource =",
        "\t\t\t\tlet",
        "\t\t\t\t    Fonte = #table(type table [x = Int64.Type], {})",
        "\t\t\t\tin",
        "\t\t\t\t    Fonte",
        "",
        "\tannotation PBI_ResultType = Table",
        "",
    ]
    return "\n".join(linhas)


def gerar_modelo() -> None:
    d = SM / "definition"
    escrever_json(SM / "definition.pbism", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2", "settings": {},
    })
    escrever_json(SM / ".platform", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "SemanticModel", "displayName": NOME},
        "config": {"version": "2.0", "logicalId": gid("sm")},
    })
    escrever(d / "database.tmdl", "database\n\tcompatibilityLevel: 1600\n")
    ordem = ["PastaDados", *TABELAS, "Medidas"]
    escrever(d / "model.tmdl", "\n".join([
        "model Model",
        "\tculture: pt-BR",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tsourceQueryCulture: pt-BR",
        "\tdataAccessOptions",
        "\t\tlegacyRedirects",
        "\t\treturnErrorValuesAsNull",
        "",
        "annotation __PBI_TimeIntelligenceEnabled = 0",
        "",
        f"annotation PBI_QueryOrder = {json.dumps(ordem, ensure_ascii=False)}",
        "",
        *[f"ref table {q(t)}" for t in [*TABELAS, "Medidas"]],
        "",
    ]))
    pasta = PASTA_DADOS_WIN.rstrip("\\") + "\\"
    escrever(d / "expressions.tmdl", "\n".join([
        f'expression PastaDados = "{pasta}" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]',
        f"\tlineageTag: {gid('e', 'PastaDados')}",
        "",
        "\tannotation PBI_ResultType = Text",
        "",
    ]))
    for nome, cols in TABELAS.items():
        escrever(d / "tables" / f"{nome}.tmdl", tmdl_tabela(nome, cols))
    escrever(d / "tables" / "Medidas.tmdl", tmdl_medidas())
    rel = []
    for a, ca, b, cb in RELACOES:
        rel += [f"relationship {gid('r', a, ca, b)}", f"\tfromColumn: {a}.{ca}", f"\ttoColumn: {b}.{cb}", ""]
    escrever(d / "relationships.tmdl", "\n".join(rel))


# ----------------------------------------------------------------------------- relatório
def L(v) -> dict:
    return {"expr": {"Literal": {"Value": v}}}


def S(texto: str) -> dict:
    return L("'" + texto.replace("'", "''") + "'")


def N(v: float) -> dict:
    return L(f"{v}D")


def B(v: bool) -> dict:
    return L("true" if v else "false")


def C(cor: str) -> dict:
    return {"solid": {"color": S(cor)}}


def col(t: str, c: str) -> dict:
    return {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}


def med(m: str) -> dict:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "Medidas"}}, "Property": m}}


def proj(campo: dict, nome: str | None = None) -> dict:
    tipo = "Column" if "Column" in campo else "Measure"
    ent = campo[tipo]["Expression"]["SourceRef"]["Entity"]
    prop = campo[tipo]["Property"]
    p = {"field": campo, "queryRef": f"{ent}.{prop}", "nativeQueryRef": prop}
    if nome:
        p["displayName"] = nome
    return p


def qref(campo: dict) -> str:
    tipo = "Column" if "Column" in campo else "Measure"
    return f"{campo[tipo]['Expression']['SourceRef']['Entity']}.{campo[tipo]['Property']}"


def cor_medida(m: str) -> dict:
    return {"solid": {"color": {"expr": med(m)}}}


class Pagina:
    def __init__(self, nome: str, titulo: str, altura: int):
        self.nome, self.titulo, self.altura, self.visuais, self.z = nome, titulo, altura, [], 0

    def add(self, nome, x, y, w, h, visual=None, filtros=None):
        self.z += 1
        v = {
            "$schema": f"{SCHEMA}/visualContainer/{V_VISUAL}/schema.json",
            "name": nome,
            "position": {"x": x, "y": y, "z": self.z * 100, "height": h, "width": w, "tabOrder": self.z * 100},
        }
        if visual:
            v["visual"] = visual
        if filtros:
            v["filterConfig"] = {"filters": filtros}
        self.visuais.append(v)
        return v


def moldura(titulo=None, subtitulo=None, subtitulo_medida=None, fundo="#FFFFFF", borda=BORDER, titulo_cor=DARK, titulo_medida=None):
    o = {
        "background": [{"properties": {"show": B(True), "color": C(fundo), "transparency": N(0)}}],
        "border": [{"properties": {"show": B(borda is not None), "color": C(borda or BORDER), "radius": N(4)}}],
        "visualHeader": [{"properties": {"show": B(False)}}],
        "dropShadow": [{"properties": {"show": B(False)}}],
    }
    if titulo or titulo_medida:
        t = {"show": B(True), "fontColor": C(titulo_cor), "fontSize": N(9.5), "bold": B(True), "fontFamily": S("Segoe UI Semibold")}
        t["text"] = {"expr": med(titulo_medida)} if titulo_medida else S(titulo)
        o["title"] = [{"properties": t}]
    else:
        o["title"] = [{"properties": {"show": B(False)}}]
    if subtitulo or subtitulo_medida:
        s = {"show": B(True), "fontColor": C(MUTED), "fontSize": N(8.5)}
        s["text"] = {"expr": med(subtitulo_medida)} if subtitulo_medida else S(subtitulo)
        o["subTitle"] = [{"properties": s}]
    return o


def caixa_texto(paragrafos, fundo=None, borda=None):
    pars = []
    for corridas, alinhamento in paragrafos:
        pars.append({
            "textRuns": [{"value": t, "textStyle": {k: v for k, v in estilo.items()}} for t, estilo in corridas],
            "horizontalTextAlignment": alinhamento,
        })
    vis = {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": pars}}]}, "drillFilterOtherVisuals": True}
    vco = {"visualHeader": [{"properties": {"show": B(False)}}], "dropShadow": [{"properties": {"show": B(False)}}]}
    vco["background"] = [{"properties": {"show": B(fundo is not None), "color": C(fundo or "#FFFFFF"), "transparency": N(0)}}]
    vco["border"] = [{"properties": {"show": B(borda is not None), "color": C(borda or BORDER), "radius": N(4)}}]
    vis["visualContainerObjects"] = vco
    return vis


def est(tam=10, cor=TEXT, negrito=False, fonte="Segoe UI"):
    e = {"fontSize": f"{tam}pt", "color": cor, "fontFamily": fonte}
    if negrito:
        e["fontWeight"] = "bold"
    return e


def cartao(medida: str, titulo: str, subtitulo=None, subtitulo_medida=None, cor=TEAL, tamanho=20, quebra=False):
    labels = {"color": C(DARK), "fontSize": N(tamanho), "fontFamily": S("Segoe UI Semibold" if not quebra else "Segoe UI")}
    if quebra:
        labels["wordWrap"] = B(True)
    return {
        "visualType": "card",
        "query": {"queryState": {"Values": {"projections": [proj(med(medida))]}}},
        "objects": {"labels": [{"properties": labels}], "categoryLabels": [{"properties": {"show": B(False)}}]},
        "visualContainerObjects": moldura(titulo, subtitulo, subtitulo_medida, borda=cor),
        "drillFilterOtherVisuals": True,
    }


def texto_longo(medida: str, titulo=None, subtitulo=None, tamanho=10, borda=BORDER, fundo="#FFFFFF"):
    v = cartao(medida, titulo, subtitulo, tamanho=tamanho, quebra=True, cor=borda)
    v["visualContainerObjects"]["background"] = [{"properties": {"show": B(True), "color": C(fundo), "transparency": N(0)}}]
    v["objects"]["labels"][0]["properties"]["color"] = C(TEXT)
    return v


def eixos(cat=None, val=None, sec=None):
    o = {}
    o["categoryAxis"] = [{"properties": {"showAxisTitle": B(False), "fontSize": N(8), **(cat or {})}}]
    o["valueAxis"] = [{"properties": {"fontSize": N(8), "gridlineColor": C("#E3E8E1"), **(val or {}), **(sec or {})}}]
    o["legend"] = [{"properties": {"show": B(True), "position": S("Top"), "fontSize": N(8)}}]
    return o


def cores_series(pares):
    return [{"properties": {"fill": C(cor)}, "selector": {"metadata": qref(campo)}} for campo, cor in pares]


def grafico(tipo, estado, titulo, objetos=None, ordem=None, subtitulo=None, titulo_medida=None):
    v = {
        "visualType": tipo,
        "query": {"queryState": {k: {"projections": p} for k, p in estado.items()}},
        "objects": objetos or {},
        "visualContainerObjects": moldura(titulo, subtitulo, titulo_medida=titulo_medida),
        "drillFilterOtherVisuals": True,
    }
    if ordem:
        v["query"]["sortDefinition"] = {"sort": [{"field": c, "direction": d} for c, d in ordem], "isDefaultSort": False}
    return v


def tabela(colunas, titulo, ordem=None, cabecalho=DARK, fonte=8.5, titulo_medida=None):
    v = grafico("tableEx", {"Values": colunas}, titulo, {
        "columnHeaders": [{"properties": {"backColor": C(cabecalho), "fontColor": C("#FFFFFF"), "fontSize": N(fonte), "wordWrap": B(True)}}],
        "values": [{"properties": {"fontSize": N(fonte), "wordWrap": B(True)}}],
        "total": [{"properties": {"totals": B(False)}}],
    }, ordem, titulo_medida=titulo_medida)
    return v


def mapa(x, y, cor_m, titulo_cat=None, tamanho=None, dicas=None, categoria=None):
    estado = {
        "Category": [proj(categoria or col("dim_municipio", "rotulo"), "Município")],
        "X": [proj(med(x), "Longitude")],
        "Y": [proj(med(y), "Latitude")],
    }
    if tamanho:
        estado["Size"] = [proj(med(tamanho))]
    if dicas:
        estado["Tooltips"] = [proj(med(m)) for m in dicas]
    objetos = {
        "categoryAxis": [{"properties": {"show": B(False), "start": N(LON[0]), "end": N(LON[1]), "gridlineShow": B(False), "showAxisTitle": B(False)}}],
        "valueAxis": [{"properties": {"show": B(False), "start": N(LAT[0]), "end": N(LAT[1]), "gridlineShow": B(False), "showAxisTitle": B(False)}}],
        "legend": [{"properties": {"show": B(False)}}],
        "categoryLabels": [{"properties": {"show": B(False)}}],
        "fillPoint": [{"properties": {"show": B(True)}}],
        "dataPoint": [{"properties": {"fill": cor_medida(cor_m)}, "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}],
        "plotArea": [{"properties": {"transparency": N(0), "image": {"image": {
            "name": S("mapa_fundo.png"),
            "url": {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1, "ItemName": "mapa_fundo.png"}}},
            "scaling": S("Fill"),
        }}}}],
    }
    v = grafico("scatterChart", estado, None, objetos)
    v["visualContainerObjects"]["padding"] = [{"properties": {"top": N(0), "bottom": N(0), "left": N(0), "right": N(0)}}]
    return v


def slicer(campo, titulo, modo="Dropdown", grupo=None, unico=False, padrao=None):
    objetos = {
        "data": [{"properties": {"mode": S(modo)}}],
        "header": [{"properties": {"show": B(True), "text": S(titulo), "fontColor": C(NAVY), "fontSize": N(8.5), "bold": B(True)}}],
        "items": [{"properties": {"fontSize": N(9)}}],
    }
    if unico:
        objetos["selection"] = [{"properties": {"singleSelect": B(True), "strictSingleSelect": B(True)}}]
    if padrao:
        t = campo["Column"]["Expression"]["SourceRef"]["Entity"]
        p = campo["Column"]["Property"]
        objetos["general"] = [{"properties": {"filter": {"filter": {
            "Version": 2,
            "From": [{"Name": "s", "Entity": t, "Type": 0}],
            "Where": [{"Condition": {"In": {
                "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "s"}}, "Property": p}}],
                "Values": [[{"Literal": {"Value": "'" + padrao + "'"}}]],
            }}}],
        }}}}]
    v = {
        "visualType": "slicer",
        "query": {"queryState": {"Values": {"projections": [proj(campo)]}}},
        "objects": objetos,
        "visualContainerObjects": moldura(None, borda=None, fundo=CANVAS),
        "drillFilterOtherVisuals": True,
    }
    if grupo:
        v["syncGroup"] = {"groupName": grupo, "fieldChanges": True, "filterChanges": True}
    return v


def topn(nome, campo_col, medida, n):
    t = campo_col["Column"]["Expression"]["SourceRef"]["Entity"]
    p = campo_col["Column"]["Property"]
    return {
        "name": nome,
        "field": campo_col,
        "type": "TopN",
        "filter": {
            "Version": 2,
            "From": [
                {"Name": "subquery", "Expression": {"Subquery": {"Query": {
                    "Version": 2,
                    "From": [{"Name": "d", "Entity": t, "Type": 0}, {"Name": "m", "Entity": "Medidas", "Type": 0}],
                    "Select": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": p}, "Name": "field"}],
                    "OrderBy": [{"Direction": 2, "Expression": {"Measure": {"Expression": {"SourceRef": {"Source": "m"}}, "Property": medida}}}],
                    "Top": n,
                }}}, "Type": 2},
                {"Name": "d", "Entity": t, "Type": 0},
            ],
            "Where": [{"Condition": {"In": {
                "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": p}}],
                "Table": {"SourceRef": {"Source": "subquery"}},
            }}}],
        },
    }


def barras_recorte(prefixo, tabela_rec, titulo):
    return grafico("clusteredBarChart", {
        "Category": [proj(col(tabela_rec, "categoria"), "Categoria")],
        "Y": [proj(med(f"{prefixo} taxa"), "Taxa exposta na categoria"), proj(med(f"{prefixo} participação"), "Participação no total exposto")],
    }, titulo, {
        **eixos(None, {"start": N(0), "end": N(1)}),
        "dataPoint": cores_series([(med(f"{prefixo} taxa"), NAVY), (med(f"{prefixo} participação"), TEAL)]),
        "labels": [{"properties": {"show": B(True), "fontSize": N(7)}}],
    }, ordem=[(med(f"{prefixo} participação"), "Descending")], subtitulo="Taxa exposta e participação no exposto (%, escala 0–100%)")



W = 1440
Y0 = 196  # início do conteúdo, abaixo do cabeçalho e da linha do tempo


def cabecalho(p: Pagina) -> None:
    p.add("cab_faixa", 0, 0, W, 56, caixa_texto([
        ([("CRÉDITO RURAL E DESMATAMENTO · AMAZÔNIA LEGAL", est(12, "#FFFFFF", True, "Segoe UI Semibold"))], "left"),
        ([("Analytics · Sicor, Prodes e MDCR (2013 a 2023)", est(8.5, "#D9F9E6"))], "left"),
    ], fundo=DARK))
    p.add("cab_selo", 1190, 14, 235, 28, caixa_texto([([("CAMADA OURO · SOMENTE LEITURA", est(8.5, "#8EE0B0", True))], "center")], fundo="#0D1F12", borda="#8EE0B0"))
    p.add("cab_linha", 0, 56, W, 4, caixa_texto([([(" ", est(1))], "left")], fundo=TEAL))
    p.add("cab_cobertura", 0, 60, W, 26, caixa_texto([([
        ("Cobertura da ouro: 43,8% do crédito da MDCR em R$. ", est(8.5, NAVY, True)),
        ("Valores nominais. Medida descritiva por município-ano, não causal.", est(8.5, TEXT)),
    ], "left")], fundo="#E8F6F3"))
    p.add("cab_abas", 0, 88, W, 36, {
        "visualType": "pageNavigator",
        "objects": {},
        "visualContainerObjects": {"background": [{"properties": {"show": B(True), "color": C("#FFFFFF"), "transparency": N(0)}}], "visualHeader": [{"properties": {"show": B(False)}}]},
        "drillFilterOtherVisuals": True,
    })
    y = 128
    p.add("f_ano", 10, y, 260, 58, slicer(col("dim_ano", "ano"), "Linha do tempo (ano)", "Between", "ano"))
    if p.nome == "p3_recortes":
        p.add("f_fin", 280, y, 250, 58, slicer(col("vw_finalidade", "categoria"), "Filtrar gráfico de finalidade"))
        p.add("f_porte", 540, y, 250, 58, slicer(col("vw_porte", "categoria"), "Filtrar gráfico de porte"))
        p.add("f_inst", 800, y, 250, 58, slicer(col("vw_instituicao", "categoria"), "Filtrar gráfico de instituição"))
    p.add("f_def", 1060, y, 370, 58, slicer(col("dim_definicao", "nome"), "Definição de exposição", grupo="definicao", unico=True,
                                             padrao="A-área · ≥ 1 km² por 1.000 km²"))


def rodape(p: Pagina) -> None:
    p.add("rodape", 10, p.altura - 40, 1420, 34, caixa_texto([([(
        "Fontes: BCB, Sicor e MDCR; INPE, Prodes municipal (via Base dos Dados). Camada ouro do pipeline PS Impacta.",
        est(7.5, MUTED))], "left")], fundo="#FFFFFF", borda=BORDER))


def cabecalho_mapa(p, nome, x, y, w, titulo, legenda, cor=DARK):
    p.add(nome, x, y, w, 40, caixa_texto([
        ([(titulo, est(8.5, cor, True))], "left"),
        ([(legenda, est(7.5, MUTED))], "left"),
    ], fundo="#FFFFFF", borda=BORDER))


def kpis(p, y, itens, altura=95):
    xs = [10, 368, 726, 1084]
    for (nome, visual), x in zip(itens, xs):
        p.add(nome, x, y, 346 if x == 1084 else 348, altura, visual)


def pagina_espacial() -> Pagina:
    p = Pagina("p1_espacial", "Espacial", 1010)
    cabecalho(p)
    kpis(p, Y0, [
        ("k_cred", cartao("Texto crédito", "CRÉDITO NO RECORTE", subtitulo_medida="Texto municípios", cor=DARK)),
        ("k_area", cartao("% A-área", "EXPOSTO · A-ÁREA", "Desmate > 1 km² por 1.000 km² (principal)", cor=TEAL)),
        ("k_a", cartao("% A", "EXPOSTO · A", "Desmate > 1 km² no ano", cor=NAVY)),
        ("k_b", cartao("% B", "EXPOSTO · B", "Desmate > 1 km² em 3 anos", cor="#6B7280")),
    ])
    y = Y0 + 105
    largura, alt = 520, 404
    cabecalho_mapa(p, "mapa1_tit", 10, y, largura, "MUNICÍPIOS · CRÉDITO EXPOSTO (SICOR)",
                   "Tamanho = R$ exposto · cor = % exposto: cinza 0% · claro 1–33% · teal 34–66% · escuro 67–100%")
    p.add("mapa1", 10, y + 40, largura, alt, mapa("Lon", "Lat", "Cor faixa", tamanho="Exposto", dicas=["Exposto (R$ mi)", "% exposto", "Faixa"]))
    cabecalho_mapa(p, "mapa2_tit", 540, y, largura, "GRADE H3 · DESMATAMENTO (PRODES, NÃO CRÉDITO)",
                   "Desmate médio anual (km²) por célula: <5 · 5–25 · 25–75 · 75–150 · ≥150 (claro → escuro)", NAVY)
    p.add("mapa2", 540, y + 40, largura, alt, mapa("Lon H3", "Lat H3", "Cor desmate", tamanho="Desmate médio (km²)",
                                                    dicas=["Desmate médio (km²)", "Desmate por 1.000 km²"], categoria=col("vw_prodes_h3", "h3_cell")))
    p.add("ranking", 1070, y, 360, alt + 40, tabela([
        proj(med("Rank"), "#"), proj(col("dim_municipio", "rotulo"), "Município"),
        proj(med("Exposto (R$ mi)"), "R$ exposto (mi)"), proj(med("Participação"), "% do exposto"),
    ], "RANKING R$ EXPOSTO", ordem=[(med("Exposto (R$ mi)"), "Descending")], cabecalho=NAVY))
    y += alt + 50
    p.add("uf", 10, y, 1420, p.altura - 50 - y, grafico("clusteredColumnChart", {
        "Category": [proj(col("dim_municipio", "uf"), "UF")],
        "Y": [proj(med("% exposto"), "% exposto")],
    }, "Parcela exposta por UF (% do crédito da UF, escala 0–100%; período e definição selecionados)", {
        **eixos(None, {"start": N(0), "end": N(1)}),
        "legend": [{"properties": {"show": B(False)}}],
        "dataPoint": cores_series([(med("% exposto"), TEAL)]),
        "labels": [{"properties": {"show": B(True), "fontSize": N(7)}}],
    }, ordem=[(col("dim_municipio", "uf"), "Ascending")]))
    rodape(p)
    return p


def pagina_temporal() -> Pagina:
    p = Pagina("p2_temporal", "Temporal", 1450)
    cabecalho(p)
    ano = col("dim_ano", "ano")
    y = Y0
    p.add("cred_ano", 10, y, 705, 270, grafico("lineClusteredColumnComboChart", {
        "Category": [proj(ano, "Ano")],
        "Y": [proj(med("Crédito (R$ bi)"), "Crédito (R$ bi)")],
        "Y2": [proj(med("% exposto"), "% exposto (definição ativa)")],
    }, "Crédito por ano (R$ bi, eixo esquerdo) e parcela exposta (eixo direito, 0–100%)", {
        **eixos({"axisType": S("Categorical")}, {"start": N(0)}, {"secShow": B(True), "secStart": N(0), "secEnd": N(1)}),
        "dataPoint": cores_series([(med("Crédito (R$ bi)"), NAVY), (med("% exposto"), TEAL)]),
    }))
    p.add("exp_ano", 725, y, 705, 270, grafico("lineChart", {
        "Category": [proj(ano, "Ano")],
        "Y": [proj(med("% A-área"), "A-área"), proj(med("% A"), "A"), proj(med("% B"), "B"), proj(med("% A-Amz"), "A-Amz"), proj(med("% CPI-municipal"), "CPI-municipal")],
    }, "Parcela exposta por definição (% do crédito, escala 0–100%)", {
        **eixos({"axisType": S("Categorical")}, {"start": N(0), "end": N(1)}),
        "dataPoint": cores_series([(med("% A-área"), TEAL), (med("% A"), NAVY), (med("% B"), "#5C7F66"), (med("% A-Amz"), "#C98B2B"), (med("% CPI-municipal"), "#8856A7")]),
    }))
    y += 280
    kpis(p, y, [
        ("k_p1", cartao("Taxa 2013–2017", "TAXA 2013–2017", subtitulo_medida="Texto P1", cor=NAVY)),
        ("k_p2", cartao("Taxa 2018–2023", "TAXA 2018–2023", subtitulo_medida="Texto P2", cor=TEAL)),
        ("k_ent", cartao("Entraram", "ENTRARAM NA EXPOSIÇÃO", "Municípios que passaram de < 50% para ≥ 50%", cor=DARK)),
        ("k_sai", cartao("Saíram", "SAÍRAM DA EXPOSIÇÃO", subtitulo_medida="Texto permaneceram", cor="#6B7280")),
    ])
    y += 105
    largura, alt = 705, 547
    leg = "Mesma escala nos dois mapas · R$ exposto no período: cinza 0 · < 50 mi · 50–250 mi · 250 mi–1 bi · ≥ 1 bi (claro → escuro)"
    cabecalho_mapa(p, "m1_tit", 10, y, largura, "2013 A 2017 · R$ EXPOSTO POR MUNICÍPIO", leg)
    cabecalho_mapa(p, "m2_tit", 725, y, largura, "2018 A 2023 · R$ EXPOSTO POR MUNICÍPIO", leg)
    p.add("m1", 10, y + 40, largura, alt, mapa("Lon P1", "Lat P1", "Cor P1", dicas=["Exposto 2013–2017 (R$ mi)", "Taxa 2013–2017"]))
    p.add("m2", 725, y + 40, largura, alt, mapa("Lon P2", "Lat P2", "Cor P2", dicas=["Exposto 2018–2023 (R$ mi)", "Taxa 2018–2023"]))
    y += 40 + alt + 10
    p.add("movimento", 10, y, 1420, p.altura - 50 - y, tabela([
        proj(col("dim_municipio", "rotulo"), "Município"), proj(med("Movimento")),
        proj(med("Exposto 2013–2017 (R$ mi)"), "Exposto 2013–2017 (R$ mi)"), proj(med("Exposto 2018–2023 (R$ mi)"), "Exposto 2018–2023 (R$ mi)"),
        proj(med("Variação (R$ mi)"), "Variação (R$ mi)"), proj(med("Variação taxa (p.p.)"), "Variação taxa (p.p.)"),
    ], "Municípios por variação do R$ exposto entre os períodos (comparação fixa 2013–2017 × 2018–2023)", ordem=[(med("Variação (R$ mi)"), "Descending")]))
    rodape(p)
    return p


def pagina_recortes() -> Pagina:
    p = Pagina("p3_recortes", "Recortes", 760)
    cabecalho(p)
    kpis(p, Y0, [
        ("k_cred", cartao("Texto crédito", "CRÉDITO TOTAL", "Valores nominais no período", cor=DARK)),
        ("k_exp", cartao("% exposto", "EXPOSIÇÃO ATIVA", subtitulo_medida="Def nome", cor=TEAL)),
        ("k_contr", cartao("Texto contratos", "CONTRATOS DISTINTOS", subtitulo_medida="Texto municípios contratos", cor=NAVY)),
        ("k_cob", cartao("Texto cobertura", "COBERTURA NA OURO", "Frente à MDCR, em R$", cor="#6B7280")),
    ])
    y = Y0 + 105
    h = p.altura - 50 - y
    p.add("rec_fin", 10, y, 468, h, barras_recorte("Finalidade", "vw_finalidade", "Por finalidade"))
    p.add("rec_porte", 486, y, 468, h, barras_recorte("Porte", "vw_porte", "Por porte do produtor"))
    p.add("rec_inst", 962, y, 468, h, barras_recorte("Instituição", "vw_instituicao", "Por tipo de instituição"))
    rodape(p)
    return p


def pagina_cobertura() -> Pagina:
    p = Pagina("p4_cobertura", "Cobertura e CPI", 1110)
    cabecalho(p)
    y = Y0
    p.add("mdcr", 10, y, 705, 300, grafico("lineChart", {
        "Category": [proj(col("vw_conc_ano", "ano"), "Ano")],
        "Y": [proj(med("MDCR (R$ bi)"), "MDCR, R$ bi"), proj(med("Ouro (R$ bi)"), "Camada ouro, R$ bi")],
        "Y2": [proj(med("Cobertura (% em R$)"), "Cobertura (%)")],
    }, "Ouro × MDCR por ano (R$ bi; cobertura no eixo direito, 0–100%)", {
        **eixos({"axisType": S("Categorical")}, {"start": N(0)}, {"secShow": B(True), "secStart": N(0), "secEnd": N(1)}),
        "dataPoint": cores_series([(med("MDCR (R$ bi)"), NAVY), (med("Ouro (R$ bi)"), TEAL), (med("Cobertura (% em R$)"), DARK)]),
    }))
    p.add("fonte", 725, y, 705, 300, grafico("barChart", {
        "Category": [proj(col("vw_conc_fonte", "fonte"), "Fonte de recurso")],
        "Y": [proj(med("Na ouro (R$ bi)"), "Na ouro"), proj(med("Fora da ouro (R$ bi)"), "Fora da ouro (sem município)")],
    }, "Crédito por fonte de recurso: na ouro × fora da ouro (R$ bi, 2013–2023)", {
        **eixos(None, {"start": N(0)}),
        "dataPoint": cores_series([(med("Na ouro (R$ bi)"), TEAL), (med("Fora da ouro (R$ bi)"), CINZA)]),
    }, ordem=[(col("vw_conc_fonte", "fonte"), "Ascending")]))
    y += 310
    p.add("cob_uf", 10, y, 705, 300, grafico("pivotTable", {
        "Rows": [proj(col("vw_conc_uf_ano", "sigla_uf"), "UF")],
        "Columns": [proj(col("vw_conc_uf_ano", "ano"), "Ano")],
        "Values": [proj(med("Cobertura UF"), "Cobertura")],
    }, "Cobertura da ouro por UF e ano (% do crédito da MDCR)", {
        "values": [{"properties": {"backColor": cor_medida("Cor cobertura UF"), "fontSize": N(8)}, "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": "Medidas.Cobertura UF"}}],
        "subTotals": [{"properties": {"rowSubtotals": B(False), "columnSubtotals": B(False)}}],
        "columnHeaders": [{"properties": {"backColor": C(DARK), "fontColor": C("#FFFFFF"), "fontSize": N(8)}}],
        "rowHeaders": [{"properties": {"fontSize": N(8)}}],
    }))
    p.add("exp_bases", 725, y, 705, 300, grafico("lineChart", {
        "Category": [proj(col("vw_conc_exposicao", "ano"), "Ano")],
        "Series": [proj(col("vw_conc_exposicao", "base"), "Base")],
        "Y": [proj(med("% exposto nas bases"), "% exposto")],
    }, "Exposição A-área: camada ouro × crédito completo da MDCR (%, escala 0–100%)", {
        **eixos({"axisType": S("Categorical")}, {"start": N(0), "end": N(1)}),
    }))
    y += 310
    h = p.altura - 50 - y
    p.add("baseline", 10, y, 705, h, grafico("clusteredBarChart", {
        "Category": [proj(col("ref_cpi_baseline", "referencia"), "Referência")],
        "Y": [proj(med("Baseline"), "% do crédito")],
    }, "Painel × CPI (% do crédito, escala 0–100%; unidades diferentes, não diretamente comparáveis)", {
        **eixos(None, {"start": N(0), "end": N(1)}),
        "legend": [{"properties": {"show": B(False)}}],
        "dataPoint": [{"properties": {"fill": cor_medida("Cor baseline")}, "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}],
        "labels": [{"properties": {"show": B(True), "fontSize": N(8)}}],
    }, ordem=[(col("ref_cpi_baseline", "referencia"), "Ascending")]))
    p.add("top15", 725, y, 705, h, tabela([
        proj(med("Rank 2020–2023"), "Rank"), proj(col("dim_municipio", "rotulo"), "Município"),
        proj(med("Exposto 2020–2023 (R$ mi)"), "Exposto (R$ mi)"), proj(med("Crédito 2020–2023 (R$ mi)"), "Crédito (R$ mi)"),
        proj(med("Taxa 2020–2023"), "Taxa"), proj(med("Participação 2020–2023"), "Partic."),
    ], None, ordem=[(med("Exposto 2020–2023 (R$ mi)"), "Descending")], cabecalho=NAVY, titulo_medida="Título top 15"),
        filtros=[topn("top15_mun", col("dim_municipio", "rotulo"), "Exposto 2020–2023", 15)])
    rodape(p)
    return p


PAGINAS = [pagina_espacial, pagina_temporal, pagina_recortes, pagina_cobertura]


TEMA = {
    "name": "PS Impacta",
    "dataColors": [TEAL, NAVY, "#5C7F66", CINZA, DARK, TEAL_DARK, "#8EE0B0", "#6B7280"],
    "background": "#FFFFFF",
    "foreground": TEXT,
    "tableAccent": TEAL,
    "textClasses": {
        "callout": {"fontFace": "Segoe UI Semibold", "color": DARK},
        "title": {"fontFace": "Segoe UI Semibold", "color": DARK, "fontSize": 10},
        "header": {"fontFace": "Segoe UI Semibold", "color": DARK},
        "label": {"fontFace": "Segoe UI", "color": TEXT},
    },
    "visualStyles": {
        "page": {"*": {
            "background": [{"color": {"solid": {"color": CANVAS}}, "transparency": 0}],
            "outspace": [{"color": {"solid": {"color": CANVAS}}, "transparency": 0}],
        }},
    },
}


def gerar_relatorio() -> None:
    d = RP / "definition"
    escrever_json(RP / "definition.pbir", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0",
        "datasetReference": {"byPath": {"path": f"../{NOME}.SemanticModel"}},
    })
    escrever_json(RP / ".platform", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Report", "displayName": NOME},
        "config": {"version": "2.0", "logicalId": gid("rp")},
    })
    versao = {"visual": V_VISUAL, "report": V_REPORT, "page": V_PAGE}
    escrever_json(d / "version.json", {"$schema": f"{SCHEMA}/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    escrever_json(d / "report.json", {
        "$schema": f"{SCHEMA}/report/{V_REPORT}/schema.json",
        "themeCollection": {
            "baseTheme": {"name": "CY26SU11", "reportVersionAtImport": versao, "type": "SharedResources"},
            "customTheme": {"name": "ps_impacta_tema.json", "reportVersionAtImport": versao, "type": "RegisteredResources"},
        },
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources", "items": [{"name": "CY26SU11", "path": "BaseThemes/CY26SU11.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources", "items": [
                {"name": "ps_impacta_tema.json", "path": "ps_impacta_tema.json", "type": "CustomTheme"},
                {"name": "mapa_fundo.png", "path": "mapa_fundo.png", "type": "Image"},
            ]},
        ],
        "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True, "useEnhancedTooltips": True},
    })
    reg = RP / "StaticResources" / "RegisteredResources"
    escrever_json(reg / "ps_impacta_tema.json", TEMA)
    reg.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(RAIZ / "dados" / "mapa_fundo.png", reg / "mapa_fundo.png")
    # Tema base do Power BI Desktop (CY26SU11), guardado em powerbi/recursos para o projeto abrir sozinho.
    base = RP / "StaticResources" / "SharedResources" / "BaseThemes"
    base.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(RAIZ / "recursos" / "CY26SU11.json", base / "CY26SU11.json")
    paginas = [f() for f in PAGINAS]
    escrever_json(d / "pages" / "pages.json", {
        "$schema": f"{SCHEMA}/pagesMetadata/1.0.0/schema.json",
        "pageOrder": [p.nome for p in paginas],
        "activePageName": paginas[0].nome,
    })
    for p in tqdm(paginas, desc="páginas", unit="pág"):
        escrever_json(d / "pages" / p.nome / "page.json", {
            "$schema": f"{SCHEMA}/page/{V_PAGE}/schema.json",
            "name": p.nome, "displayName": p.titulo, "displayOption": "FitToWidth", "height": p.altura, "width": W,
        })
        for v in p.visuais:
            escrever_json(d / "pages" / p.nome / "visuals" / v["name"] / "visual.json", v)
        tqdm.write(f"{p.titulo}: {len(p.visuais)} visuais")


def main() -> None:
    for alvo in [SM, RP]:
        if alvo.exists():
            shutil.rmtree(alvo)
    etapas = tqdm(total=3, desc="PBIP", unit="etapa")
    gerar_modelo()
    etapas.update()
    gerar_relatorio()
    etapas.update()
    escrever_json(RAIZ / f"{NOME}.pbip", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0",
        "artifacts": [{"report": {"path": f"{NOME}.Report"}}],
        "settings": {"enableAutoRecovery": True},
    })
    escrever(RAIZ / ".gitignore", "**/.pbi/localSettings.json\n**/.pbi/cache.abf\n*.pbix\n")
    etapas.update()
    etapas.close()
    tqdm.write(f"{len(MEDIDAS)} medidas, {len(TABELAS) + 1} tabelas, {len(RELACOES)} relações")


if __name__ == "__main__":
    main()
