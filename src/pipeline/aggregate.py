"""Tabelas de consumo com totais e cobertura explícita."""
import pandas as pd

from .transform import CHAVE_ANUAL, EXPOSICOES, RECORTES


def municipio_ano(limpa: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por município, ano e combinação de recortes com crédito."""
    return limpa.groupby(CHAVE_ANUAL + RECORTES, as_index=False).agg(
        contratos=("id_operacao", "size"),
        credito_centavos=("valor_centavos", "sum"),
        area_ano_km2=("area_ano_km2", "first"),
        **{coluna: (coluna, "first") for coluna in EXPOSICOES.values()},
    )


def _resumir(limpa: pd.DataFrame, janela: int, recorte: str) -> pd.DataFrame:
    sinal = limpa[EXPOSICOES[janela]]
    valor = limpa["valor_centavos"]
    grupo = "todos" if recorte == "total" else limpa[recorte]
    credito = limpa.assign(
        grupo=grupo,
        classificado=valor.where(sinal.notna(), 0),
        exposto=valor.where(sinal.fillna(False), 0),
    )
    tabela = credito.groupby(["ano", "grupo"], as_index=False).agg(
        credito_centavos=("valor_centavos", "sum"),
        credito_classificado_centavos=("classificado", "sum"),
        credito_exposto_centavos=("exposto", "sum"),
    )
    total = tabela["credito_centavos"]
    classificado = tabela["credito_classificado_centavos"]
    tabela["cobertura"] = classificado.div(total.where(total.ne(0)))
    tabela["parcela_exposta"] = tabela["credito_exposto_centavos"].div(
        classificado.where(classificado.ne(0))
    )
    return tabela.assign(janela_anos=janela, recorte=recorte)


def exposicao(limpa: pd.DataFrame) -> pd.DataFrame:
    """Resume separadamente o total e cada dimensão por ano e janela."""
    return pd.concat([
        _resumir(limpa, janela, recorte)
        for janela in EXPOSICOES
        for recorte in ("total", *RECORTES)
    ], ignore_index=True)
