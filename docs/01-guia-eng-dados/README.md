# 01 · Guia de engenharia de dados do case Impacta

Guia para estudar engenharia de dados **usando o próprio case** (crédito rural × desmatamento, Amazônia Legal, 2013–2023). Reúne o PDF completo, os textos de estudo e os exemplos executáveis em uma só pasta.

## Ordem de leitura

| # | Arquivo | Para quê |
|---|---------|----------|
| 1 | `../../notebooks/05-guia-completo/GUIA_COMPLETO_ENG_DADOS_PS_IMPACTA.pdf` | Guia completo (22 páginas), agora junto dos notebooks que o acompanham: pesquisa, regras do crédito, Prodes, problemas do case, trilha de estudo, OLAP/esquema estrela, custos, nuvem e apêndices |
| 2 | `01_mapa_do_case.md` | A pergunta, os 6 requisitos e as fontes; desenho bronze → silver → gold |
| 3 | `02_conceitos_eng_dados.md` | Módulos de estudo (ingestão, formatos, chaves, qualidade, reprodutibilidade…) com exercícios |
| 4 | `03_cuidados.md` | Armadilhas reais do case, com números medidos nos dados |
| 5 | `04_roteiro_8_dias.md` | Plano de estudo/execução em 8 dias e perguntas de arguição |
| 6 | `05_dicionario_chaves.md` | Colunas, chaves e códigos mais usados |
| 7 | `exemplos/` | Código executável (ver abaixo) |

Os notebooks que acompanham o guia estão em [`../../notebooks/`](../../notebooks/README.md), principalmente `05-guia-completo/`, onde também está o PDF completo.

## Exemplos

| Arquivo | Conteúdo |
|---|---|
| `exemplos/python/consultas.py` | 8 consultas DuckDB executáveis (testadas); `--lista` mostra o índice |
| `exemplos/python/exemplos.py` | Exemplos do guia completo em Python (testados) |
| `exemplos/python/estrela_olap.py` | Esquema estrela e consultas OLAP da Parte V (testado) |
| `exemplos/r/consultas.R`, `exemplos/r/exemplos.R` | Mesmas ideias em R. `exemplos.R` foi executado no Fedora (R 4.6.2, duckdb, dbplyr 2.6.0) com o mesmo resultado do Python; `consultas.R` não foi reexecutado |
| `exemplos/sql/bigquery.sql` | Consultas para a Base dos Dados no BigQuery, com regras de custo |

```bash
# a partir de docs/01-guia-eng-dados, com um ambiente que tenha duckdb e pandas
python exemplos/python/consultas.py --lista
python exemplos/python/consultas.py 4 6
LIMIAR_KM2=5 python exemplos/python/consultas.py 6   # troca o limiar sem editar o código
```

Os scripts leem a camada bronze fora do Git. Em `consultas.py`, defina `PS_IMPACTA_BRONZE` com o caminho de `.../Coleta bronze/datalake/bronze`. `exemplos.R` também lê `PS_IMPACTA_BRONZE`; `exemplos.py` e `estrela_olap.py` trazem o caminho fixo (`/home/luar/Desktop/datalake/...`) e precisam de ajuste em outro computador.

## Versão anterior

`guia_eng_dados_ps_impacta.pdf` e `guia_eng_dados_ps_impacta_fontes.zip` são a versão curta (6 páginas) e as fontes LuaLaTeX, substituídas pelo PDF completo e mantidas só como histórico.

## Regras do jogo

- Tudo é **descritivo**: mede onde o crédito chega, não prova que o crédito causou desmatamento.
- Os valores são **nominais** (sem inflação) e o universo é o crédito do Sicor **com município** (ver `03_cuidados.md`).
- A conferência dos totais com a MDCR (matriz do crédito rural do Banco Central) **continua pendente**.
- Os números citados vieram de execuções em 03/12/2026; refaça-as antes de citar em entrevista.
