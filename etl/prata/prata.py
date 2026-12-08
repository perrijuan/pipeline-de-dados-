"""Prata: lê a bronze Delta e entrega tabelas tipadas, com nomes padronizados e uma linha por chave.
Nada some: cada linha vai para a tabela ou para data/prata/_quarentena/<tabela>.parquet, com o motivo.
Não agrega nem decide regra do case (universo, exposição, limiar, deflação): isso é ouro.
Idempotente: sobrescreve cada arquivo (nunca append). Código 1 se alguma checagem falhar; grão quebrado para a carga.
Uso: python etl/prata/prata.py [--dicionario]   (PS_IMPACTA_DELTA = bronze, padrão data/bronze; PS_IMPACTA_PRATA = saída, padrão data/prata)"""
import os, re, sys, unicodedata, duckdb
from pathlib import Path
from deltalake import DeltaTable
from tqdm import tqdm  # barra de progresso com tempo
sys.path.insert(0, str(Path(__file__).parent))
from check import checar, unico, checar_nulos, checar_tipos, um_valor_por_chave, reconciliar, parar_se_falhou, resultados

RAIZ = Path(__file__).resolve().parents[2]  # raiz do repositório
UFS = "('AC','AM','AP','MA','MT','PA','RO','RR','TO')"  # os 9 estados com território na Amazônia Legal
PERIODO = "ano_emissao BETWEEN 2013 AND 2023"  # recorte do case: o que fica fora é contado, não é erro
DATA_BCB = "'%d/%m/%Y'"  # formato das datas nas tabelas de códigos do BCB

MACROS = r"""
CREATE OR REPLACE MACRO txt(x) AS nullif(regexp_replace(trim(x::VARCHAR), '\s+', ' ', 'g'), '');  -- espaços limpos; vazio vira NULL
CREATE OR REPLACE MACRO cod(x, n) AS CASE WHEN length(txt(x)) < n THEN lpad(txt(x), n, '0') ELSE txt(x) END;  -- zeros à esquerda, nunca corta
CREATE OR REPLACE MACRO norm(x) AS lower(strip_accents(txt(x)));  -- para comparar e juntar por nome
CREATE OR REPLACE MACRO dt(x, fmt) AS CASE WHEN year(try_strptime(txt(x), fmt)) BETWEEN 1990 AND 2030 THEN try_strptime(txt(x), fmt)::DATE END;
CREATE OR REPLACE MACRO dia(x) AS CASE WHEN year(x::DATE) >= 1900 THEN x::DATE END;  -- 0001-12-29 e afins são sentinela
"""

def snake(nome):
    """'#CODIGO' -> 'codigo'; 'Descrição do Segmento' -> 'descricao_do_segmento'; '_arquivo' fica igual."""
    s = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode().lower()
    return ("_" if nome.startswith("_") else "") + re.sub(r"[^a-z0-9]+", "_", s).strip("_")

# --- contrato: coluna -> (tipo, nulos, regra). nulos = "nunca", teto em fração ou "esperado" ---
V, DIN, KM2 = "VARCHAR", "DECIMAL(18,2)", "DECIMAL(12,4)"
DATAS_BCB = {"data_inicio": ("DATE", "esperado", "dd/mm/aaaa"), "data_fim": ("DATE", "esperado", "dd/mm/aaaa; 31/12/2099 (em vigor) vira NULL")}
LINHAGEM = {"_arquivo": (V, "nunca", "arquivo da inserção"), "_lote": (V, "nunca", "lote da carga na bronze")}
bcb = lambda t, cols: f"SELECT {cols}, dt(data_inicio, {DATA_BCB}) data_inicio, dt(data_fim, {DATA_BCB}) data_fim, _arquivo, _lote FROM {t}"

TABELAS = {  # nome: (SQL, chave, colunas, origem para a reconciliação de linhas). A ordem importa: dimensões antes do crédito.
"municipio": (f"""SELECT cod(id_municipio, 7) id_municipio, txt(nome) nome_municipio, norm(nome) nome_municipio_norm,
        upper(txt(sigla_uf)) sigla_uf, txt(id_municipio_bcb) id_municipio_bcb, coalesce(amazonia_legal = 1, false) eh_amazonia_legal, _arquivo, _lote
    FROM ibge_municipio WHERE upper(txt(sigla_uf)) IN {UFS}""",
    ["id_municipio"], {"id_municipio": (V, "nunca", "IBGE, 7 dígitos"), "nome_municipio": (V, "nunca", "txt"),
        "nome_municipio_norm": (V, "nunca", "minúsculas sem acento, para juntar por nome"), "sigla_uf": (V, "nunca", "só as 9 UFs"),
        "id_municipio_bcb": (V, "esperado", "código do BCB, para cruzar com MDCR e Estban"),
        "eh_amazonia_legal": ("BOOLEAN", "nunca", "marcação; a prata não filtra")},
    f"ibge_municipio WHERE upper(txt(sigla_uf)) IN {UFS}"),
# Prodes: o incremento é calculado dentro de cada bioma (um bioma que some num ano não vira desmatamento)
"desmatamento_bioma": (f"""SELECT cod(id_municipio, 7) id_municipio, txt(bioma) bioma, ano::SMALLINT ano_prodes,
        area_total::{KM2} area_total_km2, desmatado::{KM2} desmatado_acumulado_km2,
        (desmatado::{KM2} - lag(desmatado::{KM2}) OVER (PARTITION BY id_municipio, bioma ORDER BY ano))::{KM2} incremento_km2, _arquivo, _lote
    FROM prodes_municipio_bioma""",
    ["id_municipio", "bioma", "ano_prodes"], {"id_municipio": (V, "nunca", "7 dígitos"), "bioma": (V, "nunca", "txt"),
        "ano_prodes": ("SMALLINT", "nunca", "ano Prodes (agosto a julho)"), "area_total_km2": (KM2, "esperado", "área do município no bioma"),
        "desmatado_acumulado_km2": (KM2, "nunca", "acumulado até o ano"),
        "incremento_km2": (KM2, "esperado", "acumulado menos o do ano anterior, no mesmo bioma; NULL no 1º ano")},
    "prodes_municipio_bioma"),
"desmatamento": ("""SELECT id_municipio, ano_prodes, sum(area_total_km2)::DECIMAL(14,4) area_total_km2,
        sum(desmatado_acumulado_km2)::DECIMAL(14,4) desmatado_acumulado_km2, sum(incremento_km2)::DECIMAL(14,4) incremento_km2,
        count(*) FILTER (WHERE incremento_km2 IS NULL)::INTEGER biomas_sem_incremento, min(_arquivo) _arquivo, min(_lote) _lote
    FROM desmatamento_bioma GROUP BY id_municipio, ano_prodes""",
    ["id_municipio", "ano_prodes"], {"id_municipio": (V, "nunca", "7 dígitos"), "ano_prodes": ("SMALLINT", "nunca", "ano Prodes"),
        "area_total_km2": ("DECIMAL(14,4)", "esperado", "soma dos biomas"), "desmatado_acumulado_km2": ("DECIMAL(14,4)", "nunca", "soma dos biomas"),
        "incremento_km2": ("DECIMAL(14,4)", "esperado", "soma dos incrementos por bioma, não diferença da soma"),
        "biomas_sem_incremento": ("INTEGER", "nunca", "biomas sem ano anterior naquele ano")},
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
        (op.ano_emissao + (op.mes_emissao >= 8)::INT)::INTEGER ano_prodes_emissao,
        CASE WHEN op.valor_parcela_brl IS NULL OR op.valor_parcela_brl < 0 THEN 'valor_invalido'
             WHEN op.sigla_uf IS NULL OR op.sigla_uf NOT IN {UFS} THEN 'uf_fora_do_recorte'
             WHEN NOT regexp_full_match(op.cnpj_basico_if, '\\d{{8}}') OR NOT regexp_full_match(c.id_municipio, '\\d{{7}}') THEN 'formato_invalido'
        END motivo_quarentena
    FROM op LEFT JOIN comp c USING (id_referencia_bacen, numero_ordem, ano_emissao) LEFT JOIN municipio m ON m.id_municipio = c.id_municipio""",
    ["id_referencia_bacen", "numero_ordem", "ano_emissao"], {
        "id_referencia_bacen": (V, "nunca", "txt; com numero_ordem e ano_emissao forma a chave"), "numero_ordem": (V, "nunca", "txt"),
        "ano_emissao": ("SMALLINT", "nunca", "2013 a 2023"), "mes_emissao": ("TINYINT", "nunca", "1 a 12"),
        "data_emissao": ("DATE", "nunca", "como veio"), "ano_prodes_emissao": ("INTEGER", "nunca", "ano + 1 se o mês é agosto ou depois"),
        "sigla_uf": (V, "nunca", "maiúsculas; fora das 9 UFs vai para a quarentena"),
        "id_municipio": (V, 0.40, "do complemento, 7 dígitos; um por parcela (teto inicial de nulos: 40%)"),
        "situacao_municipio": (V, "nunca", "amazonia_legal, fora_amazonia_legal ou sem_complemento"),
        "id_empreendimento": (V, 0.01, "finalidade; descrição em empreendimento"),
        "id_categoria_emitente": (V, 0.01, "porte; descrição em categoria_emitente"),
        "id_programa": (V, 0.05, "4 dígitos; descrição em programa"), "id_fonte_recurso": (V, 0.01, "4 dígitos; descrição em fonte_recurso"),
        "id_tipo_seguro": (V, "esperado", "txt; vazio vira NULL"), "id_instrumento_credito": (V, "nunca", "2 dígitos"),
        "eh_termo_adesao_proagro": ("BOOLEAN", "nunca", "instrumento 99; a ouro filtra"),
        "cnpj_basico_if": (V, "nunca", "8 dígitos; descrição em instituicao"),
        "valor_parcela_brl": (DIN, "nunca", "nulo ou negativo vai para a quarentena"),
        "data_inicio_plantio": ("DATE", "esperado", "ano antes de 1900 vira NULL"), "data_fim_colheita": ("DATE", "esperado", "idem")},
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
        "ano": ("SMALLINT", "nunca", "ano de emissão"), "mes": ("SMALLINT", "nunca", "mês de emissão"),
        "id_programa": (V, "nunca", "código do BCB"), "id_subprograma": (V, "nunca", "código do BCB"),
        "id_fonte_recurso": (V, "nunca", "código do BCB"), "atividade": (V, "nunca", "1 agrícola, 2 pecuária"),
        "valor_custeio": (DIN, "nunca", "R$ nominal"), "valor_investimento": (DIN, "nunca", "R$ nominal"),
        "valor_comercializacao": (DIN, "nunca", "R$ nominal"), "valor_industrializacao": (DIN, "nunca", "R$ nominal"),
        "valor": (DIN, "nunca", "soma das quatro finalidades")},
    "(SELECT DISTINCT nomeuf, codmunicibge, anoemissao, mesemissao, cdprograma, cdsubprograma, cdfonterecurso, atividade FROM bcb_mdcr)"),
}
for _, _, colunas, _ in TABELAS.values(): colunas.update(LINHAGEM)

def conectar(bronze):
    """Conexão com as macros e uma view por tabela da bronze: cabeçalhos em snake_case e _lote da carga (linhagem)."""
    con = duckdb.connect(); con.execute(MACROS)
    for d in sorted(p for p in Path(bronze).iterdir() if (p / "_delta_log").exists()):
        lote = next(iter(DeltaTable(d).history(1))).get("lote", "")
        cols = ", ".join(f'"{c}" AS {snake(c)}' for c, *_ in con.execute(f"DESCRIBE SELECT * FROM delta_scan('{d}')").fetchall())
        con.execute(f"CREATE OR REPLACE VIEW {d.name} AS SELECT {cols}, '{lote}' AS _lote FROM delta_scan('{d}')")
    return con

def rodar(saida=None, bronze=None):
    saida = Path(saida or os.environ.get("PS_IMPACTA_PRATA", RAIZ / "data/prata"))
    con, resultados[:] = conectar(bronze or os.environ.get("PS_IMPACTA_DELTA", RAIZ / "data/bronze")), []
    (saida / "_quarentena").mkdir(parents=True, exist_ok=True)
    # grão: o complemento precisa ter 1 município por parcela, senão a junção multiplica o valor
    um_valor_por_chave(con, "sicor_complemento", "sicor_complemento", ["id_referencia_bacen", "numero_ordem", "ano_emissao"], "id_municipio")
    parar_se_falhou()
    for nome, (sql, chave, colunas, origem) in (barra := tqdm(TABELAS.items(), unit="tabela")):
        barra.set_description(nome)
        arq, q = saida / f"{nome}.parquet", saida / "_quarentena" / f"{nome}.parquet"
        con.execute(f"CREATE OR REPLACE TEMP TABLE t AS {sql}")
        if "motivo_quarentena" not in [c for c, *_ in con.execute("DESCRIBE t").fetchall()]:
            con.execute("ALTER TABLE t ADD COLUMN motivo_quarentena VARCHAR")
        con.execute(f"UPDATE t SET motivo_quarentena = 'chave_nula' WHERE {' OR '.join(f'{k} IS NULL' for k in chave)}")
        con.execute(f"COPY (SELECT * EXCLUDE (motivo_quarentena) FROM t WHERE motivo_quarentena IS NULL ORDER BY ALL) TO '{arq}' (FORMAT parquet)")
        con.execute(f"""COPY (SELECT '{nome}' tabela, motivo_quarentena motivo, to_json(t) linha, _arquivo, _lote FROM t
            WHERE motivo_quarentena IS NOT NULL ORDER BY ALL) TO '{q}' (FORMAT parquet)""")  # sem current_timestamp: idempotente
        con.execute(f"CREATE OR REPLACE VIEW {nome} AS SELECT * FROM '{arq}'")  # as próximas tabelas leem esta
        unico(con, arq, chave); parar_se_falhou()
        checar_nulos(con, arq, colunas); checar_tipos(con, arq, colunas)
        reconciliar(con, nome, origem, [(f"'{arq}'", "count(*)"), (f"'{q}'", "count(*)")])
    c, cq = f"'{saida}/credito.parquet'", f"'{saida}/_quarentena/credito.parquet'"
    reconciliar(con, "credito", f"sicor_operacao WHERE {PERIODO}", [(c, "sum(valor_parcela_brl)"),
        (cq, "sum((linha->>'valor_parcela_brl')::DECIMAL(18,2))")], f"sum(valor_parcela_credito::{DIN})")
    checar(con, c[1:-1], "sigla_uf nas 9 UFs", f"sigla_uf IN {UFS}")
    checar(con, c[1:-1], "id_municipio com 7 dígitos", "id_municipio IS NULL OR regexp_full_match(id_municipio, '\\d{7}')")
    checar(con, c[1:-1], "cnpj_basico_if com 8 dígitos", "regexp_full_match(cnpj_basico_if, '\\d{8}')")
    m, mq = f"'{saida}/mdcr.parquet'", f"'{saida}/_quarentena/mdcr.parquet'"
    reconciliar(con, "mdcr", "bcb_mdcr", [(m, "sum(valor)"), (mq, "sum((linha->>'valor')::DECIMAL(18,2))")],
        f"sum(vlcusteio::{DIN} + vlinvestimento::{DIN} + vlcomercializacao::{DIN} + vlindustrializacao::{DIN})")
    checar(con, m[1:-1], "sigla_uf nas 9 UFs", f"sigla_uf IN {UFS}")
    checar(con, m[1:-1], "ano entre 2013 e 2023", "ano BETWEEN 2013 AND 2023")
    relatorio(con, saida)
    return saida

def relatorio(con, saida):
    """O que a prata mantém mas conta: nada disso para a carga."""
    info = lambda rotulo, sql: tqdm.write(f"[INFO] {rotulo}: {con.execute(sql).fetchall()}")
    info("crédito fora de 2013-2023 (filtro)", f"SELECT count(*) FROM sicor_operacao WHERE NOT ({PERIODO})")
    info("quarentena por tabela e motivo", f"SELECT tabela, motivo, count(*) FROM '{saida}/_quarentena/*.parquet' GROUP BY ALL ORDER BY ALL")
    info("plantio e colheita antes de 1900 (viraram NULL)", f"""SELECT count(*) FILTER (WHERE year(data_inicio_plantio::DATE) < 1900),
        count(*) FILTER (WHERE year(data_fim_colheita::DATE) < 1900) FROM sicor_operacao WHERE {PERIODO}""")
    info("incremento do Prodes negativo (mantido)", "SELECT count(*) FROM desmatamento_bioma WHERE incremento_km2 < 0")
    info("situação do município das parcelas", "SELECT situacao_municipio, count(*) FROM credito GROUP BY 1 ORDER BY 1")
    for col, dim in [("id_empreendimento", "empreendimento"), ("id_categoria_emitente", "categoria_emitente"),
                     ("cnpj_basico_if", "instituicao"), ("id_fonte_recurso", "fonte_recurso"), ("id_programa", "programa")]:
        info(f"parcelas com {col} sem descrição em {dim}", f"SELECT count(*) FROM credito WHERE {col} NOT IN (SELECT {col} FROM {dim})")

def dicionario():
    """Dicionário de dados gerado do contrato (vai para o README)."""
    linhas = ["| Tabela | Coluna | Tipo | Nulos | Regra |", "|---|---|---|---|---|"]
    for nome, (_, chave, colunas, _) in TABELAS.items():
        linhas += [f"| `{nome}` | `{c}`{' (chave)' if c in chave else ''} | {t} | {f'até {n:.0%}' if isinstance(n, float) else n} | {r} |"
                   for c, (t, n, r) in colunas.items()]
    return "\n".join(linhas)

if __name__ == "__main__":
    if "--dicionario" in sys.argv: print(dicionario()); sys.exit()
    rodar()
    sys.exit(any(falhas for *_, falhas in resultados))
