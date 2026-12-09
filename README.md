# PS Impacta · Trilha Engenharia: crédito rural e desmatamento na Amazônia Legal

Análise descritiva da exposição do crédito rural (Sicor/BCB) ao desmatamento recente (Prodes/INPE) nos municípios da Amazônia Legal, de 2013 a 2023. Trilha de Engenharia de Dados.

## Resultado em uma frase

Pela regra principal, **76,2% do valor analisável** (R$ 146,8 bi de R$ 192,6 bi nominais, 773 municípios) foi contratado em municípios com pelo menos 1 km² de perda de vegetação por 1.000 km² de área no ciclo Prodes anterior. O universo cobre **43,8%** do crédito das nove UFs (62,1% em 2013, 31,1% em 2023). Na conciliação com a MDCR, aprovada pelo revisor, a exposição é de 76,19% na ouro e de 73,80% na MDCR. A medida é descritiva, não causal. Detalhes no [relatório da ouro](wiki-conhecimento/docs/relatorios/08_resultados_ouro.md).

## Painéis publicados

Os dois são públicos, mostram os mesmos números e leem a mesma estrela de dados; só a rota que os alimenta muda.

| Painel | Link | Alimentado por |
|---|---|---|
| **Principal** | [https://1e749734-f8cf-49fe-bdbc-ad0adf9467a8.plotly.app](https://1e749734-f8cf-49fe-bdbc-ad0adf9467a8.plotly.app) | GitHub Actions (`dados.yml` → `painel.yml`), branch `data-view` |
| **Rota Databricks** | [https://55a02199-1295-4b54-8dd8-14b48331e5f2.plotly.app](https://55a02199-1295-4b54-8dd8-14b48331e5f2.plotly.app) | job do Databricks + `dados-databricks.yml`, branch `dataview-databricks` |

## Em um minuto

| Quero… | Faça | Guia |
|---|---|---|
| rodar tudo, da coleta ao Power BI | `make rodada` | [rodada.md](wiki-conhecimento/docs/etl/pipeline/rodada.md) |
| publicar o painel (dados na `data-view`, GitHub Actions) | `make rodada PUBLICAR=1` | [publicacao-painel.md](wiki-conhecimento/docs/etl/pipeline/publicacao-painel.md) |
| rodar com um lote já baixado (sem custo no BigQuery) | `make rodada LOTE=data/insercao` | idem |
| rodar **sem Google Cloud** (só sites oficiais) | `make rodada OFICIAL=1` | [fallback.md](wiki-conhecimento/docs/etl/pipeline/fallback.md) |
| entender **cada etapa** (entrada, saída, checagens) | (só leitura) | [ETAPAS.md](ETAPAS.md) |
| ver a **modelagem do banco** (conceitual ER, relacional, lógico, físico), igual à do ETL | `python -m modelagem.validar_modelo --dados data` | [modelagem do banco](#modelagem-do-banco-a-mesma-do-etl) |
| rodar **uma etapa só** | `make bronze`, `make prata`… | [tabela abaixo](#pipeline) |
| escolher **onde executar** (contêiner local, GitHub Actions ou Databricks) | ver a seção | [três formas de executar](#três-formas-de-executar-contêiner-github-actions-e-databricks) |
| ver os diagramas do projeto | (só leitura) | [diagramas/projeto.md](wiki-conhecimento/docs/diagramas/projeto.md) |
| agendar todo dia às 02h no meu computador | Airflow no Docker: `make airflow-up` | [guia visual do Airflow](wiki-conhecimento/docs/etl/pipeline/airflow-guia-visual.md) |
| rodar na nuvem, pelo navegador | job `ps impacta - etl diario`, botão Run now | [guia visual do Databricks](wiki-conhecimento/docs/etl/pipeline/databricks-guia-visual.md) |
| ver o painel | `python app/app.py` e abrir http://localhost:8050 | [app/README.md](app/README.md) |
| ver o painel publicado | [principal](https://1e749734-f8cf-49fe-bdbc-ad0adf9467a8.plotly.app) e [rota Databricks](https://55a02199-1295-4b54-8dd8-14b48331e5f2.plotly.app) | [painéis publicados](#painéis-publicados) |
| abrir no Power BI | `powerbi/PS Impacta.pbip` | [powerbi/README.md](powerbi/README.md) |
| consultar por SQL | `data/ouro/marts.duckdb` (DuckDB) | [marts.md](wiki-conhecimento/docs/etl/pipeline/marts.md) |

## Pipeline

```mermaid
flowchart LR
  subgraph Fontes
    BQ[(Base dos Dados<br/>BigQuery / GCP)]
    SITES[Sites oficiais<br/>BCB, INPE, IBGE]
  end
  BQ --> I[Inserção]
  SITES -- reserva --> I
  I --> OF[oficial<br/>converte os sites] --> V{validar} --> B[Bronze<br/>Delta] --> P[Prata<br/>contrato e quarentena] --> O[Ouro<br/>13 tabelas]
  O --> K[Conciliar<br/>MDCR] --> M[Marts<br/>DuckDB] --> C{conferir} --> D[Dash] --> PB[Power BI]
```

O Sicor, o Prodes, o IBGE e a MDCR passam pelas mesmas camadas. A MDCR entra como base de validação: a ouro é conferida contra ela a cada execução. Os seis diagramas do projeto (visão geral, pastas, três formas automáticas, etapas separadas, reserva sem GCP e filtros) estão em [diagramas/projeto.md](wiki-conhecimento/docs/diagramas/projeto.md).

| Etapa | Onde | O que faz | Comando sozinho |
|---|---|---|---|
| Inserção | `insercao/` | baixa as fontes: Base dos Dados no BigQuery primeiro, site oficial de reserva | `make insercao` (sem GCP: `make insercao OFICIAL=1`), `make mdcr` |
| Oficial (reserva) | `insercao/oficial.py` | converte o que veio dos sites para o formato do GCP; nada a fazer se veio tudo do GCP | `make oficial` |
| Validar | `automacao/validar_insercao.py` | recusa lote incompleto antes da bronze | `make validar-insercao` |
| Bronze | `etl/bronze/` | copia a inserção para tabelas Delta, sem limpar nada | `make bronze` |
| Prata | `etl/prata/` | limpa, tipa e confere o contrato; linhas rejeitadas vão para quarentena | `make prata` |
| Ouro | `etl/ouro/` | tabelas de exposição, recortes e sensibilidade, e as seis checagens | `make ouro` |
| Conciliação | `etl/ouro/conciliar.py` | compara cobertura e exposição da ouro com a MDCR; saída em `data/ouro/conciliacao` | `make conciliar` |
| Marts | `etl/ouro/marts.py` → `data/ouro/marts.duckdb` | views para risco, território e políticas públicas | `make marts` |
| Conferir | `etl/ouro/conferir.py` | confere a ouro (anos, totais, checagens) | `make conferir-ouro` |
| Painel | `automacao/painel.py` + `automacao/estrela.py` | monta a ouro do painel em **esquema estrela** (4 dimensões, 5 fatos) e confere chaves e somas; só roda se a conferência passar | (dentro da rodada) |
| Power BI | `powerbi/scripts/` | exporta os Parquet que o `.pbip` lê | (dentro da rodada) |

## Modelagem do banco: a mesma do ETL

Os modelos conceitual (ER), relacional, lógico e físico **não são um desenho à parte**: eles descrevem as tabelas que o ETL grava. Cada tabela do modelo é um Parquet da prata ou da ouro, com as mesmas colunas, na mesma ordem, com os mesmos tipos e a mesma chave que a etapa confere antes de gravar. Explicação completa em [modelagem/README.md](modelagem/README.md).

| Nível | O que mostra | De onde vem no ETL |
|---|---|---|
| Conceitual (ER) | as entidades (município, operação de crédito, banco, desmatamento, regra de exposição) e como se ligam | as fontes Sicor, Prodes, IBGE, MDCR e IPCA |
| Relacional | as tabelas, chaves (PK), ligações (FK) e por que a prata está na 3ª forma normal | as tabelas da prata e da ouro |
| Lógico | as colunas e o grão de cada tabela (o que uma linha representa), por camada | `etl/prata/prata.py`, `etl/ouro/ouro.sql`, `etl/ouro/marts.sql` |
| Físico | tipos, arquivos, partições e o DDL em [`modelagem/fisico.sql`](modelagem/fisico.sql) | os Parquet em `data/prata` e `data/ouro` |

**Onde o ETL define cada chave, e onde o modelo a repete**

| Camada | O ETL declara a chave em | Tabelas | Exemplo |
|---|---|---|---|
| Prata | `TABELAS` em `etl/prata/prata.py` | 10 | `credito`: `id_referencia_bacen, numero_ordem, ano_emissao` |
| Ouro | `CONTRATO` em `etl/ouro/ouro.py` | 11 | `exposicao`: município, ano, ciclo Prodes, finalidade, porte, tipo de instituição e definição |
| Marts | views de `etl/ouro/marts.sql` sobre a ouro | 4 schemas | `exposicao.fato_municipio_ano` |

**Como saber que continua igual.** `python -m modelagem.validar_modelo --dados data` faz quatro conferências e para com erro em qualquer diferença:

1. **Mesmas tabelas:** todo Parquet que o ETL grava existe no modelo, e vice-versa.
2. **Mesmas colunas:** nomes, ordem e tipos iguais aos dos Parquet.
3. **Mesma chave:** lê as chaves direto do `prata.py` e do `ouro.py`, sem rodar o ETL, e compara com o DDL.
4. **Dados reais:** carrega os Parquet no DDL; chave repetida, FK sem par ou valor fora da regra são recusados.

Na última conferência, com a rodada completa de 07/12: 21 tabelas e 3,6 milhões de linhas, sem nenhuma diferença. Se o ETL mudar uma coluna ou uma chave, essa verificação falha até o modelo ser atualizado.

## Delta Lake, time travel e Iceberg

A bronze guarda as cargas em **Delta Lake** e a ouro publica as tabelas finais em **Apache Iceberg**. Os dois formatos fazem o mesmo trabalho: cada gravação vira uma versão, gravada inteira ou não gravada, e as versões antigas continuam legíveis (**time travel**). A prata e as contas da ouro usam DuckDB e Parquet.

```mermaid
flowchart LR
  L[lote da inserção] --> H{impressão mudou?}
  H -- não --> S[sem mudança<br/>nenhuma versão nova]
  H -- sim --> B[(Bronze Delta<br/>versão N, lote no commit)]
  B --> P[Prata<br/>_arquivo e _lote em cada linha]
  P --> O[Ouro Parquet] --> C{seis checagens}
  C -- falha --> X[para, Iceberg intocado]
  C -- ok --> I[(Ouro Iceberg<br/>snapshot com commit git)]
```

| | Bronze: Delta Lake | Ouro: Iceberg |
|---|---|---|
| Biblioteca | `deltalake` (sem Spark) | `pyiceberg` com catálogo SQLite local |
| Onde | `data/bronze/<tabela>/` (`_delta_log/` guarda as versões) | `data/ouro/iceberg/catalogo.db` + `warehouse/`, namespace `ouro` |
| Quando grava | a cada carga com arquivos diferentes | só depois que a ouro passa nas seis checagens |
| Quando não grava | lote igual ao último (nome, tamanho e data dos arquivos) | tabela com as mesmas linhas e valores (`count(*)` + `sum(hash)`) |
| O que fica no commit | `lote` (impressão dos arquivos) | `ps_impacta.commit` (versão do código no git), `ps_impacta.impressao`, `ps_impacta.executado_em`, `ps_impacta.ipca_base` = 2024-07 |
| Esquema | `schema_mode="overwrite"`: a bronze aceita o que vier | `union_by_name`: coluna nova entra sem recriar a tabela; cada coluna leva a descrição do `dicionario.json` |

**Por que Delta na bronze.** A bronze é a cópia fiel da inserção. Com Delta, uma carga interrompida não deixa tabela pela metade (ACID: tudo ou nada), e cada carga fica numa versão marcada com o `lote`. Rodar de novo com os mesmos arquivos não cria versão (o log diz "sem mudança"). A prata lê com `delta_scan` do DuckDB e copia o `_lote` e o `_arquivo` para cada linha, inclusive na quarentena: qualquer número da ouro volta até o arquivo e a carga de onde veio.

**Por que Iceberg na ouro.** A ouro é o que o Dash, o Power BI e o relatório leem. O Iceberg recebe só a ouro aprovada nas checagens, e cada snapshot (versão) diz qual código a gerou e quando. Assim dá para responder "qual era a exposição antes desta mudança?" sem guardar cópias à mão. São 11 tabelas: `definicao`, `dim_municipio`, `desmatamento_mun_ano`, `credito_mun_ano`, `credito_ref`, `exposicao`, `cobertura`, `recortes`, `sensibilidade`, `comparacao_cpi` e `ipca`. A pasta muda com `PS_IMPACTA_ICEBERG`. No Databricks a ouro vira tabelas Delta `ouro_<nome>`.

### Time travel na prática

Rode da raiz do repositório, com o `.venv` ativo. Testado no lote sem GCP de 07/12/2026.

```python
# Bronze (Delta): histórico de cargas e leitura de uma versão antiga
from deltalake import DeltaTable
import duckdb

d = "data/bronze/sicor_operacao"
for h in DeltaTable(d).history():
    print(h["version"], h["timestamp"], h.get("lote"))      # versão, quando, lote

duckdb.sql(f"SELECT count(*) FROM delta_scan('{d}')")             # versão atual
duckdb.sql(f"SELECT count(*) FROM delta_scan('{d}', version=0)")  # primeira carga
```

```python
# Ouro (Iceberg): snapshots e leitura de um snapshot antigo
from pyiceberg.catalog.sql import SqlCatalog

p = "data/ouro/iceberg"  # caminho absoluto também serve
cat = SqlCatalog("ps_impacta", uri=f"sqlite:///{p}/catalogo.db", warehouse=f"file://{p}/warehouse")
t = cat.load_table("ouro.exposicao")
for s in t.snapshots():
    print(s.snapshot_id, s.timestamp_ms, s.summary.get("ps_impacta.commit"))

antiga = t.scan(snapshot_id=t.snapshots()[0].snapshot_id).to_arrow()  # a primeira publicação
print(t.properties["comment"], t.properties["ps_impacta.chave"])     # descrição e grão da tabela
```

Para comparar duas publicações, leia os dois snapshots e junte pela chave (`ps_impacta.chave`) no DuckDB. Mais detalhes: [bronze](wiki-conhecimento/docs/etl/pipeline/bronze.md) e [ouro](wiki-conhecimento/docs/etl/pipeline/ouro.md).

## O script da rodada (`automacao/rodada.py`)

Um comando roda todos os códigos acima em ordem, guarda as credenciais e para no primeiro erro.

```bash
make install                      # uma vez: cria .venv e instala requirements.txt
make rodada                       # coleta nova (consulta o BigQuery)
make rodada LOTE=data/insercao    # reaproveita um lote já baixado
make rodada OFICIAL=1             # sem Google Cloud: baixa dos sites do BCB, INPE e IBGE
```

- **Credenciais**: na primeira vez, pede o projeto do Google Cloud (`GOOGLE_CLOUD_PROJECT`) e o Python do painel (`PS_IMPACTA_PY_PAINEL`, o que tem geopandas; Enter usa o mesmo). Se faltar o login do Google, abre `gcloud auth application-default login`. As respostas ficam em `.env`, que **não vai para o Git**, e não são pedidas de novo.
- **Sem GCP**: com `OFICIAL=1` a rodada não pede projeto nem login do Google. Sem a opção, se o BigQuery falhar em algum item, a inserção baixa aquele item do site e o passo `oficial` o converte (ver [reserva sem GCP](#reserva-sem-google-cloud)).
- **Passos**: inserção → MDCR → oficial → validar → bronze → prata → ouro → conciliar → marts → conferir → Dash → Power BI, com barra `tqdm`.
- **Erro**: a rodada para com `Parou em: <passo>`. Corrija e rode de novo; as camadas anteriores continuam válidas.
- Se faltar geopandas, o passo do Power BI é pulado com aviso (`pip install -r app/requirements.lock`).

Diagrama e detalhes: [rodada.md](wiki-conhecimento/docs/etl/pipeline/rodada.md).

## Reserva sem Google Cloud

Se não houver login, projeto ou cota no Google Cloud, o pipeline roda com os arquivos dos sites oficiais.

```mermaid
flowchart LR
  G{BigQuery<br/>funciona?} -- sim --> BQ[(bigquery/)]
  G -- não --> S[site oficial<br/>httpx, depois urllib] --> OR[(original/)] --> C[oficial.py<br/>converte] --> OF[(oficial/)]
  BQ --> V{validar} 
  OF --> V
  V --> B[bronze lê as duas pastas]
```

| Fonte | Site oficial | Conversão para o formato do GCP |
|---|---|---|
| Sicor operação | BCB, um `.gz` por ano, Brasil todo | filtra as 9 UFs, renomeia colunas, converte datas e números |
| Sicor complemento | BCB, um `.gz` com todos os anos | filtra municípios das 9 UFs e pega o ano na operação |
| Prodes | INPE, tabela por município e bioma | acumulado de cada ano = desmatamento até 2000 + incrementos até o ano |
| IBGE | API de municípios + planilha da Amazônia Legal 2024 | marca os municípios da Amazônia Legal pela lista oficial |

**Testado em 07/12/2026, sem GCP, numa pasta separada:** conversão em 1min28s, bronze até a conferência em cerca de 2 min, seis checagens sem falha. Universo de R$ 192,76 bi (GCP: R$ 192,60 bi, +0,08%), 773 municípios e exposição pela regra A de 92,18% (GCP: 92,18%).

Detalhes, diferenças e o teste completo: [fallback.md](wiki-conhecimento/docs/etl/pipeline/fallback.md).

## Automação no GitHub Actions

Três workflows ligam o pipeline ao painel publicado, sem servidor próprio. Cada um só avança se a conferência anterior passar, e nenhum faz force-push.

```mermaid
flowchart LR
  subgraph R1[Rota principal: data lake em arquivos]
    D1[Dados<br/>dados.yml] -->|Parquet aprovados| DV[(branch data-view)] --> P1[Painel<br/>painel.yml] --> L1[Plotly Cloud<br/>ps-impacta-dashboard]
  end
  subgraph R2[Rota alternativa: 100% nuvem]
    J[Job Databricks<br/>02h] --> VOL[(volume painel)] --> D2[Dados Databricks<br/>dados-databricks.yml] -->|contrato aprovado| DD[(branch dataview-databricks)] --> L2[Plotly Cloud<br/>ps-impacta-databricks-extra]
  end
```

| Workflow | Quando roda | O que faz | Grava em |
|---|---|---|---|
| `Dados` ([dados.yml](.github/workflows/dados.yml)) | todo dia 03h, push na `main` em coleta/ETL, botão | `make rodada OFICIAL=1` na máquina do GitHub (sem conta no GCP), confere a ouro e chama o Painel | branch `data-view` (Parquet) |
| `Painel` ([painel.yml](.github/workflows/painel.yml)) | push em `app/`, botão, ou chamado pelo Dados | junta código (`main`) e dados (`data-view`), roda o contrato de dados (`automacao/validar_painel.py`), monta o pacote e publica | Plotly Cloud, artefato `painel` |
| `Dados (Databricks)` ([dados-databricks.yml](.github/workflows/dados-databricks.yml)) | todo dia 03h30 (depois do job das 02h), botão | dispara ou lê o job do Databricks, baixa o volume `painel`, roda o mesmo contrato de dados, faz commit e monta o painel | branch `dataview-databricks`, artefato `dados-databricks` |

- **Segredos** (Settings → Secrets → Actions): `DATABRICKS_HOST` e `DATABRICKS_TOKEN` para a rota Databricks; `PLOTLY_API_KEY` para publicar sozinho (exige plano Pro do Plotly). Sem ele, o pacote pronto fica no artefato e a publicação é feita na máquina com `make painel-nuvem`.
- **Mesmo contrato nas duas rotas**: arquivos, colunas, anos 2013–2023 e totais. Na rota Databricks o contrato passou com 0 erros: 773 municípios, R$ 192,6 bi e 76,19% exposto, iguais à rota principal, e os 4 CSV da conciliação idênticos.
- **Links públicos**: [painel principal](https://1e749734-f8cf-49fe-bdbc-ad0adf9467a8.plotly.app) e [painel da rota Databricks](https://55a02199-1295-4b54-8dd8-14b48331e5f2.plotly.app) (app separado, para não misturar as rotas).

## Rota alternativa 100% em nuvem: Databricks e Power BI

A rota principal usa o **data lake em arquivos** (Delta na bronze, Iceberg na ouro, DuckDB nas marts), que roda igual no computador e no GitHub Actions. A alternativa faz o mesmo caminho **inteiro em serviços gerenciados**: processamento no Databricks e consumo pelo Power BI.

```mermaid
flowchart LR
  COL[Colab<br/>envia o lote] --> VI[(volume insercao)] --> JOB[Job Databricks Serverless<br/>validar → bronze → prata → ouro → conciliar → conferir → exportar]
  JOB --> UC[(Unity Catalog<br/>workspace.ps_impacta)]
  UC --> VP[(volume painel)] --> GH[GitHub Actions<br/>contrato de dados] --> PL[Plotly Cloud<br/>link público]
  UC -. conector Databricks .-> PBI[Power BI Service<br/>proposta, não testada]
```

| | Rota principal (data lake em arquivos) | Alternativa (100% nuvem) |
|---|---|---|
| Processamento | Python + DuckDB/Polars, um processo | Spark Serverless no Databricks |
| Armazenamento | Delta (bronze), Iceberg (ouro), Parquet | tabelas Delta no Unity Catalog e volumes |
| Orquestração | `make rodada`, Airflow no Docker ou GitHub Actions | job agendado do Databricks (02h) + GitHub Actions |
| Consumo | Dash e `.pbip` lendo Parquet locais | Plotly Cloud (via GitHub) e Power BI ligado ao catálogo |
| Custo e conta | zero; sem login (com `OFICIAL=1`) | Free Edition, com cotas; precisa de token |
| Reprodução pelo avaliador | `git clone` + `make rodada` | precisa de workspace próprio |

**Por que a principal é a de arquivos (motivos técnicos)**
- **Volume pequeno**: a ouro cabe em memória (cerca de 510 KB de Parquet no Power BI; 14 MiB no pacote do painel). Spark distribuído não traz ganho nesse tamanho, e o job leva 7 min contra menos de 2 min na rota local.
- **Reprodutibilidade**: tudo roda com `requirements.txt` e arquivos versionados, sem conta, token ou cota. Formatos abertos (Delta, Iceberg, Parquet) são lidos por DuckDB, Spark e Power BI sem conversão.
- **Auditoria**: cada snapshot do Iceberg registra versão e código, e os Parquet publicados ficam no histórico do Git (`data-view`).
- **Sem dependência de fornecedor**: o mesmo código roda no notebook, no Docker e no Actions.

**Por que manter a alternativa em nuvem (motivos técnicos)**
- **Escala**: o Sicor tem granularidade diária. Se o recorte crescer (Brasil inteiro, mais anos, nível de operação), o Spark escala sem trocar de máquina.
- **Agenda sem computador ligado**: o job roda às 02h em Serverless; o Airflow local depende da máquina.
- **Governança**: o Unity Catalog guarda permissões, linhagem e histórico das tabelas em um lugar só.
- **Consumo corporativo**: o Power BI tem conector nativo para o Databricks (SQL Warehouse), o que dispensa exportar Parquet e permite atualização agendada no Power BI Service.
- **Prova de consistência**: duas implementações independentes chegaram aos mesmos números, o que valida as regras de negócio, não só o código.

**Limites da alternativa**
- O Databricks Apps exige login no workspace, então não serve de link público. Por isso o painel da rota sai pelo GitHub para o Plotly Cloud.
- Power BI em nuvem: compartilhar no Service exige licença; "Publicar na web" depende de o administrador do tenant liberar. A ligação Power BI ↔ Databricks é proposta e **não foi testada** aqui; hoje o `.pbip` lê os Parquet locais.
- Free Edition tem cotas de computação, e o token precisa ser renovado.

## Três formas de executar: contêiner, GitHub Actions e Databricks

O código roda **num contêiner** (Docker + Airflow, `Dockerfile` e `compose.yaml`). O mesmo código foi **adaptado** para rodar no **GitHub Actions** e no **Databricks**, sem reescrever as regras. A execução pode ser **local** (no seu computador) ou **remota** (numa máquina do GitHub ou na nuvem do Databricks).

![Um código, três formas de executar: contêiner local, GitHub Actions e Databricks](wiki-conhecimento/docs/diagramas/execucao-3-formas.svg)

**Cada forma, passo a passo (animação):**

1. **Local (contêiner)**

   ![Execução local: Docker e Airflow, coleta, bronze, prata, ouro em estrela e painel em localhost:8050](wiki-conhecimento/docs/diagramas/execucao-local.gif)

2. **GitHub Actions**

   ![GitHub Actions: gatilho às 03h, make rodada no runner, estrela, contrato de dados, commit na data-view e painel no Plotly](wiki-conhecimento/docs/diagramas/execucao-github-actions.gif)

3. **Databricks**

   ![Databricks: job às 02h, notebooks em Delta, ouro exportada, workflow às 03h30, contrato e painel extra no Plotly](wiki-conhecimento/docs/diagramas/execucao-databricks.gif)

Os GIFs são gerados por `automacao/gerar_gifs_execucao.py` (Pillow + tqdm).

| | 1. Contêiner (local) | 2. GitHub Actions (remoto) | 3. Databricks (remoto) |
|---|---|---|---|
| Onde roda | Docker no seu computador | máquina `ubuntu-latest` do GitHub | Databricks Free Edition, Serverless |
| Como dispara | `make airflow-up` (Airflow em `127.0.0.1:8080`); sem contêiner: `make rodada` | todo dia às 03h, push na `main` ou botão "Run workflow" | job `ps impacta - etl diario` às 02h ou "Run now"; o `dados-databricks.yml` busca o resultado às 03h30 |
| O que roda | DAG `impacta_etl_diario`: buscar → bronze → prata → ouro → conciliar → marts → conferir → painel | `make rodada OFICIAL=1` (sem conta no Google Cloud), depois o contrato de dados | `0_validar > 1_bronze > 2_prata > 3_ouro > 3b_conciliar > 4_conferir > 5_exportar`, em PySpark |
| O que precisa | Docker e a credencial do Google em `.env` | nada (o `PLOTLY_API_KEY` só para publicar sozinho) | workspace e `DATABRICKS_HOST`/`DATABRICKS_TOKEN` nos segredos |
| Duração medida | 1 min 38 s com lote já baixado | 35 min com a coleta dos sites oficiais (08/12/2026) | 7 min 0 s (07/12/2026) |
| Saída | `data/ouro` e a estrela em `app/dados`, lidas pelo Dash local e pelo Power BI | estrela na branch `data-view` → [painel principal](https://1e749734-f8cf-49fe-bdbc-ad0adf9467a8.plotly.app) | estrela na branch `dataview-databricks` → [painel Databricks](https://55a02199-1295-4b54-8dd8-14b48331e5f2.plotly.app) |
| Guia | [airflow-guia-visual.md](wiki-conhecimento/docs/etl/pipeline/airflow-guia-visual.md), [airflow.md](wiki-conhecimento/docs/etl/pipeline/airflow.md) | [publicacao-painel.md](wiki-conhecimento/docs/etl/pipeline/publicacao-painel.md) | [databricks-guia-visual.md](wiki-conhecimento/docs/etl/pipeline/databricks-guia-visual.md), [databricks/README.md](databricks/README.md) |

**Por que o mesmo código serve nas três**
- **Contêiner**: o `Dockerfile` só instala o `requirements.txt`; o código vem do clone montado pelo `compose.yaml`. Nada é copiado ou reescrito para o Docker.
- **GitHub Actions**: o workflow instala o mesmo `requirements.txt` e chama os mesmos comandos (`python -m automacao.rodada`, `automacao.validar_painel`, `automacao.montar_painel`). Trocar o contêiner pelo Actions é trocar quem aperta o botão.
- **Databricks**: as camadas foram portadas para PySpark com as mesmas regras e checagens. A saída volta para o GitHub e passa pelo mesmo `automacao/estrela.py` e pelo mesmo contrato de dados.

**Igual nas três:** uma checagem que falha para a execução e mantém a ouro anterior. As três chegaram aos mesmos números: 773 municípios, R$ 192,6 bi no universo e 76,19% exposto. Testes úteis: `make airflow-teste` roda a DAG inteira agora com `data/insercao`, sem custo no BigQuery; `make airflow-check` mostra erros de importação.

Ainda não validado: a coleta completa pela rede dentro do Airflow (custo e duração da busca no BigQuery) e a publicação automática no Plotly Cloud pelo Actions (precisa do segredo `PLOTLY_API_KEY`, plano Pro; a montagem do pacote já roda no Actions). O diagrama antigo continua em [automacao-previa.png](wiki-conhecimento/docs/diagramas/automacao-previa.png).

## Painel e Power BI

- **Dash** (`app/`): mapa por município, recortes e conciliação. Local: `python app/app.py` e http://localhost:8050. Publicado: [principal](https://1e749734-f8cf-49fe-bdbc-ad0adf9467a8.plotly.app) e [rota Databricks](https://55a02199-1295-4b54-8dd8-14b48331e5f2.plotly.app). Os dados vêm de `app/dados`, atualizados pelo passo Painel.

### Ouro do painel em esquema estrela

O painel lê uma **estrela**: fatos no centro, dimensões em volta, nenhuma dimensão ligada a outra (não é floco de neve). O `automacao/estrela.py` monta a estrela nas duas rotas, então o painel principal e o da rota Databricks recebem os mesmos arquivos.

```mermaid
erDiagram
    dim_municipio ||--o{ fato_municipio_ano : id_municipio
    dim_ano ||--o{ fato_municipio_ano : ano
    dim_definicao ||--o{ fato_municipio_ano : definicao
    dim_ano ||--o{ fato_recortes : ano
    dim_definicao ||--o{ fato_recortes : definicao
    dim_categoria ||--o{ fato_recortes : id_categoria
    dim_ano ||--o{ fato_cobertura : ano
    dim_categoria ||--o{ fato_cobertura : id_categoria
    dim_definicao ||--o{ fato_sensibilidade : definicao
    dim_definicao ||--o{ fato_comparacao_cpi : definicao
```

| Tabela | Grão (uma linha é…) | Chave |
|---|---|---|
| `fato_municipio_ano` | município × ano × regra | `id_municipio, ano, definicao` |
| `fato_recortes` | regra × ano × categoria (finalidade, porte, instituição…) | `definicao, ano, id_categoria` |
| `fato_cobertura` | ano × categoria (UF ou total) | `ano, id_categoria` |
| `fato_sensibilidade` | regra × unidade × limiar | `definicao, unidade, limiar` |
| `fato_comparacao_cpi` | regra | `definicao` |
| `dim_municipio`, `dim_ano`, `dim_definicao`, `dim_categoria` | um município, ano, regra ou categoria | `id_municipio`, `ano`, `definicao`, `id_categoria` |

- Os fatos guardam só chaves e medidas; nome, UF e rótulos ficam nas dimensões.
- As linhas de total saíram: o total é a soma dos anos. Antes de gravar, o script confere chave única, chave estrangeira sem órfão e que nenhuma soma mudou; o `automacao/validar_painel.py` repete a conferência no GitHub.
- A malha H3 do Prodes e o GeoJSON dos municípios ficam fora da estrela: são camadas do mapa.
- **Power BI** (`powerbi/`): abra `PS Impacta.pbip`, aponte o parâmetro `PastaDados` para `powerbi/dados` e atualize ([passo a passo](powerbi/README.md)). Versão em nuvem (Power BI Service ligado ao Databricks): ver a [rota alternativa](#rota-alternativa-100-em-nuvem-databricks-e-power-bi).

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

### Wiki do GitHub

Além da pasta `wiki-conhecimento/`, o repositório tem uma [wiki do GitHub](https://github.com/perrijuan/ps-impacta-trilha-engenharia/wiki), pensada como porta de entrada para quem avalia o projeto e prefere ler no navegador, sem percorrer as pastas.

- **Página inicial (Home):** resume o projeto, traz o resultado principal (R$ 192,6 bi analisáveis, 76,2% expostos pela regra A-área), os links dos dois painéis publicados, as três formas de executar e o índice das demais páginas.
- **Demais páginas:** são cópias dos arquivos de `wiki-conhecimento/` e da raiz do repositório (uso de IA, agentes, relatórios de 00 a 08, coleta, ETL, painel e pipeline automatizado), organizadas por tema.
- **Fonte de verdade:** a wiki não é editada à mão. A versão de referência é sempre a da branch `main`; quando um arquivo muda lá, a página correspondente deve ser regenerada.
- **Como foi criada:** o GitHub só gera o repositório da wiki (`ps-impacta-trilha-engenharia.wiki.git`) depois da primeira página, criada pela tela. As páginas seguintes são enviadas por esse repositório, em commits novos, sem force.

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
git clone https://github.com/perrijuan/ps-impacta-trilha-engenharia.git
cd ps-impacta-trilha-engenharia
make install     # cria .venv e instala requirements.txt
make rodada      # tudo, da coleta ao Power BI (ou: make run, só até a conferência)
make test        # pytest em testes/
```

A inserção precisa de rede e, para o BigQuery, de login no Google Cloud (nunca versione credenciais; elas ficam em `.env`). Sem conta no Google Cloud, use `make rodada OFICIAL=1`. Os dados ficam em `data/` e **não vão para o Git**. Os caminhos podem ser trocados por `PS_IMPACTA_INSERCAO`, `PS_IMPACTA_DELTA`, `PS_IMPACTA_PRATA` e `PS_IMPACTA_OURO`.

## Pastas

| Pasta | Conteúdo |
|---|---|
| `insercao/` | coleta (GCP ou sites oficiais) e MDCR; `insercao/oficial.py` é a reserva sem GCP |
| `etl/` | as três camadas: `etl/bronze/`, `etl/prata/` e `etl/ouro/` (com conciliação, marts e conferência) |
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
