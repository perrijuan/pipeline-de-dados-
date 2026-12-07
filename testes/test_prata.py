"""Testes da prata com a prata real (data/prata, gerada por `make prata`). Nada é inventado: os testes conferem o contrato,
a reconciliação com a bronze e as regras da camada sobre os dados que o pipeline produziu. Pulados se a prata não existir."""
from pathlib import Path

import duckdb
import pytest

import check
from prata import PERIODO, TABELAS, UFS, conectar, rodar

ARQUIVOS = [*TABELAS, *(f"_quarentena/{t}" for t in TABELAS)]
MOTIVOS = {"chave_nula", "valor_invalido", "uf_fora_do_recorte", "formato_invalido"}
p = lambda caminho: str(caminho).replace("\\", "/")


def consultar(sql):
    with duckdb.connect() as con:  # conexão própria: a padrão do duckdb é compartilhada entre os testes
        return con.execute(sql).fetchall()


def falhas():
    return [c for c in check.resultados if c[3]]


def test_as_dez_tabelas_e_as_quarentenas_existem(prata_real):
    assert len(TABELAS) == 10  # 9 do case + mdcr (conciliação)
    assert [a for a in ARQUIVOS if not (prata_real / f"{a}.parquet").is_file()] == []


def test_contrato_chave_nulos_e_tipos(prata_real):  # a mesma checagem que a prata faz ao gravar, agora sobre o que está em disco
    check.resultados[:] = []
    with duckdb.connect() as con:
        for nome, (_, chave, colunas, _) in TABELAS.items():
            arq = prata_real / f"{nome}.parquet"
            check.unico(con, arq, chave)
            check.checar_nulos(con, arq, colunas)
            check.checar_tipos(con, arq, colunas)
    assert len(check.resultados) > 70
    assert falhas() == []


def test_nada_some_entre_bronze_prata_e_quarentena(bronze_real, prata_real):  # linhas de cada tabela e valor do crédito
    check.resultados[:] = []
    con = conectar(bronze_real)
    for nome, (_, _, _, origem) in TABELAS.items():
        check.reconciliar(con, nome, origem, [(f"'{p(prata_real)}/{nome}.parquet'", "count(*)"),
                                              (f"'{p(prata_real)}/_quarentena/{nome}.parquet'", "count(*)")])
    assert len(check.resultados) == 10 and falhas() == []
    valor_bronze = con.execute(f"SELECT sum(valor_parcela_credito::DECIMAL(18,2)) FROM sicor_operacao WHERE {PERIODO}").fetchone()[0]
    prata, = consultar(f"SELECT sum(valor_parcela_brl) FROM '{p(prata_real)}/credito.parquet'")[0]
    quarentena, = consultar(f"SELECT coalesce(sum((linha->>'valor_parcela_brl')::DECIMAL(18,2)), 0) FROM '{p(prata_real)}/_quarentena/credito.parquet'")[0]
    assert prata + quarentena == valor_bronze


def test_credito_dominios(prata_real):
    sql = f"""SELECT count(*), count(*) FILTER (WHERE NOT (sigla_uf IN {UFS})), count(*) FILTER (WHERE valor_parcela_brl < 0),
        count(*) FILTER (WHERE NOT (ano_emissao BETWEEN 2013 AND 2023)), count(*) FILTER (WHERE NOT (mes_emissao BETWEEN 1 AND 12)),
        count(*) FILTER (WHERE NOT regexp_full_match(cnpj_basico_if, '\\d{{8}}')),
        count(*) FILTER (WHERE id_municipio IS NOT NULL AND NOT regexp_full_match(id_municipio, '\\d{{7}}')),
        count(*) - count(DISTINCT (id_referencia_bacen, numero_ordem, ano_emissao))
        FROM '{p(prata_real)}/credito.parquet'"""
    linhas, *violacoes = consultar(sql)[0]
    assert linhas > 0 and violacoes == [0] * 7


def test_quarentena_so_tem_motivos_conhecidos(prata_real):
    motivos = {m for m, in consultar(f"SELECT DISTINCT motivo FROM '{p(prata_real)}/_quarentena/*.parquet'")}
    assert motivos <= MOTIVOS


def test_marcas_sao_marcas_nao_filtros(prata_real):  # a prata guarda o Proagro e o crédito fora da Amazônia Legal; quem filtra é a ouro
    c = f"'{p(prata_real)}/credito.parquet'"
    assert consultar(f"SELECT count(*) FROM {c} WHERE eh_termo_adesao_proagro <> (id_instrumento_credito = '99')") == [(0,)]
    assert {s for s, in consultar(f"SELECT DISTINCT situacao_municipio FROM {c}")} <= {"amazonia_legal", "fora_amazonia_legal", "sem_complemento"}
    assert consultar(f"SELECT count(*) FROM {c} WHERE (id_municipio IS NULL) <> (situacao_municipio = 'sem_complemento')") == [(0,)]


def test_municipio_so_das_nove_ufs(prata_real):
    assert consultar(f"SELECT count(*) FROM '{p(prata_real)}/municipio.parquet' WHERE NOT (sigla_uf IN {UFS})") == [(0,)]
    assert consultar(f"SELECT count(*) FILTER (WHERE eh_amazonia_legal) > 700 FROM '{p(prata_real)}/municipio.parquet'") == [(True,)]  # Amazônia Legal: 772 municípios


def test_desmatamento_do_municipio_e_a_soma_dos_biomas(prata_real):  # o incremento é somado por bioma, não calculado sobre a soma
    soma_biomas = consultar(f"SELECT sum(incremento_km2), sum(desmatado_acumulado_km2) FROM '{p(prata_real)}/desmatamento_bioma.parquet'")
    assert consultar(f"SELECT sum(incremento_km2), sum(desmatado_acumulado_km2) FROM '{p(prata_real)}/desmatamento.parquet'") == soma_biomas


def test_idempotente_rodar_de_novo_da_o_mesmo(bronze_real, tmp_path):
    impressao = lambda saida: {a: consultar(f"SELECT count(*), sum(hash(t)) FROM '{p(saida)}/{a}.parquet' t")[0] for a in ARQUIVOS}
    saida = rodar(tmp_path / "prata", bronze_real)
    primeira = impressao(saida)
    check.resultados[:] = []
    rodar(saida, bronze_real)
    assert impressao(saida) == primeira
