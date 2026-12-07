# PS Impacta · Crédito rural e desmatamento na Amazônia Legal

Análise descritiva da exposição do crédito rural (Sicor/BCB) ao desmatamento recente (Prodes/INPE) nos municípios da Amazônia Legal, de 2013 a 2023. Trilha de Engenharia de Dados.

## Resultado em uma frase

Pela regra principal, **76,2% do valor analisável** (R$ 146,8 bi de R$ 192,6 bi nominais, 773 municípios) foi contratado em municípios com pelo menos 1 km² de perda de vegetação por 1.000 km² de área no ciclo Prodes anterior. O universo cobre **43,8%** do crédito das nove UFs (62,1% em 2013, 31,1% em 2023). Na conciliação com a MDCR, aprovada pelo revisor, a exposição é de 76,19% na ouro e de 73,80% na MDCR. A medida é descritiva, não causal. Detalhes no [relatório da ouro](wiki-conhecimento/docs/relatorios/08_resultados_ouro.md).

## Pipeline

```text
insercao ──► bronze (Delta) ──► prata (Parquet, contrato, quarentena) ──► ouro (Parquet + Iceberg, 13 tabelas) ──► conciliar com a MDCR ──► conferir ──► painel
```

O Sicor, o Prodes, o IBGE e a MDCR passam pelas mesmas quatro camadas. A MDCR entra como base de validação: a ouro é conferida contra ela a cada execução.

| Etapa | Pasta | O que faz |
|---|---|---|
| Inserção | `insercao/` | baixa as fontes (site do BCB e Base dos Dados no BigQuery) |
| Bronze | `bronze/` | copia a inserção para tabelas Delta, sem limpar nada |
| Prata | `prata/` | limpa, tipa e confere o contrato; linhas rejeitadas vão para quarentena |
| Ouro | `ouro/` | gera as tabelas de exposição, recortes e sensibilidade, e roda as seis checagens |
| Conciliação | `ouro/conciliar.py` | compara cobertura e exposição da ouro com a MDCR do BCB; saída em `data/ouro/conciliacao` |
| Automação | `automacao/` | valida a inserção antes da bronze |
| Databricks | `databricks/` | a mesma rota em PySpark, com job diário às 02h ([guia](databricks/README.md)) |

## Automação

![Do dado bruto ao painel: fluxo da automação](wiki-conhecimento/docs/diagramas/automacao-previa.png)

- **Airflow local** (Docker): DAG diária às 02h que busca, valida, roda bronze, prata e ouro e confere. Uma checagem que falha para a execução e preserva a ouro anterior ([airflow.md](wiki-conhecimento/docs/etl/pipeline/airflow.md), [guia visual](wiki-conhecimento/docs/etl/pipeline/airflow-guia-visual.md)).
- **Databricks**: job `ps impacta - etl diario`, tarefas `0_validar > 1_bronze > 2_prata > 3_ouro > 4_conferir`; a execução de referência bateu com a ouro local.
- A conciliação com a MDCR roda nas duas rotas, na DAG do Airflow e no job do Databricks.
- Diagramas interativos feitos com o [Archify](https://github.com/tt-a1i/archify): [fluxo da automação](wiki-conhecimento/docs/diagramas/automacao.html) e [cronograma](wiki-conhecimento/docs/diagramas/cronograma.html) (baixe o HTML e abra no navegador).

O Airflow foi testado com dados já baixados. A coleta completa pela rede e a atualização do painel público ainda não foram validadas.

## Base de conhecimento (`wiki-conhecimento/`)

A pasta [`wiki-conhecimento/`](wiki-conhecimento/README.md) é a memória do projeto: tudo que os agentes e as pessoas leem antes de trabalhar e atualizam depois. Só há texto, imagens e PDFs; o código fica na raiz.

| Camada da base | Arquivos | Para que serve |
|---|---|---|
| Resumo para consulta rápida | [resumo-wiki.md](wiki-conhecimento/docs/etl/resumo-wiki.md), [contexto-wiki.md](wiki-conhecimento/docs/etl/contexto-wiki.md) | números de cobertura, perfil do crédito e regras de interpretação, gerados pelo pipeline |
| Pesquisa e literatura | [02_base_conhecimento_pesquisa.md](wiki-conhecimento/docs/relatorios/02_base_conhecimento_pesquisa.md), [referências de pipeline automatizado](wiki-conhecimento/docs/referencias/pipeline-automatizado.md) | literatura, regulatório, comparação com a CPI (36%), glossário e perguntas da arguição |
| Fontes e dados | [03](wiki-conhecimento/docs/relatorios/03_estrutura_datasets.md), [04](wiki-conhecimento/docs/relatorios/04_guia_das_bases.md), [07](wiki-conhecimento/docs/relatorios/07_fontes_cobertura_decisoes.md) | estrutura, grão e cobertura de Sicor, Prodes, IBGE e Estban, e as decisões ao juntar as bases |
| Resultados | [08_resultados_ouro.md](wiki-conhecimento/docs/relatorios/08_resultados_ouro.md) | as seis respostas do case, com denominadores |
| Como o pipeline funciona | [docs/etl/pipeline/](wiki-conhecimento/docs/etl/pipeline/README.md) | inserção, bronze, prata, ouro, testes, Docker e Airflow |
| Planejamento | [calendário](wiki-conhecimento/docs/calendario_tarefas.md), [relatório de atividades](wiki-conhecimento/docs/relatorios/00_relatorio_de_atividades.md) | o que foi feito e o que falta |

Como a wiki vira contexto para os agentes, o loop de julgamento e o que cada agente entregou estão na [wiki dos agentes](wiki-conhecimento/docs/agentes/README.md).

Fora do GitHub, o Notion organiza leitura e calendário, o Slack (canal ps impacta) registra pedidos e decisões, e o NotebookLM é o espaço de estudo das fontes. A regra é a mesma em todos: cada afirmação aponta para a fonte, e o que não foi confirmado em fonte primária fica marcado como **não verificado**.

## Agentes

Os agentes do OpenBot trabalham sob demanda no canal ps impacta, cada um com um papel. Todos leem a base antes de agir e registram o que mudou por commit. O registro completo está em [USO_DE_IA.md](USO_DE_IA.md) e [IDEAS.md](wiki-conhecimento/IDEAS.md).

| Agente | Papel |
|---|---|
| Data Analyst | lidera o canal; define universo, denominador e regras de exposição; gera a ouro e o relatório de resultados |
| dataagro analista | revisa a `main`, coordena os outros agentes e acompanha o cronograma |
| dataagro ps impacta / ml engineer | executam engenharia: inserção, camadas, testes e integração de Sicor, Prodes e IBGE |
| internet - search | busca literatura e fontes primárias e confere a referência da CPI |
| Research Desk | sintetiza literatura e fontes primárias, escreve o policy paper e a apresentação e prepara a arguição |
| dashboard ps impacta | constrói o painel com mapa em `app/` |
| revisor microcrédito e desmatamento | revisa conciliações e resultados; aprova antes de qualquer push |
| wsl linux / jupyter lab wsl | ambiente Fedora no WSL, Airflow local e execução de notebooks |
| github e gitlab / Slack Orchestrator | versionam o que foi revisado e publicam no canal depois de aprovado |
| hermes agent | supervisão geral, recebe progresso e bloqueios |

O candidato decide trilha, envio, publicação e escreve as limitações.

## Pesquisa e interpretação automatizadas, com filtragem

A automação vai do download à interpretação, mas cada passo passa por um filtro antes de seguir. Nada chega ao painel ou ao texto final sem atravessar todos.

1. **Coleta automática**: o Airflow e o job do Databricks baixam e processam as fontes todo dia.
2. **Filtro de dados (determinístico)**: a validação da inserção, o contrato da prata (linhas fora do contrato vão para quarentena), as seis checagens da ouro, a conciliação com a MDCR e os testes em `pytest`. Uma falha para a execução e mantém a ouro anterior.
3. **Filtro de fontes (pesquisa)**: os agentes de pesquisa só citam documento primário com link; o que não foi conferido entra marcado como **não verificado** e não é usado como fato.
4. **Filtro de interpretação**: textos e respostas são gerados a partir da ouro aprovada e da base de conhecimento, sempre com o trecho de apoio e o denominador (recuperação antes da geração, o RAG previsto). Afirmação sem apoio sai; a leitura é descritiva, nunca causal.
5. **Filtro humano**: o revisor aprova conciliações e resultados antes do push, e o candidato aprova o que é publicado.

Ainda não automatizado: a atualização agendada da documentação e o RAG sobre a ouro. Hoje os relatórios são atualizados pelos agentes sob demanda. As referências que fundamentam esse desenho estão em [pipeline-automatizado.md](wiki-conhecimento/docs/referencias/pipeline-automatizado.md).

## Como rodar

Fedora ou Linux, Python 3.12 a 3.15, Git e GNU Make:

```bash
git clone https://github.com/perrijuan/pipeline-de-dados-.git
cd pipeline-de-dados-
make install     # cria .venv e instala requirements.txt
make run         # insercao → bronze → prata → ouro → conferência
make test        # pytest em testes/
```

A inserção precisa de rede e, para o BigQuery, de login no Google Cloud (nunca versione credenciais). Os dados ficam em `data/` e **não vão para o Git**. Os caminhos podem ser trocados por `PS_IMPACTA_INSERCAO`, `PS_IMPACTA_DELTA`, `PS_IMPACTA_PRATA` e `PS_IMPACTA_OURO`. Cada etapa também roda sozinha: `make insercao`, `make bronze`, `make prata`, `make ouro`.

## Pastas

| Pasta | Conteúdo |
|---|---|
| `insercao/ bronze/ prata/ ouro/` | uma pasta por etapa do pipeline |
| `automacao/` | validação da inserção |
| `databricks/` | rota alternativa em PySpark no Databricks |
| `notebooks/` | 14 notebooks, um por conjunto de dados, para estudar o grão e as chaves |
| `testes/` | pytest sobre os dados reais ([como rodar](testes/README.md)) |
| `app/`, `assets/` | painel com mapa (em construção) |
| `data/` | dados locais, fora do Git |
| `wiki-conhecimento/` | **documentação e base de conhecimento** dos agentes |

## Regras do repositório

- Código fora de `wiki-conhecimento/`, documentação dentro.
- Nenhum dado, credencial ou arquivo sintético de teste sobe ao Git (veja `.gitignore`).
- Todo script do pipeline tem barra de progresso `tqdm`, com mensagens por `tqdm.write`.
- Mudança por branch e `merge --no-ff`; nunca `push --force` na `main`.
