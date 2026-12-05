"""Confere os arquivos que a bronze deste ETL consome."""
import os
from pathlib import Path

from tqdm import tqdm

from insercao.insercao import ITENS, RAIZ


def main():
    base = Path(os.environ.get("PS_IMPACTA_INSERCAO", RAIZ / "data" / "insercao"))
    faltantes = []

    for _, arquivo_gcp, _, arquivo_oficial in tqdm(
        ITENS.values(), desc="Arquivos para a bronze", unit="arquivo"
    ):
        destino = base / (arquivo_gcp or arquivo_oficial)
        if not destino.is_file() or destino.stat().st_size == 0:
            faltantes.append(destino)

    for destino in faltantes:
        tqdm.write(f"Insuficiente para a bronze: {destino}")
    if faltantes:
        raise SystemExit(
            f"{len(faltantes)} arquivo(s) faltante(s) ou vazio(s). "
            "Para Sicor anual, Prodes e IBGE, esta bronze requer os Parquets da Base dos Dados. "
            "Os arquivos oficiais brutos precisam ser convertidos ao contrato de entrada."
        )
    tqdm.write(f"Arquivos de entrada da bronze disponíveis em {base}.")


if __name__ == "__main__":
    main()
