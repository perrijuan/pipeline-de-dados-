-- Modelo físico (DuckDB) das camadas prata e ouro do PS Impacta.
-- Espelha o ETL: uma tabela por Parquet gravado em data/prata e data/ouro, com as mesmas
-- colunas, na mesma ordem e com os mesmos tipos. Cada PK (ou UNIQUE, quando a chave
-- aceita nulo) é a chave que o próprio ETL checa: TABELAS em etl/prata/prata.py e
-- CONTRATO em etl/ouro/ouro.py. modelagem/validar_modelo.py confere as duas coisas e
-- carrega os Parquet reais nestas tabelas.
-- Em produção os dados ficam em Parquet (prata e ouro) e Iceberg (ouro);
-- este DDL é o contrato: o que os arquivos precisam respeitar.

CREATE SCHEMA IF NOT EXISTS prata;
CREATE SCHEMA IF NOT EXISTS ouro;

-- =========================== PRATA (3FN, grão da fonte) ===========================

CREATE TABLE prata.municipio (            -- IBGE: municípios das 9 UFs da Amazônia Legal
  id_municipio        VARCHAR PRIMARY KEY CHECK (length(id_municipio) = 7),
  nome_municipio      VARCHAR NOT NULL,
  nome_municipio_norm VARCHAR,
  sigla_uf            VARCHAR NOT NULL CHECK (length(sigla_uf) = 2),
  id_municipio_bcb    VARCHAR,
  eh_amazonia_legal   BOOLEAN NOT NULL,
  _arquivo VARCHAR, _lote VARCHAR
);

CREATE TABLE prata.empreendimento (       -- BCB: define a finalidade do crédito
  id_empreendimento VARCHAR PRIMARY KEY,
  finalidade VARCHAR, atividade VARCHAR, modalidade VARCHAR, produto VARCHAR,
  data_inicio DATE, data_fim DATE,
  _arquivo VARCHAR, _lote VARCHAR
);

CREATE TABLE prata.categoria_emitente (   -- BCB: porte do tomador
  id_categoria_emitente VARCHAR PRIMARY KEY,
  descricao VARCHAR, porte VARCHAR,
  data_inicio DATE, data_fim DATE,
  _arquivo VARCHAR, _lote VARCHAR
);

CREATE TABLE prata.instituicao (          -- BCB: instituição financeira (CNPJ básico)
  cnpj_basico_if VARCHAR PRIMARY KEY,
  nome_if VARCHAR, segmento_if VARCHAR, tipo_instituicao VARCHAR,
  _arquivo VARCHAR, _lote VARCHAR
);

CREATE TABLE prata.fonte_recurso (
  id_fonte_recurso VARCHAR PRIMARY KEY,
  descricao VARCHAR, data_inicio DATE, data_fim DATE,
  _arquivo VARCHAR, _lote VARCHAR
);

CREATE TABLE prata.programa (
  id_programa VARCHAR PRIMARY KEY,
  descricao VARCHAR, financiamento VARCHAR, data_inicio DATE, data_fim DATE,
  _arquivo VARCHAR, _lote VARCHAR
);

CREATE TABLE prata.credito (              -- Sicor: uma linha por parcela de operação
  id_referencia_bacen     VARCHAR NOT NULL,
  numero_ordem            VARCHAR NOT NULL,
  ano_emissao             SMALLINT NOT NULL,
  mes_emissao             TINYINT  NOT NULL CHECK (mes_emissao BETWEEN 1 AND 12),
  data_emissao            DATE,
  sigla_uf                VARCHAR,
  id_empreendimento       VARCHAR REFERENCES prata.empreendimento (id_empreendimento),
  id_categoria_emitente   VARCHAR REFERENCES prata.categoria_emitente (id_categoria_emitente),
  id_programa             VARCHAR REFERENCES prata.programa (id_programa),
  id_fonte_recurso        VARCHAR REFERENCES prata.fonte_recurso (id_fonte_recurso),
  id_tipo_seguro          VARCHAR,          -- 1 = Proagro Tradicional, 2 = Proagro Mais
  id_instrumento_credito  VARCHAR,
  cnpj_basico_if          VARCHAR REFERENCES prata.instituicao (cnpj_basico_if),
  valor_parcela_brl       DECIMAL(18,2),
  data_inicio_plantio     DATE,
  data_fim_colheita       DATE,
  _arquivo VARCHAR, _lote VARCHAR,
  id_municipio            VARCHAR REFERENCES prata.municipio (id_municipio),  -- nulo = sem complemento
  situacao_municipio      VARCHAR NOT NULL
                          CHECK (situacao_municipio IN ('amazonia_legal', 'fora_amazonia_legal', 'sem_complemento')),
  eh_termo_adesao_proagro BOOLEAN,
  ano_prodes_emissao      INTEGER,
  PRIMARY KEY (id_referencia_bacen, numero_ordem, ano_emissao)  -- chave do ETL (prata.py)
);

CREATE TABLE prata.desmatamento (         -- Prodes: município × ciclo (todos os biomas)
  id_municipio            VARCHAR NOT NULL REFERENCES prata.municipio (id_municipio),
  ano_prodes              SMALLINT NOT NULL,
  area_total_km2          DECIMAL(14,4),
  desmatado_acumulado_km2 DECIMAL(14,4),
  incremento_km2          DECIMAL(14,4),
  biomas_sem_incremento   INTEGER,
  _arquivo VARCHAR, _lote VARCHAR,
  PRIMARY KEY (id_municipio, ano_prodes)
);

CREATE TABLE prata.desmatamento_bioma (   -- Prodes: município × bioma × ciclo
  id_municipio            VARCHAR NOT NULL REFERENCES prata.municipio (id_municipio),
  bioma                   VARCHAR NOT NULL,
  ano_prodes              SMALLINT NOT NULL,
  area_total_km2          DECIMAL(12,4),
  desmatado_acumulado_km2 DECIMAL(12,4),
  incremento_km2          DECIMAL(12,4),
  _arquivo VARCHAR, _lote VARCHAR,
  PRIMARY KEY (id_municipio, bioma, ano_prodes)
);

CREATE TABLE prata.mdcr (                 -- BCB MDCR: agregado oficial, usado só na conciliação
  sigla_uf VARCHAR, id_municipio VARCHAR, ano SMALLINT, mes SMALLINT,
  id_programa VARCHAR, id_subprograma VARCHAR, id_fonte_recurso VARCHAR, atividade VARCHAR,
  valor_custeio DECIMAL(18,2), valor_investimento DECIMAL(18,2),
  valor_comercializacao DECIMAL(18,2), valor_industrializacao DECIMAL(18,2),
  valor DECIMAL(18,2),
  _arquivo VARCHAR, _lote VARCHAR,
  -- o ETL soma as linhas repetidas da fonte, então a combinação abaixo vira única;
  -- sem FK para municipio: a MDCR é conciliada por código, não filtrada por ele
  PRIMARY KEY (sigla_uf, id_municipio, ano, mes, id_programa, id_subprograma, id_fonte_recurso, atividade)
);

-- =========================== OURO (base analítica) ===========================

CREATE TABLE ouro.definicao (             -- regras de exposição (A-área é a principal)
  definicao   VARCHAR PRIMARY KEY,
  janela_anos INTEGER NOT NULL,
  unidade     VARCHAR NOT NULL CHECK (unidade IN ('km2', 'km2_por_1000')),
  bioma       VARCHAR NOT NULL,
  limiar      DECIMAL(2,1) NOT NULL,
  recente     BOOLEAN NOT NULL,
  principal   BOOLEAN NOT NULL
);

CREATE TABLE ouro.ipca (
  ano SMALLINT, mes TINYINT,
  ipca_pct DECIMAL(8,4), fator_jul2024 DECIMAL(16,12),
  PRIMARY KEY (ano, mes)
);

CREATE TABLE ouro.dim_municipio (         -- 773 municípios da Amazônia Legal
  id_municipio VARCHAR PRIMARY KEY,
  nome_municipio VARCHAR NOT NULL,
  sigla_uf VARCHAR NOT NULL,
  tem_prodes BOOLEAN NOT NULL,
  tem_amazonia BOOLEAN NOT NULL
);

CREATE TABLE ouro.desmatamento_mun_ano (
  id_municipio VARCHAR REFERENCES ouro.dim_municipio (id_municipio),
  ano_prodes INTEGER,
  area_municipio_km2 DECIMAL(14,4),
  incremento_1 DECIMAL(14,4),
  incremento_amazonia DECIMAL(12,4),
  incremento_3 DECIMAL(38,4),
  incremento_desde_2010 DECIMAL(38,4),
  PRIMARY KEY (id_municipio, ano_prodes)
);

CREATE TABLE ouro.credito_ref (           -- célula analítica: município × ano × ciclo × recortes
  id_municipio VARCHAR REFERENCES ouro.dim_municipio (id_municipio),
  ano SMALLINT, ano_prodes_ref INTEGER,
  finalidade VARCHAR, porte VARCHAR, tipo_instituicao VARCHAR,
  valor_nominal DECIMAL(38,2), valor_real_jul2024 DECIMAL(38,2),
  parcelas BIGINT, contratos BIGINT,
  nome_municipio VARCHAR, sigla_uf VARCHAR, tem_amazonia BOOLEAN,
  area_municipio_km2 DECIMAL(14,4),
  incremento_1 DECIMAL(14,4), incremento_3 DECIMAL(38,4),
  incremento_amazonia DECIMAL(12,4), incremento_desde_2010 DECIMAL(38,4),
  PRIMARY KEY (id_municipio, ano, ano_prodes_ref, finalidade, porte, tipo_instituicao)
);

CREATE TABLE ouro.credito_mun_ano (       -- base município-ano pedida no case (total + finalidades)
  id_municipio VARCHAR NOT NULL REFERENCES ouro.dim_municipio (id_municipio),
  ano SMALLINT NOT NULL,
  finalidade VARCHAR,                      -- nula na linha de total
  total_finalidades BOOLEAN NOT NULL,
  nome_municipio VARCHAR, sigla_uf VARCHAR,
  valor_nominal DECIMAL(38,2), valor_real_jul2024 DECIMAL(38,2),
  parcelas BIGINT, contratos BIGINT,
  desmatamento_no_ano_km2 DECIMAL(14,4),
  desmatamento_amazonia_no_ano_km2 DECIMAL(12,4),
  CHECK (total_finalidades = (finalidade IS NULL)),
  UNIQUE (id_municipio, ano, total_finalidades, finalidade)  -- chave do ETL; finalidade nula na linha de total
);

CREATE TABLE ouro.exposicao (             -- credito_ref × definicao, com medida e status
  id_municipio VARCHAR REFERENCES ouro.dim_municipio (id_municipio),
  ano SMALLINT, ano_prodes_ref INTEGER,
  finalidade VARCHAR, porte VARCHAR, tipo_instituicao VARCHAR,
  valor_nominal DECIMAL(38,2), valor_real_jul2024 DECIMAL(38,2),
  parcelas BIGINT, contratos BIGINT,
  definicao VARCHAR REFERENCES ouro.definicao (definicao),
  recente BOOLEAN, medida DOUBLE,
  status VARCHAR NOT NULL CHECK (status IN ('exposto', 'nao_exposto', 'sem_dado', 'fora_do_bioma')),
  PRIMARY KEY (id_municipio, ano, ano_prodes_ref, finalidade, porte, tipo_instituicao, definicao)
);

-- ---- Agregados que a ouro grava para o painel (mesmo contrato de chave do ETL) ----

CREATE TABLE ouro.cobertura (             -- quanto do crédito das 9 UFs entra no universo
  ano SMALLINT,                            -- nulo = período 2013–2023 inteiro
  dimensao VARCHAR NOT NULL CHECK (dimensao IN ('total', 'UF', 'fonte')),
  categoria VARCHAR NOT NULL,
  parcelas_9_ufs BIGINT, contratos_9_ufs BIGINT,
  parcelas_no_universo BIGINT, contratos_no_universo BIGINT,
  valor_9_ufs DECIMAL(38,2), valor_no_universo DECIMAL(38,2), valor_sem_municipio DECIMAL(38,2),
  cobertura_pct DOUBLE, sem_municipio_pct DOUBLE,
  UNIQUE (ano, dimensao, categoria)        -- UNIQUE e não PK porque ano aceita nulo
);

CREATE TABLE ouro.recortes (              -- exposição por finalidade, porte e tipo de instituição
  definicao VARCHAR NOT NULL REFERENCES ouro.definicao (definicao),
  ano SMALLINT,                            -- nulo = período inteiro
  dimensao VARCHAR NOT NULL CHECK (dimensao IN ('total', 'finalidade', 'porte', 'instituição')),
  categoria VARCHAR NOT NULL,
  parcelas BIGINT,
  valor_nominal DECIMAL(38,2), valor_exposto DECIMAL(38,2), valor_nao_exposto DECIMAL(38,2),
  valor_sem_dado DECIMAL(38,2), valor_fora_do_bioma DECIMAL(38,2),
  exposto_pct DOUBLE, sem_dado_pct DOUBLE, fora_do_bioma_pct DOUBLE,
  exposto_entre_classificaveis_pct DOUBLE,
  valor_9_ufs DECIMAL(38,2), cobertura_pct DOUBLE,
  UNIQUE (definicao, ano, dimensao, categoria)
);

CREATE TABLE ouro.sensibilidade (         -- exposição com outros limiares
  definicao VARCHAR REFERENCES ouro.definicao (definicao),
  unidade VARCHAR NOT NULL CHECK (unidade IN ('km2', 'km2_por_1000')),
  limiar DECIMAL(11,1),
  valor_nominal DECIMAL(38,2), valor_exposto DECIMAL(38,2), exposto_pct DOUBLE,
  PRIMARY KEY (definicao, limiar)
);

CREATE TABLE ouro.comparacao_cpi (        -- recorte 2020–2023 em R$ de jul/2024, para comparar com a CPI
  definicao VARCHAR PRIMARY KEY REFERENCES ouro.definicao (definicao),
  valor_real_jul2024 DECIMAL(38,2), valor_exposto_real_jul2024 DECIMAL(38,2),
  exposto_real_pct DOUBLE, exposto_nominal_pct DOUBLE, cobertura_real_pct DOUBLE
);
