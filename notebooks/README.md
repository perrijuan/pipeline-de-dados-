# Notebooks do PS Impacta

Notebooks DuckDB sobre o crédito rural e o desmatamento na Amazônia Legal (2013–2023). Todos trazem apenas saídas agregadas, sem microdados nem credenciais. Valores nominais; leitura descritiva. A conferência dos totais com a MDCR (Banco Central) segue pendente.

## Ordem

| Notebook | Conteúdo |
|---|---|
| `01_cobertura_e_integracao.ipynb` | Pipeline oficial: cobertura e integração Sicor × IBGE × Prodes |
| `02_perfil_do_credito.ipynb` | Pipeline oficial: perfil do crédito por finalidade, porte e instituição |
| `03_exposicao_ao_desmatamento.ipynb` | Pipeline oficial: exposição ao desmatamento recente |
| `04_guia_completo_python.ipynb` | Acompanha o guia completo (`../docs/`), seções 1–12: chave, cobertura, Prodes, limiar, esquema estrela, OLAP, CSV latin-1 e UNPIVOT, recortes, concentração, auditoria BCB × Base dos Dados e a mesma conta em PySpark |
| `05_guia_completo_r.ipynb` | A mesma lógica em R (DBI + duckdb + dplyr/dbplyr), kernel R |

Apoio: `executar_notebooks.py` reexecuta 01–03 e gera `resumo-wiki.md`; `contexto-wiki.md` resume as análises antigas (DuckDB) para a wiki e os bots; `requirements.txt` é o ambiente.

Exposição de 2023 com limiar de 1 km²: 90,78% no DuckDB, no R e no PySpark.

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

Para reexecutar os notebooks 01–03 e atualizar o resumo, a partir da raiz do repositório:

```bash
IMPACTA_OUTPUT=/caminho/para/saidas .venv/bin/python notebooks/executar_notebooks.py
```

Fora do Git: `data/raw`, `data/interim`, `data/processed`, `data/output`.
