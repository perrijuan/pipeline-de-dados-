"""Inserção pelo GCP: tabelas tratadas da Base dos Dados (BigQuery) em Parquet, um arquivo por consulta.
Login: `gcloud auth login` (ou `gcloud auth application-default login`). Cada consulta tem teto de GB."""
import datetime, subprocess
import google.auth, google.auth.credentials, pyarrow.parquet as pq
from google.cloud import bigquery

ANOS = range(2013, 2024)
UFS = "('AC','AM','AP','MA','MT','PA','RO','RR','TO')"
AMAZONIA = "(SELECT id_municipio FROM `basedosdados.br_bd_diretorios_brasil.municipio` WHERE amazonia_legal = 1)"

SICOR_POR_ANO = {  # tabela: filtro extra (todas são particionadas por ano de emissão)
    "operacao": f"AND sigla_uf IN {UFS}",
    "recurso_publico_complemento_operacao": f"AND id_municipio IN {AMAZONIA}",
    **dict.fromkeys(["saldo", "liberacao", "operacoes_desclassificadas", "recurso_publico_mutuario",
                     "recurso_publico_propriedade", "recurso_publico_cooperado", "recurso_publico_gleba",
                     "proagro_cop", "proagro_complemento_cop", "proagro_rcp", "proagro_complemento_rcp",
                     "proagro_rcp_gleba", "proagro_parcela", "proagro_sumula_julgamento"], ""),
}
CONSULTAS = {  # arquivo na inserção: SQL
    **{f"sicor/{t}/{a}.parquet": f"SELECT * FROM `basedosdados.br_bcb_sicor.{t}` WHERE ano_emissao = {a} {f}"
       for t, f in SICOR_POR_ANO.items() for a in ANOS},
    **{f"sicor/{t}.parquet": f"SELECT * FROM `basedosdados.br_bcb_sicor.{t}`"
       for t in ("empreendimento", "fonte_recurso", "instituicao_financeira", "dicionario")},
    "prodes/municipio_bioma.parquet": "SELECT * FROM `basedosdados.br_inpe_prodes.municipio_bioma` "
                                      f"WHERE ano BETWEEN 2010 AND 2023 AND id_municipio IN {AMAZONIA}",  # 2010: janela antes de 2013
    "estban/municipio.parquet": "SELECT * FROM `basedosdados.br_bcb_estban.municipio` "
                                f"WHERE ano BETWEEN 2013 AND 2023 AND id_municipio IN {AMAZONIA}",
    "ibge/municipio.parquet": "SELECT * FROM `basedosdados.br_bd_diretorios_brasil.municipio` WHERE amazonia_legal = 1",
}

class TokenGcloud(google.auth.credentials.Credentials):
    """Login do gcloud que renova o token sozinho (vence em 1 h; a coleta leva horas)."""
    def refresh(self, request):
        self.token = subprocess.run(["gcloud", "auth", "print-access-token"], capture_output=True, text=True, check=True).stdout.strip()
        self.expiry = datetime.datetime.now(datetime.UTC).replace(tzinfo=None) + datetime.timedelta(minutes=45)

def conectar(projeto=None):
    """Credencial padrão do Google; se não houver, o login do gcloud."""
    try:
        cred, proj = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    except google.auth.exceptions.DefaultCredentialsError:
        cred, proj = TokenGcloud(), None
    projeto = projeto or proj or subprocess.run(["gcloud", "config", "get-value", "project"], capture_output=True, text=True).stdout.strip()
    return bigquery.Client(project=projeto, credentials=cred)

def estimar_gb(bq, sql):
    """Quanto a consulta leria, sem custo (dry run). Se a Base dos Dados não estimar, usa o tamanho da tabela."""
    job = bq.query(sql, job_config=bigquery.QueryJobConfig(dry_run=True, use_query_cache=False))
    return (job.total_bytes_processed or bq.get_table(sql.split("`")[1]).num_bytes) / 1e9

def salvar(bq, sql, destino, limite_gb=50):
    """Grava em partes (sem carregar tudo na memória) num .part que só vira .parquet no fim: nunca fica arquivo pela metade."""
    linhas = bq.query(sql, job_config=bigquery.QueryJobConfig(maximum_bytes_billed=int(limite_gb * 1e9))).result(page_size=200_000)
    parcial = destino.with_suffix(".part"); destino.parent.mkdir(parents=True, exist_ok=True)
    escritor = None
    for lote in linhas.to_arrow_iterable():
        escritor = escritor or pq.ParquetWriter(parcial, lote.schema)
        escritor.write_batch(lote)
    if escritor: escritor.close()
    else: pq.write_table(bq.query(sql + " LIMIT 0").to_arrow(), parcial)  # sem linhas: grava só as colunas
    parcial.replace(destino)
