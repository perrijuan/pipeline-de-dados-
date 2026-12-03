"""Executa os três notebooks e publica o resumo local depois de validar o lote."""

from pathlib import Path

import nbformat
from nbclient import NotebookClient


PASTA = Path(__file__).resolve().parent
CABECALHO = """# Notas para a wiki | PS Impacta

Fonte dos resultados: coleta oficial local do BCB (Sicor), INPE (Prodes) e IBGE (malha da Amazônia Legal de 2024). Período do crédito: 2013–2023. Confira o código, os gráficos e os denominadores nos notebooks. Os totais seguem o universo municipal do complemento do Sicor e estão pendentes de reconciliação externa com a MDCR.
"""


def main():
    executados = {}
    notas = []
    for arquivo in sorted(PASTA.glob("0[1-3]_*.ipynb")):
        notebook = nbformat.read(arquivo, as_version=4)
        cliente = NotebookClient(notebook, kernel_name="python3", timeout=120)
        resultado = cliente.execute(cwd=PASTA.parents[1])
        figuras = [
            item for celula in resultado.cells if celula.cell_type == "code"
            for item in celula.outputs if "image/png" in item.get("data", {})
        ]
        if not figuras:
            raise ValueError(f"{arquivo.name} terminou sem gráfico")
        (resumo,) = [
            item.text for item in resultado.cells[-1].outputs if item.output_type == "stream"
        ]
        executados[arquivo] = resultado
        notas.append(resumo)
    if len(executados) != 3:
        raise ValueError("São esperados três notebooks")
    for arquivo, resultado in executados.items():
        nbformat.write(resultado, arquivo)
        print(f"Executado: {arquivo.name}")
    (PASTA / "resumo-wiki.md").write_text(CABECALHO + "\n" + "\n".join(notas), encoding="utf-8")


if __name__ == "__main__":
    main()
