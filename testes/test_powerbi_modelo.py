"""Contratos entre o modelo semantico, os dados importados e a camada ouro."""

import re
from pathlib import Path

import duckdb
import pytest

POWER_BI = Path(__file__).resolve().parents[1] / "powerbi"
MODEL = POWER_BI / "PS Impacta.SemanticModel" / "definition"
DATA = POWER_BI / "dados"
PARQUET_TYPES = {"int64": "BIGINT", "string": "VARCHAR", "double": "DOUBLE"}
DIMENSION_KEYS = {
    "dim_ano": ("ano",),
    "dim_definicao": ("codigo",),
    "dim_municipio": ("id_municipio",),
}
FACT_KEYS = {
    "vw_municipio_ano": ("id_municipio", "ano"),
    "vw_prodes_h3": ("h3_cell", "ano"),
    "vw_finalidade": ("definicao", "ano", "categoria"),
    "vw_porte": ("definicao", "ano", "categoria"),
    "vw_instituicao": ("definicao", "ano", "categoria"),
    "vw_conc_ano": ("ano",),
    "vw_conc_uf_ano": ("sigla_uf", "ano"),
    "vw_conc_exposicao": ("base", "ano"),
    "vw_conc_fonte": ("id_fonte_recurso",),
}


@pytest.fixture
def model_data():
    with duckdb.connect() as connection:
        for path in DATA.glob("*.parquet"):
            connection.read_parquet(str(path)).create_view(path.stem)
        yield connection


def test_tmdl_matches_imported_parquet_columns_and_types(model_data):
    imported_files = set()
    for path in (MODEL / "tables").glob("*.tmdl"):
        definition = path.read_text(encoding="utf-8-sig")
        sources = re.findall(r'File\.Contents\(PastaDados & "([^"]+\.parquet)"\)', definition)
        if path.stem == "Medidas":
            assert not sources
            continue
        assert len(sources) == 1, path.name
        imported_files.update(sources)
        table = model_data.table(Path(sources[0]).stem)
        actual = dict(zip(table.columns, map(str, table.types)))
        expected = {
            column: PARQUET_TYPES[data_type]
            for data_type, column in re.findall(
                r"\t\tdataType: (\w+)\n(?:(?!\n\tcolumn ).)*?"
                r"\n\t\tsourceColumn: (\w+)",
                definition,
                re.DOTALL,
            )
        }
        assert expected == actual, path.name
    assert imported_files == {path.name for path in DATA.glob("*.parquet")}


@pytest.mark.parametrize(("table", "columns"), (DIMENSION_KEYS | FACT_KEYS).items())
def test_parquet_keys_are_unique_and_not_null(model_data, table, columns):
    keys = model_data.table(table).project(", ".join(columns))
    null_key = " OR ".join(f"{key} IS NULL" for key in columns)
    assert keys.filter(null_key).limit(1).fetchall() == []
    assert keys.count("*").fetchall() == keys.distinct().count("*").fetchall()


def test_dimensions_cover_all_relationship_keys(model_data):
    model = (MODEL / "relationships.tmdl").read_text(encoding="utf-8-sig")
    endpoints = re.findall(r"fromColumn: (\w+)\.(\w+)\s+toColumn: (\w+)\.(\w+)", model)
    assert len(endpoints) == model.count("fromColumn:") == model.count("toColumn:") > 0
    definitions = [
        (fato, "definicao", "dim_definicao", "codigo")
        for fato in ("vw_finalidade", "vw_porte", "vw_instituicao")
    ]
    for fact, foreign_key, dimension, primary_key in endpoints + definitions:
        assert DIMENSION_KEYS[dimension] == (primary_key,)
        unknown = model_data.execute(f"""
            SELECT {foreign_key} FROM {fact}
            EXCEPT
            SELECT {primary_key} FROM {dimension}
        """).fetchall()
        assert not unknown, (fact, foreign_key, unknown)


def test_coverage_matches_gold_mart_and_fact_by_year(model_data, ouro_real):
    model_data.read_parquet(str(ouro_real / "marts/cobertura/uf_ano.parquet")).create_view("gold_coverage")
    years = model_data.execute("""
        WITH gold_by_year AS (
            SELECT ano, sum(ouro) AS ouro, sum(mdcr_amazonia_legal) AS mdcr
            FROM gold_coverage GROUP BY ano
        ), fact_by_year AS (
            SELECT ano, sum(valor_nominal) AS credito
            FROM vw_municipio_ano GROUP BY ano
        )
        SELECT ano, p.ouro, p.mdcr_amazonia_legal, p.cobertura_ouro_pct, g.ouro, g.mdcr, f.credito
        FROM vw_conc_ano AS p
        FULL JOIN gold_by_year AS g USING (ano)
        FULL JOIN fact_by_year AS f USING (ano)
        ORDER BY ano
    """).fetchall()
    assert [row[0] for row in years] == list(range(2013, 2024))
    for _, ouro, mdcr, cobertura_pct, gold_ouro, gold_mdcr, fact_credito in years:
        assert ouro == pytest.approx(float(gold_ouro), rel=0, abs=0.02)
        assert mdcr == pytest.approx(float(gold_mdcr), rel=0, abs=0.02)
        assert ouro == pytest.approx(fact_credito, rel=0, abs=0.02)
        assert cobertura_pct == pytest.approx(100 * ouro / mdcr)


def test_contract_counts_match_distinct_gold_counts(model_data, ouro_real):
    model_data.read_parquet(str(ouro_real / "credito_mun_ano.parquet")).create_view("gold_municipal_credit")
    model_data.read_parquet(str(ouro_real / "cobertura.parquet")).create_view("gold_contracts")
    different_municipal = model_data.execute("""
        SELECT p.id_municipio, p.ano
        FROM vw_municipio_ano p
        LEFT JOIN gold_municipal_credit g
          ON p.id_municipio = g.id_municipio AND p.ano = g.ano AND g.total_finalidades
        WHERE p.contratos IS DISTINCT FROM g.contratos
    """).fetchall()
    assert not different_municipal
    different_annual = model_data.execute("""
        WITH annual AS (
            SELECT ano, contratos_no_universo FROM gold_contracts
            WHERE dimensao = 'total' AND ano IS NOT NULL
        )
        SELECT ano
        FROM vw_conc_ano FULL JOIN annual USING (ano)
        WHERE contratos_distintos IS DISTINCT FROM contratos_no_universo
    """).fetchall()
    assert not different_annual
    annual_total = model_data.execute("SELECT sum(contratos_distintos) FROM vw_conc_ano").fetchall()
    gold_total = model_data.execute("""
        SELECT contratos_no_universo FROM gold_contracts
        WHERE dimensao = 'total' AND ano IS NULL
    """).fetchall()
    assert annual_total == gold_total
