# wiki-conhecimento: documentação e base de conhecimento

Crédito rural e desmatamento na Amazônia Legal (2013–2023). Trilha escolhida: **Engenharia** (painel público com mapa + repositório auditável).

Esta pasta guarda **toda a documentação** do projeto: relatórios, calendário, base de conhecimento, documentação de cada camada do pipeline, testes, Docker e Airflow. O código fica nas pastas da raiz do repositório; aqui só há texto, imagens e PDFs. Ela veio da antiga branch `wiki-data` (antes, `planejamento`) na centralização de 04/12/2026 e se chamava `wiki-data/` até 07/12/2026, quando passou a se chamar `wiki-conhecimento/`.

## Onde fica cada coisa

| Pasta | O que tem |
|---|---|
| `insercao/`, `etl/bronze/`, `etl/prata/`, `etl/ouro/` | código das quatro camadas do pipeline (na raiz do repositório) |
| `automacao/`, `testes/`, `Makefile`, `requirements.txt` | validações, testes (pytest) e comandos |
| `notebooks/` | estudos exploratórios por conjunto de dados (não fazem parte do `make run`) |
| `app/`, `assets/` | painel com mapa (em construção) |
| `data/` | dados gerados, **fora do Git** |
| **`wiki-conhecimento/docs/`** | **esta documentação** (índice abaixo) |
| `wiki-conhecimento/coleta/` | coletor antigo, documentado (a referência atual é `insercao/insercao.py`) |
| `wiki-conhecimento/docs/legado/` | desenho e decisão da demonstração inicial (pandas), mantidos como histórico |

Como organizar o repositório e por quê: [docs/boas-praticas-estrutura-pipeline.md](docs/boas-praticas-estrutura-pipeline.md).

## Como trabalhar

- A `main` é a versão única e estável do repositório. Mudanças entram por branch curta e merge.
- Nome de branch: curto, minúsculo, com hífens. Um assunto por branch.
- Antes de qualquer merge grande, uma tag de segurança (a de 04/12 é `antes-da-centralizacao`).
- As branches antigas (`data-etl-elt`, `analise-de-dados`, `data-view`, `wiki-data`) continuam existindo com o histórico delas; novas mudanças vão para a `main`.
- Os relatórios são atualizados pelos agentes do canal PS Impacta, por commit, sob demanda. Ainda **não há** automação agendada de documentação.

## Índice

| Arquivo | Conteúdo |
|---|---|
| [docs/agentes/README.md](docs/agentes/README.md) | Wiki dos agentes: como a wiki dá contexto, o loop de julgamento e o que cada agente entregou em planilhas e texto |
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
