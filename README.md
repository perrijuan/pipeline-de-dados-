# PS Impacta · Crédito rural e desmatamento na Amazônia Legal

Análise descritiva da exposição do crédito rural (Sicor/BCB) ao desmatamento recente (Prodes/INPE) nos municípios da Amazônia Legal, de 2013 a 2023. Trilha de Engenharia de Dados.

## Resultado em uma frase

Pela regra principal, **76,2% do valor analisável** (R$ 146,8 bi de R$ 192,6 bi nominais, 773 municípios) foi contratado em municípios com pelo menos 1 km² de perda de vegetação por 1.000 km² de área no ciclo Prodes anterior. O universo cobre **43,8%** do crédito das nove UFs (62,1% em 2013, 31,1% em 2023). Na conciliação com a MDCR, aprovada pelo revisor, a exposição é de 76,19% na ouro e de 73,80% na MDCR. A medida é descritiva, não causal. Detalhes no [relatório da ouro](wiki-conhecimento/docs/relatorios/08_resultados_ouro.md).

## Em um minuto

| Quero… | Faça | Guia |
|---|---|---|
| rodar tudo, da coleta ao Power BI | `make rodada` | [rodada.md](wiki-conhecimento/docs/etl/pipeline/rodada.md) |
| rodar com um lote já baixado (sem custo no BigQuery) | `make rodada LOTE=data/insercao` | idem |
| agendar todo dia às 02h no meu computador | Airflow no Docker: `make airflow-up` | [guia visual do Airflow](wiki-conhecimento/docs/etl/pipeline/airflow-guia-visual.md) |
| rodar na nuvem, pelo navegador | job `ps impacta - etl diario`, botão Run now | [guia visual do Databricks](wiki-conhecimento/docs/etl/pipeline/databricks-guia-visual.md) |
| ver o painel | `python app/app.py` e abrir http://localhost:8050 | [app/README.md](app/README.md) |
| abrir no Power BI | `powerbi/PS Impacta.pbip` | [powerbi/README.md](powerbi/README.md) |
| consultar por SQL | `data/ouro/marts.duckdb` (DuckDB) | [marts.md](wiki-conhecimento/docs/etl/pipeline/marts.md) |

## Pipeline

```text
inserção ─► validar ─► bronze (Delta) ─► prata (Parquet, contrato, quarentena) ─► ouro (Parquet + Iceberg, 13 tabelas)
        ─► conciliar com a MDCR ─► marts (DuckDB) ─► conferir ─► Dash (app/dados) ─► Power BI (powerbi/dados)
```

O Sicor, o Prodes, o IBGE e a MDCR passam pelas mesmas camadas. A MDCR entra como base de validação: a ouro é conferida contra ela a cada execução.

| Etapa | Onde | O que faz | Comando sozinho |
|---|---|---|---|
| Inserção | `insercao/` | baixa as fontes (site do BCB e Base dos Dados no BigQuery) | `make insercao`, `make mdcr` |
| Validar | `automacao/validar_insercao.py` | recusa lote incompleto antes da bronze | `make validar-insercao` |
| Bronze | `bronze/` | copia a inserção para tabelas Delta, sem limpar nada | `make bronze` |
| Prata | `prata/` | limpa, tipa e confere o contrato; linhas rejeitadas vão para quarentena | `make prata` |
| Ouro | `ouro/` | tabelas de exposição, recortes e sensibilidade, e as seis checagens | `make ouro` |
| Conciliação | `ouro/conciliar.py` | compara cobertura e exposição da ouro com a MDCR; saída em `data/ouro/conciliacao` | `make conciliar` |
| Marts | `ouro/marts.py` → `data/ouro/marts.duckdb` | views para risco, território e políticas públicas | `make marts` |
| Conferir | `ouro/conferir.py` | confere a ouro (anos, totais, checagens) | `make conferir-ouro` |
| Painel | `automacao/painel.py` | copia da ouro as tabelas do Dash e monta o mapa; só roda se a conferência passar | (dentro da rodada) |
| Power BI | `powerbi/scripts/` | exporta os Parquet que o `.pbip` lê | (dentro da rodada) |

## O script da rodada (`automacao/rodada.py`)

Um comando roda todos os códigos acima em ordem, guarda as credenciais e para no primeiro erro.

```bash
make install                      # uma vez: cria .venv e instala requirements.txt
make rodada                       # coleta nova (consulta o BigQuery)
make rodada LOTE=data/insercao    # reaproveita um lote já baixado
```

- **Credenciais**: na primeira vez, pede o projeto do Google Cloud (`GOOGLE_CLOUD_PROJECT`) e o Python do painel (`PS_IMPACTA_PY_PAINEL`, o que tem geopandas; Enter usa o mesmo). Se faltar o login do Google, abre `gcloud auth application-default login`. As respostas ficam em `.env`, que **não vai para o Git**, e não são pedidas de novo.
- **Passos**: inserção → MDCR → validar → bronze → prata → ouro → conciliar → marts → conferir → Dash → Power BI, com barra `tqdm`.
- **Erro**: a rodada para com `Parou em: <passo>`. Corrija e rode de novo; as camadas anteriores continuam válidas.
- Se faltar geopandas, o passo do Power BI é pulado com aviso (`pip install -r app/requirements.lock`).

Diagrama e detalhes: [rodada.md](wiki-conhecimento/docs/etl/pipeline/rodada.md).

## Automação diária: Airflow ou Databricks

![Do dado bruto ao painel: fluxo da automação](wiki-conhecimento/docs/diagramas/automacao-previa.png)

| | Airflow (recomendado) | Databricks (alternativa) |
|---|---|---|
| Onde roda | Docker no computador (`make airflow-up`, painel em `127.0.0.1:8080`) | nuvem, Free Edition, Serverless |
| O que roda | DAG `impacta_etl_diario`: buscar → bronze → prata → ouro → conciliar → marts → conferir → painel | job `ps impacta - etl diario`: `0_validar > 1_bronze > 2_prata > 3_ouro > 3b_conciliar > 4_conferir` |
| Agenda | 02h, com o computador ligado | 02h, na nuvem (já rodou pela agenda) |
| Duração medida | 1 min 38 s com lote já baixado | 7 min 0 s (execução de 07/12/2026) |
| Saída | `data/ouro`, lida direto pelo Dash e pelo Power BI | Unity Catalog `workspace.ps_impacta` (50 tabelas), precisa baixar |
| Guia passo a passo | [airflow-guia-visual.md](wiki-conhecimento/docs/etl/pipeline/airflow-guia-visual.md), [airflow.md](wiki-conhecimento/docs/etl/pipeline/airflow.md) | [databricks-guia-visual.md](wiki-conhecimento/docs/etl/pipeline/databricks-guia-visual.md), [databricks/README.md](databricks/README.md) |

- Nas duas rotas, uma checagem que falha para a execução e preserva a ouro anterior.
- O Databricks bateu os mesmos números da rota local: 773 municípios, R$ 192,6 bi no universo, R$ 445,20 bi na prata e 76,19% exposto.
- Testes úteis: `make airflow-teste` roda a DAG inteira agora com `data/insercao`, sem custo no BigQuery; `make airflow-check` mostra erros de importação.
- Diagramas interativos feitos com o [Archify](https://github.com/tt-a1i/archify): [fluxo da automação](wiki-conhecimento/docs/diagramas/automacao.html) e [cronograma](wiki-conhecimento/docs/diagramas/cronograma.html) (baixe o HTML e abra no navegador).

Ainda não validado: a coleta completa pela rede dentro do Airflow (custo e duração da busca no BigQuery) e a atualização automática do painel publicado.

## Painel e Power BI

- **Dash** (`app/`): mapa por município, recortes e conciliação. Local: `python app/app.py` e http://localhost:8050. Publicação: `render.yaml` (serviço `ps-impacta-dashboard`, `gunicorn`). Os dados vêm de `app/dados`, atualizados pelo passo Painel.
- **Power BI** (`powerbi/`): abra `PS Impacta.pbip`, aponte o parâmetro `PastaDados` para `powerbi/dados` e atualize ([passo a passo](powerbi/README.md)).

## Base de conhecimento (`wiki-conhecimento/`)

A pasta [`wiki-conhecimento/`](wiki-conhecimento/README.md) é a memória do projeto: tudo que os agentes e as pessoas leem antes de trabalhar e atualizam depois. Só há texto, imagens e PDFs; o código fica na raiz.

| Camada da base | Arquivos | Para que serve |
|---|---|---|
| Resumo para consulta rápida | [resumo-wiki.md](wiki-conhecimento/docs/etl/resumo-wiki.md), [contexto-wiki.md](wiki-conhecimento/docs/etl/contexto-wiki.md) | números de cobertura, perfil do crédito e regras de interpretação, gerados pelo pipeline |
| Pesquisa e literatura | [02_base_conhecimento_pesquisa.md](wiki-conhecimento/docs/relatorios/02_base_conhecimento_pesquisa.md), [referências de pipeline automatizado](wiki-conhecimento/docs/referencias/pipeline-automatizado.md) | literatura, regulatório, comparação com a CPI (36%), glossário e perguntas da arguição |
| Fontes e dados | [03](wiki-conhecimento/docs/relatorios/03_estrutura_datasets.md), [04](wiki-conhecimento/docs/relatorios/04_guia_das_bases.md), [07](wiki-conhecimento/docs/relatorios/07_fontes_cobertura_decisoes.md) | estrutura, grão e cobertura de Sicor, Prodes, IBGE e Estban, e as decisões ao juntar as bases |
| Resultados | [08_resultados_ouro.md](wiki-conhecimento/docs/relatorios/08_resultados_ouro.md) | as seis respostas do case, com denominadores |
| Como o pipeline funciona | [docs/etl/pipeline/](wiki-conhecimento/docs/etl/pipeline/README.md) | inserção, camadas, marts, testes, Docker, rodada, Airflow e Databricks, com os dois guias visuais |
| Planejamento | [calendário](wiki-conhecimento/docs/calendario_tarefas.md), [relatório de atividades](wiki-conhecimento/docs/relatorios/00_relatorio_de_atividades.md) | o que foi feito e o que falta |

Como a wiki vira contexto para os agentes, o loop de julgamento e o que cada agente entregou estão na [wiki dos agentes](wiki-conhecimento/docs/agentes/README.md).

Fora do GitHub, o Notion organiza leitura e calendário, o Slack (canal ps impacta) registra pedidos e decisões, e o NotebookLM é o espaço de estudo das fontes. A regra é a mesma em todos: cada afirmação aponta para a fonte, e o que não foi confirmado em fonte primária fica marcado como **não verificado**.

## Agentes

Os agentes do OpenBot trabalham sob demanda no canal ps impacta, cada um com um papel. Todos leem a base antes de agir e registram o que mudou por commit. O registro completo está em [USO_DE_IA.md](USO_DE_IA.md) e [IDEAS.md](wiki-conhecimento/IDEAS.md).

| Agente | Papel |
|---|---|
| Data Analyst | lidera o canal; define universo, denominador e regras de exposição; gera a ouro e o relatório de resultados |
| dataagro analista | revisa a `main`, coordena os outros agentes e acompanha o cronograma |
| dataagro ps impacta / ml engineer | executam engenharia: inserção, camadas, testes, rodada, Airflow e Databricks |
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

1. **Coleta automática**: a rodada, o Airflow e o job do Databricks baixam e processam as fontes.
2. **Filtro de dados (determinístico)**: a validação da inserção, o contrato da prata (linhas fora do contrato vão para quarentena), as seis checagens da ouro, a conciliação com a MDCR e os testes em `pytest`. Uma falha para a execução e mantém a ouro anterior.
3. **Filtro de fontes (pesquisa)**: os agentes de pesquisa só citam documento primário com link; o que não foi conferido entra marcado como **não verificado** e não é usado como fato.
4. **Filtro de interpretação**: textos e respostas são gerados a partir da ouro aprovada e da base de conhecimento, sempre com o trecho de apoio e o denominador. Afirmação sem apoio sai; a leitura é descritiva, nunca causal.
5. **Filtro humano**: o revisor aprova conciliações e resultados antes do push, e o candidato aprova o que é publicado.

Ainda não automatizado: a atualização agendada da documentação e o RAG sobre a ouro. As referências desse desenho estão em [pipeline-automatizado.md](wiki-conhecimento/docs/referencias/pipeline-automatizado.md).

## Como rodar do zero

Fedora ou Linux, Python 3.12 a 3.15, Git e GNU Make:

```bash
git clone https://github.com/perrijuan/pipeline-de-dados-.git
cd pipeline-de-dados-
make install     # cria .venv e instala requirements.txt
make rodada      # tudo, da coleta ao Power BI (ou: make run, só até a conferência)
make test        # pytest em testes/
```

A inserção precisa de rede e, para o BigQuery, de login no Google Cloud (nunca versione credenciais; elas ficam em `.env`). Os dados ficam em `data/` e **não vão para o Git**. Os caminhos podem ser trocados por `PS_IMPACTA_INSERCAO`, `PS_IMPACTA_DELTA`, `PS_IMPACTA_PRATA` e `PS_IMPACTA_OURO`.

## Pastas

| Pasta | Conteúdo |
|---|---|
| `insercao/ bronze/ prata/ ouro/` | uma pasta por etapa do pipeline |
| `automacao/` | validação da inserção, `rodada.py` (tudo em ordem) e `painel.py` (dados do Dash) |
| `dags/` | DAG diária do Airflow (`etl_diario.py`); `Dockerfile` e `compose.yaml` na raiz |
| `databricks/` | rota alternativa em PySpark no Databricks, com notebook do Colab para enviar os dados |
| `app/`, `assets/` | painel Dash com mapa |
| `powerbi/` | projeto `.pbip` e scripts de exportação |
| `notebooks/` | 14 notebooks, um por conjunto de dados, para estudar o grão e as chaves |
| `testes/` | pytest sobre os dados reais ([como rodar](testes/README.md)) |
| `data/` | dados locais, fora do Git |
| `wiki-conhecimento/` | **documentação e base de conhecimento** dos agentes |

## Regras do repositório

- Código fora de `wiki-conhecimento/`, documentação dentro.
- Nenhum dado, credencial ou arquivo sintético de teste sobe ao Git (veja `.gitignore`); credenciais só em `.env`.
- DuckDB e Polars no pipeline, sem pandas.
- Todo script do pipeline tem barra de progresso `tqdm`, com mensagens por `tqdm.write`.
- Mudança por branch e `merge --no-ff`; nunca `push --force` na `main`.
