# PS Impacta · notebooks complementares

Estes notebooks usam DuckDB para consultar diretamente os arquivos da coleta no Fedora. As saídas executadas fazem parte dos notebooks.

| Notebook | Pergunta |
| --- | --- |
| `03_auditoria_fontes_sicor.ipynb` | Os totais anuais de crédito nas nove UFs coincidem entre a coleta direta do BCB e a cópia da Base dos Dados? |
| `04_concentracao_municipal.ipynb` | Qual parcela do valor exposto se concentra nos dez maiores municípios expostos a cada ano? |

Use `contexto_wiki_duckdb.md` como resumo para a wiki e como contexto dos bots.

## Reexecutar no Fedora

Ambiente verificado com Python 3.15. Execute na pasta dos notebooks.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m ipykernel install --sys-prefix --name ps-impacta-duckdb --display-name 'Python (PS Impacta DuckDB)'
.venv/bin/jupyter-execute 03_auditoria_fontes_sicor.ipynb 04_concentracao_municipal.ipynb --timeout=420
```

Por padrão, o caminho das entradas é `../Coleta bronze/datalake/bronze` a partir da pasta dos notebooks. Se descompactar em outro local, defina `PS_IMPACTA_BRONZE` para o caminho da camada bronze. As leituras usam os arquivos locais e exibem apenas resultados agregados. A auditoria percorre os arquivos compactados do Sicor.

Para executar no JupyterLab, disponibilize o kernel ao servidor (definindo `JUPYTER_PATH` com o caminho absoluto de `.venv/share/jupyter` antes de iniciar sua sessão) e selecione **Python (PS Impacta DuckDB)**.
