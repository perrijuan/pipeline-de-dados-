"""Inserção: baixa os dados brutos, como chegaram. Cada item tenta o GCP (Base dos Dados, Parquet)
e, se falhar, baixa do site oficial (BCB, INPE, IBGE). O que já existe não é baixado de novo.
Uso:   python insercao/insercao.py [--so prodes] [--oficial]
Saída: PS_IMPACTA_INSERCAO (padrão data/insercao), em bigquery/ (GCP) e original/ (site oficial).
GCP:   gcloud auth login && gcloud config set project SEU_PROJETO
       ou GOOGLE_CLOUD_PROJECT + credencial ADC, como no Airflow (compose.yaml)"""
import argparse, os, shutil, subprocess, urllib.request, warnings
from pathlib import Path
import pyarrow.parquet as pq
from tqdm import tqdm  # barra de progresso: itens e, no GCP, linhas baixadas

warnings.filterwarnings("ignore", message="BigQuery Storage module not found")  # só avisa que usa a API REST

RAIZ = Path(__file__).resolve().parents[1]  # raiz do repositório: a saída não depende de onde você roda
BD, BC ="basedosdados", "https://www.bcb.gov.br/htms/sicor"
UFS = "('AC','AM','AP','MA','MT','PA','RO','RR','TO')"  # os 9 estados com território na Amazônia Legal
MUN = f"(SELECT id_municipio FROM `{BD}.br_bd_diretorios_brasil.municipio` WHERE sigla_uf IN {UFS})"  # todas as cidades deles
ANOS = range(2013, 2024)

ITENS = {  # nome: (SQL no GCP, arquivo do GCP, url oficial, arquivo do site)
    **{f"sicor_operacao_{a}": (f"SELECT * FROM `{BD}.br_bcb_sicor.operacao` WHERE ano_emissao = {a} AND sigla_uf IN {UFS}",
        f"bigquery/sicor/operacao/{a}.parquet", f"{BC}/DadosBrutos/SICOR_OPERACAO_BASICA_ESTADO_{a}.gz",
        f"original/sicor/operacao_{a}.gz") for a in ANOS},
    **{f"sicor_complemento_{a}": (f"SELECT * FROM `{BD}.br_bcb_sicor.recurso_publico_complemento_operacao` "
        f"WHERE ano_emissao = {a} AND id_municipio IN {MUN}", f"bigquery/sicor/recurso_publico_complemento_operacao/{a}.parquet",
        f"{BC}/DadosBrutos/SICOR_COMPLEMENTO_OPERACAO_BASICA.gz", "original/sicor/complemento.gz") for a in ANOS},
    "prodes": (f"SELECT * FROM `{BD}.br_inpe_prodes.municipio_bioma` WHERE ano BETWEEN 2009 AND 2023 AND id_municipio IN {MUN}",
        "bigquery/prodes/municipio_bioma.parquet",
        "http://www.dpi.inpe.br/prodesdigital/tabelatxt.php?ano=2023&estado=&ordem=MUNICIPIO&type=tabela&output=txt&",
        "original/prodes/prodes_municipal.txt"),
    "ibge": (f"SELECT * FROM `{BD}.br_bd_diretorios_brasil.municipio` WHERE sigla_uf IN {UFS}", "bigquery/ibge/municipio.parquet",
        "https://servicodados.ibge.gov.br/api/v1/localidades/municipios", "original/ibge/municipios.json"),
    # tabelas de códigos do BCB: só existem no site oficial
    **{f"codigos_{t}": (None, None, f"{BC}/{t}.csv", f"original/sicor/{t}.csv") for t in ("Empreendimento", "CategoriaEmitente", "FonteRecursos", "Programa")},
    "codigos_SICOR_LISTA_IFS": (None, None, f"{BC}/DadosBrutos/SICOR_LISTA_IFS.csv", "original/sicor/SICOR_LISTA_IFS.csv"),
}

def gravar(arq, escrever):
    """Escreve num .part e só renomeia no fim: nunca fica arquivo pela metade."""
    arq.parent.mkdir(parents=True, exist_ok=True)
    tmp = arq.with_name(arq.name + ".part")
    try:
        escrever(tmp)
        if tmp.stat().st_size == 0: raise IOError("arquivo vazio")
        tmp.replace(arq)
    finally:
        tmp.unlink(missing_ok=True)

def via_gcp(sql, arq):
    from google.cloud import bigquery
    if os.environ.get("GOOGLE_CLOUD_PROJECT"):  # contêiner/Airflow: credencial renovável (ADC), sem gcloud na imagem
        bq = bigquery.Client(project=os.environ["GOOGLE_CLOUD_PROJECT"])
    else:  # máquina local: projeto e token do gcloud
        from google.oauth2.credentials import Credentials
        gcloud = lambda *a: subprocess.run(["gcloud", *a], capture_output=True, text=True, check=True).stdout.strip()
        bq = bigquery.Client(project=gcloud("config", "get-value", "project"), credentials=Credentials(gcloud("auth", "print-access-token")))
    teto = bigquery.QueryJobConfig(maximum_bytes_billed=50 * 10**9)  # acima de 50 GB o BigQuery recusa e não cobra
    gravar(arq, lambda tmp: pq.write_table(bq.query(sql, job_config=teto).to_arrow(progress_bar_type="tqdm"), tmp))

def via_site(url, arq):
    def baixar(tmp):
        try:  # 1ª tentativa: httpx
            import httpx
            with httpx.stream("GET", url, timeout=300, follow_redirects=True) as r, open(tmp, "wb") as f:
                r.raise_for_status()
                for bloco in r.iter_bytes(1 << 20): f.write(bloco)
        except Exception:  # reserva: biblioteca padrão do Python
            req = urllib.request.Request(url, headers={"User-Agent": "ps-impacta"})
            with urllib.request.urlopen(req, timeout=300) as r, open(tmp, "wb") as f: shutil.copyfileobj(r, f)
    gravar(arq, baixar)

def coletar(saida=None, so="", oficial=False):
    saida = Path(saida or os.environ.get("PS_IMPACTA_INSERCAO", RAIZ / "data/insercao"))
    log, itens = {}, [n for n in ITENS if so in n]
    tqdm.write(f"{len(itens)} itens -> {saida}")
    for nome in (barra := tqdm(itens, unit="item")):
        sql, arq_gcp, url, arq_site = ITENS[nome]
        barra.set_description(nome)  # o GCP pode levar minutos por item
        if (arq_gcp and (saida / arq_gcp).exists()) or (saida / arq_site).exists():
            log[nome] = "já existia"; tqdm.write(f"{nome}: já existia"); continue
        try:
            if oficial or not sql: raise RuntimeError("GCP pulado")
            via_gcp(sql, saida / arq_gcp); log[nome] = "gcp"
        except Exception as erro_gcp:
            try:
                via_site(url, saida / arq_site); log[nome] = "site oficial"
            except Exception as erro_site:
                log[nome] = f"FALHOU (gcp: {str(erro_gcp)[:80]} | site: {str(erro_site)[:80]})"
        tqdm.write(f"{nome}: {log[nome]}")
    return log

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--so", default="", help="só itens com esse texto no nome (ex.: prodes, operacao_2023)")
    a.add_argument("--oficial", action="store_true", help="pula o GCP e baixa só dos sites oficiais")
    a = a.parse_args()
    log = coletar(so=a.so, oficial=a.oficial)
    raise SystemExit(any(m.startswith("FALHOU") for m in log.values()))
