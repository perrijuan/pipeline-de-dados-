-- Data marts da ouro em estrela. {OURO} = pasta da ouro. As views só leem a ouro checada.
-- dim: dimensões compartilhadas (mesmas chaves nas 3 marts, para os números baterem entre elas).
-- exposicao: risco da carteira e pesquisa (itens 1, 3 e 4 do case).
-- cobertura: universo e qualidade do dado (item 2).
-- referencia: CPI, série nominal × real, fronteira e concentração (itens 5 e 6).
-- Exposição é TERRITORIAL: o crédito conta como exposto quando o MUNICÍPIO passa o limiar.
-- Não diz que a operação ou o imóvel financiado desmatou.
CREATE SCHEMA IF NOT EXISTS dim;
CREATE SCHEMA IF NOT EXISTS exposicao;
CREATE SCHEMA IF NOT EXISTS cobertura;
CREATE SCHEMA IF NOT EXISTS referencia;

-- ===================== DIMENSÕES =====================
CREATE OR REPLACE VIEW dim.municipio AS
SELECT m.id_municipio, m.nome_municipio, m.sigla_uf, m.tem_prodes, m.tem_amazonia, a.area_municipio_km2
FROM '{OURO}/dim_municipio.parquet' m
LEFT JOIN (SELECT id_municipio, max(area_municipio_km2) area_municipio_km2
           FROM '{OURO}/desmatamento_mun_ano.parquet' GROUP BY 1) a USING (id_municipio);

CREATE OR REPLACE VIEW dim.ano AS
SELECT ano, CASE WHEN ano <= 2017 THEN '2013-2017' ELSE '2018-2023' END periodo, ano BETWEEN 2020 AND 2023 janela_cpi,
       avg(fator_jul2024) fator_medio_jul2024
FROM '{OURO}/ipca.parquet' WHERE ano BETWEEN 2013 AND 2023 GROUP BY ano;

CREATE OR REPLACE VIEW dim.definicao AS
SELECT *, CASE definicao
  WHEN 'A-área' THEN '≥ 1 km² por 1.000 km² de área no último ciclo Prodes (principal)'
  WHEN 'A' THEN '≥ 1 km² no último ciclo Prodes'
  WHEN 'A-Amz' THEN '≥ 1 km² no último ciclo, só bioma Amazônia'
  WHEN 'B' THEN '≥ 1 km² somado nos 3 últimos ciclos'
  WHEN 'CPI-municipal' THEN 'Desmatamento acumulado desde 2010 (aproximação municipal da CPI)' END descricao
FROM '{OURO}/definicao.parquet';

CREATE OR REPLACE VIEW dim.categoria AS
SELECT DISTINCT 'finalidade' dimensao, finalidade categoria FROM '{OURO}/credito_ref.parquet'
UNION SELECT DISTINCT 'porte', porte FROM '{OURO}/credito_ref.parquet'
UNION SELECT DISTINCT 'instituicao', tipo_instituicao FROM '{OURO}/credito_ref.parquet';

CREATE OR REPLACE VIEW dim.universo AS
SELECT 'Sicor, crédito rural com município identificado (recursos equalizados e fundos constitucionais), '
    || 'municípios da Amazônia Legal, 2013–2023' universo,
       (SELECT cobertura_ouro_pct FROM read_csv('{OURO}/conciliacao/ano.csv', header = true) WHERE ano IS NULL) cobertura_mdcr_pct;

-- ===================== MART 1: EXPOSICAO =====================
-- Fato base: município × ano × definição × ciclo Prodes de referência, com qualidade em cada linha.
-- O ciclo entra na chave porque o crédito de jan–jul e o de ago–dez do mesmo ano usam ciclos diferentes.
CREATE OR REPLACE VIEW exposicao.fato_municipio_ano AS
WITH e AS (
  SELECT x.id_municipio, x.ano, x.definicao, x.ano_prodes_ref,
         sum(valor_nominal) valor_nominal, sum(valor_real_jul2024) valor_real_jul2024, sum(contratos) contratos,
         coalesce(sum(valor_nominal) FILTER (WHERE status = 'exposto'), 0) valor_exposto,
         coalesce(sum(valor_real_jul2024) FILTER (WHERE status = 'exposto'), 0) valor_exposto_real_jul2024,
         coalesce(sum(valor_nominal) FILTER (WHERE status = 'nao_exposto'), 0) valor_nao_exposto,
         coalesce(sum(valor_nominal) FILTER (WHERE status = 'fora_do_bioma'), 0) valor_fora_do_bioma
  FROM '{OURO}/exposicao.parquet' x GROUP BY ALL)
SELECT e.id_municipio, e.ano, e.definicao, e.ano_prodes_ref, e.valor_nominal, e.valor_real_jul2024,
       e.valor_exposto, e.valor_exposto_real_jul2024, e.valor_nao_exposto, e.valor_fora_do_bioma,
       e.contratos, round(100 * e.valor_exposto / nullif(e.valor_nominal, 0), 2) exposto_pct,
       CASE WHEN d.id_municipio IS NULL THEN 'sem_dado' WHEN d.incremento_1 = 0 THEN 'zero' ELSE 'positivo' END prodes_situacao,
       d.incremento_1 desmatamento_ciclo_km2,
       e.valor_fora_do_bioma > 0 tem_fora_do_bioma,
       c.cobertura_pct cobertura_mdcr_pct
FROM e
LEFT JOIN '{OURO}/desmatamento_mun_ano.parquet' d ON d.id_municipio = e.id_municipio AND d.ano_prodes = e.ano_prodes_ref
LEFT JOIN (SELECT id_municipio::VARCHAR id_municipio, ano, cobertura_pct
           FROM read_csv('{OURO}/conciliacao/mun_ano.csv', header = true)) c
       ON c.id_municipio = e.id_municipio AND c.ano = e.ano;

-- Recortes: definição × ano × dimensão × categoria, nominal e real. Cada dimensão soma o total (sem cruzar dimensões).
CREATE OR REPLACE VIEW exposicao.recortes AS
WITH x AS (SELECT *, CASE status WHEN 'exposto' THEN valor_nominal ELSE 0 END vexp,
                     CASE status WHEN 'exposto' THEN valor_real_jul2024 ELSE 0 END vexp_real
           FROM '{OURO}/exposicao.parquet'),
g AS (
  SELECT definicao, ano, 'finalidade' dimensao, finalidade categoria, sum(valor_nominal) vn, sum(valor_real_jul2024) vr, sum(vexp) ve, sum(vexp_real) ver FROM x GROUP BY ALL
  UNION ALL SELECT definicao, ano, 'porte', porte, sum(valor_nominal), sum(valor_real_jul2024), sum(vexp), sum(vexp_real) FROM x GROUP BY ALL
  UNION ALL SELECT definicao, ano, 'instituicao', tipo_instituicao, sum(valor_nominal), sum(valor_real_jul2024), sum(vexp), sum(vexp_real) FROM x GROUP BY ALL)
SELECT definicao, ano, dimensao, categoria, vn valor_nominal, vr valor_real_jul2024, ve valor_exposto,
       ver valor_exposto_real_jul2024, round(100 * ve / nullif(vn, 0), 2) exposto_pct,
       round(100 * vn / sum(vn) OVER (PARTITION BY definicao, ano, dimensao), 2) participacao_pct
FROM g;

-- Curva de sensibilidade: % exposto conforme o limiar.
CREATE OR REPLACE VIEW exposicao.sensibilidade AS
SELECT definicao, unidade, limiar, valor_nominal, valor_exposto, exposto_pct FROM '{OURO}/sensibilidade.parquet';

-- ===================== MART 2: COBERTURA =====================
CREATE OR REPLACE VIEW cobertura.uf_ano AS
SELECT * FROM read_csv('{OURO}/conciliacao/uf_ano.csv', header = true);

CREATE OR REPLACE VIEW cobertura.fonte AS
SELECT * FROM read_csv('{OURO}/conciliacao/fonte.csv', header = true);

CREATE OR REPLACE VIEW cobertura.municipio_ano AS
SELECT id_municipio::VARCHAR id_municipio, ano, mdcr valor_mdcr, ouro valor_nominal, perda_cobertura, cobertura_pct,
       ouro > mdcr + 1 ouro_acima_mdcr
FROM read_csv('{OURO}/conciliacao/mun_ano.csv', header = true);

-- Qualidade por ano: quanto do valor cai em cada situação do Prodes e fora do bioma (definição principal).
CREATE OR REPLACE VIEW cobertura.qualidade_ano AS
SELECT ano, count(*) celulas,
       count(*) FILTER (WHERE prodes_situacao = 'sem_dado') celulas_sem_dado_prodes,
       count(*) FILTER (WHERE prodes_situacao = 'zero') celulas_desmatamento_zero,
       sum(valor_nominal) valor_nominal,
       coalesce(sum(valor_nominal) FILTER (WHERE prodes_situacao = 'sem_dado'), 0) valor_sem_dado_prodes,
       coalesce(sum(valor_nominal) FILTER (WHERE prodes_situacao = 'zero'), 0) valor_desmatamento_zero,
       sum(valor_fora_do_bioma) valor_fora_do_bioma,
       count(*) FILTER (WHERE cobertura_mdcr_pct IS NULL) celulas_sem_mdcr
FROM exposicao.fato_municipio_ano WHERE definicao = 'A-área' GROUP BY ano;

-- ===================== MART 3: REFERENCIA =====================
CREATE OR REPLACE VIEW referencia.serie_anual AS
SELECT ano, definicao, sum(valor_nominal) valor_nominal, sum(valor_real_jul2024) valor_real_jul2024,
       sum(valor_exposto) valor_exposto, sum(valor_exposto_real_jul2024) valor_exposto_real_jul2024,
       round(100 * sum(valor_exposto) / nullif(sum(valor_nominal), 0), 2) exposto_pct,
       round(100 * sum(valor_exposto_real_jul2024) / nullif(sum(valor_real_jul2024), 0), 2) exposto_real_pct
FROM exposicao.fato_municipio_ano GROUP BY ano, definicao;

CREATE OR REPLACE VIEW referencia.comparacao_cpi AS
SELECT * FROM '{OURO}/comparacao_cpi.parquet';

-- Fronteira: R$ exposto (real, jul/2024) por município, 2013–2017 × 2018–2023, por definição.
CREATE OR REPLACE VIEW referencia.fronteira AS
SELECT id_municipio, definicao,
       sum(valor_exposto_real_jul2024) FILTER (WHERE ano <= 2017) exposto_real_2013_2017,
       sum(valor_exposto_real_jul2024) FILTER (WHERE ano >= 2018) exposto_real_2018_2023,
       coalesce(sum(valor_exposto_real_jul2024) FILTER (WHERE ano >= 2018), 0)
         - coalesce(sum(valor_exposto_real_jul2024) FILTER (WHERE ano <= 2017), 0) variacao_real
FROM exposicao.fato_municipio_ano GROUP BY id_municipio, definicao;

-- Concentração: participação dos 10 e dos 50 maiores municípios no crédito de cada ano.
CREATE OR REPLACE VIEW referencia.concentracao AS
WITH m AS (SELECT ano, id_municipio, sum(valor_nominal) valor_nominal
           FROM exposicao.fato_municipio_ano WHERE definicao = 'A-área' GROUP BY ALL),
r AS (SELECT ano, valor_nominal, row_number() OVER (PARTITION BY ano ORDER BY valor_nominal DESC) pos FROM m)
SELECT ano, round(100 * sum(valor_nominal) FILTER (WHERE pos <= 10) / sum(valor_nominal), 2) top10_pct,
       round(100 * sum(valor_nominal) FILTER (WHERE pos <= 50) / sum(valor_nominal), 2) top50_pct
FROM r GROUP BY ano;
