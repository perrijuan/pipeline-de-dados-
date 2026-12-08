"""Reserva sem GCP: converte os arquivos dos sites oficiais (original/) para o mesmo formato dos Parquets
da Base dos Dados (bigquery/). Assim bronze, prata e ouro rodam iguais, com ou sem o Google Cloud.

Só converte o que falta em bigquery/: com o GCP completo, não faz nada. Saída em oficial/, com a mesma
estrutura de pastas de bigquery/; a bronze lê as duas pastas juntas.
Uso: python -m insercao.oficial [--refazer]   (PS_IMPACTA_INSERCAO = lote, padrão data/insercao)

Diferenças conhecidas em relação ao GCP (ver wiki, etl/pipeline/fallback.md):
- IBGE: id_municipio_bcb fica vazio (a Base dos Dados traz esse código; o site do IBGE não).
- Prodes: vegetação natural e não vegetação ficam vazias (o arquivo do INPE só traz o último ano).
- Complemento: o ano de emissão vem da operação (o arquivo do BCB não tem data).
"""
import argparse, json, os, re, zipfile
from pathlib import Path

import duckdb
import polars as pl
from tqdm import tqdm  # barra de progresso com tempo

from insercao.insercao import ANOS, ITENS, RAIZ, gravar, via_site

UFS = ("AC", "AM", "AP", "MA", "MT", "PA", "RO", "RR", "TO")  # os 9 estados com território na Amazônia Legal
PREFIXO_UF = {"11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA", "16": "AP", "17": "TO", "21": "MA", "51": "MT"}
LISTA_AL = ("https://geoftp.ibge.gov.br/organizacao_do_territorio/estrutura_territorial/amazonia_legal/2024/"
            "Municipios_da_Amazonia_Legal_2024.ods", "original/ibge/amazonia_legal_2024.ods")  # lista oficial do IBGE
SICOR = "read_csv('{}', delim=';', header=true, all_varchar=true, compression='gzip', encoding='latin-1')"
DATA = "try_strptime(nullif(trim(\"{}\"), ''), '%d/%m/%Y')::DATE"

# arquivo do BCB -> coluna da Base dos Dados (texto, número ou data)
TEXTO = {"#REF_BACEN": "id_referencia_bacen", "NU_ORDEM": "numero_ordem", "CNPJ_IF": "cnpj_basico_instituicao_financeira",
         "CD_INST_CREDITO": "id_instrumento_credito", "CD_CATEG_EMITENTE": "id_categoria_emitente",
         "CD_FONTE_RECURSO": "id_fonte_recurso", "CNPJ_AGENTE_INVEST": "cnpj_basico_agente_investimento", "CD_ESTADO": "sigla_uf",
         "CD_REF_BACEN_INVESTIMENTO": "id_referencia_bacen_investimento", "CD_TIPO_SEGURO": "id_tipo_seguro",
         "CD_EMPREENDIMENTO": "id_empreendimento", "CD_PROGRAMA": "id_programa", "CD_SUBPROGRAMA": "id_subprograma",
         "CD_TIPO_ENCARG_FINANC": "id_tipo_encargo_financeiro", "CD_TIPO_IRRIGACAO": "id_tipo_irrigacao",
         "CD_TIPO_AGRICULTURA": "id_tipo_agricultura", "CD_FASE_CICLO_PRODUCAO": "id_fase_ciclo_producao",
         "CD_TIPO_CULTIVO": "id_tipo_cultivo", "CD_TIPO_INTGR_CONSOR": "id_tipo_integracao_consorcio",
         "CD_TIPO_GRAO_SEMENTE": "id_tipo_grao_semente", "CD_CONTRATO_STN": "id_contrato_sistema_tesouro_nacional",
         "CD_CNPJ_CADASTRANTE": "cnpj_basico_cadastrante", "CD_CICLO_CULTIVAR": "id_tipo_ciclo_cultivar", "CD_TIPO_SOLO": "id_tipo_solo"}
NUMERO = {"VL_ALIQ_PROAGRO": "valor_aliquota_proagro", "VL_JUROS": "taxa_juro", "VL_PRESTACAO_INVESTIMENTO": "valor_prestacao_investimento",
          "VL_PREV_PROD": "valor_previsao_producao", "VL_QUANTIDADE": "valor_quantidade_itens_financiados",
          "VL_RECEITA_BRUTA_ESPERADA": "valor_receita_bruta_esperada", "VL_PARC_CREDITO": "valor_parcela_credito",
          "VL_REC_PROPRIO": "valor_recurso_proprio", "VL_PERC_RISCO_STN": "valor_percentual_risco_stn",
          "VL_PERC_RISCO_FUNDO_CONST": "valor_percentual_risco_fundo_constitucional", "VL_REC_PROPRIO_SRV": "valor_recurso_proprio_srv",
          "VL_AREA_FINANC": "area_financiada", "VL_PRODUTIV_OBTIDA": "valor_produtividade_obtida",
          "VL_JUROS_ENC_FINAN_POSFIX": "taxa_juro_encargo_financeiro_posfixado", "VL_PERC_CUSTO_EFET_TOTAL": "valor_percentual_custo_efetivo_total",
          "VL_AREA_INFORMADA": "area_informada", "PC_BONUS_CAR": "percentual_bonus_car"}
DATAS = {"DT_VENCIMENTO": "data_vencimento", "DT_FIM_COLHEITA": "data_fim_colheita", "DT_FIM_PLANTIO": "data_fim_plantio",
         "DT_INIC_COLHEITA": "data_inicio_colheita", "DT_INIC_PLANTIO": "data_inicio_plantio"}

oficial = lambda arq_gcp: "oficial/" + arq_gcp.removeprefix("bigquery/")  # bigquery/x -> oficial/x
lista_sql = lambda arqs: "[" + ", ".join(f"'{a}'" for a in arqs) + "]"


def copiar(con, sql, arq):
    """Grava o resultado da consulta em Parquet, pelo .part da inserção (nunca fica arquivo pela metade)."""
    gravar(arq, lambda tmp: con.execute(f"COPY ({sql}) TO '{tmp}' (FORMAT parquet)"))
    return con.sql(f"SELECT count(*) FROM '{arq}'").fetchall()[0][0]


def operacao(con, base, a, arq):
    origem = SICOR.format(base / f"original/sicor/operacao_{a}.gz")
    colunas = {c for c, *_ in con.sql(f"DESCRIBE SELECT * FROM {origem}").fetchall()}  # anos antigos têm menos colunas
    sel = [f'nullif(trim("{c}"), \'\') AS {n}' for c, n in TEXTO.items() if c in colunas]
    sel += [f'try_cast(nullif(trim("{c}"), \'\') AS DOUBLE) AS {n}' for c, n in NUMERO.items() if c in colunas]
    sel += [f"{DATA.format(c)} AS {n}" for c, n in DATAS.items() if c in colunas]
    return copiar(con, f"""SELECT year(e)::BIGINT ano_emissao, month(e)::BIGINT mes_emissao, e data_emissao, {', '.join(sel)}
        FROM (SELECT *, {DATA.format('DT_EMISSAO')} e FROM {origem})
        WHERE trim(CD_ESTADO) IN {UFS} AND year(e) = {a}""", arq)


def complemento(con, base, anos):
    """O arquivo do BCB é um só, com todos os anos e o Brasil todo: filtra as 9 UFs e pega o ano na operação."""
    ops = [str(p) for pasta in ("bigquery", "oficial") for p in sorted((base / pasta / "sicor/operacao").glob("*.parquet"))]
    if not ops:
        raise FileNotFoundError("sem operações: converta ou baixe a operação antes do complemento")
    con.execute(f"""CREATE OR REPLACE TEMP TABLE comp AS
        SELECT o.ano_emissao, o.mes_emissao, trim(c."#REF_BACEN") id_referencia_bacen, trim(c.NU_ORDEM) numero_ordem,
               nullif(trim(c.REF_BACEN_EFETIVO), '') id_referencia_bacen_efetivo, trim(c.CD_IBGE_MUNICIPIO) id_municipio,
               nullif(trim(c.AGENCIA_IF), '') cnpj_agencia, nullif(trim(c.NUM_CEDULA_IF), '') numero_cedula
        FROM {SICOR.format(base / 'original/sicor/complemento.gz')} c
        JOIN (SELECT DISTINCT id_referencia_bacen, numero_ordem, ano_emissao, mes_emissao
              FROM read_parquet({lista_sql(ops)}, union_by_name=true)) o
          ON o.id_referencia_bacen = trim(c."#REF_BACEN") AND o.numero_ordem = trim(c.NU_ORDEM)
        WHERE left(trim(c.CD_IBGE_MUNICIPIO), 2) IN {tuple(PREFIXO_UF)}""")
    return {a: copiar(con, f"SELECT * FROM comp WHERE ano_emissao = {a}", arq) for a, arq in anos.items()}


def prodes(con, base, arq):
    """Tabela do INPE: uma linha por município e bioma, com o desmatamento até 2000 e o incremento de cada ano.
    Acumulado do ano y = Desmatamento2000 + incrementos de 2001 a y (igual à Base dos Dados)."""
    origem = f"read_csv('{base / 'original/prodes/prodes_municipal.txt'}', header=true, all_varchar=true)"
    col = {c.strip().lower(): c for c, *_ in con.sql(f"DESCRIBE SELECT * FROM {origem}").fetchall()}  # 'Hidrografia ' tem espaço
    num = lambda nome: f'coalesce(try_cast("{col[nome]}" AS DOUBLE), 0)'
    anos = [f"""SELECT {y}::BIGINT ano, CodIbge id_municipio, Bioma bioma, try_cast(AreaKm2 AS DOUBLE) area_total,
            round({' + '.join([num('desmatamento2000')] + [num(f'incremento{i}') for i in range(2001, y + 1)])}, 4) desmatado,
            NULL::DOUBLE vegetacao_natural, NULL::DOUBLE nao_vegetacao_natural, try_cast("{col['hidrografia']}" AS DOUBLE) hidrografia
        FROM {origem} WHERE left(CodIbge, 2) IN {tuple(PREFIXO_UF)}""" for y in range(2009, 2024)]
    return copiar(con, " UNION ALL ".join(anos) + " ORDER BY ano, id_municipio, bioma", arq)


def ibge(con, base, arq):
    """Municípios da API do IBGE + lista oficial da Amazônia Legal (planilha .ods, lida sem biblioteca extra)."""
    lista = base / LISTA_AL[1]
    if not lista.exists():
        via_site(LISTA_AL[0], lista)
    with zipfile.ZipFile(lista) as z:  # .ods é um zip com content.xml
        codigos = set(re.findall(r'(?:office:value="|<text:p>)(\d{7})(?:"|</text:p>)', z.read("content.xml").decode()))
    codigos = {c for c in codigos if c[:2] in PREFIXO_UF}
    if len(codigos) < 700:
        raise ValueError(f"lista da Amazônia Legal com só {len(codigos)} municípios: confira {LISTA_AL[0]}")

    def uf(m):  # microrregiao vem vazia em municípios novos: usa a região imediata
        return (m.get("microrregiao") or {}).get("mesorregiao", {}).get("UF") or m["regiao-imediata"]["regiao-intermediaria"]["UF"]
    linhas = [{"id_municipio": str(m["id"]), "nome": m["nome"], "id_uf": str(uf(m)["id"]), "sigla_uf": uf(m)["sigla"],
               "nome_uf": uf(m)["nome"], "id_municipio_bcb": None, "amazonia_legal": int(str(m["id"]) in codigos)}
              for m in json.loads((base / "original/ibge/municipios.json").read_text(encoding="utf-8"))]
    tabela = pl.DataFrame(linhas, schema={"id_municipio": pl.String, "nome": pl.String, "id_uf": pl.String, "sigla_uf": pl.String,
                                          "nome_uf": pl.String, "id_municipio_bcb": pl.String, "amazonia_legal": pl.Int64})
    tabela = tabela.filter(pl.col("sigla_uf").is_in(UFS)).sort("id_municipio")
    gravar(arq, lambda tmp: tabela.write_parquet(tmp))
    return f"{tabela.height} municípios, {tabela['amazonia_legal'].sum()} na Amazônia Legal"


def converter(base=None, refazer=False):
    base = Path(base or os.environ.get("PS_IMPACTA_INSERCAO", RAIZ / "data/insercao"))
    con, log, pendentes = duckdb.connect(), {}, {}
    for nome, (_, arq_gcp, _, arq_site) in ITENS.items():
        if not arq_gcp:
            continue  # tabelas de códigos: já vêm só do site, a bronze lê direto
        if (base / arq_gcp).exists():
            log[nome] = "GCP já tem"
        elif (base / oficial(arq_gcp)).exists() and not refazer:
            log[nome] = "já convertido"
        elif not (base / arq_site).exists():
            log[nome] = f"FALTA {arq_site} (rode a inserção)"
        else:
            pendentes[nome] = base / oficial(arq_gcp)
    for nome, msg in log.items():
        if not msg.startswith("GCP"):
            tqdm.write(f"{nome}: {msg}")

    comp = {int(n.rsplit("_", 1)[1]): arq for n, arq in pendentes.items() if n.startswith("sicor_complemento_")}
    tarefas = [n for n in pendentes if not n.startswith("sicor_complemento_")] + (["sicor_complemento"] if comp else [])
    for nome in (barra := tqdm(tarefas, desc="Convertendo", unit="item")):
        barra.set_description(nome)
        try:
            if nome.startswith("sicor_operacao_"):
                msg = f"{operacao(con, base, int(nome[-4:]), pendentes[nome]):,} linhas"
            elif nome == "sicor_complemento":
                for a, n in complemento(con, base, comp).items():
                    log[f"sicor_complemento_{a}"] = f"{n:,} linhas"; tqdm.write(f"sicor_complemento_{a}: {n:,} linhas")
                continue
            elif nome == "prodes":
                msg = f"{prodes(con, base, pendentes[nome]):,} linhas"
            else:
                msg = ibge(con, base, pendentes[nome])
        except Exception as erro:
            msg = f"FALHOU ({str(erro)[:120]})"
        log[nome] = msg
        tqdm.write(f"{nome}: {msg}")
    if not tarefas:
        tqdm.write(f"Nada a converter em {base}: " + ("tudo veio do GCP." if all(m == "GCP já tem" for m in log.values()) else "veja acima."))
    return log


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--refazer", action="store_true", help="converte de novo o que já está em oficial/")
    log = converter(refazer=a.parse_args().refazer)
    raise SystemExit(any(m.startswith(("FALHOU", "FALTA")) for m in log.values()))
