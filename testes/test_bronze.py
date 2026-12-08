"""Testes da bronze Delta com a inserção real (data/insercao): pytest testes/test_bronze.py. Pulados se a inserção estiver ausente ou vazia."""
from pathlib import Path
import duckdb, polars as pl, pytest
from deltalake import DeltaTable
from bronze import carregar, ultimo_lote, arquivos, origem, FONTES, INSERCAO

@pytest.fixture(scope="module")
def pasta(tmp_path_factory):
    pasta_insercao = Path(INSERCAO)
    faltantes = [
        padrao for _, padrao, _ in FONTES.values()
        if not any(arquivo.is_file() for arquivo in arquivos(padrao))  # GCP (bigquery/) ou sites oficiais (oficial/)
    ]
    if len(faltantes) == len(FONTES) and (not pasta_insercao.is_dir() or not any(pasta_insercao.iterdir())):
        pytest.skip(f"{pasta_insercao} sem dados: rode `make insercao` antes")
    if faltantes:
        pytest.fail(f"Inserção incompleta em {pasta_insercao}: {', '.join(faltantes)}")
    saida, _ = carregar(tmp_path_factory.mktemp("bronze"))
    return saida

def test_copia_fiel(pasta):  # a bronze não perde nem cria linhas em relação à inserção
    for nome, (leitor, padrao, _) in FONTES.items():
        linhas = duckdb.execute(f"SELECT count(*) FROM {origem(leitor, padrao)}").fetchone()[0]
        assert pl.scan_delta(str(pasta / nome)).select(pl.len()).collect().item() == linhas, nome

def test_idempotencia(pasta):  # rodar de novo com a mesma origem não cria versão nova
    antes = {n: DeltaTable(pasta / n).version() for n in FONTES}
    _, log = carregar(pasta)
    assert {n: DeltaTable(pasta / n).version() for n in FONTES} == antes
    assert set(log.values()) == {"sem mudança"}

def test_versao_e_lote_registrados(pasta):  # cada versão guarda a impressão da origem e pode ser lida de volta
    assert ultimo_lote(pasta / "ibge_municipio")
    assert pl.read_delta(str(pasta / "ibge_municipio"), version=0).height > 0  # time travel
