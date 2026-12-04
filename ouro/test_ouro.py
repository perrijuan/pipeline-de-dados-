"""Testes da ouro: pytest ouro/   (bronze sintética -> prata -> ouro duas vezes; sem dados reais nem rede)."""
import shutil, sys
from pathlib import Path
import duckdb, pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "prata"))
from test_prata import bronze_sintetica
from prata import rodar as rodar_prata
from ouro import PASTA, SAIDAS, checar_saida, rodar
from check import resultados

con = duckdb.connect()
impressao = lambda arq: con.execute(f"SELECT count(*), sum(hash(t)) FROM '{arq}' t").fetchone()  # linhas + soma dos hashes


@pytest.fixture(scope="module")
def duas_rodadas(tmp_path_factory):
    pasta = tmp_path_factory.mktemp("ouro")
    prata = rodar_prata(pasta / "prata", bronze_sintetica(pasta / "bronze"))
    saida = rodar(prata, pasta / "ouro", PASTA / "ipca_sgs_433.json", False)
    primeira, checks = {n: impressao(saida / f"{n}.parquet") for n in SAIDAS}, list(resultados)
    rodar(prata, saida, PASTA / "ipca_sgs_433.json", False)
    return saida, primeira, checks


def test_idempotencia(duas_rodadas):  # rodar de novo dá as mesmas linhas e os mesmos valores
    saida, primeira, _ = duas_rodadas
    assert {n: impressao(saida / f"{n}.parquet") for n in SAIDAS} == primeira


def test_checagens_passam(duas_rodadas):  # chave única, nulos proibidos, finalidade nula só no total
    checks = duas_rodadas[2]
    assert checks and [c for c in checks if c[3]] == []


def test_nulo_proibido_falha(duas_rodadas, tmp_path):
    copia = Path(shutil.copytree(duas_rodadas[0], tmp_path / "ouro"))
    arq = copia / "dim_municipio.parquet"
    con.execute(f"COPY (SELECT * REPLACE (NULL::VARCHAR AS nome_municipio) FROM '{duas_rodadas[0]}/dim_municipio.parquet') "
                f"TO '{arq}' (FORMAT parquet)")
    resultados[:] = []
    checar_saida(copia)
    assert [c[1] for c in resultados if c[3]] == ["nome_municipio sem nulo"]
