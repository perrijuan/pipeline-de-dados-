# Guia de estudos · Engenharia de dados no case Impacta

Guia pessoal para você estudar engenharia de dados **usando o próprio case** (crédito rural × desmatamento, Amazônia Legal, 2013–2023). Cada conceito aparece com a pergunta do case, um exemplo executável (Python e R) e o cuidado que você precisa ter.

## Como usar (ordem sugerida)
| # | Arquivo | Para quê |
|---|---------|----------|
| 1 | `01_mapa_do_case.md` | Entender a pergunta, os 6 requisitos e as fontes; ver o desenho bronze → silver → gold |
| 2 | `02_conceitos_eng_dados.md` | Módulos de estudo (ingestão, formatos, chaves, qualidade, reprodutibilidade…) com exercícios |
| 3 | `03_cuidados.md` | **Armadilhas reais** do case, com os números que medi nos dados |
| 4 | `exemplos/python/consultas.py` | 8 consultas DuckDB executáveis (testadas) |
| 5 | `exemplos/r/consultas.R` | Mesmas ideias em R (revisado, **não executado** — falta instalar `DBI` e `duckdb`) |
| 6 | `exemplos/sql/bigquery.sql` | Consultas para a Base dos Dados no BigQuery, com regras de custo |
| 7 | `04_roteiro_8_dias.md` | Plano de estudo/execução em 8 dias + perguntas de arguição |
| 8 | `05_dicionario_chaves.md` | Colunas, chaves e códigos que você mais vai usar |

## Rodar os exemplos
```bash
cd ~/Desktop/datalake/guia-estudos-eng-dados
# Python (use o venv que já tem duckdb/pandas)
~/Desktop/datalake/notebooks-analise/.venv/bin/python exemplos/python/consultas.py --lista
~/Desktop/datalake/notebooks-analise/.venv/bin/python exemplos/python/consultas.py 4 6
# Troque o limiar de desmatamento sem editar o código:
LIMIAR_KM2=5 ~/Desktop/datalake/notebooks-analise/.venv/bin/python exemplos/python/consultas.py 6
# R (depois de instalar os pacotes)
Rscript -e 'install.packages(c("DBI","duckdb"))'
Rscript exemplos/r/consultas.R
```
Os scripts esperam a camada bronze em `../Coleta bronze/datalake/bronze`. Se estiver em outro lugar, defina `PS_IMPACTA_BRONZE`.

## Regras do jogo
- Tudo aqui é **descritivo**: mede onde o crédito chega, não prova que o crédito causou desmatamento.
- Os valores são **nominais** (sem inflação) e o universo é crédito do Sicor **com município** (ver `03_cuidados.md`).
- A conferência dos totais com a MDCR (matriz do crédito rural do Banco Central) **ainda está pendente** no projeto.
- Os números citados vieram de execuções reais na máquina em 03/12/2026; refaça-as antes de citar em entrevista.
