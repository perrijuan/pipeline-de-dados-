"""Conciliação do snapshot importado pelo Power BI com as views da ouro."""
import json
from pathlib import Path

import duckdb
import pytest

RAIZ = Path(__file__).resolve().parents[1]
POWER_BI = RAIZ / "powerbi"
DEFINICOES = {
    "A-área": "exposto_a_area",
    "A": "exposto_a",
    "B": "exposto_b",
    "A-Amz": "exposto_a_amz",
    "CPI-municipal": "exposto_cpi_municipal",
}


def test_serie_powerbi_concilia_por_ano_e_definicao(ouro_real):
    with duckdb.connect() as con:
        vw = con.read_parquet(str(POWER_BI / "dados/vw_municipio_ano.parquet"))
        assert vw.count("*").fetchall()[0][0] == vw.select("id_municipio, ano").distinct().count("*").fetchall()[0][0]
        referencia = con.read_parquet(str(ouro_real / "marts/referencia/serie_anual.parquet"))
        for definicao, coluna in DEFINICOES.items():
            painel = vw.aggregate(f"ano, sum(valor_nominal), sum({coluna})").order("ano").fetchall()
            esperado = referencia.filter(f"definicao = '{definicao}'").select(
                "ano, valor_nominal, valor_exposto"
            ).order("ano").fetchall()
            assert len(painel) == len(esperado) == 11
            for linha, (ano, nominal, exposto) in zip(painel, esperado):
                assert linha == (ano, pytest.approx(float(nominal), abs=0.02), pytest.approx(float(exposto), abs=0.02))


def test_linha_do_tempo_tem_relacao_com_todas_as_series():
    relacoes = (POWER_BI / "PS Impacta.SemanticModel/definition/relationships.tmdl").read_text()
    for tabela in (
        "vw_municipio_ano", "vw_prodes_h3", "vw_finalidade", "vw_porte",
        "vw_instituicao", "vw_conc_ano", "vw_conc_uf_ano", "vw_conc_exposicao",
    ):
        assert f"fromColumn: {tabela}.ano\n\ttoColumn: dim_ano.ano" in relacoes
    paginas = POWER_BI / "PS Impacta.Report/definition/pages"
    for pasta in sorted(p for p in paginas.iterdir() if p.is_dir()):
        seletor = json.loads((pasta / "visuals/f_ano/visual.json").read_text())
        assert seletor["visual"]["syncGroup"]["groupName"] == "ano"
