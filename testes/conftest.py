"""Configuração dos testes: coloca o código das camadas no caminho e entrega as camadas reais (data/bronze, data/prata, data/ouro).
Não há dado inventado aqui: sem a camada gerada no computador, o teste dela é pulado (rode `make bronze prata ouro` antes)."""
import os
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
for camada in ("insercao", "etl/bronze", "etl/prata", "etl/ouro"):
    sys.path.insert(0, str(RAIZ / camada))


def _camada(variavel, padrao, marca, comando):
    pasta = Path(os.environ.get(variavel, RAIZ / padrao))
    if not (pasta / marca).exists():
        pytest.skip(f"{pasta} não existe: rode `{comando}` antes")
    return pasta


@pytest.fixture(scope="session")
def bronze_real():
    return _camada("PS_IMPACTA_DELTA", "data/bronze", "sicor_operacao/_delta_log", "make bronze")


@pytest.fixture(scope="session")
def prata_real():
    return _camada("PS_IMPACTA_PRATA", "data/prata", "credito.parquet", "make prata")


@pytest.fixture(scope="session")
def ouro_real():
    return _camada("PS_IMPACTA_OURO", "data/ouro", "exposicao.parquet", "make ouro")
