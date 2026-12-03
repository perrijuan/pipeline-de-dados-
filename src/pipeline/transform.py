"""Validação de chaves e integração das observações por município e ano."""
import math

import pandas as pd

from .ingest import COLUNAS

MUNICIPIO = "id_municipio"
CHAVE_ANUAL = [MUNICIPIO, "ano"]
RECORTES = ["finalidade", "porte", "tipo_instituicao"]
EXPOSICOES = {1: "exposto_1ano", 3: "exposto_3anos"}
LIMIAR_KM2 = 1.0


def _codigo_ibge(valor: object) -> bool:
    return isinstance(valor, str) and len(valor) == 7 and valor.isascii() and valor.isdigit()


def _inteiro_no_intervalo(valor: object, minimo: int, maximo: int) -> bool:
    return type(valor) is int and minimo <= valor <= maximo


def _texto(valor: object) -> bool:
    return isinstance(valor, str) and bool(valor.strip())


def _area(valor: object) -> bool:
    return type(valor) in (int, float) and math.isfinite(valor) and valor >= 0


def _quadro(linhas: list, tabela: str, chaves: list[str], regras: dict) -> pd.DataFrame:
    for i, linha in enumerate(linhas, start=1):
        for coluna, aceita in regras.items():
            if not aceita(linha[coluna]):
                raise ValueError(f"{tabela}, linha {i}: valor inválido em {coluna}.")
    quadro = pd.DataFrame(linhas, columns=COLUNAS[tabela]).drop_duplicates()
    if quadro.duplicated(chaves).any():
        raise ValueError(f"{tabela}: valores conflitantes na chave {', '.join(chaves)}.")
    tipos = {coluna: "string" for coluna in quadro.columns}
    tipos.update({coluna: "Int64" for coluna in ("ano", "valor_centavos") if coluna in quadro})
    if "area_km2" in quadro:
        tipos["area_km2"] = "Float64"
    return quadro.astype(tipos)


def _anexar_areas(credito: pd.DataFrame, prodes: pd.DataFrame) -> pd.DataFrame:
    defasagens = []
    for defasagem in range(4):
        coluna = "area_ano_km2" if defasagem == 0 else f"area_t{defasagem}"
        areas = prodes.assign(ano=prodes["ano"] + defasagem).rename(columns={"area_km2": coluna})
        credito = credito.merge(areas, on=CHAVE_ANUAL, how="left", validate="many_to_one")
        if defasagem:
            defasagens.append(coluna)
    for janela, coluna in EXPOSICOES.items():
        soma = credito[defasagens[:janela]].sum(axis=1, min_count=janela)
        credito[coluna] = soma.ge(LIMIAR_KM2).astype("boolean").mask(soma.isna())
    return credito.drop(columns=defasagens)


def limpar(dados: dict) -> pd.DataFrame:
    ibge = _quadro(dados["ibge"], "ibge", [MUNICIPIO], {MUNICIPIO: _codigo_ibge})
    prodes = _quadro(dados["prodes"], "prodes", CHAVE_ANUAL, {
        MUNICIPIO: _codigo_ibge, "ano": lambda v: _inteiro_no_intervalo(v, 2010, 2023),
        "area_km2": _area,
    })
    sicor = _quadro(dados["sicor"], "sicor", ["id_operacao"], {
        "id_operacao": _texto, MUNICIPIO: lambda v: v is None or _codigo_ibge(v),
        "ano": lambda v: _inteiro_no_intervalo(v, 2013, 2023),
        "valor_centavos": lambda v: _inteiro_no_intervalo(v, 0, 2**63 - 1),
        **dict.fromkeys(RECORTES, _texto),
    })
    credito = sicor.merge(ibge, on=MUNICIPIO, how="inner", validate="many_to_one")
    return _anexar_areas(credito, prodes)
