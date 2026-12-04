"""Executa as seis checagens da ouro, quando chamado pelo candidato."""
from argparse import ArgumentParser
import os
from pathlib import Path

import duckdb
from tqdm import tqdm

from ouro import FONTES, PASTA, PRATA, carregar_ipca


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--prata", type=Path, default=Path(os.getenv("PS_IMPACTA_PRATA", PRATA)))
    parser.add_argument("--ipca", type=Path, default=PASTA / "ipca_sgs_433.json")
    args = parser.parse_args()
    with duckdb.connect(config={"threads": 4}) as con, tqdm(
        total=3, desc="Conferência manual", unit="etapa"
    ) as barra:
        for nome in FONTES:
            con.read_parquet(str(args.prata / f"{nome}.parquet")).create_view(nome)
        carregar_ipca(con, args.ipca)
        barra.update()
        con.execute((PASTA / "ouro.sql").read_text(encoding="utf-8"))
        barra.update()
        falhas = con.sql((PASTA / "checagens.sql").read_text(encoding="utf-8")).fetchall()
        barra.update()
        for (falha,) in falhas[:20]:
            tqdm.write(falha)
        if falhas:
            raise SystemExit(f"{len(falhas)} falhas nas checagens da ouro.")
    tqdm.write("Seis checagens sem falhas.")


if __name__ == "__main__":
    main()
