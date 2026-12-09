# Modelagem do data lake e do banco de dados

Este documento mostra como os dados estão organizados: as camadas do data lake, as tabelas de cada camada e as chaves que ligam umas às outras. As definições de cada coluna estão no [DICIONARIO.md](DICIONARIO.md). Tudo aqui foi tirado do código: `etl/bronze/bronze.py` (`FONTES`), `etl/prata/prata.py` (`TABELAS`), `etl/ouro/ouro.py` (`SAIDAS` e `CONTRATO`) e `etl/ouro/marts.sql`.

Este arquivo é a visão geral, em uma página. A modelagem detalhada do banco, nos quatro níveis (conceitual, relacional, lógico e físico), com o DDL em [`modelagem/fisico.sql`](modelagem/fisico.sql) e a conferência automática contra o ETL (`python -m modelagem.validar_modelo --dados data`), está em [modelagem/README.md](modelagem/README.md).

## 1. Data lake: camadas e formatos

```mermaid
flowchart LR
    subgraph F["Fontes oficiais"]
        F1["Sicor (BCB)"]
        F2["Prodes (INPE)"]
        F3["IBGE"]
        F4["MDCR (BCB, API Olinda)"]
        F5["IPCA (BCB, SGS 433)"]
    end
    subgraph I["Inserção · data/insercao"]
        I1["Parquet do BigQuery<br/>ou dos sites oficiais"]
        I2["CSV e JSON originais<br/>(códigos do Sicor, MDCR)"]
    end
    subgraph B["Bronze · Delta Lake · data/bronze"]
        B1["10 tabelas Delta<br/>sem limpeza<br/>versão por carga"]
    end
    subgraph P["Prata · Parquet · data/prata"]
        P1["10 tabelas tipadas<br/>1 linha por chave"]
        P2["_quarentena/<br/>linhas recusadas + motivo"]
    end
    subgraph O["Ouro · Parquet + Apache Iceberg · data/ouro"]
        O1["11 tabelas<br/>esquema estrela"]
        O2["conciliacao/*.csv<br/>(MDCR)"]
    end
    subgraph M["Consumo"]
        M1["marts.duckdb<br/>views por assunto"]
        M2["Painel Dash/Plotly<br/>e Power BI"]
    end
    F1 & F2 & F3 --> I1
    F1 & F4 --> I2
    I1 & I2 --> B1
    B1 -->|"contrato de dados"| P1
    B1 -.->|"fora do contrato"| P2
    P1 -->|"seis checagens"| O1
    F5 --> O1
    P1 --> O2
    O1 --> O2
    O1 --> M1 --> M2
```

| Camada | Formato | Pasta | O que garante |
|---|---|---|---|
| Inserção | Parquet, CSV e JSON | `data/insercao` | arquivo como veio da fonte |
| Bronze | Delta Lake | `data/bronze/<tabela>` | carga atômica, versão por carga (time travel), sem versão nova se o lote não mudou; Sicor particionado por `ano_emissao` |
| Prata | Parquet | `data/prata` | tipos, nomes padronizados, chave única, `_arquivo` e `_lote` em toda linha; o que falha vai para `_quarentena` |
| Ouro | Parquet publicado em Apache Iceberg | `data/ouro`, `data/ouro/iceberg` | contrato por tabela (chave e nulos), seis checagens; snapshot só depois de passar |
| Consumo | DuckDB (views) e Parquet | `data/ouro/marts.duckdb`, `data/ouro/marts/` | leitura pronta para o painel e o Power BI |

Nenhuma camada vai para o Git; só o código que a gera.

## 2. Bronze: tabelas Delta

| Tabela Delta | Origem na inserção | Partição |
|---|---|---|
| `sicor_operacao` | `sicor/operacao/*.parquet` | `ano_emissao` |
| `sicor_complemento` | `sicor/recurso_publico_complemento_operacao/*.parquet` | `ano_emissao` |
| `prodes_municipio_bioma` | `prodes/municipio_bioma.parquet` | nenhuma |
| `ibge_municipio` | `ibge/municipio.parquet` | nenhuma |
| `bcb_empreendimento` | `Empreendimento.csv` | nenhuma |
| `bcb_categoria_emitente` | `CategoriaEmitente.csv` | nenhuma |
| `bcb_instituicao` | `SICOR_LISTA_IFS.csv` | nenhuma |
| `bcb_fonte_recurso` | `FonteRecursos.csv` | nenhuma |
| `bcb_programa` | `Programa.csv` | nenhuma |
| `bcb_mdcr` | `mdcr/*.json` | nenhuma |

## 3. Prata: modelo relacional

O crédito fica no grão da parcela do Sicor e aponta para as tabelas de códigos. O complemento do Sicor entra antes, reduzido a um município por parcela.

```mermaid
erDiagram
    municipio ||--o{ credito : "id_municipio"
    municipio ||--o{ desmatamento_bioma : "id_municipio"
    municipio ||--o{ desmatamento : "id_municipio"
    municipio ||--o{ mdcr : "id_municipio"
    empreendimento ||--o{ credito : "id_empreendimento"
    categoria_emitente ||--o{ credito : "id_categoria_emitente"
    instituicao ||--o{ credito : "cnpj_basico_if"
    fonte_recurso ||--o{ credito : "id_fonte_recurso"
    programa ||--o{ credito : "id_programa"
    fonte_recurso ||--o{ mdcr : "id_fonte_recurso"
    desmatamento_bioma }o--|| desmatamento : "soma dos biomas"

    credito {
        varchar id_referencia_bacen PK
        varchar numero_ordem PK
        smallint ano_emissao PK
        tinyint mes_emissao
        date data_emissao
        integer ano_prodes_emissao
        varchar sigla_uf
        varchar id_municipio FK
        varchar situacao_municipio
        varchar id_empreendimento FK
        varchar id_categoria_emitente FK
        varchar id_programa FK
        varchar id_fonte_recurso FK
        varchar cnpj_basico_if FK
        varchar id_instrumento_credito
        boolean eh_termo_adesao_proagro
        decimal valor_parcela_brl
    }
    municipio {
        varchar id_municipio PK
        varchar nome_municipio
        varchar sigla_uf
        varchar id_municipio_bcb
        boolean eh_amazonia_legal
    }
    desmatamento_bioma {
        varchar id_municipio PK
        varchar bioma PK
        smallint ano_prodes PK
        decimal area_total_km2
        decimal desmatado_acumulado_km2
        decimal incremento_km2
    }
    desmatamento {
        varchar id_municipio PK
        smallint ano_prodes PK
        decimal area_total_km2
        decimal incremento_km2
        integer biomas_sem_incremento
    }
    empreendimento {
        varchar id_empreendimento PK
        varchar finalidade
        varchar atividade
        varchar produto
    }
    categoria_emitente {
        varchar id_categoria_emitente PK
        varchar descricao
        varchar porte
    }
    instituicao {
        varchar cnpj_basico_if PK
        varchar nome_if
        varchar segmento_if
        varchar tipo_instituicao
    }
    fonte_recurso {
        varchar id_fonte_recurso PK
        varchar descricao
    }
    programa {
        varchar id_programa PK
        varchar descricao
        varchar financiamento
    }
    mdcr {
        varchar id_municipio PK
        smallint ano PK
        smallint mes PK
        varchar id_programa PK
        varchar id_subprograma PK
        varchar id_fonte_recurso PK
        varchar atividade PK
        decimal valor
    }
```

Toda tabela da prata também tem `_arquivo` e `_lote` (omitidos no diagrama). A chave composta de cada tabela é conferida como única antes de gravar.

## 4. Ouro: esquema estrela

A ouro junta crédito e desmatamento no grão município × ano. As dimensões são o município, a definição de exposição e o tempo (IPCA mensal). A ligação entre crédito e desmatamento usa `ano_prodes_ref`, o ciclo Prodes encerrado antes da emissão.

```mermaid
erDiagram
    dim_municipio ||--o{ desmatamento_mun_ano : "id_municipio"
    dim_municipio ||--o{ credito_mun_ano : "id_municipio"
    dim_municipio ||--o{ credito_ref : "id_municipio"
    desmatamento_mun_ano ||--o{ credito_ref : "ano_prodes = ano_prodes_ref"
    credito_ref ||--o{ exposicao : "mesma célula"
    definicao ||--o{ exposicao : "definicao"
    definicao ||--o{ recortes : "definicao"
    definicao ||--o{ sensibilidade : "definicao"
    definicao ||--|| comparacao_cpi : "definicao"
    ipca ||--o{ credito_ref : "fator_jul2024 do mês de emissão"

    dim_municipio {
        varchar id_municipio PK
        varchar nome_municipio
        varchar sigla_uf
        boolean tem_prodes
        boolean tem_amazonia
    }
    desmatamento_mun_ano {
        varchar id_municipio PK
        smallint ano_prodes PK
        decimal area_municipio_km2
        decimal incremento_1
        decimal incremento_3
        decimal incremento_amazonia
        decimal incremento_desde_2010
    }
    credito_mun_ano {
        varchar id_municipio PK
        smallint ano PK
        boolean total_finalidades PK
        varchar finalidade PK
        decimal valor_nominal
        decimal valor_real_jul2024
        integer contratos
        decimal desmatamento_no_ano_km2
    }
    credito_ref {
        varchar id_municipio PK
        smallint ano PK
        integer ano_prodes_ref PK
        varchar finalidade PK
        varchar porte PK
        varchar tipo_instituicao PK
        decimal valor_nominal
        decimal valor_real_jul2024
        integer parcelas
        integer contratos
    }
    exposicao {
        varchar definicao PK
        varchar id_municipio PK
        smallint ano PK
        integer ano_prodes_ref PK
        varchar finalidade PK
        varchar porte PK
        varchar tipo_instituicao PK
        decimal medida
        varchar status
        decimal valor_nominal
    }
    definicao {
        varchar definicao PK
        integer janela_anos
        varchar unidade
        varchar bioma
        decimal limiar
        boolean principal
    }
    ipca {
        smallint ano PK
        smallint mes PK
        decimal ipca_pct
        decimal fator_jul2024
    }
    recortes {
        varchar definicao PK
        smallint ano PK
        varchar dimensao PK
        varchar categoria PK
        decimal valor_nominal
        decimal valor_exposto
        decimal exposto_pct
        decimal cobertura_pct
    }
    sensibilidade {
        varchar definicao PK
        decimal limiar PK
        decimal exposto_pct
    }
    comparacao_cpi {
        varchar definicao PK
        decimal valor_real_jul2024
        decimal exposto_real_pct
        decimal exposto_nominal_pct
    }
    cobertura {
        smallint ano PK
        varchar dimensao PK
        varchar categoria PK
        decimal cobertura_pct
    }
```

| Papel | Tabelas |
|---|---|
| Dimensões | `dim_municipio`, `definicao`, `ipca` |
| Fatos no grão município × ano | `credito_ref` (fato principal), `exposicao`, `credito_mun_ano`, `desmatamento_mun_ano` |
| Agregados prontos para o painel | `recortes`, `sensibilidade`, `comparacao_cpi`, `cobertura` |

`ano` (em `cobertura` e `recortes`) é nulo na linha do período inteiro; `finalidade` é nula só na linha de total de `credito_mun_ano`. `medida` nula em `exposicao` quer dizer "sem dado Prodes", não desmatamento zero.

## 5. Consumo: views do `marts.duckdb`

| Schema | Views |
|---|---|
| `dim` | `municipio`, `ano`, `definicao`, `categoria`, `universo` |
| `exposicao` | `fato_municipio_ano`, `recortes`, `sensibilidade` |
| `cobertura` | `uf_ano`, `fonte`, `municipio_ano`, `qualidade_ano` |
| `referencia` | `serie_anual`, `comparacao_cpi`, `fronteira`, `concentracao` |

As views leem os Parquet da ouro e são exportadas também em `data/ouro/marts/<schema>/<view>.parquet` para o Power BI.
