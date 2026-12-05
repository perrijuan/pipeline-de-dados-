# executar_notebooks.py

Reexecuta os notebooks 01–03 da branch `analise-de-dados` e regrava `resumo-wiki.md`. Código em formato de documento: salve o bloco abaixo como `executar_notebooks.py`. Como rodar no [README](README.md).

````python
"""Executa os três notebooks e publica o resumo local depois de validar o lote."""

import os
from pathlib import Path

import nbformat
from nbclient import NotebookClient


AQUI = Path(__file__).resolve().parent
# Os notebooks ficam na branch analise-de-dados; aponte para a pasta notebooks/ dela.
PASTA = Path(os.environ.get("IMPACTA_NOTEBOOKS", AQUI.parents[2] / "notebooks")).resolve()
CABECALHO = """# Notas para a wiki | PS Impacta

Fonte dos resultados: coleta oficial local do BCB (Sicor), INPE (Prodes) e IBGE (malha da Amazônia Legal de 2024). Período do crédito: 2013–2023. Confira o código, os gráficos e os denominadores nos notebooks. Os totais seguem o universo municipal do complemento do Sicor e estão pendentes de reconciliação externa com a MDCR.
"""


def main():
    if not PASTA.is_dir():
        raise SystemExit("Defina IMPACTA_NOTEBOOKS com o caminho de notebooks/ da branch analise-de-dados")
    executados = {}
    notas = []
    for arquivo in sorted(PASTA.glob("0[1-3]_*.ipynb")):
        notebook = nbformat.read(arquivo, as_version=4)
        cliente = NotebookClient(notebook, kernel_name="python3", timeout=120)
        resultado = cliente.execute(cwd=PASTA.parent)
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
    (AQUI / "resumo-wiki.md").write_text(CABECALHO + "\n" + "\n".join(notas), encoding="utf-8")


if __name__ == "__main__":
    main()

````
