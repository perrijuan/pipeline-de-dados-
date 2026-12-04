"""Gera a camada ouro do PS Impacta a partir dos Parquets da prata."""
import argparse
from datetime import datetime
from decimal import Decimal
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

import duckdb
from tqdm import tqdm


PASTA = Path(__file__).resolve().parent
RAIZ = PASTA.parent
PRATA = RAIZ / "data" / "prata"
OURO = RAIZ / "data" / "ouro"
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


def rodar(prata, saida, ipca, atualizar_ipca):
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
            saida.mkdir(exist_ok=True)
            for arquivo in sorted(temporaria.iterdir()):
                arquivo.replace(saida / arquivo.name)
    tqdm.write(f"Camada ouro gravada em {saida}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prata", type=Path, default=Path(os.getenv("PS_IMPACTA_PRATA", PRATA)))
    parser.add_argument("--saida", type=Path, default=Path(os.getenv("PS_IMPACTA_OURO", OURO)))
    parser.add_argument("--ipca", type=Path, default=PASTA / "ipca_sgs_433.json")
    parser.add_argument("--atualizar-ipca", action="store_true")
    args = parser.parse_args()
    rodar(args.prata.resolve(), args.saida.resolve(), args.ipca.resolve(), args.atualizar_ipca)


if __name__ == "__main__":
    main()
