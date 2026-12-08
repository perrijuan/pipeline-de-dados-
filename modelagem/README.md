# Modelagem do banco de dados

Três níveis, do mais abstrato ao que está gravado em disco:

| Nível | Pergunta que responde | Onde está |
|---|---|---|
| **Conceitual (ER)** | Que coisas do mundo real o estudo relaciona? | [seção 1](#1-modelo-conceitual-er) |
| **Lógico** | Que tabelas, chaves e relações implementam isso? | [seção 2](#2-modelo-lógico) |
| **Físico** | Como fica gravado: tipos, arquivos, partições, restrições? | [seção 3](#3-modelo-físico) e [`fisico.sql`](fisico.sql) |

O modelo físico é **conferido contra os dados reais**: `python -m modelagem.validar_modelo --dados data`
cria as tabelas de `fisico.sql` e carrega os Parquet do pipeline. Se uma chave duplicar,
uma FK ficar órfã ou um `CHECK` falhar, a carga é recusada. Última rodada: 17 tabelas,
3,6 milhões de linhas, **nenhuma violação**.

---

## 1. Modelo conceitual (ER)

Entidades do problema, sem detalhe técnico. O crédito rural (Sicor) é contratado num
município; o desmatamento (Prodes) é medido no mesmo município por ciclo anual. A
**exposição** é a ligação entre os dois: o crédito de um município num ano, olhado pelo
desmatamento do ciclo anterior, segundo uma regra.

```mermaid
erDiagram
    UF ||--o{ MUNICIPIO : "contém"
    MUNICIPIO ||--o{ OPERACAO_CREDITO : "recebe"
    MUNICIPIO ||--o{ DESMATAMENTO_CICLO : "tem medido"
    BIOMA ||--o{ DESMATAMENTO_CICLO : "recorta"
    OPERACAO_CREDITO }o--|| EMPREENDIMENTO : "tem finalidade de"
    OPERACAO_CREDITO }o--|| CATEGORIA_EMITENTE : "tomador tem porte"
    OPERACAO_CREDITO }o--|| INSTITUICAO_FINANCEIRA : "é concedida por"
    OPERACAO_CREDITO }o--|| FONTE_RECURSO : "usa recurso de"
    OPERACAO_CREDITO }o--|| PROGRAMA : "pertence a"
    OPERACAO_CREDITO }o--|| IPCA_MES : "é corrigida por"
    MUNICIPIO ||--o{ MDCR_AGREGADO : "tem total oficial"
    MUNICIPIO ||--o{ EXPOSICAO : "é classificado em"
    DEFINICAO_EXPOSICAO ||--o{ EXPOSICAO : "aplica a regra"
    DESMATAMENTO_CICLO ||--o{ EXPOSICAO : "ciclo de referência"
```

| Entidade | O que é | Fonte |
|---|---|---|
| Município / UF | Unidade territorial da Amazônia Legal (773 municípios, 9 UFs) | IBGE |
| Operação de crédito | Parcela de um contrato de crédito rural, com valor e data de emissão | Sicor (BCB) |
| Empreendimento | Classifica a finalidade: custeio, investimento, comercialização, industrialização | BCB |
| Categoria do emitente | Porte do produtor (pequeno, médio, grande…) | BCB |
| Instituição financeira | Banco ou cooperativa que concedeu o crédito (CNPJ básico) | BCB |
| Fonte de recurso / Programa | De onde vem o dinheiro (equalizado, fundo constitucional…) e o programa (Pronaf, Pronamp…) | BCB |
| Desmatamento por ciclo | km² desmatados no ciclo Prodes (agosto a julho), por bioma | INPE Prodes |
| IPCA mensal | Corrige valores para R$ de jul/2024 | BCB SGS 433 |
| MDCR | Total oficial do crédito rural por município, usado para medir a cobertura | BCB |
| Definição de exposição | Regra que decide se o município está "exposto" (A-área, A, B, A-Amz, CPI-municipal) | Este estudo |
| Exposição | Crédito de um município-ano classificado por uma definição | Derivada |

**Cardinalidades que importam**
- Um contrato (`id_referencia_bacen`) tem várias parcelas (`numero_ordem`); a parcela é o grão do Sicor.
- Um município tem um registro de desmatamento por ciclo e, à parte, um por bioma e ciclo.
- Uma operação pode **não ter município** (sem complemento no Sicor): ela fica no modelo, mas fora do universo da análise.

---

## 2. Modelo lógico

Duas partes: a **prata**, normalizada (3ª forma normal, uma tabela por entidade, no grão da
fonte), e a **ouro**, já desnormalizada para análise.

### 2.1 Prata: normalizada, grão da fonte

```mermaid
erDiagram
    municipio ||--o{ credito : "id_municipio"
    municipio ||--o{ desmatamento : "id_municipio"
    municipio ||--o{ desmatamento_bioma : "id_municipio"
    empreendimento ||--o{ credito : "id_empreendimento"
    categoria_emitente ||--o{ credito : "id_categoria_emitente"
    instituicao ||--o{ credito : "cnpj_basico_if"
    fonte_recurso ||--o{ credito : "id_fonte_recurso"
    programa ||--o{ credito : "id_programa"

    municipio {
        varchar id_municipio PK "IBGE, 7 dígitos"
        varchar nome_municipio
        varchar sigla_uf
        boolean eh_amazonia_legal
    }
    credito {
        varchar id_referencia_bacen PK "contrato"
        varchar numero_ordem PK "parcela"
        smallint ano_emissao
        tinyint mes_emissao
        varchar id_municipio FK "nulo = sem complemento"
        varchar id_empreendimento FK
        varchar id_categoria_emitente FK
        varchar cnpj_basico_if FK
        varchar id_fonte_recurso FK
        varchar id_programa FK
        decimal valor_parcela_brl
        varchar situacao_municipio "amazonia_legal | fora | sem_complemento"
        boolean eh_termo_adesao_proagro
        integer ano_prodes_emissao
    }
    empreendimento {
        varchar id_empreendimento PK
        varchar finalidade
        varchar atividade
        varchar produto
    }
    categoria_emitente {
        varchar id_categoria_emitente PK
        varchar porte
    }
    instituicao {
        varchar cnpj_basico_if PK
        varchar nome_if
        varchar tipo_instituicao
    }
    fonte_recurso {
        varchar id_fonte_recurso PK
        varchar descricao
    }
    programa {
        varchar id_programa PK
        varchar descricao
    }
    desmatamento {
        varchar id_municipio PK
        smallint ano_prodes PK
        decimal area_total_km2
        decimal incremento_km2
    }
    desmatamento_bioma {
        varchar id_municipio PK
        varchar bioma PK
        smallint ano_prodes PK
        decimal incremento_km2
    }
```

`mdcr` (agregado oficial do BCB) fica fora do diagrama: não tem chave própria, porque é
um total por UF × município × ano × mês × programa × subprograma × fonte × atividade, e só
entra na conciliação de totais.

### 2.2 Ouro: base analítica

A ouro troca normalização por facilidade de análise: cada tabela já traz o que a pergunta
precisa, sem junções no painel.

```mermaid
erDiagram
    dim_municipio ||--o{ credito_mun_ano : "id_municipio"
    dim_municipio ||--o{ credito_ref : "id_municipio"
    dim_municipio ||--o{ desmatamento_mun_ano : "id_municipio"
    credito_ref ||--o{ exposicao : "mesma célula"
    definicao ||--o{ exposicao : "definicao"
    desmatamento_mun_ano ||--o{ credito_ref : "ano_prodes = ano_prodes_ref"
    ipca ||--o{ credito_ref : "corrige valor_real_jul2024"

    dim_municipio {
        varchar id_municipio PK
        varchar nome_municipio
        varchar sigla_uf
        boolean tem_prodes
        boolean tem_amazonia
    }
    credito_mun_ano {
        varchar id_municipio FK
        smallint ano
        varchar finalidade "nula = total"
        boolean total_finalidades
        decimal valor_nominal
        decimal valor_real_jul2024
        bigint contratos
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
        decimal incremento_1
        decimal incremento_3
    }
    desmatamento_mun_ano {
        varchar id_municipio PK
        integer ano_prodes PK
        decimal incremento_1
        decimal incremento_3
        decimal incremento_desde_2010
    }
    definicao {
        varchar definicao PK
        integer janela_anos
        varchar unidade
        decimal limiar
        boolean principal
    }
    exposicao {
        varchar id_municipio PK
        smallint ano PK
        varchar definicao PK
        varchar finalidade PK
        varchar porte PK
        varchar tipo_instituicao PK
        double medida
        varchar status "exposto | nao_exposto | sem_dado | fora_do_bioma"
    }
    ipca {
        smallint ano PK
        tinyint mes PK
        decimal fator_jul2024
    }
```

- **`credito_mun_ano`** é a base município-ano pedida no case: 773 municípios × 11 anos, uma
  linha de total e uma por finalidade. Município sem crédito no ano aparece com valor 0.
- **`credito_ref`** é a célula da análise: município × ano × ciclo Prodes de referência ×
  finalidade × porte × instituição.
- **`exposicao`** cruza cada célula com as 5 definições. `sem_dado` (sem Prodes) não é o
  mesmo que desmatamento zero.
- As tabelas `cobertura`, `recortes`, `sensibilidade` e `comparacao_cpi` são agregações
  dessas, gravadas para o painel.

### 2.3 Marts: esquema estrela (consumo no painel e no Power BI)

```mermaid
erDiagram
    dim_municipio ||--o{ fato_municipio_ano : "id_municipio"
    dim_ano ||--o{ fato_municipio_ano : "ano"
    dim_definicao ||--o{ fato_municipio_ano : "definicao"
    dim_ano ||--o{ recortes : "ano"
    dim_definicao ||--o{ recortes : "definicao"
    dim_categoria ||--o{ recortes : "dimensao, categoria"
    dim_ano ||--o{ serie_anual : "ano"
    dim_definicao ||--o{ serie_anual : "definicao"
    dim_municipio ||--o{ fronteira : "id_municipio"
    dim_municipio ||--o{ cobertura_municipio_ano : "id_municipio"

    fato_municipio_ano {
        varchar id_municipio FK
        smallint ano FK
        varchar definicao FK
        decimal valor_nominal
        decimal valor_exposto
        decimal valor_exposto_real_jul2024
        varchar prodes_situacao
        double cobertura_mdcr_pct
    }
    dim_ano {
        smallint ano PK
        varchar periodo
        double fator_medio_jul2024
        boolean janela_cpi
    }
```

| Schema | Tabelas | Uso |
|---|---|---|
| `dim` | `municipio`, `ano`, `definicao`, `categoria`, `universo` | Dimensões compartilhadas |
| `exposicao` | `fato_municipio_ano`, `recortes`, `sensibilidade` | Pergunta central e recortes |
| `cobertura` | `uf_ano`, `municipio_ano`, `fonte`, `qualidade_ano` | Quanto a ouro alcança da MDCR |
| `referencia` | `serie_anual`, `comparacao_cpi`, `fronteira`, `concentracao` | Evolução e comparação com a CPI |

---

## 3. Modelo físico

O DDL completo, com tipos, PKs, FKs e `CHECK`s, está em [`fisico.sql`](fisico.sql).

### 3.1 Armazenamento por camada

| Camada | Formato | Organização | Tamanho (rodada completa) |
|---|---|---|---|
| Bronze | Parquet, tudo `VARCHAR` como veio da fonte, + `_arquivo` | Partição Hive por ano (`sicor_operacao/ano_emissao=2013/…`) | ~99 MB |
| Prata | Parquet tipado, 1 arquivo por tabela, + `_arquivo` e `_lote` (linhagem) | `data/prata/<tabela>.parquet`; linhas rejeitadas em `_quarentena/` | ~39 MB |
| Ouro | Parquet + CSV, e Iceberg (snapshot por rodada) | `data/ouro/<tabela>.parquet`; Iceberg em `data/ouro/iceberg` (catálogo SQLite) | ~15 MB |
| Marts | Views DuckDB + Parquet | `data/ouro/marts.duckdb` e `data/ouro/marts/<schema>/<view>.parquet` | incluso na ouro |

Na rota Databricks a mesma ouro vira tabelas Delta no Unity Catalog; os tipos são os mesmos.

### 3.2 Decisões físicas

- **Códigos como texto (`VARCHAR`)**: código IBGE, CNPJ e ids do BCB têm zeros à esquerda; como número, perderiam os zeros e as junções quebrariam.
- **Dinheiro em `DECIMAL(18,2)`** na prata e `DECIMAL(38,2)` nas somas: sem erro de arredondamento de ponto flutuante. Percentuais ficam em `DOUBLE`.
- **Área em `DECIMAL(14,4)`**: km² com 4 casas, como o Prodes publica.
- **Tipos pequenos para tempo** (`SMALLINT` ano, `TINYINT` mês): arquivos menores e leitura mais rápida no Parquet colunar.
- **Partição por ano só na bronze**: é onde o volume está (2,5 milhões de parcelas) e a coleta é incremental por ano. Na prata e na ouro o volume é pequeno e um arquivo por tabela é mais rápido.
- **Sem índices manuais**: o DuckDB cria índice ART para PK e UNIQUE; o Parquet guarda min/max por bloco, que já filtram ano e município.
- **Linhagem física**: `_arquivo` (de qual arquivo veio) e `_lote` (qual rodada) em toda linha da prata; snapshot do Iceberg na ouro.

### 3.3 Volumes e chaves conferidos

| Tabela | Linhas | Chave primária | Situação |
|---|---:|---|---|
| `prata.credito` | 2.514.059 | `id_referencia_bacen, numero_ordem` | sem duplicata; 0 FK órfã nas 6 FKs |
| `prata.municipio` | 809 | `id_municipio` | 9 UFs inteiras; 773 na Amazônia Legal |
| `prata.desmatamento` | 12.120 | `id_municipio, ano_prodes` | ok |
| `prata.desmatamento_bioma` | 14.115 | `id_municipio, bioma, ano_prodes` | ok |
| `prata.mdcr` | 484.851 | — (agregado) | só conciliação |
| `ouro.dim_municipio` | 773 | `id_municipio` | ok |
| `ouro.credito_mun_ano` | 24.762 | `id_municipio, ano, finalidade` | 8.503 linhas de total (773 × 11) |
| `ouro.credito_ref` | 87.406 | 6 colunas | ok |
| `ouro.exposicao` | 437.030 | 7 colunas | `credito_ref` × 5 definições |

Situação do município nas parcelas da prata: 1.878.718 na Amazônia Legal, 173.559 fora e
461.782 sem complemento (sem município identificável).
