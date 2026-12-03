# Análise de dados do PS Impacta

Crédito rural e desmatamento na Amazônia Legal, 2013–2023. A exposição é uma medida descritiva no nível municipal, sem leitura causal.

```
docs/        só o documento: GUIA_COMPLETO_ENG_DADOS_PS_IMPACTA.pdf
notebooks/   as execuções, com saídas gravadas
```

- [docs/GUIA_COMPLETO_ENG_DADOS_PS_IMPACTA.pdf](docs/GUIA_COMPLETO_ENG_DADOS_PS_IMPACTA.pdf): pesquisa, problemas do case, engenharia de dados, DuckDB, migração para PySpark e todo o código nos apêndices A–H.
- [notebooks/](notebooks/README.md): DuckDB + Polars por padrão, sem pandas. Só o 06 usa PySpark, para comparar e mostrar por que as próximas camadas (silver e gold) usam DuckDB.

O código do ETL fica na branch `data-etl-elt`. O painel fica em `data-view`.
