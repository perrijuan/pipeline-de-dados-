# Análise de dados do PS Impacta

Crédito rural e desmatamento na Amazônia Legal, 2013–2023. A exposição é uma medida descritiva no nível municipal, sem leitura causal.

```
docs/        só o documento: GUIA_COMPLETO_ENG_DADOS_PS_IMPACTA.pdf
notebooks/   14 notebooks, um por conjunto de dados, com saídas gravadas
```

- [docs/GUIA_COMPLETO_ENG_DADOS_PS_IMPACTA.pdf](docs/GUIA_COMPLETO_ENG_DADOS_PS_IMPACTA.pdf): pesquisa, problemas do case, engenharia de dados, DuckDB, migração para PySpark e todo o código nos apêndices A–H.
- [notebooks/](notebooks/README.md): um notebook por arquivo do Sicor e do Proagro, cada um sozinho, sem juntar com os outros, para estudar o grão e decidir a camada prata. DuckDB + Polars, sem pandas.

O código do ETL fica na branch `data-etl-elt`. O painel fica em `data-view`.
