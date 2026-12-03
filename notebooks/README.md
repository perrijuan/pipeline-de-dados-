# Notebooks do PS Impacta

Notebooks DuckDB sobre o crédito rural e o desmatamento na Amazônia Legal (2013–2023). Todos trazem apenas saídas agregadas, sem microdados nem credenciais. Valores nominais; leitura descritiva. A conferência dos totais com a MDCR (Banco Central) segue pendente.

## Ordem das pastas

| Pasta | Conteúdo |
|---|---|
| `01-pipeline-oficial/` | 3 notebooks sobre as saídas do pipeline (cobertura e integração, perfil do crédito, exposição), `executar_notebooks.py` e o `resumo-wiki.md` gerado por ele |
| `05-guia-completo/` | Guia completo em PDF + notebooks de acompanhamento em Python e R, na mesma ordem do PDF, com o mapa de qual notebook das pastas 01–04 aprofunda cada parte |

As antigas pastas `02-analise-sicor-prodes`, `03-auditoria-duckdb` e `04-estudo-duckdb` foram centralizadas na pasta 05 (Parte VI do PDF e seções 8–12 do notebook). `contexto-wiki.md` guarda o resumo daquelas análises para a wiki e os bots.

## Ambiente

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r notebooks/requirements.txt
.venv/bin/python -m ipykernel install --user --name ps-impacta --display-name 'Python (PS Impacta)'
```

Abra o Jupyter na pasta do notebook e use o kernel **Python (PS Impacta)**. As saídas já vêm gravadas; use *Run All* para refazer.

## Entradas

- **Pastas 02, 03 e 04** leem a camada bronze (Parquets, CSVs e TXT do Sicor, Prodes e IBGE), que fica fora do Git. Defina `PS_IMPACTA_BRONZE` com o caminho de `.../Coleta bronze/datalake/bronze`. Sem a variável, os notebooks procuram `Coleta bronze` na pasta acima da pasta atual.
- **Pasta 01** lê `auditoria.json`, `municipio_ano.csv`, `credito_recortes.csv` e `exposicao.csv`, saídas locais do pipeline (série 2013–2023, com `bronze_oficial` como origem no JSON), também fora do Git. Defina `IMPACTA_OUTPUT` com a pasta delas.

Para reexecutar os notebooks da pasta 01 e atualizar o resumo, a partir da raiz do repositório:

```bash
IMPACTA_OUTPUT=/caminho/para/saidas .venv/bin/python notebooks/01-pipeline-oficial/executar_notebooks.py
```

Fora do Git: `data/raw`, `data/interim`, `data/processed`, `data/output`.
