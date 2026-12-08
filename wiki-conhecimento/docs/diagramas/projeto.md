# Diagramas do projeto

Seis desenhos explicam o PS Impacta inteiro: o que entra, por onde passa, como roda sozinho, como roda passo a passo e o que acontece quando o Google Cloud não está disponível. O GitHub desenha os blocos `mermaid` direto na página.

| # | Diagrama | Responde |
|---|---|---|
| 1 | [Visão geral](#1-visão-geral) | de onde vêm os dados e onde terminam |
| 2 | [Camadas e pastas](#2-camadas-e-pastas) | o que cada código lê e grava |
| 3 | [Três formas automáticas](#3-três-formas-automáticas-de-rodar) | rodada, Airflow e Databricks |
| 4 | [Cada etapa separada](#4-cada-etapa-separada) | qual `make` roda só um passo |
| 5 | [Reserva sem Google Cloud](#5-reserva-sem-google-cloud) | GCP → site oficial → conversão → bronze |
| 6 | [Filtros que param a execução](#6-filtros-que-param-a-execução) | onde um erro barra o dado |

## 1. Visão geral

```mermaid
flowchart LR
  subgraph Fontes
    BQ[(Base dos Dados<br/>BigQuery / GCP)]
    BCB[Site do BCB<br/>Sicor + códigos]
    INPE[Site do INPE<br/>Prodes]
    IBGE[API e planilha do IBGE<br/>municípios + Amazônia Legal]
    MDCR[API Olinda do BCB<br/>MDCR]
  end
  subgraph Pipeline["Pipeline (DuckDB, Polars, Delta, Iceberg)"]
    I[Inserção] --> B[Bronze] --> P[Prata] --> O[Ouro] --> K[Conciliação] --> MT[Marts]
  end
  BQ --> I
  BCB --> I
  INPE --> I
  IBGE --> I
  MDCR --> I
  MT --> D[Dash<br/>app/]
  MT --> PB[Power BI<br/>powerbi/]
  O --> R[Relatórios<br/>wiki-conhecimento/]
```

O GCP é a primeira opção para Sicor, Prodes e IBGE. Os sites oficiais são a reserva, e as tabelas de códigos do BCB e a MDCR só existem nos sites.

## 2. Camadas e pastas

```mermaid
flowchart TB
  subgraph insercao["data/insercao (arquivos como chegaram)"]
    BQ1[bigquery/<br/>Parquet do GCP]
    OR[original/<br/>arquivos dos sites]
    OF[oficial/<br/>sites convertidos ao formato do GCP]
  end
  OR -- "insercao/oficial.py<br/>(só o que faltou no GCP)" --> OF
  BQ1 --> BR
  OF --> BR
  OR -- "códigos do BCB e MDCR" --> BR
  BR["data/bronze<br/>10 tabelas Delta, versão por lote"] --> PR["data/prata<br/>tabelas tipadas + _quarentena/"]
  PR --> OU["data/ouro<br/>13 tabelas Parquet + Iceberg"]
  OU --> CO["data/ouro/conciliacao<br/>7 comparações com a MDCR"]
  OU --> MA["data/ouro/marts.duckdb<br/>views em estrela"]
  OU --> AD["app/dados (Dash)"]
  AD --> PD["powerbi/dados (Power BI)"]
```

| Pasta de código | Lê | Grava |
|---|---|---|
| `insercao/insercao.py` | GCP ou sites | `data/insercao/bigquery/` ou `original/` |
| `insercao/baixar_mdcr.py` | API Olinda | `data/insercao/original/mdcr/` |
| `insercao/oficial.py` | `original/` | `data/insercao/oficial/` |
| `etl/bronze/bronze.py` | `bigquery/` + `oficial/` + `original/` | `data/bronze/` |
| `etl/prata/prata.py` | `data/bronze/` | `data/prata/` |
| `etl/ouro/ouro.py`, `conciliar.py`, `marts.py` | `data/prata/` | `data/ouro/` |
| `automacao/painel.py`, `powerbi/scripts/` | `data/ouro/` | `app/dados/`, `powerbi/dados/` |

## 3. Três formas automáticas de rodar

O mesmo código, chamado por três orquestradores. Todos param no primeiro erro.

```mermaid
flowchart TB
  subgraph R["make rodada (automacao/rodada.py), um comando"]
    direction LR
    r0[credenciais<br/>.env] --> r1[inserção] --> r2[MDCR] --> r3[oficial] --> r4[validar] --> r5[bronze] --> r6[prata] --> r7[ouro] --> r8[conciliar] --> r9[marts] --> r10[conferir] --> r11[Dash] --> r12[Power BI]
  end
  subgraph A["Airflow no Docker, todo dia às 02h"]
    direction LR
    a1["buscar<br/>(inserção, MDCR, oficial, validar)"] --> a2[bronze] --> a3[prata] --> a4[ouro] --> a5[conciliar] --> a6[marts] --> a7[conferir] --> a8[painel]
  end
  subgraph DB["Databricks na nuvem, todo dia às 02h"]
    direction LR
    c0[Colab: baixa e envia ao Volume] --> d0[0_validar] --> d1[1_bronze] --> d2[2_prata] --> d3[3_ouro] --> d4[3b_conciliar] --> d5[4_conferir]
  end
```

| | `make rodada` | Airflow | Databricks |
|---|---|---|---|
| Quando usar | rodar agora, do zero ao Power BI | rotina diária local | rotina na nuvem, escala |
| Sem GCP | `make rodada OFICIAL=1` | o passo `oficial` converte o que veio dos sites | rode `make oficial` e envie o lote com a pasta `oficial/`; `1_bronze` lê as duas pastas |
| Lote já baixado | `make rodada LOTE=data/insercao` | parâmetro `{"lote": ...}` | o que estiver no Volume |
| Guia | [rodada.md](../etl/pipeline/rodada.md) | [guia visual](../etl/pipeline/airflow-guia-visual.md) | [guia visual](../etl/pipeline/databricks-guia-visual.md) |

## 4. Cada etapa separada

Cada passo também roda sozinho, na raiz do repositório. Cada um lê a saída do anterior, então dá para repetir só a etapa que mudou.

```mermaid
flowchart LR
  i["make insercao<br/>(OFICIAL=1 = sem GCP)"] --> m[make mdcr] --> o[make oficial] --> v[make validar-insercao] --> b[make bronze] --> p[make prata] --> u[make ouro] --> c[make conciliar] --> mt[make marts] --> cf[make conferir-ouro]
  cf -.-> t[make test]
  cf -.-> g[make grafico]
```

| Comando | Faz | Saída |
|---|---|---|
| `make insercao` | baixa Sicor, Prodes, IBGE e códigos (GCP, senão site) | `data/insercao/` |
| `make insercao OFICIAL=1` | o mesmo, direto dos sites, sem GCP | `data/insercao/original/` |
| `make mdcr` | baixa a MDCR | `data/insercao/original/mdcr/` |
| `make oficial` | converte os arquivos dos sites ao formato do GCP (nada a fazer se veio do GCP) | `data/insercao/oficial/` |
| `make validar-insercao` | recusa lote incompleto | (só confere) |
| `make bronze` | valida e copia para Delta | `data/bronze/` |
| `make prata` | contrato, tipos, quarentena | `data/prata/` |
| `make ouro` | exposição, recortes, checagens | `data/ouro/` |
| `make conciliar` | compara com a MDCR | `data/ouro/conciliacao/` |
| `make marts` | views para consulta | `data/ouro/marts.duckdb` |
| `make conferir-ouro` | as seis checagens, para rodar à mão | (só confere) |
| `make run` | inserção até a conferência, sem Dash e Power BI | tudo acima |

Os caminhos mudam com `PS_IMPACTA_INSERCAO`, `PS_IMPACTA_DELTA`, `PS_IMPACTA_PRATA` e `PS_IMPACTA_OURO`.

## 5. Reserva sem Google Cloud

```mermaid
flowchart TB
  S([cada item da inserção]) --> E{arquivo já<br/>existe no lote?}
  E -- sim --> J[pula: já existia]
  E -- não --> G{modo OFICIAL=1<br/>ou item só existe no site?}
  G -- não --> Q[consulta o BigQuery<br/>teto de 50 GB]
  Q -- deu certo --> BQ[(bigquery/*.parquet)]
  Q -- falhou: sem login,<br/>sem projeto, sem cota --> W
  G -- sim --> W[baixa do site oficial<br/>httpx]
  W -- falhou --> U[tenta de novo<br/>urllib]
  W -- deu certo --> OR[(original/)]
  U -- deu certo --> OR
  U -- falhou --> X[FALHOU<br/>a inserção sai com erro]
  OR --> C["insercao/oficial.py<br/>converte só o que falta em bigquery/"]
  C --> OF[(oficial/*.parquet<br/>mesmas colunas do GCP)]
  BQ --> V{validar:<br/>cada item em bigquery/<br/>ou oficial/?}
  OF --> V
  V -- não --> PARA[para antes da bronze<br/>e diz o que falta]
  V -- sim --> B[bronze lê as duas pastas<br/>e segue igual até o Power BI]
```

Detalhes da conversão, diferenças em relação ao GCP e o teste completo sem GCP: [fallback.md](../etl/pipeline/fallback.md).

## 6. Filtros que param a execução

```mermaid
flowchart LR
  I[inserção] --> V{validar<br/>lote completo?}
  V -- não --> X1[para]
  V -- sim --> B[bronze] --> P{prata<br/>contrato e grão}
  P -- linha fora do contrato --> Q[(quarentena<br/>com o motivo)]
  P -- grão quebrado --> X2[para]
  P --> O{ouro<br/>seis checagens}
  O -- falha --> X3[para; ouro anterior fica]
  O --> K[conciliar com a MDCR] --> C{conferir<br/>anos e total}
  C -- falha --> X4[para; painel não atualiza]
  C -- ok --> D[Dash e Power BI]
```

Outros desenhos: [fluxo da automação](automacao.html) e [cronograma](cronograma.html), feitos com o Archify (baixe o HTML e abra no navegador).
