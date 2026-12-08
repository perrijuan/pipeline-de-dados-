"""Rodada completa do PS Impacta: roda os códigos em ordem e guarda as credenciais.

Uso (na raiz do repositório):
  python -m automacao.rodada                  # coleta nova no BigQuery
  python -m automacao.rodada data/insercao    # usa um lote já baixado (pula a inserção)
  python -m automacao.rodada --oficial        # sem Google Cloud: baixa dos sites oficiais e converte
  python -m automacao.rodada --publicar       # ao final, envia os Parquet à branch data-view (aciona o painel)

Na primeira vez pede as credenciais e as salva em .env (fora do Git). Com --oficial não pede o projeto
do Google nem faz login: a inserção vai direto aos sites do BCB, INPE e IBGE.
Reserva automática: se o GCP falhar em algum item, a inserção baixa do site oficial e o passo
"oficial" converte esses arquivos para o formato que a bronze lê (sem nada a fazer quando o GCP deu certo).
Para no primeiro erro e diz em qual passo parou.
"""
import os
import pathlib
import shutil
import subprocess
import sys

from tqdm import tqdm  # regra do pipeline: barra de progresso com tempo

os.chdir(pathlib.Path(__file__).resolve().parents[1])
ENV = pathlib.Path(".env")
PY = sys.executable

args = sys.argv[1:]
oficial = "--oficial" in args          # modo sem Google Cloud
publicar = "--publicar" in args        # no fim, envia os dados à data-view e aciona o workflow do painel
args = [a for a in args if a not in ("--oficial", "--publicar")]

# 1. Credenciais: lê o .env; o que faltar é perguntado uma vez e salvo.
cred = dict(l.split("=", 1) for l in ENV.read_text().splitlines() if "=" in l) if ENV.exists() else {}
perguntas = {"GOOGLE_CLOUD_PROJECT": "Projeto do Google Cloud (BigQuery)",
             "PS_IMPACTA_PY_PAINEL": "Python com geopandas para o Power BI (Enter = este Python)"}
for chave, texto in perguntas.items():
    if chave not in cred and not (oficial and chave == "GOOGLE_CLOUD_PROJECT"):
        cred[chave] = input(f"{texto}: ").strip() or (PY if chave == "PS_IMPACTA_PY_PAINEL" else "")
ENV.write_text("".join(f"{k}={v}\n" for k, v in cred.items()))
os.environ.update(cred)
adc = pathlib.Path.home() / ".config/gcloud/application_default_credentials.json"
if not oficial and not adc.exists():
    if shutil.which("gcloud"):
        subprocess.run(["gcloud", "auth", "application-default", "login"])  # login do Google, uma vez só
    else:
        tqdm.write("gcloud não instalado: a inserção usa os sites oficiais (reserva).")

# 2. Passos, na mesma ordem da DAG do Airflow.
lote = args[0] if args else None
if lote:
    os.environ["PS_IMPACTA_INSERCAO"] = str(pathlib.Path(lote).resolve())
passos = [
    ("inserção", [PY, "-m", "insercao.insercao", *(["--oficial"] if oficial else [])]),
    ("mdcr", [PY, "-m", "insercao.baixar_mdcr"]),
    ("oficial", [PY, "-m", "insercao.oficial"]),  # reserva: converte o que veio dos sites; sem nada a fazer se veio tudo do GCP
    ("validar", [PY, "-m", "automacao.validar_insercao"]),
    ("bronze", [PY, "etl/bronze/bronze.py"]),
    ("prata", [PY, "etl/prata/prata.py"]),
    ("ouro", [PY, "etl/ouro/ouro.py"]),
    ("conciliar", [PY, "etl/ouro/conciliar.py"]),
    ("marts", [PY, "etl/ouro/marts.py"]),
    ("conferir", [PY, "etl/ouro/conferir.py"]),
    ("dash", [PY, "-m", "automacao.painel"]),
    ("power bi", [cred["PS_IMPACTA_PY_PAINEL"], "powerbi/scripts/exportar_dados.py", "data/ouro", "app/dados", "powerbi/dados"]),
]
if publicar:
    passos.append(("data-view", [PY, "-m", "automacao.publicar_dados"]))
if lote:
    passos = passos[1:]

# 3. Roda em ordem e para no primeiro erro.
for nome, cmd in tqdm(passos, desc="Rodada", unit="passo"):
    if nome == "power bi" and subprocess.run([cmd[0], "-c", "import geopandas"], capture_output=True).returncode:
        tqdm.write("power bi: pulado, falta geopandas (pip install -r app/requirements.lock)")
        continue
    tqdm.write(f"→ {nome}")
    if subprocess.run(cmd).returncode:
        sys.exit(f"Parou em: {nome}")
tqdm.write("Rodada completa.")
