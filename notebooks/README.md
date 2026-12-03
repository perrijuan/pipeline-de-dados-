# Notebooks do PS Impacta

Notebooks DuckDB + Polars sobre o crédito rural e o desmatamento na Amazônia Legal (2013–2023). Todos trazem apenas saídas agregadas, sem microdados nem credenciais. Valores nominais; leitura descritiva. A conferência dos totais com a MDCR (Banco Central) segue pendente.

## Ordem

| Notebook | Conteúdo |
|---|---|
| `01_cobertura_e_integracao.ipynb` | Pipeline oficial: cobertura e integração Sicor × IBGE × Prodes |
| `02_perfil_do_credito.ipynb` | Pipeline oficial: perfil do crédito por finalidade, porte e instituição |
| `03_exposicao_ao_desmatamento.ipynb` | Pipeline oficial: exposição ao desmatamento recente |
| `04_guia_completo_python.ipynb` | Acompanha o guia completo (`../docs/GUIA_COMPLETO_ENG_DADOS_PS_IMPACTA.pdf`), seções 1–11, DuckDB + Polars: chave, cobertura, Prodes, limiar, esquema estrela, OLAP, CSV latin-1 e UNPIVOT, recortes, concentração e auditoria BCB × Base dos Dados |
| `05_guia_completo_r.ipynb` | A mesma lógica em R (DBI + duckdb + dplyr/dbplyr), kernel R |
| `06_duckdb_vs_pyspark.ipynb` | Mesma consulta (exposição 2013–2023) em DuckDB e PySpark: resultado idêntico, DuckDB de 12 a 76 vezes mais rápido, e numa sessão de 50 consultas o Spark faz esperar 5 minutos a mais; por isso as próximas camadas usam DuckDB. Único notebook com PySpark |

`requirements.txt` é o ambiente. Os arquivos de apoio da parte de ETL (`resumo-wiki.md`, `contexto-wiki.md` e `executar_notebooks.py`) ficam na branch [`wiki-data`](https://github.com/perrijuan/pipeline-de-dados-/tree/wiki-data/docs/etl), em `docs/etl/`.

Padrão: DuckDB para o SQL e Polars para as tabelas em Python (`con.sql(...).pl()`), sem pandas. Só o 06 usa PySpark, para comparar. Exposição de 2023 com limiar de 1 km²: 90,78% nos três motores. O código é curto de propósito: os exemplos longos ficam nos apêndices do PDF.

## Ambiente

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r notebooks/requirements.txt
.venv/bin/python -m ipykernel install --user --name ps-impacta --display-name 'Python (PS Impacta)'
```

Abra o Jupyter na pasta `notebooks/` e use o kernel **Python (PS Impacta)**. As saídas já vêm gravadas; use *Run All* para refazer.

## Entradas

- **Notebooks 04 e 05** leem a camada bronze (Parquets, CSVs e TXT do Sicor, Prodes e IBGE), que fica fora do Git. Defina `PS_IMPACTA_BRONZE` com o caminho de `.../Coleta bronze/datalake/bronze`. Sem a variável, os notebooks procuram `Coleta bronze` na pasta acima da pasta atual.
- **Notebooks 01–03** leem `auditoria.json`, `municipio_ano.csv`, `credito_recortes.csv` e `exposicao.csv`, saídas locais do pipeline (série 2013–2023, com `bronze_oficial` como origem no JSON), também fora do Git. Defina `IMPACTA_OUTPUT` com a pasta delas.

Para reexecutar os notebooks 01–03 e atualizar o resumo, use o `executar_notebooks.py` da branch `wiki-data` (`docs/etl/README.md`), com `IMPACTA_NOTEBOOKS` apontando para esta pasta.

Fora do Git: `data/raw`, `data/interim`, `data/processed`, `data/output`.
