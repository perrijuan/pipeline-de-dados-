# aaxaxmkaxa — Base de conhecimento e planejamento

Crédito rural e desmatamento na Amazônia Legal (2013–2023). Trilha escolhida: **Engenharia** (painel público com mapa + repositório auditável).

Esta branch (`wiki-data`, antiga `planejamento`) guarda os relatórios, a base de conhecimento e a lógica da camada bronze (coleta). Os relatórios e o planejamento ficam em `docs/`; o coletor, em `coleta/`.

## Mapa de branches

Cada tipo de trabalho fica na sua branch. Não misturar.

| Branch | O que fica aqui | O que não fica |
|---|---|---|
| `wiki-data` (antiga `planejamento`) | Relatórios, calendário, base de conhecimento, decisões, plano de entregas e a lógica da camada bronze (`coleta/`: baixa da fonte original ou do GCP, à escolha) | Transformação, análise e painel |
| `data-etl-elt` | Código do fluxo Sicor → Prodes → IBGE → base município-ano (extração, transformação, carga), testes, ambiente declarado e dicionário de dados | Relatórios e prompts |
| [`IDEAS.md` na `main`](https://github.com/perrijuan/pipeline-de-dados-/blob/main/IDEAS.md) | Papéis dos agentes e propostas de automação | Código do pipeline |
| `main` | Espelho do estado estável. Recebe merge das demais quando algo está conferido | Trabalho em andamento |

Regras:
- Cada assunto novo vira uma branch própria, com nome curto e em minúsculas, com hífens.
- Uma branch recebe apenas o que o seu escopo diz. Se algo serve a duas, fica na que o usa e a outra só aponta para ela.
- O merge na `main` só acontece quando o usuário pede.

## Atualização pelo bot

Os relatórios abaixo são mantidos pelo bot (agentes do canal PS Impacta) e servem de insumo para o **brainstorm**. A cada rodada de estudo ou decisão, o bot atualiza os arquivos em `docs/` e este índice, sempre por commit nesta branch, para que o histórico mostre o que mudou e quando.

> Estado atual: as atualizações são feitas pelo bot sob demanda, por commit. Ainda **não há** automação agendada (GitHub Actions) configurada. Se for desejada, deve ser criada à parte.

## Índice

| Arquivo | Conteúdo |
|---|---|
| [docs/calendario_tarefas.md](docs/calendario_tarefas.md) | Calendário de tarefas por dia, 01/12 a 08/12 (também em [.ics](docs/calendario_tarefas.ics) para importar) |
| [docs/coleta/README.md](docs/coleta/README.md) | Lógica de coleta (web scraping + GCP/BigQuery), com o código em [`coleta/`](coleta/) |
| [docs/etl/README.md](docs/etl/README.md) | Arquivos de apoio da parte de ETL: resumo e contexto para a wiki e código que reexecuta os notebooks (vindos da branch `analise-de-dados`); documentação do pipeline da `data-etl-elt` (inserção, bronze, prata, ouro e automação) em `docs/etl/pipeline/` |
| [docs/relatorios/00_relatorio_de_atividades.md](docs/relatorios/00_relatorio_de_atividades.md) | Relatório do que foi feito até agora |
| [docs/relatorios/01_plano_trilha_engenharia.md](docs/relatorios/01_plano_trilha_engenharia.md) | Plano da trilha de Engenharia, entregas diárias de 01/12 a 08/12 |
| [docs/relatorios/02_base_conhecimento_pesquisa.md](docs/relatorios/02_base_conhecimento_pesquisa.md) | Literatura, fontes, regulatório, comparativo com a CPI (36%), glossário, perguntas da arguição, plano de estudo |
| [docs/relatorios/03_estrutura_datasets.md](docs/relatorios/03_estrutura_datasets.md) | Estrutura de Sicor, Prodes, IBGE, Estban e Base dos Dados |
| [docs/relatorios/04_guia_das_bases.md](docs/relatorios/04_guia_das_bases.md) | Guia com formato real das bases, medido em amostras; atualizado em 03/12 com o grão de cada conjunto e a camada prata, e em 04/12 com a prata de 9 tabelas e a ouro |
| [docs/relatorios/05_pesquisa_duckdb_vs_pyspark.md](docs/relatorios/05_pesquisa_duckdb_vs_pyspark.md) | Pesquisa DuckDB × PySpark para os notebooks e o pipeline (recomendação: DuckDB) |
| [docs/relatorios/06_pesquisa_ferramentas_webscraping.pdf](docs/relatorios/06_pesquisa_ferramentas_webscraping.pdf) | Pesquisa de ferramentas de web scraping em 2026 (6 páginas): recomendação por perfil, pilha típica e cuidados. Base para a camada bronze |
| [docs/relatorios/07_fontes_cobertura_decisoes.md](docs/relatorios/07_fontes_cobertura_decisoes.md) | Fontes, origem de cada variável, cobertura efetiva (Sicor 2023: 32% do valor com município) e decisões ao juntar as bases |
| [docs/relatorios/08_resultados_ouro.md](docs/relatorios/08_resultados_ouro.md) | Relatório da camada ouro: as seis respostas (exposição 76,2% pela regra principal, cobertura, recortes, comparação com a CPI) |

## Convenções

- Itens marcados como **não verificado** não foram confirmados em fonte primária: confirmar antes de citar.
- A exposição é uma medida **descritiva**, não causal.
- Prazo final: 09/12, condicionado à confirmação da data do e-mail da trilha. Meta interna: concluir em 08/12.
- Envio, publicação e a seção de limitações são decisões do candidato.

## Pendências conhecidas

- Lista oficial de municípios da Amazônia Legal (IBGE) ainda não baixada.
- Fonte para o tipo de instituição (de-para de CNPJ).
- Confirmar códigos de porte (`CD_CATEG_EMITENTE`) e de programa no dicionário do Sicor.
- Validar totais contra a MDCR do BCB.
