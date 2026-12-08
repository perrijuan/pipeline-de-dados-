# Databricks notebook source
# MAGIC %md
# MAGIC # Prata
# MAGIC Mesmo `etl/prata/prata.py`: lê a bronze e entrega tabelas tipadas, com nomes padronizados e uma linha por chave.
# MAGIC Nada some: cada linha vai para `prata_<tabela>` ou para `quarentena_<tabela>`, com o motivo.
# MAGIC Não agrega nem decide regra do case: isso é ouro. Se uma checagem falhar, o notebook falha e o job para.

# COMMAND ----------

from pyspark.sql import functions as F

from check import checar, checar_nulos, checar_tipos, falhou, parar_se_falhou, reconciliar, resultados, um_valor_por_chave, unico
from config import preparar, rodar_sql

preparar(spark)
UFS = "('AC','AM','AP','MA','MT','PA','RO','RR','TO')"  # os 9 estados com território na Amazônia Legal
PERIODO = "ano_emissao BETWEEN 2013 AND 2023"  # recorte do case: o que fica fora é contado, não é erro
DATA_BCB = "'dd/MM/yyyy'"  # formato das datas nas tabelas de códigos do BCB

# As macros da prata, como funções SQL do Spark
FUNCOES = r"""
CREATE OR REPLACE TEMPORARY FUNCTION txt(x STRING) RETURNS STRING
  RETURN nullif(regexp_replace(trim(x), '\\s+', ' '), '');  -- espaços limpos, vazio vira NULL
CREATE OR REPLACE TEMPORARY FUNCTION cod(x STRING, n INT) RETURNS STRING
  RETURN CASE WHEN length(txt(x)) < n THEN lpad(txt(x), n, '0') ELSE txt(x) END;  -- zeros à esquerda, nunca corta
CREATE OR REPLACE TEMPORARY FUNCTION norm(x STRING) RETURNS STRING
  RETURN lower(translate(txt(x), 'ÁÀÂÃÄÉÈÊËÍÌÎÏÓÒÔÕÖÚÙÛÜÇáàâãäéèêëíìîïóòôõöúùûüç',
                                 'AAAAAEEEEIIIIOOOOOUUUUCaaaaaeeeeiiiiooooouuuuc'));  -- para comparar e juntar por nome
CREATE OR REPLACE TEMPORARY FUNCTION dt(x STRING, fmt STRING) RETURNS DATE
  RETURN CASE WHEN year(try_to_timestamp(txt(x), fmt)) BETWEEN 1990 AND 2030 THEN to_date(try_to_timestamp(txt(x), fmt)) END;
CREATE OR REPLACE TEMPORARY FUNCTION dia(x STRING) RETURNS DATE
  RETURN CASE WHEN year(try_cast(x AS DATE)) >= 1900 THEN try_cast(x AS DATE) END;  -- 0001-12-29 e afins são sentinela
"""

# COMMAND ----------

# --- contrato: coluna -> (tipo, nulos, regra). nulos = "nunca", teto em fração ou "esperado" ---
V, DIN, KM2 = "string", "decimal(18,2)", "decimal(12,4)"
DATAS_BCB = {"data_inicio": ("date", "esperado", "dd/mm/aaaa"), "data_fim": ("date", "esperado", "dd/mm/aaaa; 31/12/2099 (em vigor) vira NULL")}
LINHAGEM = {"_arquivo": (V, "nunca", "arquivo da inserção"), "_lote": (V, "nunca", "lote da carga na bronze")}
bcb = lambda t, cols: f"SELECT {cols}, dt(data_inicio, {DATA_BCB}) data_inicio, dt(data_fim, {DATA_BCB}) data_fim, _arquivo, _lote FROM {t}"

TABELAS = {  # nome: (SQL, chave, colunas, origem para a reconciliação de linhas). A ordem importa: dimensões antes do crédito.
"municipio": (f"""SELECT cod(id_municipio, 7) id_municipio, txt(nome) nome_municipio, norm(nome) nome_municipio_norm,
        upper(txt(sigla_uf)) sigla_uf, txt(id_municipio_bcb) id_municipio_bcb, coalesce(amazonia_legal = 1, false) eh_amazonia_legal, _arquivo, _lote
    FROM ibge_municipio WHERE upper(txt(sigla_uf)) IN {UFS}""",
    ["id_municipio"], {"id_municipio": (V, "nunca", "IBGE, 7 dígitos"), "nome_municipio": (V, "nunca", "txt"),
        "nome_municipio_norm": (V, "nunca", "minúsculas sem acento, para juntar por nome"), "sigla_uf": (V, "nunca", "só as 9 UFs"),
        "id_municipio_bcb": (V, "esperado", "código do BCB, para cruzar com MDCR e Estban"),
        "eh_amazonia_legal": ("boolean", "nunca", "marcação; a prata não filtra")},
    f"ibge_municipio WHERE upper(txt(sigla_uf)) IN {UFS}"),
# Prodes: o incremento é calculado dentro de cada bioma (um bioma que some num ano não vira desmatamento)
"desmatamento_bioma": (f"""SELECT cod(id_municipio, 7) id_municipio, txt(bioma) bioma, ano::SMALLINT ano_prodes,
        area_total::{KM2} area_total_km2, desmatado::{KM2} desmatado_acumulado_km2,
        (desmatado::{KM2} - lag(desmatado::{KM2}) OVER (PARTITION BY id_municipio, bioma ORDER BY ano))::{KM2} incremento_km2, _arquivo, _lote
    FROM prodes_municipio_bioma""",
    ["id_municipio", "bioma", "ano_prodes"], {"id_municipio": (V, "nunca", "7 dígitos"), "bioma": (V, "nunca", "txt"),
        "ano_prodes": ("smallint", "nunca", "ano Prodes (agosto a julho)"), "area_total_km2": (KM2, "esperado", "área do município no bioma"),
        "desmatado_acumulado_km2": (KM2, "nunca", "acumulado até o ano"),
        "incremento_km2": (KM2, "esperado", "acumulado menos o do ano anterior, no mesmo bioma; NULL no 1º ano")},
    "prodes_municipio_bioma"),
"desmatamento": ("""SELECT id_municipio, ano_prodes, sum(area_total_km2)::DECIMAL(14,4) area_total_km2,
        sum(desmatado_acumulado_km2)::DECIMAL(14,4) desmatado_acumulado_km2, sum(incremento_km2)::DECIMAL(14,4) incremento_km2,
        CAST(count(*) FILTER (WHERE incremento_km2 IS NULL) AS INT) biomas_sem_incremento, min(_arquivo) _arquivo, min(_lote) _lote
    FROM desmatamento_bioma GROUP BY id_municipio, ano_prodes""",
    ["id_municipio", "ano_prodes"], {"id_municipio": (V, "nunca", "7 dígitos"), "ano_prodes": ("smallint", "nunca", "ano Prodes"),
        "area_total_km2": ("decimal(14,4)", "esperado", "soma dos biomas"), "desmatado_acumulado_km2": ("decimal(14,4)", "nunca", "soma dos biomas"),
        "incremento_km2": ("decimal(14,4)", "esperado", "soma dos incrementos por bioma, não diferença da soma"),
        "biomas_sem_incremento": ("int", "nunca", "biomas sem ano anterior naquele ano")},
    "(SELECT DISTINCT id_municipio, ano FROM prodes_municipio_bioma)"),
"empreendimento": (bcb("bcb_empreendimento", "txt(codigo) id_empreendimento, txt(finalidade) finalidade, txt(atividade) atividade, "
        "txt(modalidade) modalidade, txt(produto) produto"),
    ["id_empreendimento"], {"id_empreendimento": (V, "nunca", "#CODIGO"), **{c: (V, "esperado", "txt") for c in
        ("finalidade", "atividade", "modalidade", "produto")}, **DATAS_BCB}, "bcb_empreendimento"),
"categoria_emitente": (bcb("bcb_categoria_emitente", "txt(codigo) id_categoria_emitente, txt(descricao) descricao, "
        "CASE WHEN norm(descricao) LIKE 'pequeno%' THEN 'pequeno' WHEN norm(descricao) LIKE 'medio%' THEN 'medio' "
        "WHEN norm(descricao) LIKE 'grande%' THEN 'grande' ELSE 'outro' END porte"),
    ["id_categoria_emitente"], {"id_categoria_emitente": (V, "nunca", "#CODIGO"), "descricao": (V, "nunca", "txt"),
        "porte": (V, "nunca", "pequeno, medio, grande ou outro (repasse a cooperativa, todas as categorias)"), **DATAS_BCB},
    "bcb_categoria_emitente"),
# tipo_instituicao sai dos valores medidos de SEGMENTO_IF (cooperativa de crédito, banco privado/público/cooperativo, desenvolvimento, financeira)
"instituicao": ("""SELECT cod(cnpj_if, 8) cnpj_basico_if, txt(nome_if) nome_if, txt(segmento_if) segmento_if,
        CASE WHEN norm(segmento_if) LIKE '%cooperativ%' THEN 'cooperativa'
             WHEN norm(segmento_if) = 'banco publico' OR norm(segmento_if) LIKE 'banco de desenvolvimento%' THEN 'publico'
             WHEN norm(segmento_if) = 'banco privado' THEN 'privado'
             WHEN norm(segmento_if) LIKE 'sociedade de credito%' THEN 'financeira'
             WHEN txt(segmento_if) IS NULL THEN 'sem_segmento' ELSE 'outro' END tipo_instituicao, _arquivo, _lote
    FROM bcb_instituicao""",
    ["cnpj_basico_if"], {"cnpj_basico_if": (V, "nunca", "8 dígitos"), "nome_if": (V, "nunca", "txt"),
        "segmento_if": (V, "esperado", "como veio do BCB"), "tipo_instituicao": (V, "nunca", "categoria a partir do segmento")},
    "bcb_instituicao"),
"fonte_recurso": (bcb("bcb_fonte_recurso", "txt(codigo) id_fonte_recurso, txt(descricao) descricao"),
    ["id_fonte_recurso"], {"id_fonte_recurso": (V, "nunca", "4 dígitos"), "descricao": (V, "nunca", "txt"), **DATAS_BCB},
    "bcb_fonte_recurso"),
"programa": (bcb("bcb_programa", "txt(codigo) id_programa, txt(descricao) descricao, txt(financiamento) financiamento"),
    ["id_programa"], {"id_programa": (V, "nunca", "4 dígitos"), "descricao": (V, "nunca", "txt"),
        "financiamento": (V, "esperado", "txt"), **DATAS_BCB}, "bcb_programa"),
# Sicor: 1 linha por parcela. O complemento é reduzido à chave da parcela antes da junção (enriquecimento 1 para 1).
"credito": (f"""WITH op AS (
        SELECT txt(id_referencia_bacen) id_referencia_bacen, txt(numero_ordem) numero_ordem, ano_emissao::SMALLINT ano_emissao,
               mes_emissao::TINYINT mes_emissao, data_emissao::DATE data_emissao, upper(txt(sigla_uf)) sigla_uf,
               txt(id_empreendimento) id_empreendimento, txt(id_categoria_emitente) id_categoria_emitente,
               cod(id_programa, 4) id_programa, cod(id_fonte_recurso, 4) id_fonte_recurso, txt(id_tipo_seguro) id_tipo_seguro,
               cod(id_instrumento_credito, 2) id_instrumento_credito, cod(cnpj_basico_instituicao_financeira, 8) cnpj_basico_if,
               valor_parcela_credito::{DIN} valor_parcela_brl,
               dia(data_inicio_plantio) data_inicio_plantio, dia(data_fim_colheita) data_fim_colheita, _arquivo, _lote
        FROM sicor_operacao WHERE {PERIODO}),
    comp AS (SELECT txt(id_referencia_bacen) id_referencia_bacen, txt(numero_ordem) numero_ordem, ano_emissao::SMALLINT ano_emissao,
               min(cod(id_municipio, 7)) id_municipio FROM sicor_complemento GROUP BY 1, 2, 3)
    SELECT op.*, c.id_municipio,
        CASE WHEN c.id_municipio IS NULL THEN 'sem_complemento' WHEN m.eh_amazonia_legal THEN 'amazonia_legal'
             ELSE 'fora_amazonia_legal' END situacao_municipio,
        op.id_instrumento_credito = '99' eh_termo_adesao_proagro,
        (op.ano_emissao + CAST(op.mes_emissao >= 8 AS INT))::INT ano_prodes_emissao,
        CASE WHEN op.valor_parcela_brl IS NULL OR op.valor_parcela_brl < 0 THEN 'valor_invalido'
             WHEN op.sigla_uf IS NULL OR op.sigla_uf NOT IN {UFS} THEN 'uf_fora_do_recorte'
             WHEN NOT op.cnpj_basico_if RLIKE '^[0-9]{{8}}$' OR NOT c.id_municipio RLIKE '^[0-9]{{7}}$' THEN 'formato_invalido'
        END motivo_quarentena
    FROM op LEFT JOIN comp c USING (id_referencia_bacen, numero_ordem, ano_emissao) LEFT JOIN municipio m ON m.id_municipio = c.id_municipio""",
    ["id_referencia_bacen", "numero_ordem", "ano_emissao"], {
        "id_referencia_bacen": (V, "nunca", "txt; com numero_ordem e ano_emissao forma a chave"), "numero_ordem": (V, "nunca", "txt"),
        "ano_emissao": ("smallint", "nunca", "2013 a 2023"), "mes_emissao": ("tinyint", "nunca", "1 a 12"),
        "data_emissao": ("date", "nunca", "como veio"), "ano_prodes_emissao": ("int", "nunca", "ano + 1 se o mês é agosto ou depois"),
        "sigla_uf": (V, "nunca", "maiúsculas; fora das 9 UFs vai para a quarentena"),
        "id_municipio": (V, 0.40, "do complemento, 7 dígitos; um por parcela (teto inicial de nulos: 40%)"),
        "situacao_municipio": (V, "nunca", "amazonia_legal, fora_amazonia_legal ou sem_complemento"),
        "id_empreendimento": (V, 0.01, "finalidade; descrição em empreendimento"),
        "id_categoria_emitente": (V, 0.01, "porte; descrição em categoria_emitente"),
        "id_programa": (V, 0.05, "4 dígitos; descrição em programa"), "id_fonte_recurso": (V, 0.01, "4 dígitos; descrição em fonte_recurso"),
        "id_tipo_seguro": (V, "esperado", "txt; vazio vira NULL"), "id_instrumento_credito": (V, "nunca", "2 dígitos"),
        "eh_termo_adesao_proagro": ("boolean", "nunca", "instrumento 99; a ouro filtra"),
        "cnpj_basico_if": (V, "nunca", "8 dígitos; descrição em instituicao"),
        "valor_parcela_brl": (DIN, "nunca", "nulo ou negativo vai para a quarentena"),
        "data_inicio_plantio": ("date", "esperado", "ano antes de 1900 vira NULL"), "data_fim_colheita": ("date", "esperado", "idem")},
    f"sicor_operacao WHERE {PERIODO}"),
# MDCR (BCB): agregado oficial por município e mês, usado na conciliação da ouro. Linhas com a mesma chave são somadas.
"mdcr": (f"""SELECT upper(txt(nomeuf)) sigla_uf, cod(codmunicibge, 7) id_municipio, anoemissao::SMALLINT ano, mesemissao::SMALLINT mes,
        txt(cdprograma) id_programa, txt(cdsubprograma) id_subprograma, txt(cdfonterecurso) id_fonte_recurso, txt(atividade) atividade,
        sum(vlcusteio::{DIN})::{DIN} valor_custeio, sum(vlinvestimento::{DIN})::{DIN} valor_investimento,
        sum(vlcomercializacao::{DIN})::{DIN} valor_comercializacao, sum(vlindustrializacao::{DIN})::{DIN} valor_industrializacao,
        sum(vlcusteio::{DIN} + vlinvestimento::{DIN} + vlcomercializacao::{DIN} + vlindustrializacao::{DIN})::{DIN} valor,
        any_value(_arquivo) _arquivo, any_value(_lote) _lote
    FROM bcb_mdcr GROUP BY ALL""",
    ["sigla_uf", "id_municipio", "ano", "mes", "id_programa", "id_subprograma", "id_fonte_recurso", "atividade"],
    {"sigla_uf": (V, "nunca", "só as 9 UFs"), "id_municipio": (V, "nunca", "IBGE, 7 dígitos"),
        "ano": ("smallint", "nunca", "ano de emissão"), "mes": ("smallint", "nunca", "mês de emissão"),
        "id_programa": (V, "nunca", "código do BCB"), "id_subprograma": (V, "nunca", "código do BCB"),
        "id_fonte_recurso": (V, "nunca", "código do BCB"), "atividade": (V, "nunca", "1 agrícola, 2 pecuária"),
        "valor_custeio": (DIN, "nunca", "R$ nominal"), "valor_investimento": (DIN, "nunca", "R$ nominal"),
        "valor_comercializacao": (DIN, "nunca", "R$ nominal"), "valor_industrializacao": (DIN, "nunca", "R$ nominal"),
        "valor": (DIN, "nunca", "soma das quatro finalidades")},
    "(SELECT DISTINCT nomeuf, codmunicibge, anoemissao, mesemissao, cdprograma, cdsubprograma, cdfonterecurso, atividade FROM bcb_mdcr) d"),
}
for _, _, colunas, _ in TABELAS.values():
    colunas.update(LINHAGEM)

# COMMAND ----------

# Bronze -> uma view por tabela, com o nome de origem e o _lote da carga (linhagem)
for linha in spark.sql("SHOW TABLES LIKE 'bronze_*'").collect():
    carga = spark.sql(f"DESCRIBE HISTORY {linha.tableName}").where("userMetadata IS NOT NULL").first()
    if carga is None:
        raise RuntimeError(f"{linha.tableName} sem lote no histórico: rode a 1_bronze antes")
    lote = carga["userMetadata"]
    spark.sql(f"CREATE OR REPLACE TEMP VIEW {linha.tableName.removeprefix('bronze_')} AS SELECT *, '{lote.replace(chr(39), '')}' AS _lote FROM {linha.tableName}")
rodar_sql(spark, FUNCOES)
resultados.clear()

# grão: o complemento precisa ter 1 município por parcela, senão a junção multiplica o valor
um_valor_por_chave(spark, "sicor_complemento", "sicor_complemento", ["id_referencia_bacen", "numero_ordem", "ano_emissao"], "id_municipio")
parar_se_falhou()

for nome, (sql, chave, colunas, origem) in TABELAS.items():
    t = spark.sql(sql)
    if "motivo_quarentena" not in t.columns:
        t = t.withColumn("motivo_quarentena", F.lit(None).cast("string"))
    chave_nula = " OR ".join(f"{k} IS NULL" for k in chave)
    t.withColumn("motivo_quarentena", F.expr(f"CASE WHEN {chave_nula} THEN 'chave_nula' ELSE motivo_quarentena END")).createOrReplaceTempView("t")
    spark.sql(f"CREATE OR REPLACE TABLE prata_{nome} AS SELECT * EXCEPT (motivo_quarentena) FROM t WHERE motivo_quarentena IS NULL")
    spark.sql(f"""CREATE OR REPLACE TABLE quarentena_{nome} AS SELECT '{nome}' tabela, motivo_quarentena motivo,
        to_json(struct(*)) linha, _arquivo, _lote FROM t WHERE motivo_quarentena IS NOT NULL""")
    spark.sql(f"CREATE OR REPLACE TEMP VIEW {nome} AS SELECT * FROM prata_{nome}")  # as próximas tabelas leem esta
    unico(spark, f"prata_{nome}", chave); parar_se_falhou()
    checar_nulos(spark, f"prata_{nome}", colunas); checar_tipos(spark, f"prata_{nome}", colunas)
    reconciliar(spark, nome, origem, [(f"prata_{nome}", "count(*)"), (f"quarentena_{nome}", "count(*)")])

reconciliar(spark, "credito", f"sicor_operacao WHERE {PERIODO}", [("prata_credito", "sum(valor_parcela_brl)"),
    ("quarentena_credito", f"sum(CAST(get_json_object(linha, '$.valor_parcela_brl') AS {DIN}))")], f"sum(valor_parcela_credito::{DIN})")
checar(spark, "prata_credito", "sigla_uf nas 9 UFs", f"sigla_uf IN {UFS}")
checar(spark, "prata_credito", "id_municipio com 7 dígitos", "id_municipio IS NULL OR id_municipio RLIKE '^[0-9]{7}$'")
checar(spark, "prata_credito", "cnpj_basico_if com 8 dígitos", "cnpj_basico_if RLIKE '^[0-9]{8}$'")
reconciliar(spark, "mdcr", "bcb_mdcr", [("prata_mdcr", "sum(valor)"),
    ("quarentena_mdcr", f"sum(CAST(get_json_object(linha, '$.valor') AS {DIN}))")],
    f"sum(vlcusteio::{DIN} + vlinvestimento::{DIN} + vlcomercializacao::{DIN} + vlindustrializacao::{DIN})")
checar(spark, "prata_mdcr", "sigla_uf nas 9 UFs", f"sigla_uf IN {UFS}")
checar(spark, "prata_mdcr", "ano entre 2013 e 2023", "ano BETWEEN 2013 AND 2023")

# COMMAND ----------

# O que a prata mantém mas conta: nada disso para a carga
def info(rotulo, sql):
    print(f"[INFO] {rotulo}: {[tuple(l) for l in spark.sql(sql).collect()]}")

info("crédito fora de 2013-2023 (filtro)", f"SELECT count(*) FROM sicor_operacao WHERE NOT ({PERIODO})")
info("quarentena por tabela e motivo", " UNION ALL ".join(f"SELECT tabela, motivo, count(*) FROM quarentena_{n} GROUP BY ALL" for n in TABELAS))
info("plantio e colheita antes de 1900 (viraram NULL)", f"""SELECT count_if(year(try_cast(data_inicio_plantio AS DATE)) < 1900),
    count_if(year(try_cast(data_fim_colheita AS DATE)) < 1900) FROM sicor_operacao WHERE {PERIODO}""")
info("incremento do Prodes negativo (mantido)", "SELECT count(*) FROM desmatamento_bioma WHERE incremento_km2 < 0")
info("situação do município das parcelas", "SELECT situacao_municipio, count(*) FROM credito GROUP BY 1 ORDER BY 1")
for col, dim in [("id_empreendimento", "empreendimento"), ("id_categoria_emitente", "categoria_emitente"),
                 ("cnpj_basico_if", "instituicao"), ("id_fonte_recurso", "fonte_recurso"), ("id_programa", "programa")]:
    info(f"parcelas com {col} sem descrição em {dim}", f"SELECT count(*) FROM credito c WHERE NOT EXISTS (SELECT 1 FROM {dim} d WHERE d.{col} = c.{col})")

if falhou():
    raise RuntimeError("Alguma checagem da prata falhou (veja os [FAIL] acima).")
