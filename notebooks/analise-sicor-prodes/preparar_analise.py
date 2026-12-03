"""Leituras locais compartilhadas pelos notebooks do PS Impacta."""

from pathlib import Path
import os

import duckdb
import pandas as pd


BRONZE = Path(os.environ.get(
    "PS_IMPACTA_BRONZE", Path.cwd().parent / "Coleta bronze/datalake/bronze"
)).expanduser()
BQ = BRONZE / "bigquery"
SICOR = BRONZE / "original/sicor"
ANOS = range(2013, 2024)
CHAVE = ["id_referencia_bacen", "numero_ordem"]
VALOR = "valor_parcela_credito"
COLUNAS = CHAVE + [
    "ano_emissao", "sigla_uf", VALOR, "id_instrumento_credito",
    "id_empreendimento", "id_categoria_emitente", "cnpj_basico_instituicao_financeira",
]


def codigo(serie, largura=None):
    limpo = serie.astype("string").str.strip().str.replace(r"\.0+$", "", regex=True)
    limpo = limpo.mask(limpo.eq(""))
    return limpo.str.zfill(largura) if largura else limpo


def ler_parquet(arquivo, colunas):
    """Lê somente as colunas usadas pela análise."""
    return duckdb.read_parquet(str(arquivo)).project(", ".join(colunas)).df()


def ler_texto(arquivo, separador=",", codificacao="utf-8"):
    """Lê os campos como texto para preservar os códigos com zeros à esquerda."""
    return duckdb.sql(
        "FROM read_csv(?, delim = ?, encoding = ?, header = true, all_varchar = true, "
        "quote = ?, escape = ?, strict_mode = ?)",
        params=[str(arquivo), separador, codificacao, '"', '"', codificacao != "latin-1"],
    ).df()


def municipio_ibge():
    mapa = ler_parquet(
        BQ / "ibge/municipio.parquet", ["id_municipio", "nome", "sigla_uf", "amazonia_legal"]
    )
    mapa = mapa.loc[mapa["amazonia_legal"].astype(str).str.lower().isin(["1", "true", "sim"])].copy()
    mapa["id_municipio"] = codigo(mapa["id_municipio"], 7)
    assert mapa["id_municipio"].is_unique and mapa["id_municipio"].notna().all()
    assert mapa["sigla_uf"].nunique() == 9, "O diretório precisa cobrir as nove UFs."
    return mapa.drop(columns="amazonia_legal")


def ler_ano(ano, mapa):
    operacao = ler_parquet(BQ / f"sicor/operacao/{ano}.parquet", COLUNAS)
    comp = ler_parquet(
        BQ / f"sicor/recurso_publico_complemento_operacao/{ano}.parquet",
        CHAVE + ["ano_emissao", "id_municipio"],
    )
    assert operacao["ano_emissao"].eq(ano).all() and comp["ano_emissao"].eq(ano).all()
    for tabela in [operacao, comp]:
        for campo in CHAVE:
            tabela[campo] = codigo(tabela[campo])
    fora_uf = int((~operacao["sigla_uf"].isin(mapa["sigla_uf"])).sum())
    operacao = operacao.loc[operacao["sigla_uf"].isin(mapa["sigla_uf"])].copy()
    instrumento = pd.to_numeric(operacao["id_instrumento_credito"], errors="coerce")
    termo = instrumento.eq(99).fillna(False)
    operacao = operacao.loc[~termo].copy()
    operacao[VALOR] = pd.to_numeric(operacao[VALOR], errors="raise").astype(float)
    sem_valor = int(operacao[VALOR].isna().sum())
    assert operacao[VALOR].dropna().ge(0).all(), "Há valores negativos para revisar."
    chave_completa = operacao[CHAVE].notna().all(axis=1)
    repetida = chave_completa & operacao.duplicated(CHAVE, keep=False)
    assert not repetida.any(), f"{ano}: chaves de operação repetidas. Revise antes de somar."
    comp["id_municipio"] = codigo(comp["id_municipio"], 7)
    comp = comp.dropna(subset=CHAVE + ["id_municipio"]).drop_duplicates(CHAVE + ["id_municipio"])
    ambiguo = comp.duplicated(CHAVE, keep=False)
    chaves_ambiguas = comp.loc[ambiguo, CHAVE].drop_duplicates().assign(chave_ambigua=True)
    unico = comp.loc[~ambiguo, CHAVE + ["id_municipio"]]
    unidos = operacao.merge(unico, on=CHAVE, how="left", validate="many_to_one")
    unidos = unidos.merge(chaves_ambiguas, on=CHAVE, how="left", validate="many_to_one")
    unidos = unidos.merge(
        mapa.rename(columns={"sigla_uf": "uf_ibge"}), on="id_municipio",
        how="left", validate="many_to_one",
    )
    uf_incompativel = unidos["uf_ibge"].notna() & unidos["uf_ibge"].ne(unidos["sigla_uf"])
    unidos["localizado"] = unidos["uf_ibge"].notna() & ~uf_incompativel
    assert len(unidos) == len(operacao)
    assert abs(unidos[VALOR].sum() - operacao[VALOR].sum()) < 0.01
    auditoria = {
        "ano": ano,
        "linhas_fora_das_nove_ufs": fora_uf,
        "termos_adesao_excluidos": int(termo.sum()),
        "linhas_sem_valor": sem_valor,
        "linhas_sem_chave_completa": int((~chave_completa).sum()),
        "linhas_com_municipio_ambiguo": int(unidos["chave_ambigua"].eq(True).sum()),
        "linhas_com_uf_divergente": int(uf_incompativel.sum()),
    }
    return unidos, auditoria


def prodes_municipal(mapa):
    anos = range(2010, 2024)
    colunas = [f"incremento{ano}" for ano in anos]
    base = ler_texto(BRONZE / "original/prodes/prodes_municipal.txt")[
        ["CodIbge", "Bioma", *colunas]
    ]
    base = base.rename(columns={"CodIbge": "id_municipio", "Bioma": "bioma"})
    base["id_municipio"] = codigo(base["id_municipio"], 7)
    base = base.loc[base["id_municipio"].isin(mapa["id_municipio"])].copy()
    base["bioma"] = base["bioma"].str.strip()
    assert not base.duplicated(["id_municipio", "bioma"]).any()
    long = base.melt(id_vars=["id_municipio", "bioma"], value_vars=colunas,
                     var_name="ano", value_name="incremento_km2")
    long["ano"] = long["ano"].str.removeprefix("incremento").astype(int)
    long["incremento_km2"] = pd.to_numeric(long["incremento_km2"], errors="raise")
    assert long["incremento_km2"].dropna().ge(0).all()
    grupo = long.groupby(["id_municipio", "ano"])["incremento_km2"]
    area = grupo.sum(min_count=1).where(grupo.count().eq(grupo.size()))
    painel = area.unstack().reindex(index=mapa["id_municipio"], columns=list(anos))
    return painel, long


def tabela_dominio(arquivo, campo, largura=None):
    base = ler_texto(SICOR / arquivo, separador=";", codificacao="latin-1")
    chave = "#CNPJ_IF" if "#CNPJ_IF" in base else "#CODIGO"
    base = base[[chave, campo]].astype("string")
    base[chave] = codigo(base[chave], largura)
    base[campo] = base[campo].str.strip()
    base = base.dropna(subset=[chave, campo]).drop_duplicates()
    conflitos = base.duplicated(chave, keep=False)
    return base.loc[~conflitos].set_index(chave)[campo], base.loc[conflitos, chave].nunique()


def rotular(sicor):
    specs = [
        ("id_empreendimento", "finalidade", "Empreendimento.csv", "FINALIDADE", None),
        ("id_categoria_emitente", "porte", "CategoriaEmitente.csv", "DESCRICAO", None),
        ("cnpj_basico_instituicao_financeira", "segmento_if",
         "SICOR_LISTA_IFS.csv", "SEGMENTO_IF", 8),
    ]
    sem_rotulo = {}
    for origem, destino, arquivo, campo, largura in specs:
        dominio, conflitos = tabela_dominio(arquivo, campo, largura)
        sicor[destino] = codigo(sicor[origem], largura).map(dominio).fillna("Sem classificação")
        sem_rotulo[destino] = conflitos
    return sicor, sem_rotulo
