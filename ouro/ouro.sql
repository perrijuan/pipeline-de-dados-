-- t é o ano Prodes mais recente cujo ciclo terminou antes da emissão.
CREATE TEMP TABLE definicao AS
SELECT * FROM (VALUES
  ('A-área',       1, 'km2_por_1000', 'todos',    1.0, true, true),
  ('A',            1, 'km2',          'todos',    1.0, true, false),
  ('B',            3, 'km2',          'todos',    1.0, true, false),
  ('A-Amz',        1, 'km2',          'Amazonia', 1.0, true, false),
  ('CPI-municipal',0, 'km2',          'todos',    1.0, false, false)
) AS t(definicao, janela_anos, unidade, bioma, limiar, recente, principal);

CREATE TEMP TABLE dim_municipio AS
SELECT m.id_municipio, m.nome_municipio, m.sigla_uf,
       COALESCE(p.tem_prodes, false) AS tem_prodes,
       COALESCE(p.tem_amazonia, false) AS tem_amazonia
FROM municipio m
LEFT JOIN (
  SELECT id_municipio, true AS tem_prodes, bool_or(bioma = 'Amazônia') AS tem_amazonia
  FROM desmatamento_bioma GROUP BY id_municipio
) p USING (id_municipio)
WHERE m.eh_amazonia_legal;

CREATE TEMP TABLE desmatamento_mun_ano AS
WITH anual AS (
  SELECT m.id_municipio, y.ano_prodes::INTEGER AS ano_prodes,
         d.area_total_km2 AS area_municipio_km2,
         CASE WHEN d.biomas_sem_incremento = 0 THEN d.incremento_km2 END AS incremento_1,
         a.incremento_km2 AS incremento_amazonia
  FROM dim_municipio m
  CROSS JOIN range(2009, 2024) y(ano_prodes)
  LEFT JOIN desmatamento d USING (id_municipio, ano_prodes)
  LEFT JOIN desmatamento_bioma a
    ON a.id_municipio = m.id_municipio AND a.ano_prodes = y.ano_prodes AND a.bioma = 'Amazônia'
)
SELECT *,
       CASE WHEN count(incremento_1) OVER tres = 3
            THEN sum(incremento_1) OVER tres END AS incremento_3,
       CASE WHEN count(incremento_1) FILTER (WHERE ano_prodes >= 2010) OVER historico = ano_prodes - 2009
              AND ano_prodes >= 2010
            THEN sum(incremento_1) FILTER (WHERE ano_prodes >= 2010) OVER historico END AS incremento_desde_2010
FROM anual
WINDOW tres AS (PARTITION BY id_municipio ORDER BY ano_prodes ROWS BETWEEN 2 PRECEDING AND CURRENT ROW),
       historico AS (PARTITION BY id_municipio ORDER BY ano_prodes ROWS UNBOUNDED PRECEDING);

CREATE TEMP TABLE credito_9_ufs AS
SELECT c.id_referencia_bacen, c.numero_ordem, c.id_municipio, c.sigla_uf,
       c.ano_emissao AS ano, c.ano_prodes_emissao - 1 AS ano_prodes_ref,
       c.mes_emissao, c.situacao_municipio,
       coalesce(e.finalidade, 'Sem classificação') AS finalidade,
       coalesce(ce.porte, 'Sem classificação') AS porte,
       coalesce(i.tipo_instituicao, 'Sem classificação') AS tipo_instituicao,
       c.id_fonte_recurso, coalesce(f.descricao, 'Sem classificação') AS fonte,
       c.valor_parcela_brl AS valor_nominal,
       round(c.valor_parcela_brl::DECIMAL(20,2) * ipca.fator_jul2024, 2)::DECIMAL(20,2) AS valor_real_jul2024
FROM credito c
LEFT JOIN empreendimento e USING (id_empreendimento)
LEFT JOIN categoria_emitente ce USING (id_categoria_emitente)
LEFT JOIN instituicao i USING (cnpj_basico_if)
LEFT JOIN fonte_recurso f USING (id_fonte_recurso)
LEFT JOIN ipca ON ipca.ano = c.ano_emissao AND ipca.mes = c.mes_emissao
WHERE c.ano_emissao BETWEEN 2013 AND 2023 AND c.eh_termo_adesao_proagro IS NOT TRUE;

CREATE TEMP VIEW credito_universo AS
SELECT * FROM credito_9_ufs WHERE situacao_municipio = 'amazonia_legal';

CREATE TEMP TABLE credito_ref AS
WITH celulas AS (
  SELECT id_municipio, ano, ano_prodes_ref, finalidade, porte, tipo_instituicao,
         sum(valor_nominal) AS valor_nominal, sum(valor_real_jul2024) AS valor_real_jul2024,
         count(*) AS parcelas, count(DISTINCT id_referencia_bacen) AS contratos
  FROM credito_universo GROUP BY ALL
)
SELECT c.*, m.nome_municipio, m.sigla_uf, m.tem_amazonia,
       d.area_municipio_km2, d.incremento_1, d.incremento_3,
       d.incremento_amazonia, d.incremento_desde_2010
FROM celulas c
JOIN dim_municipio m USING (id_municipio)
LEFT JOIN desmatamento_mun_ano d ON d.id_municipio = c.id_municipio AND d.ano_prodes = c.ano_prodes_ref;

-- Totais e finalidades calculados diretamente das parcelas para contar contratos distintos.
CREATE TEMP TABLE credito_mun_ano AS
WITH agregado AS (
  SELECT id_municipio, ano, finalidade, grouping(finalidade) = 1 AS total_finalidades,
         sum(valor_nominal) AS valor_nominal, sum(valor_real_jul2024) AS valor_real_jul2024,
         count(*) AS parcelas, count(DISTINCT id_referencia_bacen) AS contratos
  FROM credito_universo GROUP BY GROUPING SETS ((id_municipio, ano), (id_municipio, ano, finalidade))
), chaves AS (
  SELECT m.id_municipio, y.ano::SMALLINT ano, NULL::VARCHAR finalidade, true total_finalidades
  FROM dim_municipio m CROSS JOIN range(2013, 2024) y(ano)
  UNION ALL
  SELECT id_municipio, ano, finalidade, total_finalidades FROM agregado WHERE NOT total_finalidades
)
SELECT c.*, m.nome_municipio, m.sigla_uf,
       coalesce(a.valor_nominal, 0) AS valor_nominal,
       coalesce(a.valor_real_jul2024, 0) AS valor_real_jul2024,
       coalesce(a.parcelas, 0) AS parcelas, coalesce(a.contratos, 0) AS contratos,
       d.incremento_1 AS desmatamento_no_ano_km2,
       d.incremento_amazonia AS desmatamento_amazonia_no_ano_km2
FROM chaves c JOIN dim_municipio m USING (id_municipio)
LEFT JOIN agregado a ON a.id_municipio = c.id_municipio AND a.ano = c.ano
  AND a.total_finalidades = c.total_finalidades AND a.finalidade IS NOT DISTINCT FROM c.finalidade
LEFT JOIN desmatamento_mun_ano d ON d.id_municipio = c.id_municipio AND d.ano_prodes = c.ano;

CREATE TEMP MACRO medida(j, unidade, bioma, i1, i3, ia, ih, area) AS
  CASE j WHEN 0 THEN ih WHEN 3 THEN i3
  ELSE CASE WHEN bioma = 'Amazonia' THEN ia
            WHEN unidade = 'km2_por_1000' THEN 1000.0 * i1 / nullif(area, 0)
            ELSE i1 END END;

CREATE TEMP MACRO estado(fora, valor, limiar) AS CASE
  WHEN fora THEN 'fora_do_bioma' WHEN valor IS NULL THEN 'sem_dado'
  WHEN valor >= limiar THEN 'exposto' ELSE 'nao_exposto' END;

CREATE TEMP VIEW exposicao AS
SELECT c.id_municipio, c.ano, c.ano_prodes_ref, c.finalidade, c.porte, c.tipo_instituicao,
       c.valor_nominal, c.valor_real_jul2024, c.parcelas, c.contratos, d.definicao, d.recente,
       medida(d.janela_anos, d.unidade, d.bioma, incremento_1, incremento_3,
              incremento_amazonia, incremento_desde_2010, area_municipio_km2) AS medida,
       estado(d.bioma = 'Amazonia' AND c.area_municipio_km2 IS NOT NULL AND NOT c.tem_amazonia,
              medida, d.limiar) AS status
FROM credito_ref c CROSS JOIN definicao d;

CREATE TEMP MACRO pct(num, den) AS 100.0 * num / nullif(den, 0);

CREATE TEMP VIEW cobertura AS
SELECT ano, CASE WHEN grouping(sigla_uf) = 0 THEN 'UF'
                 WHEN grouping(fonte) = 0 THEN 'fonte' ELSE 'total' END AS dimensao,
       CASE WHEN grouping(sigla_uf) = 0 THEN sigla_uf
            WHEN grouping(fonte) = 0 THEN fonte ELSE 'Todas' END AS categoria,
       count(*) AS parcelas_9_ufs, count(DISTINCT id_referencia_bacen) AS contratos_9_ufs,
       count(*) FILTER (WHERE situacao_municipio = 'amazonia_legal') AS parcelas_no_universo,
       count(DISTINCT id_referencia_bacen) FILTER (WHERE situacao_municipio = 'amazonia_legal') AS contratos_no_universo,
       sum(valor_nominal) AS valor_9_ufs,
       coalesce(sum(valor_nominal) FILTER (WHERE situacao_municipio = 'amazonia_legal'), 0) AS valor_no_universo,
       coalesce(sum(valor_nominal) FILTER (WHERE situacao_municipio = 'sem_complemento'), 0) AS valor_sem_municipio,
       pct(valor_no_universo, valor_9_ufs) AS cobertura_pct,
       pct(valor_sem_municipio, valor_9_ufs) AS sem_municipio_pct
FROM credito_9_ufs GROUP BY GROUPING SETS ((), (ano), (sigla_uf), (ano, sigla_uf), (fonte), (ano, fonte));

CREATE TEMP VIEW indicadores AS
SELECT e.definicao, e.ano,
       CASE WHEN grouping(finalidade) = 0 THEN 'finalidade' WHEN grouping(porte) = 0 THEN 'porte'
            WHEN grouping(tipo_instituicao) = 0 THEN 'instituição' ELSE 'total' END AS dimensao,
       coalesce(finalidade, porte, tipo_instituicao, 'Todas') AS categoria,
       sum(e.parcelas)::BIGINT AS parcelas,
       sum(e.valor_nominal) AS valor_nominal,
       coalesce(sum(e.valor_nominal) FILTER (WHERE status = 'exposto'), 0) AS valor_exposto,
       coalesce(sum(e.valor_nominal) FILTER (WHERE status = 'nao_exposto'), 0) AS valor_nao_exposto,
       coalesce(sum(e.valor_nominal) FILTER (WHERE status = 'sem_dado'), 0) AS valor_sem_dado,
       coalesce(sum(e.valor_nominal) FILTER (WHERE status = 'fora_do_bioma'), 0) AS valor_fora_do_bioma,
       pct(valor_exposto, sum(valor_nominal)) AS exposto_pct,
       pct(valor_sem_dado, sum(valor_nominal)) AS sem_dado_pct,
       pct(valor_fora_do_bioma, sum(valor_nominal)) AS fora_do_bioma_pct,
       pct(valor_exposto, valor_exposto + valor_nao_exposto) AS exposto_entre_classificaveis_pct
FROM exposicao e WHERE recente
GROUP BY GROUPING SETS (
  (definicao, ano), (definicao, ano, finalidade), (definicao, ano, porte), (definicao, ano, tipo_instituicao),
  (definicao), (definicao, finalidade), (definicao, porte), (definicao, tipo_instituicao)
);

CREATE TEMP VIEW denominador_recortes AS
SELECT ano,
       CASE WHEN grouping(finalidade) = 0 THEN 'finalidade' WHEN grouping(porte) = 0 THEN 'porte'
            WHEN grouping(tipo_instituicao) = 0 THEN 'instituição' ELSE 'total' END AS dimensao,
       coalesce(finalidade, porte, tipo_instituicao, 'Todas') AS categoria,
       sum(valor_nominal) AS valor_9_ufs
FROM credito_9_ufs GROUP BY GROUPING SETS (
  (ano), (ano, finalidade), (ano, porte), (ano, tipo_instituicao),
  (), (finalidade), (porte), (tipo_instituicao)
);

CREATE TEMP VIEW recortes AS
SELECT a.*, b.valor_9_ufs, pct(a.valor_nominal, b.valor_9_ufs) AS cobertura_pct
FROM indicadores a JOIN denominador_recortes b
 ON a.ano IS NOT DISTINCT FROM b.ano AND a.dimensao = b.dimensao AND a.categoria = b.categoria;

CREATE TEMP VIEW sensibilidade AS
WITH grade AS (
  SELECT d.*, g.limiar AS limiar_grade
  FROM definicao d
  CROSS JOIN (VALUES (0.5), (1), (2), (5), (10), (25), (50)) g(limiar)
  WHERE d.recente AND (d.unidade <> 'km2_por_1000' OR g.limiar <= 10)
)
SELECT g.definicao, g.unidade, g.limiar_grade AS limiar, sum(c.valor_nominal) AS valor_nominal,
       coalesce(sum(c.valor_nominal) FILTER (
         WHERE NOT (g.bioma = 'Amazonia' AND NOT c.tem_amazonia)
         AND medida(g.janela_anos, g.unidade, g.bioma, incremento_1, incremento_3,
                    incremento_amazonia, incremento_desde_2010, area_municipio_km2) >= g.limiar_grade
       ), 0) AS valor_exposto,
       pct(valor_exposto, sum(valor_nominal)) AS exposto_pct
FROM credito_ref c CROSS JOIN grade g GROUP BY ALL;

CREATE TEMP VIEW comparacao_cpi AS
SELECT definicao, sum(valor_real_jul2024) AS valor_real_jul2024,
       coalesce(sum(valor_real_jul2024) FILTER (WHERE status = 'exposto'), 0) AS valor_exposto_real_jul2024,
       pct(valor_exposto_real_jul2024, sum(valor_real_jul2024)) AS exposto_real_pct,
       pct(coalesce(sum(valor_nominal) FILTER (WHERE status = 'exposto'), 0), sum(valor_nominal)) AS exposto_nominal_pct,
       pct(sum(valor_real_jul2024), (SELECT sum(valor_real_jul2024) FROM credito_9_ufs WHERE ano BETWEEN 2020 AND 2023))
         AS cobertura_real_pct
FROM exposicao WHERE ano BETWEEN 2020 AND 2023 GROUP BY definicao;
