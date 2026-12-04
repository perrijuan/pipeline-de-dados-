"""Testes da prata: pytest prata/   (bronze sintética pequena, sem dados reais: roda num clone limpo e no CI)."""
import duckdb, pytest
from deltalake import write_deltalake, CommitProperties
from prata import rodar, conectar, TABELAS
from check import resultados

con = duckdb.connect()  # conexão própria: a padrão do duckdb é compartilhada com os outros testes
ARQUIVOS = [*TABELAS, *(f"_quarentena/{n}" for n in TABELAS)]
impressao = lambda arq: con.execute(f"SELECT count(*), sum(hash(t)) FROM '{arq}' t").fetchone()  # linhas + soma dos hashes

# Dados de exemplo (inventados). Operação: A1 e A2 válidas, B1 válida (município fora da Amazônia Legal),
# depois chave nula, valor negativo, UF fora, CNPJ com 9 dígitos e uma parcela de 2012 (fora do período).
BRONZE = {
"sicor_operacao": """SELECT * FROM (VALUES
    ('A','1',2015,8,'pa','01010101010101','2222','1','100','5','9','1234567',100.50,DATE '0001-12-29'),
    ('A','2',2015,3,'PA','01010101010101','3333','10','100','99','','12345678',200.00,DATE '2015-04-01'),
    ('B','1',2016,1,'MA','01010101010101','2222','1','100','1','9','12345678',50.00,NULL),
    (NULL,'1',2016,1,'PA','  ','2222','1','100','1','9','12345678',10.00,NULL),
    ('C','1',2017,1,'PA','01010101010101','2222','1','100','1','9','12345678',-5.00,NULL),
    ('D','1',2018,1,'SP','01010101010101','2222','1','100','1','9','12345678',7.00,NULL),
    ('E','1',2019,1,'PA','01010101010101','2222','1','100','1','9','123456789',8.00,NULL),
    ('F','1',2012,1,'PA','01010101010101','2222','1','100','1','9','12345678',9.00,NULL))
    t(id_referencia_bacen, numero_ordem, ano_emissao, mes_emissao, sigla_uf, id_empreendimento, id_categoria_emitente, id_programa,
      id_fonte_recurso, id_instrumento_credito, id_tipo_seguro, cnpj_basico_instituicao_financeira, valor_parcela_credito, data_inicio_plantio)""",
"sicor_complemento": """SELECT * FROM (VALUES ('A','1',2015,'1500107'), ('A','1',2015,'1500107'), ('B','1',2016,'2100055'))
    t(id_referencia_bacen, numero_ordem, ano_emissao, id_municipio)""",
"ibge_municipio": """SELECT * FROM (VALUES ('1500107','Cidade  A','PA',1,'1'), ('2100055','Cidade B','MA',0,'2'), ('3550308','Cidade C','SP',0,'3'))
    t(id_municipio, nome, sigla_uf, amazonia_legal, id_municipio_bcb)""",
"prodes_municipio_bioma": """SELECT * FROM (VALUES ('1500107','Amazônia',2009,100.0,10.0), ('1500107','Amazônia',2010,100.0,12.0),
    ('1500107','Cerrado',2010,50.0,5.0), ('1500107','Amazônia',2011,100.0,11.0)) t(id_municipio, bioma, ano, area_total, desmatado)""",
"bcb_empreendimento": """SELECT * FROM (VALUES ('01010101010101','01/01/2013','31/12/2099','CUSTEIO','AGRÍCOLA','LAVOURA','SOJA'))
    t("#CODIGO", DATA_INICIO, DATA_FIM, FINALIDADE, ATIVIDADE, MODALIDADE, PRODUTO)""",
"bcb_categoria_emitente": """SELECT * FROM (VALUES ('2222','Pequeno Produtor Rural','01/01/2013',NULL), ('3333','Médio Produtor Rural','01/01/2013',NULL))
    t("#CODIGO", DESCRICAO, DATA_INICIO, DATA_FIM)""",
"bcb_instituicao": """SELECT * FROM (VALUES ('01234567','Banco X','BANCO PÚBLICO'), ('12345678','Coop Y','COOPERATIVA DE CRÉDITO'))
    t("#CNPJ_IF", NOME_IF, SEGMENTO_IF)""",
"bcb_fonte_recurso": """SELECT * FROM (VALUES ('0100','TESOURO NACIONAL','01/11/2011','31/12/2099')) t("#CODIGO", DESCRICAO, DATA_INICIO, DATA_FIM)""",
"bcb_programa": """SELECT * FROM (VALUES ('0001','PRONAF','01/11/2011','31/12/2099','Pode')) t("#CODIGO", DESCRICAO, DATA_INICIO, DATA_FIM, FINANCIAMENTO)""",
}

def bronze_sintetica(pasta, complemento=BRONZE["sicor_complemento"]):
    for nome, sql in {**BRONZE, "sicor_complemento": complemento}.items():
        extra = ", make_date(ano_emissao::INT, mes_emissao::INT, 1) data_emissao, NULL::DATE data_fim_colheita" if nome == "sicor_operacao" else ""
        dados = con.sql(f"SELECT *{extra}, '{nome}.csv' _arquivo FROM ({sql})").arrow().read_all()
        write_deltalake(pasta / nome, dados, mode="overwrite", commit_properties=CommitProperties(custom_metadata={"lote": "teste"}))
    return pasta

@pytest.fixture(scope="module")
def duas_rodadas(tmp_path_factory):
    bronze, pasta = bronze_sintetica(tmp_path_factory.mktemp("bronze")), tmp_path_factory.mktemp("prata")
    saida = rodar(pasta, bronze)
    primeira, checks = {a: impressao(saida / f"{a}.parquet") for a in ARQUIVOS}, list(resultados)
    rodar(pasta, bronze)
    return saida, primeira, checks

def test_idempotencia(duas_rodadas):  # tabelas e quarentena
    saida, primeira, _ = duas_rodadas
    assert {a: impressao(saida / f"{a}.parquet") for a in ARQUIVOS} == primeira

def test_checagens_passam(duas_rodadas):  # chave única, nulos e tipos pelo contrato, reconciliação de linhas e de valor, domínios
    assert [c for c in duas_rodadas[2] if c[3]] == []

def test_nada_some_quarentena_com_motivo(duas_rodadas):
    q = con.execute(f"SELECT motivo, linha->>'id_referencia_bacen' FROM '{duas_rodadas[0]}/_quarentena/credito.parquet' ORDER BY 2").fetchall()
    assert q == [("valor_invalido", "C"), ("uf_fora_do_recorte", "D"), ("formato_invalido", "E"), ("chave_nula", None)]

def test_limpeza_do_credito(duas_rodadas):
    linhas = con.execute(f"""SELECT id_referencia_bacen || numero_ordem, sigla_uf, cnpj_basico_if, id_instrumento_credito, id_programa,
        data_inicio_plantio, ano_prodes_emissao, situacao_municipio, eh_termo_adesao_proagro, id_tipo_seguro
        FROM '{duas_rodadas[0]}/credito.parquet' ORDER BY 1""").fetchall()
    assert [l[0] for l in linhas] == ["A1", "A2", "B1"]  # F (2012) ficou fora pelo período
    a1, a2, b1 = linhas
    assert a1[1:9] == ("PA", "01234567", "05", "0001", None, 2016, "amazonia_legal", False)  # 'pa', zeros à esquerda, data 0001 vira NULL
    assert (a2[7], a2[8], a2[9]) == ("sem_complemento", True, None)  # instrumento 99 é marcado, não filtrado; '' vira NULL
    assert b1[7] == "fora_amazonia_legal"

def test_desmatamento_soma_incrementos_por_bioma(duas_rodadas):
    d = con.execute(f"SELECT ano_prodes, incremento_km2, biomas_sem_incremento FROM '{duas_rodadas[0]}/desmatamento.parquet' ORDER BY 1").fetchall()
    assert [(a, float(i) if i is not None else None, b) for a, i, b in d] == [(2009, None, 1), (2010, 2.0, 1), (2011, -1.0, 0)]

def test_dimensoes(duas_rodadas):
    s = duas_rodadas[0]
    assert con.execute(f"SELECT nome_municipio, eh_amazonia_legal FROM '{s}/municipio.parquet' ORDER BY 1").fetchall() == \
        [("Cidade A", True), ("Cidade B", False)]  # espaços colapsados; SP fora das 9 UFs
    assert con.execute(f"SELECT porte FROM '{s}/categoria_emitente.parquet' ORDER BY 1").fetchall() == [("medio",), ("pequeno",)]
    assert con.execute(f"SELECT tipo_instituicao FROM '{s}/instituicao.parquet' ORDER BY 1").fetchall() == [("cooperativa",), ("publico",)]

def test_dois_municipios_param_a_carga(tmp_path):
    bronze = bronze_sintetica(tmp_path / "bronze", """SELECT * FROM (VALUES ('A','1',2015,'1500107'), ('A','1',2015,'2100055'))
        t(id_referencia_bacen, numero_ordem, ano_emissao, id_municipio)""")
    with pytest.raises(SystemExit, match="carga parada"):
        rodar(tmp_path / "prata", bronze)

def test_macros():
    con = conectar(".")  # sem bronze: só as macros
    assert con.execute("SELECT txt('   '), txt(' a   b '), cod('123', 8), cod('123456789', 8), dt('31/12/2099', '%d/%m/%Y')").fetchone() \
        == (None, "a b", "00000123", "123456789", None)
