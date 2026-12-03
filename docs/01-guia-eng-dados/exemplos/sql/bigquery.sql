-- Exemplos para a Base dos Dados no BigQuery (dialeto GoogleSQL).
-- Tabelas usadas pelo coletor do projeto (Coleta bronze/bronze_gcp.py):
--   basedosdados.br_bcb_sicor.operacao
--   basedosdados.br_bcb_sicor.recurso_publico_complemento_operacao
--   basedosdados.br_inpe_prodes.municipio_bioma
--   basedosdados.br_bd_diretorios_brasil.municipio
-- (confira os nomes no catálogo da Base dos Dados antes de rodar; podem mudar.)
--
-- REGRAS DE OURO (custo = bytes lidos, e a cota gratuita é limitada):
--   1. SEMPRE filtre por ano (o enunciado exige) e selecione só as colunas necessárias.
--   2. Rode primeiro em "dry run" (bq query --dry_run  ou  QueryJobConfig(dry_run=True)) e veja os bytes.
--   3. Use maximum_bytes_billed como trava de segurança.
--   4. SELECT * e LIMIT NÃO reduzem custo em tabelas colunares; filtro de partição/colunas, sim.

-- 1) Quanto uma consulta vai custar? (dry run no cliente Python)
--    cfg = bigquery.QueryJobConfig(dry_run=True, use_query_cache=False)
--    job = client.query(SQL, job_config=cfg);  print(job.total_bytes_processed / 1e9, "GB")

-- 2) Volume e valor por ano/UF (um ano por vez!)
SELECT ano_emissao, sigla_uf,
       COUNT(*)                         AS parcelas,
       SUM(valor_parcela_credito) / 1e9 AS valor_bi
FROM `basedosdados.br_bcb_sicor.operacao`
WHERE ano_emissao = 2023
GROUP BY ano_emissao, sigla_uf
ORDER BY valor_bi DESC;

-- 3) Operações com município (somente recursos públicos) — junção pela chave composta
SELECT o.ano_emissao, c.id_municipio, SUM(o.valor_parcela_credito) AS valor
FROM `basedosdados.br_bcb_sicor.operacao` o
JOIN `basedosdados.br_bcb_sicor.recurso_publico_complemento_operacao` c
  ON  c.ano_emissao         = o.ano_emissao
  AND c.id_referencia_bacen = o.id_referencia_bacen
  AND c.numero_ordem        = o.numero_ordem
WHERE o.ano_emissao = 2023
  AND c.ano_emissao = 2023            -- filtre os DOIS lados para limitar bytes
GROUP BY 1, 2;

-- 4) Prodes: incremento a partir do acumulado
SELECT ano, id_municipio, bioma,
       desmatado - LAG(desmatado) OVER (PARTITION BY id_municipio, bioma ORDER BY ano) AS incremento_km2
FROM `basedosdados.br_inpe_prodes.municipio_bioma`
WHERE ano BETWEEN 2010 AND 2023
  AND id_municipio IN (SELECT id_municipio
                       FROM `basedosdados.br_bd_diretorios_brasil.municipio`
                       WHERE amazonia_legal = 1);

-- 5) Municípios da Amazônia Legal (chave de junção: id_municipio, 7 dígitos, TEXTO)
SELECT id_municipio, nome, sigla_uf
FROM `basedosdados.br_bd_diretorios_brasil.municipio`
WHERE amazonia_legal = 1;
