# 01 · Guia de engenharia de dados do case Impacta

Guia para estudar engenharia de dados **usando o próprio case** (crédito rural × desmatamento, Amazônia Legal, 2013–2023). Esta pasta tem os textos curtos de estudo; o PDF completo, com todo o código nos apêndices A–H, fica em `notebooks/05-guia-completo/`.

## Ordem de leitura

| # | Arquivo | Para quê |
|---|---------|----------|
| 1 | `../../notebooks/05-guia-completo/GUIA_COMPLETO_ENG_DADOS_PS_IMPACTA.pdf` | Guia completo (34 páginas), agora junto dos notebooks que o acompanham: pesquisa, regras do crédito, Prodes, problemas do case, trilha de estudo, OLAP/esquema estrela, custos, nuvem e apêndices |
| 2 | `01_mapa_do_case.md` | A pergunta, os 6 requisitos e as fontes; desenho bronze → silver → gold |
| 3 | `02_conceitos_eng_dados.md` | Módulos de estudo (ingestão, formatos, chaves, qualidade, reprodutibilidade…) com exercícios |
| 4 | `03_cuidados.md` | Armadilhas reais do case, com números medidos nos dados |
| 5 | `04_roteiro_8_dias.md` | Plano de estudo/execução em 8 dias e perguntas de arguição |
| 6 | `05_dicionario_chaves.md` | Colunas, chaves e códigos mais usados |

Os notebooks que acompanham o guia estão em [`../../notebooks/`](../../notebooks/README.md), principalmente `05-guia-completo/`, onde também está o PDF completo.

## Código dos exemplos

A antiga pasta `exemplos/` foi removida: todo o código está nos apêndices do PDF completo, prontos para copiar.

| Apêndice | Script | Situação |
|---|---|---|
| A | `exemplos.py` | testado |
| B | `exemplos.R` | testado (R 4.6.2, duckdb, dbplyr 2.6.0) |
| C | `estrela_olap.py` (esquema estrela e OLAP) | testado |
| D | `laboratorio_duckdb.py` (Parte VI) | testado |
| E | `spark_exposicao.py` (PySpark) | testado |
| F | `consultas.py` (8 consultas comentadas) | testado |
| G | `consultas.R` | testado |
| H | `bigquery.sql` (Base dos Dados, regras de custo) | não executado |

Os scripts leem a camada bronze fora do Git, pela variável `PS_IMPACTA_BRONZE` (`.../Coleta bronze/datalake/bronze`). A seção IV.6 do PDF mostra os comandos.

## Versão anterior

`guia_eng_dados_ps_impacta.pdf` e `guia_eng_dados_ps_impacta_fontes.zip` são a versão curta (6 páginas) e as fontes LuaLaTeX, substituídas pelo PDF completo e mantidas só como histórico.

## Regras do jogo

- Tudo é **descritivo**: mede onde o crédito chega, não prova que o crédito causou desmatamento.
- Os valores são **nominais** (sem inflação) e o universo é o crédito do Sicor **com município** (ver `03_cuidados.md`).
- A conferência dos totais com a MDCR (matriz do crédito rural do Banco Central) **continua pendente**.
- Os números citados vieram de execuções em 03/12/2026; refaça-as antes de citar em entrevista.
