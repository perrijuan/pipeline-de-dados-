# Guia completo + notebooks de acompanhamento

Leia o PDF e rode o notebook na mesma ordem: cada seção do notebook diz qual parte do guia executa e quais notebooks desta pasta `notebooks/` aprofundam o tema (tabela na seção "Como usar junto com os notebooks" do PDF).

| Arquivo | O que é |
|---|---|
| `GUIA_COMPLETO_ENG_DADOS_PS_IMPACTA.pdf` | Guia completo (pesquisa, problemas, técnica, trilha de estudo, engenharia de dados, apêndices) |
| `guia_completo_ps_impacta.ipynb` | Acompanhamento em Python/DuckDB: chave, cobertura, Prodes, limiar, esquema estrela, OLAP (com gráficos) |
| `guia_completo_r.ipynb` | Mesma lógica em R (DBI + duckdb + dplyr/dbplyr), kernel R |

Os dois notebooks foram executados no Fedora com os dados reais de 2013–2023 e estão com as saídas salvas. Não há erros nas execuções; os resultados batem entre si e com os demais notebooks (ex.: exposição de 90,78% em 2023 com limiar de 1 km²).

## Como rodar (Fedora)

```bash
cd ~/Desktop/datalake/guia-completo-notebook
.venv/bin/jupyter lab --no-browser --ip=127.0.0.1
```

Ambiente Python: o mesmo de `notebooks/requirements.txt` (duckdb, pandas, matplotlib). Os dados vêm de `PS_IMPACTA_BRONZE`, como nos demais notebooks. R: comandos de instalação no topo de `exemplos.R` (em `docs/01-guia-eng-dados/`). Mude `ANO` e `LIMIAR` na primeira célula.

Leitura descritiva, sem causalidade; valores nominais; conferência com a MDCR pendente.
