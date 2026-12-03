# Notebooks para a wiki do PS Impacta

Os três notebooks usam DuckDB para ler as saídas oficiais e já incluem os gráficos e as tabelas agregadas.

Para reexecutar, disponibilize `auditoria.json`, `municipio_ano.csv`, `credito_recortes.csv` e `exposicao.csv` em uma pasta com a série de 2013 a 2023. O JSON deve identificar a origem como `bronze_oficial`. Os quatro arquivos são saídas locais do pipeline e ficam fora do Git.

No Fedora, a partir da raiz do repositório:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install duckdb==2.0.1 pandas==2.2.3 matplotlib==3.10.1 nbformat==5.10.4 nbclient==0.10.2 ipykernel==6.29.5
IMPACTA_OUTPUT=/caminho/para/saidas .venv/bin/python notebooks/executar_notebooks.py
```

O comando atualiza os três notebooks e o [resumo para a wiki](resumo-wiki.md).


## Outros notebooks e documentos desta branch

Todos trazem apenas saídas agregadas, sem microdados nem credenciais. Valores nominais; leitura descritiva. A conferência dos totais com a MDCR (Banco Central) segue pendente.

| Pasta | Conteúdo |
|---|---|
| `notebooks/duckdb-rapido/` | 3 notebooks didáticos de análise rápida com DuckDB (primeiros passos, Sicor, exposição ao Prodes) |
| `notebooks/analise-sicor-prodes/` | Cobertura do Sicor e exposição ao desmatamento, com `contexto_wiki.md` |
| `notebooks/auditoria-duckdb/` | Auditoria das fontes do Sicor e concentração municipal |
| `notebooks/estudo-duckdb/` | Dois notebooks de estudo com SQL à vista |
| `notebooks/pratica-duckdb/` | Dois notebooks curtos de prática com exercícios |
| `docs/guia-estudos-eng-dados/` | Guia de estudos de engenharia de dados com exemplos Python, R e SQL |
| `docs/guia-eng-dados/` | Guia completo de pesquisa e engenharia de dados (`GUIA_COMPLETO_ENG_DADOS_PS_IMPACTA.pdf`), guia anterior em PDF, exemplos e fontes LuaLaTeX |
| `docs/relatorio-analitico/` | Relatório analítico em LuaLaTeX (PDF e fontes) |
