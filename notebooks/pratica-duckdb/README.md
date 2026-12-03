# Prática rápida de DuckDB · PS Impacta

1. `01_explore_o_sicor.ipynb` lê um ano de Parquet e mostra o volume, as parcelas e as referências distintas por UF.
2. `02_cruze_credito_e_prodes.ipynb` faz a junção por município e estima a exposição em janelas de um e três anos.

Abra no JupyterLab e use **Run All Cells**. Os dois notebooks já incluem as saídas de 2023 e exercícios para mudar os parâmetros. No Fedora, o kernel **Python (PS Impacta DuckDB)** foi usado para testar os notebooks.

Por padrão, os notebooks procuram os arquivos locais em `../Coleta bronze/datalake/bronze`. Se descompactar o ZIP em outra pasta, aponte `PS_IMPACTA_BRONZE` para a camada bronze antes de iniciar o JupyterLab, ou ajuste o caminho na primeira célula.

Para registrar um kernel em outro ambiente, use estes comandos na pasta descompactada.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install duckdb==2.0.1 pandas==3.1.2 ipykernel==7.4.0
.venv/bin/python -m ipykernel install --user --name ps-impacta-duckdb --display-name 'Python (PS Impacta DuckDB)'
```

O DuckDB lê e agrega os dados locais. O pandas é usado para exibir os resultados. O ZIP inclui somente os notebooks, suas saídas agregadas e este guia.
