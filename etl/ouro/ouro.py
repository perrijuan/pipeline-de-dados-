"""Gera a camada ouro do PS Impacta a partir dos Parquets da prata."""
import argparse
from datetime import datetime
from decimal import Decimal
import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

import duckdb
from tqdm import tqdm


PASTA = Path(__file__).resolve().parent
RAIZ = PASTA.parents[1]  # raiz do repositório (etl/ouro -> raiz)
PRATA = RAIZ / "data" / "prata"
OURO = RAIZ / "data" / "ouro"
sys.path.insert(0, str(PASTA.parent / "prata"))
from check import checar, checar_nulos, resultados, unico  # mesmas checagens da prata
from iceberg import publicar  # ouro checada -> Apache Iceberg

FONTES = (
    "credito", "municipio", "desmatamento", "desmatamento_bioma",
    "empreendimento", "categoria_emitente", "instituicao", "fonte_recurso",
)
SAIDAS = {
    "definicao": "definicao",
    "dim_municipio": "id_municipio",
    "desmatamento_mun_ano": "id_municipio, ano_prodes",
    "credito_mun_ano": "id_municipio, ano, total_finalidades DESC, finalidade",
    "credito_ref": "id_municipio, ano, ano_prodes_ref, finalidade, porte, tipo_instituicao",
    "exposicao": "definicao, id_municipio, ano, ano_prodes_ref, finalidade, porte, tipo_instituicao",
    "cobertura": "ano, dimensao, categoria",
    "recortes": "definicao, ano, dimensao, categoria",
    "sensibilidade": "definicao, limiar",
    "comparacao_cpi": "definicao",
    "ipca": "ano, mes",
}
# Contrato de cada saída: chave (grão) e colunas que podem ter nulo.
# Coluna fora da lista: nulo proibido. "esperado": o nulo tem significado e só é contado.
SEM_DADO = "esperado"  # Prodes sem o ano de referência: a exposição vira "sem_dado"
CONTRATO = {
    "definicao": (["definicao"], {}),
    "dim_municipio": (["id_municipio"], {}),
    "desmatamento_mun_ano": (["id_municipio", "ano_prodes"], dict.fromkeys(
        ["area_municipio_km2", "incremento_1", "incremento_3", "incremento_amazonia", "incremento_desde_2010"], SEM_DADO)),
    "credito_mun_ano": (["id_municipio", "ano", "total_finalidades", "finalidade"], {
        "finalidade": "esperado",  # NULL só na linha de total (conferido abaixo)
        "desmatamento_no_ano_km2": SEM_DADO, "desmatamento_amazonia_no_ano_km2": SEM_DADO}),
    "credito_ref": (["id_municipio", "ano", "ano_prodes_ref", "finalidade", "porte", "tipo_instituicao"], dict.fromkeys(
        ["area_municipio_km2", "incremento_1", "incremento_3", "incremento_amazonia", "incremento_desde_2010"], SEM_DADO)),
    "exposicao": (["definicao", "id_municipio", "ano", "ano_prodes_ref", "finalidade", "porte", "tipo_instituicao"],
                  {"medida": SEM_DADO}),
    "cobertura": (["ano", "dimensao", "categoria"], {"ano": "esperado"}),  # ano NULL = período inteiro
    "recortes": (["definicao", "ano", "dimensao", "categoria"],
                 {"ano": "esperado", "exposto_entre_classificaveis_pct": "esperado"}),  # pct NULL: nada classificável
    "sensibilidade": (["definicao", "limiar"], {}),
    "comparacao_cpi": (["definicao"], {}),
    "ipca": (["ano", "mes"], {}),
}
assert CONTRATO.keys() == SAIDAS.keys()


def checar_saida(saida):
    """Chave única e política de nulos de cada saída, como na prata. Falha = código 1 no fim."""
    with duckdb.connect() as con:
        for nome, (chave, nulos) in CONTRATO.items():
            arq = saida / f"{nome}.parquet"
            unico(con, arq, chave)
            colunas = [c for c, *_ in con.execute(f"DESCRIBE SELECT * FROM '{arq}'").fetchall()]
            checar_nulos(con, arq, {c: (None, nulos.get(c, "nunca"), "") for c in colunas})
        checar(con, saida / "credito_mun_ano.parquet", "finalidade nula só na linha de total",
               "(finalidade IS NULL) = total_finalidades")


SGS = (
    "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados"
    "?formato=json&dataInicial=01/01/2013&dataFinal=31/07/2024"
)


def carregar_ipca(con, arquivo):
    dados = {}
    for registro in json.loads(arquivo.read_text(encoding="utf-8")):
        data = datetime.strptime(registro["data"], "%d/%m/%Y")
        chave = (data.year, data.month)
        if chave in dados:
            raise ValueError(f"IPCA duplicado em {chave}")
        dados[chave] = Decimal(registro["valor"])
    meses = [
        (ano, mes) for ano in range(2013, 2025)
        for mes in range(1, 13) if (ano, mes) <= (2024, 7)
    ]
    if set(dados) != set(meses):
        raise ValueError("O IPCA deve cobrir todos os meses de jan/2013 a jul/2024.")
    fator = Decimal(1)
    linhas = []
    for ano, mes in reversed(meses):
        taxa = dados[ano, mes]
        linhas.append((ano, mes, taxa, fator))
        fator *= 1 + taxa / 100
    con.execute("""
        CREATE TEMP TABLE ipca (
          ano SMALLINT, mes TINYINT, ipca_pct DECIMAL(8,4), fator_jul2024 DECIMAL(16,12),
          PRIMARY KEY (ano, mes)
        )
    """)
    con.executemany("INSERT INTO ipca VALUES (?, ?, ?, ?)", linhas)


def rodar(prata, saida, ipca, atualizar_ipca, iceberg=None):
    """iceberg: pasta do catálogo Iceberg (padrão <saida>/iceberg). Só recebe a ouro que passou nas checagens."""
    if saida == prata or saida.is_relative_to(prata):
        raise ValueError("A saída da ouro precisa ficar fora da pasta da prata.")
    destino_temporario = saida.parent
    destino_temporario.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(config={"threads": 4}) as con, tqdm(
        total=3 + len(SAIDAS), desc="Ouro", unit="etapa"
    ) as barra:
        barra.set_postfix_str("prata")
        for nome in FONTES:
            caminho = prata / f"{nome}.parquet"
            con.read_parquet(str(caminho)).create_view(nome)
        barra.update()
        barra.set_postfix_str("IPCA")
        if atualizar_ipca or not ipca.exists():
            with urlopen(SGS, timeout=30) as resposta:
                conteudo = resposta.read()
            json.loads(conteudo)
            ipca.parent.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=ipca.parent) as pasta:
                arquivo = Path(pasta) / ipca.name
                arquivo.write_bytes(conteudo)
                carregar_ipca(con, arquivo)
                arquivo.replace(ipca)
        else:
            carregar_ipca(con, ipca)
        barra.update()

        barra.set_postfix_str("SQL")
        con.execute((PASTA / "ouro.sql").read_text(encoding="utf-8"))
        barra.update()

        with TemporaryDirectory(dir=destino_temporario) as pasta:
            temporaria = Path(pasta)
            for nome, ordem in SAIDAS.items():
                barra.set_postfix_str(nome)
                relacao = con.table(nome).order(ordem)
                relacao.write_parquet(str(temporaria / f"{nome}.parquet"), compression="zstd")
                if nome in ("cobertura", "recortes", "comparacao_cpi", "sensibilidade"):
                    relacao.write_csv(str(temporaria / f"{nome}.csv"), header=True)
                barra.update()
            resultados[:] = []
            checar_saida(temporaria)
            if any(falhas for *_, falhas in resultados):
                tqdm.write("Falha nas checagens da camada ouro.")
                return saida

            saida.mkdir(exist_ok=True)
            for arquivo in sorted(temporaria.iterdir()):
                arquivo.replace(saida / arquivo.name)
    tqdm.write(f"Camada ouro gravada em {saida}")
    publicar(saida, Path(iceberg or os.getenv("PS_IMPACTA_ICEBERG", saida / "iceberg")),
             {nome: chave for nome, (chave, _) in CONTRATO.items()})
    return saida


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prata", type=Path, default=Path(os.getenv("PS_IMPACTA_PRATA", PRATA)))
    parser.add_argument("--saida", type=Path, default=Path(os.getenv("PS_IMPACTA_OURO", OURO)))
    parser.add_argument("--ipca", type=Path, default=PASTA / "ipca_sgs_433.json")
    parser.add_argument("--atualizar-ipca", action="store_true")
    args = parser.parse_args()
    rodar(args.prata.resolve(), args.saida.resolve(), args.ipca.resolve(), args.atualizar_ipca)
    sys.exit(any(falhas for *_, falhas in resultados))


if __name__ == "__main__":
    main()
