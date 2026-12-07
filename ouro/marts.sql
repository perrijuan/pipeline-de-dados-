-- Data marts da ouro: views prontas para três áreas de analistas. {OURO} = pasta da ouro.
-- Cada view lê só a ouro já checada; nada é recalculado fora das regras de ouro.sql.
CREATE SCHEMA IF NOT EXISTS risco;
CREATE SCHEMA IF NOT EXISTS territorio;
CREATE SCHEMA IF NOT EXISTS politicas;

-- ============ 1. RISCO SOCIOAMBIENTAL DO CRÉDITO (instituições, produtos, carteiras) ============
-- Exposição por ano, definição e recorte (total, finalidade, porte, tipo de instituição).
CREATE OR REPLACE VIEW risco.exposicao_recortes AS
SELECT definicao, d.principal, ano, dimensao, categoria, parcelas, valor_nominal, valor_exposto,
       valor_nao_exposto, valor_sem_dado, valor_fora_do_bioma, exposto_pct, cobertura_pct
FROM '{OURO}/recortes.parquet' JOIN '{OURO}/definicao.parquet' d USING (definicao)
WHERE ano IS NOT NULL;

-- Município × ano × definição: quanto do crédito do município está exposto.
CREATE OR REPLACE VIEW risco.exposicao_municipio AS
SELECT id_municipio, any_value(nome_municipio) nome_municipio, any_value(sigla_uf) sigla_uf, ano, definicao,
       sum(valor_nominal) valor_nominal, sum(valor_real_jul2024) valor_real_jul2024,
       sum(valor_nominal) FILTER (WHERE status = 'exposto') valor_exposto,
       round(100 * coalesce(sum(valor_nominal) FILTER (WHERE status = 'exposto'), 0) / nullif(sum(valor_nominal), 0), 2) exposto_pct,
       sum(contratos) contratos
FROM '{OURO}/exposicao.parquet' JOIN '{OURO}/dim_municipio.parquet' USING (id_municipio)
GROUP BY id_municipio, ano, definicao;

-- Quanto o resultado depende do limiar escolhido (robustez da definição).
CREATE OR REPLACE VIEW risco.sensibilidade AS
SELECT * FROM '{OURO}/sensibilidade.parquet';

-- ============ 2. MONITORAMENTO TERRITORIAL (municípios, UFs, fronteira do desmatamento) ============
-- Município × ano: crédito total, valor real e desmatamento do ciclo Prodes.
CREATE OR REPLACE VIEW territorio.municipio_ano AS
SELECT c.id_municipio, c.nome_municipio, c.sigla_uf, c.ano, c.valor_nominal, c.valor_real_jul2024,
       c.contratos, c.desmatamento_no_ano_km2, c.desmatamento_amazonia_no_ano_km2,
       m.tem_amazonia, d.area_municipio_km2,
       round(1000 * c.desmatamento_no_ano_km2 / nullif(d.area_municipio_km2, 0), 4) desmatamento_por_1000km2
FROM '{OURO}/credito_mun_ano.parquet' c
JOIN '{OURO}/dim_municipio.parquet' m USING (id_municipio)
LEFT JOIN '{OURO}/desmatamento_mun_ano.parquet' d ON d.id_municipio = c.id_municipio AND d.ano_prodes = c.ano
WHERE c.total_finalidades;

-- UF × ano: crédito, desmatamento e exposição pela definição principal.
CREATE OR REPLACE VIEW territorio.uf_ano AS
WITH e AS (SELECT sigla_uf, ano, sum(valor_exposto) valor_exposto FROM risco.exposicao_municipio
           WHERE definicao = 'A-área' GROUP BY ALL)
SELECT sigla_uf, ano, count(*) municipios, sum(valor_nominal) valor_nominal, sum(valor_real_jul2024) valor_real_jul2024,
       sum(desmatamento_no_ano_km2) desmatamento_km2, e.valor_exposto,
       round(100 * e.valor_exposto / nullif(sum(valor_nominal), 0), 2) exposto_pct
FROM territorio.municipio_ano LEFT JOIN e USING (sigla_uf, ano) GROUP BY sigla_uf, ano, e.valor_exposto;

-- Fronteira: município em 2013–2017 contra 2018–2023, definição principal.
CREATE OR REPLACE VIEW territorio.fronteira AS
SELECT id_municipio, any_value(nome_municipio) nome_municipio, any_value(sigla_uf) sigla_uf,
       coalesce(sum(valor_exposto) FILTER (WHERE ano <= 2017), 0) exposto_2013_2017,
       coalesce(sum(valor_exposto) FILTER (WHERE ano >= 2018), 0) exposto_2018_2023,
       coalesce(sum(valor_exposto) FILTER (WHERE ano >= 2018), 0) - coalesce(sum(valor_exposto) FILTER (WHERE ano <= 2017), 0) variacao
FROM risco.exposicao_municipio WHERE definicao = 'A-área' GROUP BY id_municipio;

-- ============ 3. PESQUISA E POLÍTICAS PÚBLICAS (universo, cobertura, comparação, valores reais) ============
-- Cobertura da ouro frente à MDCR do BCB, por UF e ano (conciliacao/uf_ano.csv).
CREATE OR REPLACE VIEW politicas.cobertura_mdcr AS
SELECT * FROM read_csv('{OURO}/conciliacao/uf_ano.csv', header = true);

-- Cobertura por fonte de recurso (o que a ouro deixa de fora e por quê).
CREATE OR REPLACE VIEW politicas.cobertura_fonte AS
SELECT * FROM read_csv('{OURO}/conciliacao/fonte.csv', header = true);

-- Série anual em R$ nominais e reais (IPCA, jul/2024) com a exposição de cada definição.
CREATE OR REPLACE VIEW politicas.serie_anual AS
SELECT ano, definicao, sum(valor_nominal) valor_nominal, sum(valor_real_jul2024) valor_real_jul2024,
       sum(valor_exposto) valor_exposto, round(100 * sum(valor_exposto) / nullif(sum(valor_nominal), 0), 2) exposto_pct
FROM risco.exposicao_municipio GROUP BY ano, definicao;

-- Comparação com a CPI (2020–2023, R$ de jul/2024).
CREATE OR REPLACE VIEW politicas.comparacao_cpi AS
SELECT * FROM '{OURO}/comparacao_cpi.parquet';
