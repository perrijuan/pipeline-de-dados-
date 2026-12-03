# Análise de dados do PS Impacta

Notebooks e documentos sobre o crédito rural e o desmatamento na Amazônia Legal de 2013 a 2023. A exposição é uma medida descritiva no nível municipal.

## Estrutura

```
notebooks/
  01-pipeline-oficial/       cobertura e integração, perfil do crédito, exposição
  02-analise-sicor-prodes/   análise direta da camada bronze (Sicor × Prodes)
  03-auditoria-duckdb/       auditoria das fontes e concentração municipal
  04-estudo-duckdb/          trilha de estudo com DuckDB e SQL
  contexto-wiki.md · requirements.txt · README.md
docs/
  01-guia-eng-dados/         guia completo (PDF), textos de estudo e exemplos
  02-relatorio-analitico/    relatório analítico em LuaLaTeX (PDF e fontes)
```

- [Notebooks: ordem, ambiente e entradas](notebooks/README.md)
- [Resumo para a wiki do pipeline oficial](notebooks/01-pipeline-oficial/resumo-wiki.md) e [contexto das demais análises](notebooks/contexto-wiki.md), com as ressalvas sobre a comparação com a CPI e a reconciliação com a MDCR
- [Guia de engenharia de dados](docs/01-guia-eng-dados/README.md)

O código do ETL fica em `data-etl-elt`. O painel fica em `data-view`.
