"""Desenha a série de exposição e a de cobertura com a mesma escala."""
from argparse import ArgumentParser
import os
from pathlib import Path
import csv

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import PercentFormatter
from tqdm import tqdm

from ouro import OURO


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--dados", type=Path, default=Path(os.getenv("PS_IMPACTA_OURO", OURO)))
    args = parser.parse_args()

    with tqdm(total=3, desc="Gráfico", unit="etapa") as barra:
        with (args.dados / "recortes.csv").open(encoding="utf-8") as arquivo:
            linhas = [
                r for r in csv.DictReader(arquivo)
                if r["dimensao"] == "total" and r["ano"]
            ]
        barra.update()

        fig, (exposicao, cobertura) = plt.subplots(
            1, 2, figsize=(11, 4.8), sharex=True, sharey=True, layout="constrained"
        )
        fig.suptitle("Crédito rural e desmatamento recente na Amazônia Legal",
                     fontsize=15, x=0.03, ha="left", fontweight="bold")
        estilos = [
            ("A-área", "≥ 1 km² por 1.000 km², 1 ciclo", "#005f56", "-"),
            ("A", "≥ 1 km², 1 ciclo", "#3e61a0", "--"),
            ("B", "≥ 1 km², 3 ciclos", "#925814", ":"),
        ]
        for definicao, rotulo, cor, estilo in estilos:
            serie = [r for r in linhas if r["definicao"] == definicao]
            exposicao.plot([int(r["ano"]) for r in serie], [float(r["exposto_pct"]) for r in serie],
                           label=rotulo, color=cor, linestyle=estilo, linewidth=2, marker=".", markersize=5)
        exposicao.set_title("Exposição em % do valor no universo", loc="left", fontsize=11)
        exposicao.legend(loc="lower left", frameon=False, fontsize=9)

        serie = [r for r in linhas if r["definicao"] == "A-área"]
        cobertura.plot([int(r["ano"]) for r in serie], [float(r["cobertura_pct"]) for r in serie],
                       color="#29313d", linewidth=2, marker=".", markersize=5)
        cobertura.set_title("Cobertura em % do valor nas 9 UFs", loc="left", fontsize=11)
        for eixo in (exposicao, cobertura):
            eixo.set_ylim(0, 100)
            eixo.set_yticks(range(0, 101, 20))
            eixo.yaxis.set_major_formatter(PercentFormatter(100, decimals=0))
            eixo.tick_params(axis="y", labelleft=True)
            eixo.set_xticks(range(2013, 2024, 2))
            eixo.set_xlabel("Ano civil de emissão")
            eixo.grid(axis="y", color="#dce3e5", linewidth=0.8)
            eixo.set_axisbelow(True)
            eixo.spines[["top", "right"]].set_visible(False)
        barra.update()
        fig.savefig(args.dados / "exposicao_e_cobertura.png", dpi=180)
        plt.close(fig)
        barra.update()


if __name__ == "__main__":
    main()
