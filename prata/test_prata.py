"""Testes da prata: pytest prata/   (roda a prata duas vezes numa pasta temporária)."""
import duckdb, pytest
from prata import rodar, txt, TABELAS
from check import resultados

impressao = lambda arq: duckdb.execute(f"SELECT count(*), sum(hash(t)) FROM '{arq}' t").fetchone()  # linhas + soma dos hashes

@pytest.fixture(scope="module")
def duas_rodadas(tmp_path_factory):
    pasta = tmp_path_factory.mktemp("prata")
    saida, nulos = rodar(pasta)
    primeira, checks = {n: impressao(saida / f"{n}.parquet") for n in TABELAS}, list(resultados)
    rodar(pasta)
    return saida, nulos, primeira, checks

def test_idempotencia(duas_rodadas):
    saida, _, primeira, _ = duas_rodadas
    assert {n: impressao(saida / f"{n}.parquet") for n in TABELAS} == primeira

def test_checagens_passam(duas_rodadas):  # chaves únicas, obrigatórias sem NULL, valor >= 0
    assert [c for c in duas_rodadas[3] if c[3]] == []

def test_nulos_permitidos_sao_parciais(duas_rodadas):
    nulos = duas_rodadas[1]
    linhas = duckdb.execute(f"SELECT count(*) FROM '{duas_rodadas[0]}/credito.parquet'").fetchone()[0]
    assert 0 < nulos["credito"]["id_municipio"][0] < linhas  # parte do crédito não tem município: vira NULL, não some
    assert nulos["desmatamento"]["incremento_km2"][0] > 0    # 1º ano de cada município não tem incremento

def test_vazio_vira_nulo():
    assert duckdb.execute(f"SELECT {txt(repr('   '))}, {txt(repr(' 12 '))}").fetchone() == (None, "12")
