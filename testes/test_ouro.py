"""Testes da ouro com a ouro e a prata reais (data/ouro e data/prata, gerados por `make ouro`). Pulados se não existirem.
As conferências são invariantes (somas que fecham, limites, monotonia), não números copiados do relatório."""
import duckdb

import check
import ouro
from ouro import SAIDAS, checar_saida

DEFINICOES = {"A-área", "A", "B", "A-Amz", "CPI-municipal"}
p = lambda caminho: str(caminho).replace("\\", "/")


def consultar(sql):
    with duckdb.connect() as con:
        return con.execute(sql).fetchall()


def test_todas_as_saidas_existem(ouro_real):
    assert len(SAIDAS) == 11
    assert [s for s in SAIDAS if not (ouro_real / f"{s}.parquet").is_file()] == []
    assert all((ouro_real / f"{s}.csv").is_file() for s in ("cobertura", "recortes", "comparacao_cpi", "sensibilidade"))


def test_contrato_chave_unica_e_nulos(ouro_real):  # a mesma checagem que a ouro faz ao gravar
    check.resultados[:] = []
    checar_saida(ouro_real)
    assert len(check.resultados) > 100
    assert [c for c in check.resultados if c[3]] == []


def test_cinco_definicoes_de_exposicao(ouro_real):
    definicoes = consultar(f"SELECT definicao, principal FROM '{p(ouro_real)}/definicao.parquet'")
    assert {nome for nome, _ in definicoes} == DEFINICOES
    assert [nome for nome, principal in definicoes if principal] == ["A-área"]
    assert {d for d, in consultar(f"SELECT DISTINCT definicao FROM '{p(ouro_real)}/exposicao.parquet'")} == DEFINICOES


def test_universo_fecha_com_a_prata(ouro_real, prata_real):  # Amazônia Legal, 2013-2023, sem Termo de Adesão ao Proagro
    universo = consultar(f"""SELECT sum(valor_parcela_brl) FROM '{p(prata_real)}/credito.parquet'
        WHERE situacao_municipio = 'amazonia_legal' AND ano_emissao BETWEEN 2013 AND 2023 AND NOT eh_termo_adesao_proagro""")
    assert consultar(f"SELECT sum(valor_nominal) FROM '{p(ouro_real)}/credito_ref.parquet'") == universo
    assert consultar(f"SELECT sum(valor_nominal) FROM '{p(ouro_real)}/credito_mun_ano.parquet' WHERE total_finalidades") == universo


def test_cada_real_cai_em_um_so_estado(ouro_real):  # exposto + não exposto + sem dado + fora do bioma = valor da linha
    ruins = consultar(f"""SELECT count(*) FROM '{p(ouro_real)}/recortes.parquet'
        WHERE abs(valor_exposto + valor_nao_exposto + valor_sem_dado + valor_fora_do_bioma - valor_nominal) > 0.01""")
    assert ruins == [(0,)]
    assert consultar(f"SELECT count(*) FROM '{p(ouro_real)}/exposicao.parquet' WHERE status NOT IN ('exposto', 'nao_exposto', 'sem_dado', 'fora_do_bioma')") == [(0,)]


def test_percentuais_entre_0_e_100(ouro_real):
    r = f"'{p(ouro_real)}/recortes.parquet'"
    colunas = ("exposto_pct", "sem_dado_pct", "fora_do_bioma_pct", "exposto_entre_classificaveis_pct", "cobertura_pct")
    cond = " OR ".join(f"{c} < 0 OR {c} > 100.000001" for c in colunas)
    assert consultar(f"SELECT count(*) FROM {r} WHERE {cond}") == [(0,)]
    cob = f"'{p(ouro_real)}/cobertura.parquet'"
    assert consultar(f"SELECT count(*) FROM {cob} WHERE valor_no_universo > valor_9_ufs OR cobertura_pct > 100.000001 OR sem_municipio_pct > 100.000001") == [(0,)]


def test_sensibilidade_so_diminui_quando_o_limiar_sobe(ouro_real):
    ruins = consultar(f"""SELECT count(*) FROM (SELECT valor_exposto - lag(valor_exposto) OVER (PARTITION BY definicao ORDER BY limiar) AS dif
        FROM '{p(ouro_real)}/sensibilidade.parquet') WHERE dif > 0""")
    assert ruins == [(0,)]


def test_ipca_de_jan_2013_a_jul_2024(ouro_real):
    assert consultar(f"SELECT count(*), min(ano::INT * 100 + mes), max(ano::INT * 100 + mes) FROM '{p(ouro_real)}/ipca.parquet'") == [(11 * 12 + 7, 201301, 202407)]
    assert consultar(f"SELECT fator_jul2024 = 1 FROM '{p(ouro_real)}/ipca.parquet' WHERE ano = 2024 AND mes = 7") == [(True,)]


def test_idempotente_rodar_de_novo_da_o_mesmo(prata_real, tmp_path):
    impressao = lambda saida, s: consultar(f"SELECT count(*), sum(hash(t)) FROM '{p(saida)}/{s}.parquet' t")[0]
    a = ouro.rodar(prata_real, tmp_path / "a", ouro.PASTA / "ipca_sgs_433.json", False)
    b = ouro.rodar(prata_real, tmp_path / "b", ouro.PASTA / "ipca_sgs_433.json", False)
    assert {s: impressao(a, s) for s in SAIDAS} == {s: impressao(b, s) for s in SAIDAS}


def test_iceberg_grava_le_igual_e_nao_repete_snapshot(ouro_real, tmp_path):
    import pyarrow.parquet as pq
    from iceberg import catalogo, publicar
    chaves = {nome: chave for nome, (chave, _) in ouro.CONTRATO.items()}
    assert all(oque.startswith("snapshot") for oque in publicar(ouro_real, tmp_path, chaves).values())
    assert set(publicar(ouro_real, tmp_path, chaves).values()) == {"sem mudança"}  # 2ª rodada: nenhum snapshot novo
    cat = catalogo(tmp_path)
    for nome in SAIDAS:
        tabela = cat.load_table(f"ouro.{nome}")
        assert len(tabela.history()) == 1, nome
        lido, original = tabela.scan().to_arrow(), pq.read_table(ouro_real / f"{nome}.parquet")
        assert lido.num_rows == original.num_rows, nome
        assert sorted(map(str, lido.to_pylist())) == sorted(map(str, original.to_pylist())), nome
    recortes = cat.load_table("ouro.recortes")
    assert recortes.properties["ps_impacta.chave"] == "definicao, ano, dimensao, categoria"
    assert recortes.schema().find_field("cobertura_pct").doc
