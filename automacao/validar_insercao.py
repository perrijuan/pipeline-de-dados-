"""Confere os arquivos que a bronze deste ETL consome.

Sicor anual, Prodes e IBGE valem se vieram do GCP (bigquery/) ou se foram convertidos dos sites
oficiais (oficial/, com `python -m insercao.oficial`). Tabelas de códigos do BCB: só original/.
"""
import os
from pathlib import Path

from tqdm import tqdm

from insercao.insercao import ITENS, RAIZ


def opcoes(arquivo_gcp, arquivo_oficial):
    """Caminhos aceitos para um item, na ordem de preferência."""
    if not arquivo_gcp:
        return [arquivo_oficial]
    return [arquivo_gcp, "oficial/" + arquivo_gcp.removeprefix("bigquery/")]


def main():
    base = Path(os.environ.get("PS_IMPACTA_INSERCAO", RAIZ / "data" / "insercao"))
    faltantes, sem_conversao = [], []

    for _, arquivo_gcp, _, arquivo_oficial in tqdm(
        ITENS.values(), desc="Arquivos para a bronze", unit="arquivo"
    ):
        if not any((base / c).is_file() and (base / c).stat().st_size > 0 for c in opcoes(arquivo_gcp, arquivo_oficial)):
            faltantes.append(base / opcoes(arquivo_gcp, arquivo_oficial)[0])
            if arquivo_gcp and (base / arquivo_oficial).is_file():
                sem_conversao.append(arquivo_oficial)

    for destino in faltantes:
        tqdm.write(f"Insuficiente para a bronze: {destino}")
    if faltantes:
        dica = (f" {len(sem_conversao)} deles já foram baixados do site oficial: rode `python -m insercao.oficial` (make oficial)."
                if sem_conversao else "")
        raise SystemExit(
            f"{len(faltantes)} arquivo(s) faltante(s) ou vazio(s). Sicor anual, Prodes e IBGE precisam vir do GCP (bigquery/) "
            f"ou da conversão dos sites oficiais (oficial/).{dica}"
        )
    tqdm.write(f"Arquivos de entrada da bronze disponíveis em {base}.")


if __name__ == "__main__":
    main()
