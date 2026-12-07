"""Rodada completa do PS Impacta: roda os códigos em ordem e guarda as credenciais.

Uso (na raiz do repositório):
  python -m automacao.rodada                  # coleta nova no BigQuery
  python -m automacao.rodada data/insercao    # usa um lote já baixado (pula a inserção)

Na primeira vez pede as credenciais e as salva em .env (fora do Git).
Para no primeiro erro e diz em qual passo parou.
"""
import os
import pathlib
import subprocess
import sys

from tqdm import tqdm  # regra do pipeline: barra de progresso com tempo

os.chdir(pathlib.Path(__file__).resolve().parents[1])
ENV = pathlib.Path(".env")
PY = sys.executable

# 1. Credenciais: lê o .env; o que faltar é perguntado uma vez e salvo.
cred = dict(l.split("=", 1) for l in ENV.read_text().splitlines() if "=" in l) if ENV.exists() else {}
perguntas = {"GOOGLE_CLOUD_PROJECT": "Projeto do Google Cloud (BigQuery)",
             "PS_IMPACTA_PY_PAINEL": "Python com geopandas para o Power BI (Enter = este Python)"}
for chave, texto in perguntas.items():
    if chave not in cred:
        cred[chave] = input(f"{texto}: ").strip() or (PY if chave == "PS_IMPACTA_PY_PAINEL" else "")
ENV.write_text("".join(f"{k}={v}\n" for k, v in cred.items()))
os.environ.update(cred)
if not (pathlib.Path.home() / ".config/gcloud/application_default_credentials.json").exists():
    subprocess.run(["gcloud", "auth", "application-default", "login"])  # login do Google, uma vez só

# 2. Passos, na mesma ordem da DAG do Airflow.
lote = sys.argv[1] if len(sys.argv) > 1 else None
if lote:
    os.environ["PS_IMPACTA_INSERCAO"] = str(pathlib.Path(lote).resolve())
passos = [
    ("inserção", [PY, "-m", "insercao.insercao"]),
    ("mdcr", [PY, "-m", "insercao.baixar_mdcr"]),
    ("validar", [PY, "-m", "automacao.validar_insercao"]),
    ("bronze", [PY, "bronze/bronze.py"]),
    ("prata", [PY, "prata/prata.py"]),
    ("ouro", [PY, "ouro/ouro.py"]),
    ("conciliar", [PY, "ouro/conciliar.py"]),
    ("marts", [PY, "ouro/marts.py"]),
    ("conferir", [PY, "ouro/conferir.py"]),
    ("dash", [PY, "-m", "automacao.painel"]),
    ("power bi", [cred["PS_IMPACTA_PY_PAINEL"], "powerbi/scripts/exportar_dados.py", "data/ouro", "app/dados", "powerbi/dados"]),
]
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
