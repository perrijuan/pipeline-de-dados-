# Análise de dados do PS Impacta

Crédito rural e desmatamento na Amazônia Legal, 2013–2023. A exposição é uma medida descritiva no nível municipal, sem leitura causal.

## Estrutura: duas pastas

```
docs/        o que se lê: guia completo (PDF), relatório analítico, textos curtos de estudo
notebooks/   o que se executa: todos os notebooks, com as saídas gravadas
```

- [docs/](docs/README.md): comece por `GUIA_COMPLETO_ENG_DADOS_PS_IMPACTA.pdf`. Ele traz pesquisa, problemas do case, técnica, trilha de estudo, engenharia de dados, laboratório DuckDB, migração para PySpark e todo o código nos apêndices A–H.
- [notebooks/](notebooks/README.md): 01–03 são o pipeline oficial; 04 (Python) e 05 (R) acompanham o guia na mesma ordem.

O código do ETL fica na branch `data-etl-elt`. O painel fica em `data-view`.
