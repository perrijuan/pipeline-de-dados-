# Notebooks do PS Impacta

Os dois notebooks já incluem os resultados. Para executar de novo, abra o Jupyter nesta pasta com o kernel **Python (PS Impacta)**. No Fedora:

```bash
cd ~/Desktop/datalake/notebooks-analise
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m ipykernel install --user --name ps-impacta --display-name 'Python (PS Impacta)'
```

Por padrão, as entradas ficam na pasta vizinha `Coleta bronze/datalake/bronze`. Se o bronze estiver em outro local, defina `PS_IMPACTA_BRONZE` antes de abrir o Jupyter. DuckDB lê os Parquets, CSVs e o TXT locais já coletados. O pandas recebe as tabelas para calcular os indicadores. [DuckDB · leitura de CSV](https://duckdb.org/docs/stable/data/csv/overview)

- `01_cobertura_sicor.ipynb` tem a cobertura geográfica e os controles da junção.
- `02_prodes_exposicao.ipynb` tem a série do Prodes, os resultados pelas duas janelas e os recortes.
- `contexto_wiki.md` é o resumo para a wiki e os bots.
