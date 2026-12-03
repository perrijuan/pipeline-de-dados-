"""bronze_gcp: coleta os dados tratados da Base dos Dados (BigQuery) em Parquet.

Uso:
  python bronze_gcp.py                 # coleta tudo em datalake/bronze/bigquery
  python bronze_gcp.py --check         # só mostra quantos GB cada consulta leria (sem custo)
  python bronze_gcp.py --so prodes     # só as tabelas cujo nome contém "prodes"

Login: `gcloud auth login` (ou `gcloud auth application-default login`) e projeto no `gcloud config`.
Cada consulta filtra por ano e tem teto de GB: acima do teto o BigQuery recusa e não cobra.
"""
import argparse
import datetime
import subprocess
from pathlib import Path

import google.auth
import google.auth.credentials
import pyarrow.parquet as pq
from google.cloud import bigquery
from tqdm import tqdm

DESTINO = Path("datalake/bronze/bigquery")
ANOS = range(2013, 2024)
AMAZONIA = "(SELECT id_municipio FROM `basedosdados.br_bd_diretorios_brasil.municipio` WHERE amazonia_legal = 1)"
UFS = "('AC','AM','AP','MA','MT','PA','RO','RR','TO')"

# Tabelas do Sicor com partição por ano de emissão: uma consulta (e um arquivo) por ano.
SICOR_POR_ANO = {
    "operacao": f"AND sigla_uf IN {UFS}",
    "recurso_publico_complemento_operacao": f"AND id_municipio IN {AMAZONIA}",
    "saldo": "", "liberacao": "", "operacoes_desclassificadas": "",
    "recurso_publico_mutuario": "", "recurso_publico_propriedade": "",
    "recurso_publico_cooperado": "", "recurso_publico_gleba": "",
    "proagro_cop": "", "proagro_complemento_cop": "", "proagro_rcp": "", "proagro_complemento_rcp": "",
    "proagro_rcp_gleba": "", "proagro_parcela": "", "proagro_sumula_julgamento": "",
}

CONSULTAS = {
    f"sicor/{t}/{a}.parquet": f"SELECT * FROM `basedosdados.br_bcb_sicor.{t}` WHERE ano_emissao = {a} {filtro}"
    for t, filtro in SICOR_POR_ANO.items() for a in ANOS
}
CONSULTAS |= {f"sicor/{t}.parquet": f"SELECT * FROM `basedosdados.br_bcb_sicor.{t}`"
              for t in ("empreendimento", "fonte_recurso", "instituicao_financeira", "dicionario")}
CONSULTAS |= {
    "prodes/municipio_bioma.parquet":   # desde 2010 para a janela de 3 anos antes de 2013
        f"SELECT * FROM `basedosdados.br_inpe_prodes.municipio_bioma` "
        f"WHERE ano BETWEEN 2010 AND 2023 AND id_municipio IN {AMAZONIA}",
    "estban/municipio.parquet":
        f"SELECT * FROM `basedosdados.br_bcb_estban.municipio` "
        f"WHERE ano BETWEEN 2013 AND 2023 AND id_municipio IN {AMAZONIA}",
    "ibge/municipio.parquet":
        "SELECT * FROM `basedosdados.br_bd_diretorios_brasil.municipio` WHERE amazonia_legal = 1",
}


class TokenGcloud(google.auth.credentials.Credentials):
    """Login do gcloud que renova o token sozinho (ele vence em 1 hora e a coleta leva horas)."""
    def refresh(self, request):
        self.token = subprocess.run(["gcloud", "auth", "print-access-token"],
                                    capture_output=True, text=True, check=True).stdout.strip()
        # google-auth compares expiry with a timezone-naive UTC timestamp.
        agora_utc = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
        self.expiry = agora_utc + datetime.timedelta(minutes=45)


def conectar(projeto):
    """Usa a credencial padrão; se não houver, usa o login do gcloud."""
    try:
        cred, proj = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    except google.auth.exceptions.DefaultCredentialsError:
        cred, proj = TokenGcloud(), None
    if not (projeto or proj):
        projeto = subprocess.run(["gcloud", "config", "get-value", "project"],
                                 capture_output=True, text=True).stdout.strip()
    return bigquery.Client(project=projeto or proj, credentials=cred)


def salvar(bq, sql, destino, limite_gb):
    """Grava o resultado em partes, sem carregar a tabela inteira na memória."""
    cfg = bigquery.QueryJobConfig(maximum_bytes_billed=int(limite_gb * 1e9))
    linhas = bq.query(sql, job_config=cfg).result(page_size=200_000)
    parcial = destino.with_suffix(".part")
    destino.parent.mkdir(parents=True, exist_ok=True)
    escritor = None
    for lote in linhas.to_arrow_iterable():
        if escritor is None:
            escritor = pq.ParquetWriter(parcial, lote.schema)
        escritor.write_batch(lote)
    if escritor is None:            # consulta sem linhas: grava só as colunas
        pq.write_table(bq.query(sql + " LIMIT 0").to_arrow(), parcial)
    else:
        escritor.close()
    parcial.rename(destino)         # só vira .parquet quando terminou, então nunca fica arquivo pela metade


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--check", action="store_true", help="só estima GB, sem baixar")
    a.add_argument("--so", default="", help="filtra pelo nome do arquivo (ex.: prodes, operacao)")
    a.add_argument("--projeto", help="projeto GCP que paga a consulta (padrão: o do gcloud)")
    a.add_argument("--limite-gb", type=float, default=50, help="teto de GB por consulta")
    a = a.parse_args()

    bq = conectar(a.projeto)
    consultas = {k: v for k, v in CONSULTAS.items() if a.so in k}
    print(f"Projeto: {bq.project} | {len(consultas)} consultas")

    total_gb, falhas = 0.0, []
    for nome, sql in tqdm(consultas.items(), desc="Total", unit="tabela"):
        destino = DESTINO / nome
        try:
            if a.check:
                job = bq.query(sql, job_config=bigquery.QueryJobConfig(dry_run=True, use_query_cache=False))
                # A Base dos Dados nem sempre devolve a estimativa; aí vale o tamanho da tabela como teto.
                gb = (job.total_bytes_processed or bq.get_table(sql.split("`")[1]).num_bytes) / 1e9
                total_gb += gb
                if gb > a.limite_gb:
                    tqdm.write(f"[!] {nome}: até {gb:.1f} GB (acima do teto de {a.limite_gb:.0f} GB)")
                continue
            if destino.exists():
                continue
            salvar(bq, sql, destino, a.limite_gb)
        except Exception as e:
            erro = (str(e).splitlines() or [type(e).__name__])[0][:200]
            falhas.append((nome, erro))
            tqdm.write(f"[ ] {nome}: {erro}")    # mostra na hora, não só no fim

    if a.check:
        print(f"Total estimado (teto): {total_gb:.1f} GB (cota gratuita: 1 TB/mês)")
    for nome, erro in falhas:
        print(f"[ ] {nome}: {erro}")
    print(f"{len(consultas) - len(falhas)}/{len(consultas)} ok")


if __name__ == "__main__":
    main()
