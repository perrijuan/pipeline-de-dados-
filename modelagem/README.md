# Modelagem do banco de dados

A modelagem vai do mais abstrato ao que está gravado em disco. Cada nível detalha o anterior:

```mermaid
flowchart LR
  C[1 Conceitual ER<br/>entidades e relações] --> R[2 Relacional<br/>tabelas, PK, FK, normalização]
  R --> L[3 Lógico<br/>colunas, grão, camadas]
  L --> F[4 Físico<br/>tipos, arquivos, DDL]
```

| Nível | Pergunta que responde | Para quem | Onde está |
|---|---|---|---|
| **Conceitual (ER)** | Que coisas do mundo real o estudo relaciona? | quem não é técnico | [seção 1](#1-modelo-conceitual-er) |
| **Relacional** | Em que tabelas isso vira, e como elas se ligam por chaves? | quem vai consultar | [seção 2](#2-modelo-relacional) |
| **Lógico** | Que colunas cada tabela tem, qual o grão, em que camada fica? | quem mantém o pipeline | [seção 3](#3-modelo-lógico) |
| **Físico** | Como fica gravado: tipos, arquivos, partições, restrições? | quem roda e audita | [seção 4](#4-modelo-físico) e [`fisico.sql`](fisico.sql) |

**Como ler os diagramas** (notação "pé de galinha" do Mermaid):

| Símbolo | Lê-se | Exemplo |
|---|---|---|
| `\|\|--o{` | um para zero ou muitos | um município recebe zero ou muitas operações |
| `}o--\|\|` | muitos para exatamente um | muitas operações têm exatamente uma finalidade |
| `PK` | chave primária: identifica a linha, nunca repete nem é nula | `id_municipio` |
| `FK` | chave estrangeira: aponta para a PK de outra tabela | `credito.id_municipio` → `municipio` |

**Os modelos são os do ETL, não um desenho à parte.** Cada tabela do modelo é um arquivo
que o pipeline grava, com as mesmas colunas, tipos e chaves. `python -m modelagem.validar_modelo --dados data`
confere isso direto no código do ETL e nos dados (detalhes na [seção 5](#5-como-o-modelo-bate-com-o-etl)).
Última rodada: 21 tabelas, 3,6 milhões de linhas, **nenhuma diferença e nenhuma violação**.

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

## 2. Modelo relacional

O modelo relacional traduz as entidades do ER em **relações (tabelas)**. Cada linha é uma
ocorrência, cada coluna é um atributo, a PK identifica a linha e a FK liga uma tabela a outra.
Notação usada abaixo:
- `→ tabela` é uma chave estrangeira.
- Nos esquemas em texto, as colunas da chave primária vêm primeiro. Na tabela logo depois de cada esquema elas aparecem <ins>sublinhadas</ins>.

### 2.1 Do ER para tabelas: as regras aplicadas

| Situação no ER | Regra de mapeamento | Como ficou |
|---|---|---|
| Entidade forte (Município, Instituição…) | vira uma tabela, com o identificador natural como PK | `municipio(id_municipio)`, `instituicao(cnpj_basico_if)` |
| Relação 1:N (Município recebe Operações) | a PK do lado "1" vai como FK no lado "N" | `credito.id_municipio → municipio` |
| Entidade dependente (Parcela dentro do Contrato) | PK composta: identificador do pai + número próprio | `credito(id_referencia_bacen, numero_ordem, ano_emissao)` |
| Atributo que se repete no tempo (desmatamento por ciclo) | tabela própria com PK composta entidade + tempo | `desmatamento(id_municipio, ano_prodes)` |
| Relação N:N (Exposição = célula de crédito × Definição) | tabela associativa com as duas chaves | `exposicao(…, definicao)` |
| Domínio fechado (status, situação, unidade) | `CHECK` com a lista de valores, sem tabela | `status IN ('exposto', …)` |

### 2.2 Esquema relacional da prata (fonte normalizada)

Todas as colunas que o ETL grava, na ordem do arquivo. Toda tabela da prata também tem
`_arquivo` e `_lote` (linhagem), omitidas abaixo.

```text
municipio          (id_municipio, nome_municipio, nome_municipio_norm, sigla_uf, id_municipio_bcb, eh_amazonia_legal)
empreendimento     (id_empreendimento, finalidade, atividade, modalidade, produto, data_inicio, data_fim)
categoria_emitente (id_categoria_emitente, descricao, porte, data_inicio, data_fim)
instituicao        (cnpj_basico_if, nome_if, segmento_if, tipo_instituicao)
fonte_recurso      (id_fonte_recurso, descricao, data_inicio, data_fim)
programa           (id_programa, descricao, financiamento, data_inicio, data_fim)

credito            (id_referencia_bacen, numero_ordem, ano_emissao,
                    mes_emissao, data_emissao, sigla_uf,
                    id_empreendimento     → empreendimento,
                    id_categoria_emitente → categoria_emitente,
                    id_programa           → programa,
                    id_fonte_recurso      → fonte_recurso,
                    id_tipo_seguro, id_instrumento_credito,
                    cnpj_basico_if        → instituicao,
                    valor_parcela_brl, data_inicio_plantio, data_fim_colheita,
                    id_municipio          → municipio,           -- nulo = sem complemento
                    situacao_municipio, eh_termo_adesao_proagro, ano_prodes_emissao)

desmatamento       (id_municipio → municipio, ano_prodes,
                    area_total_km2, desmatado_acumulado_km2, incremento_km2, biomas_sem_incremento)
desmatamento_bioma (id_municipio → municipio, bioma, ano_prodes,
                    area_total_km2, desmatado_acumulado_km2, incremento_km2)
mdcr               (sigla_uf, id_municipio, ano, mes, id_programa, id_subprograma, id_fonte_recurso, atividade,
                    valor_custeio, valor_investimento, valor_comercializacao, valor_industrializacao, valor)
```

| Tabela | Chave primária | Por que essa chave |
|---|---|---|
| `municipio` | <ins>id_municipio</ins> | código IBGE de 7 dígitos, único no país |
| `empreendimento` | <ins>id_empreendimento</ins> | código do BCB que define finalidade, atividade e produto |
| `categoria_emitente` | <ins>id_categoria_emitente</ins> | código do BCB do porte do tomador |
| `instituicao` | <ins>cnpj_basico_if</ins> | 8 primeiros dígitos do CNPJ: identificam o banco sem a filial |
| `fonte_recurso`, `programa` | <ins>id_fonte_recurso</ins>, <ins>id_programa</ins> | códigos do BCB |
| `credito` | <ins>id_referencia_bacen, numero_ordem, ano_emissao</ins> | o contrato tem várias parcelas; é a chave com que o ETL junta a operação ao complemento (município) e checa a unicidade. Nos dados atuais contrato + parcela já não repetem, e o ano entra porque o ETL usa as três colunas |
| `desmatamento` | <ins>id_municipio, ano_prodes</ins> | uma medida por município e ciclo |
| `desmatamento_bioma` | <ins>id_municipio, bioma, ano_prodes</ins> | um município pode estar em mais de um bioma |
| `mdcr` | <ins>sigla_uf, id_municipio, ano, mes, id_programa, id_subprograma, id_fonte_recurso, atividade</ins> | o ETL soma as linhas repetidas da fonte, então essa combinação fica única; sem FK, porque só serve para conciliar totais |

**Integridade referencial conferida nos dados reais:** as 6 FKs de `credito` e as FKs de
`desmatamento` têm **0 linhas órfãs** (toda FK aponta para uma linha que existe).

### 2.3 Normalização da prata (por que 3FN)

| Forma normal | Regra | Como a prata atende |
|---|---|---|
| **1FN** | cada célula guarda um valor só, sem listas | datas, valores e códigos em colunas separadas; biomas em linhas, não em lista |
| **2FN** | nenhuma coluna depende só de parte de uma PK composta | em `credito`, data, valor e códigos dependem da parcela inteira (contrato + número), não só do contrato |
| **3FN** | nenhuma coluna depende de outra coluna que não é chave | a descrição da finalidade, o porte e o tipo de banco saem de `credito` e ficam nas tabelas de códigos; `credito` guarda só o código |

Ganho prático: se o BCB corrigir o nome de uma finalidade, muda uma linha em `empreendimento`,
e não 2,5 milhões de linhas em `credito`.

### 2.4 Esquema relacional da ouro (base analítica)

```text
definicao            (definicao, janela_anos, unidade, bioma, limiar, recente, principal)
ipca                 (ano, mes, ipca_pct, fator_jul2024)
dim_municipio        (id_municipio, nome_municipio, sigla_uf, tem_prodes, tem_amazonia)
desmatamento_mun_ano (id_municipio → dim_municipio, ano_prodes, incremento_1, incremento_3, …)
credito_ref          (id_municipio → dim_municipio, ano, ano_prodes_ref, finalidade, porte, tipo_instituicao,
                      valor_nominal, valor_real_jul2024, parcelas, contratos, …)
credito_mun_ano      (id_municipio → dim_municipio, ano, finalidade [nula = total], total_finalidades, valores…)
                      UNIQUE (id_municipio, ano, total_finalidades, finalidade)
exposicao            (id_municipio → dim_municipio, ano, ano_prodes_ref, finalidade, porte, tipo_instituicao,
                      valor_nominal, valor_real_jul2024, parcelas, contratos,
                      definicao → definicao, recente, medida, status)

-- agregados gravados para o painel
cobertura            (ano [nulo = período inteiro], dimensao, categoria, parcelas_9_ufs, …, cobertura_pct)
                      UNIQUE (ano, dimensao, categoria)
recortes             (definicao → definicao, ano [nulo = período inteiro], dimensao, categoria, valor_exposto, …)
                      UNIQUE (definicao, ano, dimensao, categoria)
sensibilidade        (definicao → definicao, limiar, unidade, valor_nominal, valor_exposto, exposto_pct)
comparacao_cpi       (definicao → definicao, valor_real_jul2024, valor_exposto_real_jul2024, exposto_real_pct, …)
```

Quando uma coluna da chave pode ser nula (o `ano` nulo quer dizer "2013–2023 inteiro"), a
chave vira `UNIQUE` em vez de PK, porque PK não aceita nulo. É a mesma chave que o ETL checa.

A ouro **desnormaliza de propósito**. Por exemplo, `credito_ref` já traz a finalidade e o porte
como texto, e não como código. A ouro é só leitura: ninguém edita uma linha dela, e cada rodada
grava tudo de novo a partir da prata. Assim, o risco de inconsistência que a 3FN evita não existe aqui, e o painel não
precisa fazer junções.

---

## 3. Modelo lógico

O modelo lógico detalha as colunas de cada tabela e o **grão** de cada uma, isto é, o que
uma linha representa. Ele também diz em que camada a tabela fica. São duas partes: a
**prata**, normalizada (3ª forma normal, uma tabela por entidade, no grão da fonte), e a
**ouro**, já desnormalizada para análise.

| Tabela | Camada | Grão (uma linha = …) |
|---|---|---|
| `credito` | prata | uma parcela de um contrato de crédito rural |
| `desmatamento` | prata | um município num ciclo Prodes (agosto a julho) |
| `desmatamento_bioma` | prata | um município, num bioma, num ciclo |
| `credito_mun_ano` | ouro | um município num ano (linha de total) ou num ano e finalidade |
| `credito_ref` | ouro | município × ano × ciclo de referência × finalidade × porte × tipo de instituição |
| `exposicao` | ouro | uma célula de `credito_ref` classificada por uma definição |
| `cobertura` | ouro | um ano (ou o período) × um recorte de UF ou fonte |
| `recortes` | ouro | uma definição × ano (ou período) × categoria de finalidade, porte ou instituição |
| `sensibilidade` | ouro | uma definição com um limiar alternativo |
| `comparacao_cpi` | ouro | uma definição no recorte 2020–2023 |
| `fato_municipio_ano` | marts | um município, num ano, por uma definição |

Os diagramas abaixo mostram as colunas principais; a lista completa está nos esquemas da
seção 2 e em [`fisico.sql`](fisico.sql).

### 3.1 Prata: normalizada, grão da fonte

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
        smallint ano_emissao PK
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

`mdcr` (agregado oficial do BCB) fica fora do diagrama porque não se liga às outras tabelas:
a chave é UF × município × ano × mês × programa × subprograma × fonte × atividade, e ela só
entra na conciliação de totais.

### 3.2 Ouro: base analítica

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
        integer ano_prodes_ref PK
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
  dessas, gravadas para o painel. Estão no esquema da seção 2.4 e em `fisico.sql`, com as
  chaves do ETL.

### 3.3 Marts: esquema estrela (consumo no painel e no Power BI)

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

### 3.4 Ouro do painel: esquema estrela (`app/dados`)

As marts acima servem ao SQL e ao Power BI. O painel Dash lê outra estrela, menor, gravada pelo
`automacao/estrela.py` a partir da ouro (rota principal) ou da exportação do Databricks (rota alternativa).
É estrela, não floco de neve: cada fato liga direto às dimensões, e nenhuma dimensão aponta para outra.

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

| Tabela | Grão | Chave (PK) | Ligações (FK) |
|---|---|---|---|
| `dim_municipio` | município | `id_municipio` | |
| `dim_ano` | ano de 2013 a 2023 (com `periodo` e `janela_cpi`) | `ano` | |
| `dim_definicao` | regra de exposição (e referências externas da CPI) | `definicao` | |
| `dim_categoria` | categoria de um recorte (finalidade, porte, UF…) | `id_categoria` | |
| `fato_municipio_ano` | município × ano × regra | `id_municipio, ano, definicao` | município, ano, regra |
| `fato_recortes` | regra × ano × categoria | `definicao, ano, id_categoria` | regra, ano, categoria |
| `fato_cobertura` | ano × categoria | `ano, id_categoria` | ano, categoria |
| `fato_sensibilidade` | regra × unidade × limiar | `definicao, unidade, limiar` | regra |
| `fato_comparacao_cpi` | regra | `definicao` | regra |

Antes de gravar, o script confere chave única e não nula, chave estrangeira sem órfão, somas das medidas
iguais às da ouro e total por município igual à soma dos anos (por isso as linhas de total saíram).

---

## 4. Modelo físico

O DDL completo, com tipos, PKs, FKs e `CHECK`s, está em [`fisico.sql`](fisico.sql).

### 4.1 Armazenamento por camada

| Camada | Formato | Organização | Tamanho (rodada completa) |
|---|---|---|---|
| Bronze | Parquet, tudo `VARCHAR` como veio da fonte, + `_arquivo` | Partição Hive por ano (`sicor_operacao/ano_emissao=2013/…`) | ~99 MB |
| Prata | Parquet tipado, 1 arquivo por tabela, + `_arquivo` e `_lote` (linhagem) | `data/prata/<tabela>.parquet`; linhas rejeitadas em `_quarentena/` | ~39 MB |
| Ouro | Parquet + CSV, e Iceberg (snapshot por rodada) | `data/ouro/<tabela>.parquet`; Iceberg em `data/ouro/iceberg` (catálogo SQLite) | ~15 MB |
| Marts | Views DuckDB + Parquet | `data/ouro/marts.duckdb` e `data/ouro/marts/<schema>/<view>.parquet` | incluso na ouro |

Na rota Databricks a mesma ouro vira tabelas Delta no Unity Catalog; os tipos são os mesmos.

### 4.2 Decisões físicas

- **Códigos como texto (`VARCHAR`)**: código IBGE, CNPJ e ids do BCB têm zeros à esquerda; como número, perderiam os zeros e as junções quebrariam.
- **Dinheiro em `DECIMAL(18,2)`** na prata e `DECIMAL(38,2)` nas somas: sem erro de arredondamento de ponto flutuante. Percentuais ficam em `DOUBLE`.
- **Área em `DECIMAL(14,4)`**: km² com 4 casas, como o Prodes publica.
- **Tipos pequenos para tempo** (`SMALLINT` ano, `TINYINT` mês): arquivos menores e leitura mais rápida no Parquet colunar.
- **Partição por ano só na bronze**: é onde o volume está (2,5 milhões de parcelas) e a coleta é incremental por ano. Na prata e na ouro o volume é pequeno e um arquivo por tabela é mais rápido.
- **Sem índices manuais**: o DuckDB cria índice ART para PK e UNIQUE; o Parquet guarda min/max por bloco, que já filtram ano e município.
- **Linhagem física**: `_arquivo` (de qual arquivo veio) e `_lote` (qual rodada) em toda linha da prata; snapshot do Iceberg na ouro.

### 4.3 Volumes e chaves conferidos

| Tabela | Linhas | Chave primária | Situação |
|---|---:|---|---|
| `prata.credito` | 2.514.059 | `id_referencia_bacen, numero_ordem, ano_emissao` | sem duplicata; 0 FK órfã nas 6 FKs |
| `prata.municipio` | 809 | `id_municipio` | 9 UFs inteiras; 773 na Amazônia Legal |
| `prata.desmatamento` | 12.120 | `id_municipio, ano_prodes` | ok |
| `prata.desmatamento_bioma` | 14.115 | `id_municipio, bioma, ano_prodes` | ok |
| `prata.mdcr` | 484.851 | 8 colunas (UF … atividade) | só conciliação |
| `ouro.dim_municipio` | 773 | `id_municipio` | ok |
| `ouro.desmatamento_mun_ano` | 11.595 | `id_municipio, ano_prodes` | ok |
| `ouro.credito_mun_ano` | 24.762 | `id_municipio, ano, total_finalidades, finalidade` (UNIQUE) | 8.503 linhas de total (773 × 11) |
| `ouro.credito_ref` | 87.406 | 6 colunas | ok |
| `ouro.exposicao` | 437.030 | 7 colunas | `credito_ref` × 5 definições |
| `ouro.cobertura` | 345 | `ano, dimensao, categoria` (UNIQUE) | ok |
| `ouro.recortes` | 576 | `definicao, ano, dimensao, categoria` (UNIQUE) | ok |
| `ouro.sensibilidade` | 26 | `definicao, limiar` | ok |
| `ouro.comparacao_cpi` | 5 | `definicao` | ok |

Situação do município nas parcelas da prata: 1.878.718 na Amazônia Legal, 173.559 fora e
461.782 sem complemento (sem município identificável).

---

## 5. Como o modelo bate com o ETL

O modelo não foi desenhado separado do pipeline: ele **descreve o que o ETL já grava**. Cada
tabela do modelo é um arquivo Parquet de uma etapa, e cada chave é a que a própria etapa checa
antes de gravar.

| Camada | Quem grava | Onde o ETL declara a chave | Tabelas |
|---|---|---|---|
| Prata | [`etl/prata/prata.py`](../etl/prata/prata.py) | dicionário `TABELAS` (2º item de cada tabela), checado por `unico()` | 10 |
| Ouro | [`etl/ouro/ouro.sql`](../etl/ouro/ouro.sql) + [`etl/ouro/ouro.py`](../etl/ouro/ouro.py) | dicionário `CONTRATO` (chave e política de nulos), checado por `checar_saida()` | 11 |
| Marts | [`etl/ouro/marts.sql`](../etl/ouro/marts.sql) | views sobre a ouro (sem chave própria) | 4 schemas |

```mermaid
flowchart LR
  E1[prata.py<br/>TABELAS] --> P[(data/prata/*.parquet)]
  E2[ouro.py<br/>CONTRATO] --> O[(data/ouro/*.parquet)]
  F[fisico.sql] --> V{validar_modelo.py}
  E1 -. chaves .-> V
  E2 -. chaves .-> V
  P --> V
  O --> V
  V --> R[ok ou lista de diferenças]
```

**O que `validar_modelo.py` confere, nesta ordem** (qualquer diferença termina com erro):

| # | Conferência | Pega, por exemplo |
|---|---|---|
| 1 | **Mesmas tabelas**: todo Parquet da prata e da ouro tem tabela no modelo, e vice-versa | o ETL passou a gravar uma saída nova e o modelo não foi atualizado |
| 2 | **Mesmas colunas, ordem e tipos** que o Parquet | uma coluna renomeada no SQL ou um tipo que mudou de `DECIMAL` para `DOUBLE` |
| 3 | **Mesma chave** que o ETL declara (lida do código, sem executar o ETL) | a PK do modelo com uma coluna a menos que a chave do `prata.py` |
| 4 | **Dados reais** carregados no DDL: PK sem duplicata, FK sem órfã, `CHECK` respeitado | um status fora da lista ou um município que não existe na dimensão |

**Ajustes feitos para alinhar com o ETL** (rodada de conferência):
- `prata.credito`: a PK passou a ter `ano_emissao`, como a chave do `prata.py`.
- `prata.mdcr`: ganhou a chave de 8 colunas que o ETL checa (antes estava sem PK).
- `ouro.credito_mun_ano`: a `UNIQUE` passou a incluir `total_finalidades`, como no `CONTRATO`.
- `ouro.cobertura`, `recortes`, `sensibilidade` e `comparacao_cpi`: entraram no modelo, porque o ETL as grava.
- Diagramas: `exposicao` mostra `ano_prodes_ref` na chave, e os esquemas da seção 2 listam todas as colunas.

Resultado: 21 tabelas, colunas e tipos idênticos aos Parquet, 21 chaves iguais às do ETL e
nenhuma violação nos 3,6 milhões de linhas.
