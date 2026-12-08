"""Testes de conciliação dos data marts (etl/ouro/marts.py) sobre a ouro real. Pulados se a ouro não existir.
Cada mart precisa fechar com o total da ouro (crédito e % exposto da definição principal)."""
import duckdb
import pytest

import marts

p = lambda caminho: str(caminho).replace("\\", "/")


@pytest.fixture(scope="module")
def banco(ouro_real):
    if not (ouro_real / "conciliacao" / "uf_ano.csv").is_file():
        pytest.skip("rode etl/ouro/conciliar.py antes")
    marts.OURO = ouro_real
    marts.SQL = (marts.pathlib.Path("etl/ouro/marts.sql").read_text(encoding="utf-8")
                 .replace("{OURO}", p(ouro_real)))
    marts.main()
    with duckdb.connect(str(ouro_real / "marts.duckdb"), read_only=True) as con:
        yield con


def um(con, sql):
    return con.execute(sql).fetchall()[0][0]


def test_schemas_com_views_e_parquet(banco, ouro_real):
    views = banco.execute("SELECT schema_name, view_name FROM duckdb_views() WHERE NOT internal").fetchall()
    assert {s for s, _ in views} == set(marts.AREAS)
    for area, view in views:
        assert (ouro_real / "marts" / area / f"{view}.parquet").is_file()
        assert um(banco, f"SELECT count(*) FROM {area}.{view}") > 0


def test_cada_mart_fecha_o_credito_da_ouro(banco, ouro_real):
    ouro = float(um(banco, f"SELECT sum(valor_nominal) FROM '{p(ouro_real)}/credito_mun_ano.parquet' WHERE total_finalidades"))
    assert um(banco, "SELECT sum(valor_nominal) FROM cobertura.municipio_ano") == pytest.approx(ouro)
    for definicao in ("A-área", "A", "A-Amz", "B", "CPI-municipal"):
        for view in ("exposicao.fato_municipio_ano", "referencia.serie_anual"):
            assert float(um(banco, f"SELECT sum(valor_nominal) FROM {view} WHERE definicao = '{definicao}'")) == pytest.approx(ouro), view
    for dimensao in ("finalidade", "porte", "instituicao"):
        assert float(um(banco, f"SELECT sum(valor_nominal) FROM exposicao.recortes WHERE definicao = 'A-área' AND dimensao = '{dimensao}'")) == pytest.approx(ouro), dimensao


def test_percentual_exposto_igual_em_todas_as_marts(banco, ouro_real):
    pct = lambda sql: round(100 * float(um(banco, sql)), 2)
    ouro = pct(f"SELECT sum(valor_exposto) / sum(valor_nominal) FROM '{p(ouro_real)}/recortes.parquet' "
               "WHERE definicao = 'A-área' AND dimensao = 'total'")
    assert pct("SELECT sum(valor_exposto) / sum(valor_nominal) FROM exposicao.fato_municipio_ano WHERE definicao = 'A-área'") == ouro
    assert pct("SELECT sum(valor_exposto) / sum(valor_nominal) FROM referencia.serie_anual WHERE definicao = 'A-área'") == ouro
    for dimensao in ("finalidade", "porte", "instituicao"):
        assert pct("SELECT sum(valor_exposto) / sum(valor_nominal) FROM exposicao.recortes "
                   f"WHERE definicao = 'A-área' AND dimensao = '{dimensao}'") == ouro, dimensao


def test_fronteira_fecha_com_o_fato(banco):
    fato = um(banco, "SELECT sum(valor_exposto_real_jul2024) FROM exposicao.fato_municipio_ano")
    fronteira = um(banco, "SELECT sum(coalesce(exposto_real_2013_2017, 0) + coalesce(exposto_real_2018_2023, 0)) FROM referencia.fronteira")
    assert float(fronteira) == pytest.approx(float(fato))


def test_chaves_unicas(banco):
    chaves = {"dim.municipio": "id_municipio", "dim.ano": "ano", "dim.definicao": "definicao",
              "exposicao.fato_municipio_ano": "id_municipio, ano, definicao, ano_prodes_ref",
              "exposicao.recortes": "definicao, ano, dimensao, categoria",
              "cobertura.municipio_ano": "id_municipio, ano", "cobertura.qualidade_ano": "ano",
              "referencia.serie_anual": "ano, definicao", "referencia.fronteira": "id_municipio, definicao",
              "referencia.concentracao": "ano"}
    for view, chave in chaves.items():
        assert um(banco, f"SELECT count(*) - count(DISTINCT ({chave})) FROM {view}") == 0, view
