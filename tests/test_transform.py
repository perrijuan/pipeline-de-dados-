import pandas as pd
import pytest

from pipeline import aggregate, transform


def test_exposicao_usa_apenas_anos_anteriores(amostra):
    amostra["prodes"].append({"id_municipio": "1501402", "ano": 2023, "area_km2": 17.0})

    limpa = transform.limpar(amostra)
    linha = limpa.iloc[0]
    assert linha.area_ano_km2 == 17.0
    assert not linha.exposto_1ano
    assert linha.exposto_3anos


def test_ano_ausente_nao_vira_zero(amostra):
    amostra["prodes"].pop(0)

    linha = transform.limpar(amostra).iloc[0]

    assert not linha.exposto_1ano
    assert pd.isna(linha.exposto_3anos)


def test_duplicatas_identicas_nao_inflam_totais(amostra):
    amostra["sicor"] *= 2

    base = aggregate.municipio_ano(transform.limpar(amostra))

    assert base.loc[0, "contratos"] == 1
    assert base.loc[0, "credito_centavos"] == 100


def test_rejeita_conflito_na_chave_de_operacao(amostra):
    original = amostra["sicor"][0]
    amostra["sicor"].append({**original, "valor_centavos": 50})

    with pytest.raises(ValueError, match="id_operacao"):
        transform.limpar(amostra)


def test_conserva_denominador_e_cobertura(amostra):
    base = amostra["sicor"][0]
    amostra["ibge"].append({"id_municipio": "1302603"})
    amostra["sicor"] += [
        {**base, "id_operacao": "teste-2", "id_municipio": "1302603", "valor_centavos": 200},
        {**base, "id_operacao": "teste-3", "id_municipio": "3550308", "valor_centavos": 300},
    ]

    anual = aggregate.exposicao(transform.limpar(amostra))
    total = anual.loc[(anual["recorte"] == "total") & (anual["janela_anos"] == 3)].iloc[0]

    assert total.credito_centavos == 300
    assert total.credito_classificado_centavos == 100
    assert total.credito_exposto_centavos == 100
    assert total.parcela_exposta == pytest.approx(1)
    assert total.cobertura == pytest.approx(1 / 3)


def test_tabelas_vazias_geram_saidas_com_colunas():
    limpa = transform.limpar({"sicor": [], "prodes": [], "ibge": []})

    assert aggregate.municipio_ano(limpa).empty
    assert "parcela_exposta" in aggregate.exposicao(limpa).columns
