"""Testes dos data marts (ouro/marts.py) sobre a ouro real. Pulados se a ouro não existir.
As views precisam fechar com as tabelas da ouro de onde vêm."""
import duckdb
import pytest

import marts

p = lambda caminho: str(caminho).replace("\\", "/")


@pytest.fixture(scope="module")
def banco(ouro_real):
    if not (ouro_real / "conciliacao" / "uf_ano.csv").is_file():
        pytest.skip("rode ouro/conciliar.py antes")
    marts.OURO = ouro_real
    marts.SQL = (marts.pathlib.Path("ouro/marts.sql").read_text(encoding="utf-8")
                 .replace("{OURO}", p(ouro_real)))
    marts.main()
    with duckdb.connect(str(ouro_real / "marts.duckdb"), read_only=True) as con:
        yield con


def um(con, sql):
    return con.execute(sql).fetchall()[0][0]


def test_tres_areas_com_views_e_parquet(banco, ouro_real):
    views = banco.execute("SELECT schema_name, view_name FROM duckdb_views() WHERE NOT internal").fetchall()
    assert {s for s, _ in views} == set(marts.AREAS)
    for area, view in views:
        assert (ouro_real / "marts" / area / f"{view}.parquet").is_file()
        assert um(banco, f"SELECT count(*) FROM {area}.{view}") > 0


def test_credito_fecha_com_a_ouro(banco, ouro_real):
    ouro = um(banco, f"SELECT sum(valor_nominal) FROM '{p(ouro_real)}/credito_mun_ano.parquet' WHERE total_finalidades")
    assert um(banco, "SELECT sum(valor_nominal) FROM territorio.municipio_ano") == ouro
    assert um(banco, "SELECT sum(valor_nominal) FROM territorio.uf_ano") == ouro
    for definicao in ("A-área", "A"):
        assert um(banco, f"SELECT sum(valor_nominal) FROM politicas.serie_anual WHERE definicao = '{definicao}'") == ouro


def test_exposicao_bate_com_os_recortes(banco):
    mart = um(banco, "SELECT sum(valor_exposto) FROM risco.exposicao_municipio WHERE definicao = 'A-área'")
    recorte = um(banco, "SELECT sum(valor_exposto) FROM risco.exposicao_recortes WHERE definicao = 'A-área' AND dimensao = 'total'")
    assert mart == recorte
    assert um(banco, "SELECT sum(exposto_2013_2017 + exposto_2018_2023) FROM territorio.fronteira") == mart


def test_chaves_unicas(banco):
    chaves = {"risco.exposicao_municipio": "id_municipio, ano, definicao", "territorio.municipio_ano": "id_municipio, ano",
              "territorio.uf_ano": "sigla_uf, ano", "territorio.fronteira": "id_municipio",
              "politicas.serie_anual": "ano, definicao"}
    for view, chave in chaves.items():
        assert um(banco, f"SELECT count(*) - count(DISTINCT ({chave})) FROM {view}") == 0, view
