"""Leitura do contrato de entrada e preservação do lote bruto."""
import json
from pathlib import Path

COLUNAS = {
    "ibge": ("id_municipio",),
    "prodes": ("id_municipio", "ano", "area_km2"),
    "sicor": ("id_operacao", "id_municipio", "ano", "valor_centavos",
              "finalidade", "porte", "tipo_instituicao"),
}


def ler(path: Path) -> dict:
    """Lê o JSON normalizado e valida a estrutura de cada tabela."""
    return validar(path.read_bytes())


def validar(conteudo: bytes) -> dict:
    dados = json.loads(conteudo)
    if not isinstance(dados, dict):
        raise ValueError("A entrada deve ser um objeto JSON com ibge, prodes e sicor.")
    for tabela, colunas in COLUNAS.items():
        linhas = dados.get(tabela)
        if not isinstance(linhas, list):
            raise ValueError(f"{tabela}: esperava uma lista de registros.")
        for numero, linha in enumerate(linhas, start=1):
            if not isinstance(linha, dict):
                raise ValueError(f"{tabela}, linha {numero}: esperava um objeto JSON.")
            faltam = [coluna for coluna in colunas if coluna not in linha]
            if faltam:
                raise ValueError(f"{tabela}, linha {numero}: faltam {', '.join(faltam)}.")
    return dados
