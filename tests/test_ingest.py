import json

import pytest

from pipeline import ingest


def test_leitura_preserva_codigo_ibge(tmp_path, amostra):
    source = tmp_path / "sample.json"
    source.write_text(json.dumps(amostra), encoding="utf-8")

    assert ingest.ler(source)["ibge"] == [{"id_municipio": "1501402"}]


def test_rejeita_coluna_obrigatoria_ausente(tmp_path, amostra):
    amostra["sicor"][0].pop("id_operacao")
    source = tmp_path / "sample.json"
    source.write_text(json.dumps(amostra), encoding="utf-8")

    with pytest.raises(ValueError, match="sicor.*id_operacao"):
        ingest.ler(source)


def test_aceita_tabelas_vazias(tmp_path):
    source = tmp_path / "empty.json"
    source.write_text('{"ibge": [], "prodes": [], "sicor": []}', encoding="utf-8")

    assert ingest.ler(source) == {"ibge": [], "prodes": [], "sicor": []}
