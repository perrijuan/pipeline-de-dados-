"""Testes da bronze Delta com a inserção real (data/insercao): pytest testes/test_bronze.py. Pulados se a inserção estiver ausente ou vazia."""
from pathlib import Path
import duckdb, polars as pl, pytest
from deltalake import DeltaTable
from bronze import carregar, ultimo_lote, FONTES, INSERCAO

@pytest.fixture(scope="module")
def pasta(tmp_path_factory):
    origem = Path(INSERCAO)
    faltantes = [
        padrao for _, padrao, _ in FONTES.values()
        if not any(arquivo.is_file() for arquivo in origem.glob(padrao))
    ]
    if len(faltantes) == len(FONTES) and (not origem.is_dir() or not any(origem.iterdir())):
        pytest.skip(f"{origem} sem dados: rode `make insercao` antes")
    if faltantes:
        pytest.fail(f"Inserção incompleta em {origem}: {', '.join(faltantes)}")
    saida, _ = carregar(tmp_path_factory.mktemp("bronze"))
    return saida

def test_copia_fiel(pasta):  # a bronze não perde nem cria linhas em relação à inserção
    for nome, (leitor, padrao, _) in FONTES.items():
        origem = duckdb.execute(f"SELECT count(*) FROM {leitor.format(f'{INSERCAO}/{padrao}')}").fetchone()[0]
        assert pl.scan_delta(str(pasta / nome)).select(pl.len()).collect().item() == origem, nome

def test_idempotencia(pasta):  # rodar de novo com a mesma origem não cria versão nova
    antes = {n: DeltaTable(pasta / n).version() for n in FONTES}
    _, log = carregar(pasta)
    assert {n: DeltaTable(pasta / n).version() for n in FONTES} == antes
    assert set(log.values()) == {"sem mudança"}

def test_versao_e_lote_registrados(pasta):  # cada versão guarda a impressão da origem e pode ser lida de volta
    assert ultimo_lote(pasta / "ibge_municipio")
    assert pl.read_delta(str(pasta / "ibge_municipio"), version=0).height > 0  # time travel
