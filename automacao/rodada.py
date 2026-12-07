"""Rodada completa do PS Impacta, com escolha entre local, Airflow e Databricks.

Uso (na raiz do repositório):
  python -m automacao.rodada escolher                       # diagnóstico e recomendação, não roda nada
  python -m automacao.rodada rodar                          # usa a recomendação
  python -m automacao.rodada rodar --modo local --lote data/insercao --powerbi
  python -m automacao.rodada rodar --modo local --de ouro   # recomeça de uma etapa
  python -m automacao.rodada rodar --modo airflow --lote "$PWD/data/insercao"
  python -m automacao.rodada rodar --modo databricks --enviar data/insercao
  python -m automacao.rodada rodar --simular                # só mostra os comandos

Modos:
  local       mesmas etapas e ordem da DAG, no .venv, sem Docker.
  airflow     dispara a DAG impacta_etl_diario no contêiner (make airflow-up antes) e espera o fim.
  databricks  envia o lote ao Volume (opcional) e roda o job "ps impacta - etl diario" pelo CLI.
--powerbi gera os Parquet do Power BI (powerbi/dados) a partir de data/ouro no fim (local e airflow).
"""
import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

from tqdm import tqdm  # regra do pipeline: barra de progresso com tempo

RAIZ = pathlib.Path(__file__).resolve().parents[1]
os.chdir(RAIZ)
PY = sys.executable
DAG = "impacta_etl_diario"
JOB = os.getenv("PS_IMPACTA_JOB", "ps impacta - etl diario")
PERFIL = os.getenv("DATABRICKS_PROFILE", "impacta")
VOLUME = "dbfs:/Volumes/workspace/ps_impacta/insercao"

# Mesma ordem da DAG (dags/etl_diario.py). "insercao" só roda sem --lote (consulta o BigQuery).
ETAPAS = [
    ("insercao", [PY, "-u", "-m", "insercao.insercao"]),
    ("mdcr", [PY, "-u", "-m", "insercao.baixar_mdcr"]),
    ("validar", [PY, "-u", "-m", "automacao.validar_insercao"]),
    ("bronze", [PY, "-u", "bronze/bronze.py"]),
    ("prata", [PY, "-u", "prata/prata.py"]),
    ("ouro", [PY, "-u", "ouro/ouro.py"]),
    ("conciliar", [PY, "-u", "ouro/conciliar.py"]),
    ("marts", [PY, "-u", "ouro/marts.py"]),
    ("conferir", [PY, "-u", "ouro/conferir.py"]),
]
# O exportador do Power BI usa as bibliotecas do painel (app/requirements.lock, com geopandas).
PY_PAINEL = os.getenv("PS_IMPACTA_PY_PAINEL", PY)
POWERBI = ("powerbi", [PY_PAINEL, "-u", "powerbi/scripts/exportar_dados.py", "data/ouro", "app/dados", "powerbi/dados"])


def painel_pronto():
    if sh([PY_PAINEL, "-c", "import geopandas, matplotlib, tqdm"])[0]:
        return True
    tqdm.write(f"{PY_PAINEL} não tem as bibliotecas do painel. Instale com "
               "`pip install -r requirements.txt -r app/requirements.lock` "
               "ou aponte PS_IMPACTA_PY_PAINEL para o Python do painel.")
    return False


def sh(cmd, timeout=60):
    """Roda um comando de diagnóstico; devolve (ok, saída). Nunca levanta erro."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode == 0, (r.stdout + r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as erro:
        return False, str(erro)


def job_id():
    ok, saida = sh(["databricks", "jobs", "list", "-p", PERFIL, "-o", "json"])
    if not ok:
        return None
    try:
        jobs = json.loads(saida)
    except json.JSONDecodeError:
        return None
    jobs = jobs.get("jobs", jobs) if isinstance(jobs, dict) else jobs
    return next((j["job_id"] for j in jobs if j.get("settings", {}).get("name") == JOB), None)


def diagnostico():
    """Confere o que cada modo precisa. Cada item: (pronto, motivo)."""
    d = {}
    ouro = RAIZ / "data/ouro/exposicao.parquet"
    lote = RAIZ / "data/insercao"
    d["lote local"] = (lote.is_dir() and any(lote.iterdir()), str(lote))
    d["ouro local"] = (ouro.is_file(), "data/ouro (Dash e Power BI leem daqui)")
    adc = pathlib.Path.home() / ".config/gcloud/application_default_credentials.json"
    d["gcloud (coleta nova)"] = (adc.is_file(), "credencial ADC para o BigQuery")
    tem_docker = shutil.which("docker") is not None
    d["docker"] = (tem_docker and sh(["docker", "info"], 20)[0], "daemon respondendo")
    ok, saida = sh(["docker", "compose", "ps", "--status", "running", "--services"], 20) if d["docker"][0] else (False, "")
    d["airflow no ar"] = (ok and "airflow" in saida, "make airflow-up")
    tem_cli = shutil.which("databricks") is not None
    d["databricks CLI"] = (tem_cli and sh(["databricks", "current-user", "me", "-p", PERFIL], 30)[0], f"perfil {PERFIL}")
    jid = job_id() if d["databricks CLI"][0] else None
    d["job databricks"] = (jid is not None, f"{JOB} ({jid})" if jid else JOB)
    return d, jid


def recomendar(d):
    """Regra: o painel e o Power BI leem data/ouro local. Airflow e local entregam ali; o Databricks
    entrega no Unity Catalog. Por isso: Airflow > local > Databricks, salvo se a máquina não tiver os dados."""
    if d["airflow no ar"][0]:
        return "airflow", "Airflow no ar: agenda às 02h, histórico e reexecução por tarefa, saída em data/ouro."
    if d["lote local"][0] or d["gcloud (coleta nova)"][0]:
        return "local", "Sem Airflow no ar, mas há lote ou credencial: mesma ordem da DAG, saída em data/ouro."
    if d["job databricks"][0]:
        return "databricks", "Sem dados nem credencial locais; o job do Databricks roda na nuvem (saída no Unity Catalog)."
    return None, "Nenhum modo pronto: rode `make airflow-up`, baixe um lote ou faça `databricks auth login -p impacta`."


TABELA = """
Critério                     | Airflow (Docker)             | Databricks (job)
-----------------------------|------------------------------|--------------------------------
Onde fica a ouro             | data/ouro local (Parquet)    | Unity Catalog (Delta)
Dash e Power BI              | leem direto                  | exigem baixar as tabelas
Motor                        | DuckDB + Polars (o testado)  | PySpark (rota alternativa)
Agenda                       | 02h, máquina ligada          | 02h, na nuvem
Custo                        | zero                         | Free Edition, com cota
Quem acompanha               | quem tem acesso à máquina    | qualquer analista do workspace
Indicado para                | a entrega do case            | demonstrar escala e uso em equipe
"""


def escolher(_args):
    d, _ = diagnostico()
    for item, (ok, motivo) in d.items():
        print(f"  {'✓' if ok else '—'} {item:22} {motivo}")
    print(TABELA)
    modo, motivo = recomendar(d)
    print(f"Recomendação: {modo or 'nenhum'}. {motivo}")
    return 0 if modo else 1


def rodar_etapas(etapas, env, simular):
    barra = tqdm(etapas, desc="Rodada", unit="etapa")
    for nome, cmd in barra:
        barra.set_postfix_str(nome)
        if simular:
            tqdm.write(f"[simular] {nome}: {' '.join(cmd)}")
            continue
        inicio = time.time()
        r = subprocess.run(cmd, env=env)
        if r.returncode:
            dica = f"Recomece com --de {nome}." if nome in dict(ETAPAS) else "Corrija e rode de novo só esse passo."
            tqdm.write(f"FALHOU em {nome} (código {r.returncode}). {dica}")
            return r.returncode
        tqdm.write(f"{nome}: ok em {time.time() - inicio:.0f} s")
    return 0


def modo_local(args):
    env = dict(os.environ)
    etapas = list(ETAPAS)
    if args.lote:
        env["PS_IMPACTA_INSERCAO"] = str(pathlib.Path(args.lote).resolve())
        etapas = [e for e in etapas if e[0] != "insercao"]
    nomes = [n for n, _ in etapas]
    if args.de:
        etapas = etapas[nomes.index(args.de):]
    if args.powerbi:
        if not args.simular and not painel_pronto():
            return 1
        etapas.append(POWERBI)
    return rodar_etapas(etapas, env, args.simular)


def modo_airflow(args):
    base = ["docker", "compose", "exec", "-T", "airflow", "airflow"]
    conf = json.dumps({"lote": str(pathlib.Path(args.lote).resolve())} if args.lote else {})
    cmd = base + ["dags", "trigger", DAG, "-c", conf, "-o", "json"]
    if args.simular:
        tqdm.write("[simular] " + " ".join(cmd))
        return 0
    ok, saida = sh(cmd, 120)
    if not ok:
        tqdm.write(f"Não disparou a DAG: {saida[-400:]}")
        return 1
    run_id = json.loads(saida[saida.index("["):])[0]["dag_run_id"]
    tqdm.write(f"DAG disparada: {run_id}. Acompanhe em http://localhost:8080")
    with tqdm(desc="Airflow", unit="min", bar_format="{desc}: {elapsed} {postfix}") as barra:
        while True:
            _, s = sh(base + ["dags", "list-runs", DAG, "-o", "json"], 120)
            try:
                estado = next(r["state"] for r in json.loads(s[s.index("["):]) if r["run_id"] == run_id)
            except (ValueError, StopIteration, KeyError):
                estado = "?"
            barra.set_postfix_str(estado)
            if estado in ("success", "failed"):
                break
            time.sleep(30)
    if estado != "success":
        tqdm.write("DAG falhou; veja a tarefa vermelha no painel do Airflow.")
        return 1
    if not args.powerbi:
        return 0
    return rodar_etapas([POWERBI], dict(os.environ), False) if painel_pronto() else 1


def modo_databricks(args):
    jid = job_id()
    if jid is None and not args.simular:
        tqdm.write(f"Job '{JOB}' não encontrado no perfil {PERFIL}. Veja databricks/README.md.")
        return 1
    passos = []
    if args.enviar:
        passos.append(("enviar lote", ["databricks", "fs", "cp", "-r", "--overwrite", args.enviar, VOLUME, "-p", PERFIL]))
    passos.append(("job databricks", ["databricks", "jobs", "run-now", str(jid), "-p", PERFIL, "--timeout", "3h"]))
    codigo = rodar_etapas(passos, dict(os.environ), args.simular)
    if not codigo and args.powerbi:
        tqdm.write("Aviso: a ouro do Databricks fica no Unity Catalog; o Power BI local segue com data/ouro.")
    return codigo


def rodar(args):
    modo = args.modo
    if modo is None:
        d, _ = diagnostico()
        modo, motivo = recomendar(d)
        tqdm.write(f"Modo escolhido: {modo or 'nenhum'}. {motivo}")
        if modo is None:
            return 1
    return {"local": modo_local, "airflow": modo_airflow, "databricks": modo_databricks}[modo](args)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="acao", required=True)
    sub.add_parser("escolher", help="diagnóstico e recomendação")
    r = sub.add_parser("rodar", help="roda a rodada completa")
    r.add_argument("--modo", choices=["local", "airflow", "databricks"])
    r.add_argument("--lote", help="pasta de inserção já baixada (não consulta o BigQuery)")
    r.add_argument("--de", choices=[n for n, _ in ETAPAS], help="recomeça desta etapa (modo local)")
    r.add_argument("--enviar", help="pasta enviada ao Volume antes do job (modo databricks)")
    r.add_argument("--powerbi", action="store_true", help="gera powerbi/dados no fim")
    r.add_argument("--simular", action="store_true", help="só mostra os comandos")
    args = p.parse_args()
    sys.exit(escolher(args) if args.acao == "escolher" else rodar(args))


if __name__ == "__main__":
    main()
