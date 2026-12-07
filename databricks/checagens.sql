-- Mesmo ouro/checagens.sql, em Spark SQL (ANTI JOIN vira LEFT ANTI JOIN).
-- Execute na conexão de ouro.py, após ouro.sql. Cada linha devolvida é uma falha.
WITH prata_universo AS (
  SELECT count(*) AS parcelas, sum(valor_parcela_brl) AS valor
  FROM credito WHERE situacao_municipio = 'amazonia_legal'
    AND ano_emissao BETWEEN 2013 AND 2023 AND eh_termo_adesao_proagro IS NOT TRUE
), base AS (
  SELECT sum(parcelas) AS parcelas, sum(valor_nominal) AS valor
  FROM credito_mun_ano WHERE total_finalidades
), universo AS (
  SELECT sum(valor_nominal) AS valor, count(*) AS parcelas FROM credito_universo
)
SELECT '1: total da base difere da prata' AS falha
FROM prata_universo p, base b
WHERE p.valor IS DISTINCT FROM b.valor OR p.parcelas IS DISTINCT FROM b.parcelas
UNION ALL
SELECT '1: total desagregado por finalidade difere da prata'
FROM prata_universo p CROSS JOIN (
  SELECT sum(valor_nominal) valor, sum(parcelas) parcelas FROM credito_mun_ano WHERE NOT total_finalidades
) b WHERE p.valor IS DISTINCT FROM b.valor OR p.parcelas IS DISTINCT FROM b.parcelas
UNION ALL
SELECT '2: os quatro status não recompõem o universo em ' || d.definicao
FROM definicao d CROSS JOIN universo u LEFT JOIN (
  SELECT definicao, sum(valor_nominal) AS valor, sum(parcelas) AS parcelas,
         count(*) FILTER (WHERE status NOT IN ('exposto', 'nao_exposto', 'sem_dado', 'fora_do_bioma')
                         OR status IS NULL) AS status_invalidos
  FROM exposicao GROUP BY definicao
) e USING (definicao)
WHERE u.valor IS DISTINCT FROM e.valor OR u.parcelas IS DISTINCT FROM e.parcelas OR e.status_invalidos <> 0
UNION ALL
SELECT '3: chave duplicada na base município-ano'
FROM credito_mun_ano GROUP BY id_municipio, ano, total_finalidades, finalidade HAVING count(*) > 1
UNION ALL
SELECT '3: chave duplicada na base de exposição'
FROM exposicao GROUP BY definicao, id_municipio, ano, ano_prodes_ref, finalidade, porte, tipo_instituicao
HAVING count(*) > 1
UNION ALL
SELECT '4: município do universo ausente da dimensão: ' || coalesce(c.id_municipio, 'NULL')
FROM credito_universo c LEFT ANTI JOIN dim_municipio m USING (id_municipio)
GROUP BY c.id_municipio
UNION ALL
SELECT '5: ciclo Prodes inválido em ' || c.id_referencia_bacen || '/' || c.numero_ordem
FROM credito c WHERE c.situacao_municipio = 'amazonia_legal' AND c.eh_termo_adesao_proagro IS NOT TRUE
  AND (c.data_emissao IS NULL OR c.ano_prodes_emissao - 1 NOT BETWEEN 2012 AND 2023
  OR c.ano_prodes_emissao IS DISTINCT FROM year(c.data_emissao) + (month(c.data_emissao) >= 8)::INT
  OR make_date(c.ano_prodes_emissao - 1, 7, 31) >= c.data_emissao)
UNION ALL
SELECT '6: divergência da sensibilidade em ' || d.definicao
FROM definicao d
LEFT JOIN sensibilidade s ON s.definicao = d.definicao AND s.limiar = d.limiar
LEFT JOIN indicadores i ON i.definicao = d.definicao AND i.ano IS NULL AND i.dimensao = 'total'
WHERE d.recente AND (s.definicao IS NULL OR i.definicao IS NULL
                     OR s.valor_exposto IS DISTINCT FROM i.valor_exposto);
