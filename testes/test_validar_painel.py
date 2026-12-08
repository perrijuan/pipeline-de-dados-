"""Testes do contrato de dados do painel (automacao/validar_painel.py)."""
import pathlib
import shutil

import pandas as pd
import pytest

from automacao import validar_painel as vp

DADOS = pathlib.Path(__file__).resolve().parents[1] / "app" / "dados"
precisa_dados = pytest.mark.skipif(not (DADOS / "fato_municipio_ano.parquet").exists(),
                                   reason="app/dados sem Parquet do painel")


@pytest.fixture
def copia(tmp_path):
    destino = tmp_path / "dados"
    shutil.copytree(DADOS, destino, ignore=shutil.ignore_patterns("*.geojson", "conciliacao"))
    return destino


@precisa_dados
def test_dados_atuais_passam(copia, tmp_path):
    rel = tmp_path / "contrato.json"
    r = vp.validar(copia, relatorio=rel)
    assert r.erros == []
    assert rel.exists()
    assert not (copia / "manifesto.json").exists()  # não mexe na pasta de dados
    assert "aprovado" in vp.resumo_markdown(r)


@precisa_dados
def test_chave_duplicada_falha(copia):
    f = copia / "fato_municipio_ano.parquet"
    df = pd.read_parquet(f)
    pd.concat([df, df.head(1)]).to_parquet(f, index=False)
    assert any("duplicada" in e for e in vp.validar(copia).erros)


@precisa_dados
def test_arquivo_ausente_falha(copia):
    (copia / "fato_recortes.parquet").unlink()
    assert any("ausente" in e for e in vp.validar(copia).erros)


@precisa_dados
def test_percentual_fora_da_faixa_falha(copia):
    f = copia / "fato_sensibilidade.parquet"
    df = pd.read_parquet(f)
    df.loc[0, "exposto_pct"] = 140.0
    df.to_parquet(f, index=False)
    assert any("fora de 0–100" in e for e in vp.validar(copia).erros)


@precisa_dados
def test_fato_sem_par_na_dimensao_falha(copia):  # estrela: todo fato liga a uma linha da dimensão
    f = copia / "dim_municipio.parquet"
    pd.read_parquet(f).iloc[1:].to_parquet(f, index=False)
    assert any("sem par em dim_municipio" in e for e in vp.validar(copia).erros)
