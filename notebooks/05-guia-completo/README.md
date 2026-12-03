# 05 · Guia completo + notebooks de acompanhamento

Referência única do estudo: o PDF explica, os notebooks executam na mesma ordem. O conteúdo das antigas pastas `02-analise-sicor-prodes`, `03-auditoria-duckdb` e `04-estudo-duckdb` foi incorporado aqui (Parte VI do PDF e seções 8–12 do notebook). Fora desta pasta fica só o pipeline oficial, em `../01-pipeline-oficial/`.

| Arquivo | O que é |
|---|---|
| `GUIA_COMPLETO_ENG_DADOS_PS_IMPACTA.pdf` | Guia completo (34 páginas): pesquisa, problemas do case, técnica, trilha de estudo, engenharia de dados (OLAP, esquema estrela, custos, nuvem), laboratório DuckDB, migração para PySpark e apêndices A–H com todo o código (Python, R, PySpark, SQL do BigQuery) |
| `guia_completo_ps_impacta.ipynb` | Acompanhamento em Python/DuckDB, seções 1–12: chave, cobertura, Prodes, limiar, esquema estrela, OLAP, CSV latin-1 e UNPIVOT, recortes por finalidade/porte/instituição, concentração, auditoria BCB × Base dos Dados e a mesma conta em PySpark |
| `guia_completo_r.ipynb` | Mesma lógica em R (DBI + duckdb + dplyr/dbplyr), kernel R |

Os dois notebooks foram executados no Fedora com os dados reais de 2013–2023, sem erros, com as saídas salvas. Exposição de 2023 com limiar de 1 km²: 90,78% no DuckDB, no R e no PySpark.

## Como rodar

```bash
export PS_IMPACTA_BRONZE=".../Coleta bronze/datalake/bronze"
python -m pip install -r ../requirements.txt     # duckdb, pandas, matplotlib, jupyterlab
python -m pip install pyspark                   # opcional (seção 12), precisa de Java
jupyter lab
```

R: comandos de instalação no topo do Apêndice B do PDF (`exemplos.R`). Mude `ANO` e `LIMIAR` na primeira célula para refazer tudo.

Leitura descritiva, sem causalidade; valores nominais; conferência com a MDCR pendente.
