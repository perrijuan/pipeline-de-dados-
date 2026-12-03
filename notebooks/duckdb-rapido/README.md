# Notebooks DuckDB · análise rápida (PS Impacta)

Ordem sugerida:
1. `01_primeiros_passos_duckdb.ipynb` — DESCRIBE, SELECT, GROUP BY, JOIN, CTE e janelas no Sicor.
2. `02_sicor_analise_rapida.ipynb` — evolução, finalidade, porte, instituição, qualidade das chaves.
3. `03_exposicao_prodes_duckdb.ipynb` — exposição do crédito ao desmatamento (Prodes), limiar e recortes.

Cada notebook termina com exercícios. Já vêm executados (saídas salvas); use *Run All* para refazer.

## Rodar no JupyterLab (Fedora/WSL)
```bash
cd ~/Desktop/datalake/notebooks-duckdb-rapido
~/Desktop/datalake/notebooks-analise/.venv/bin/python -m pip install jupyterlab   # se faltar
~/Desktop/datalake/notebooks-analise/.venv/bin/python -m jupyterlab
```
Ou crie um ambiente novo: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/jupyter lab`.

Os notebooks esperam a pasta `../Coleta bronze/datalake/bronze`. Se ela estiver em outro lugar, defina `PS_IMPACTA_BRONZE`.

Notas: valores nominais; leitura descritiva (não causal); ainda sem conferência de totais com a MDCR/Banco Central.
