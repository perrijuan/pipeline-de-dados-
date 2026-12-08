"""ETL diário do PS Impacta, todo dia às 02h (horário de São Paulo).

Ordem das tarefas: buscar -> bronze -> prata -> ouro -> conciliar -> marts -> conferir -> painel
O passo painel atualiza app/dados (os dados do Dash) só depois de a ouro passar na conferência.
A MDCR (BCB) entra na inserção, passa por bronze e prata e é conciliada com a ouro.

Para reprocessar um lote já baixado, sem consultar o BigQuery,
dispare a DAG com o parâmetro {"lote": "/caminho/da/insercao"}.
"""
import os
import subprocess

import pendulum
from airflow.sdk import Param, dag, get_current_context, task

CODIGO = os.environ["PS_IMPACTA_CODIGO"]       # clone do repositório, montado pelo compose.yaml
PYTHON = "/home/airflow/etl-venv/bin/python"   # Python com as bibliotecas do pipeline (Dockerfile)


def rodar(comando, lote=None):
    """Roda um passo do pipeline. Se o passo falhar, a tarefa falha."""
    env = dict(os.environ)
    if lote:
        env["PS_IMPACTA_INSERCAO"] = lote
    subprocess.run([PYTHON, "-u", *comando.split()], cwd=CODIGO, env=env, check=True)


@dag(
    dag_id="impacta_etl_diario",
    schedule="0 2 * * *",                # todo dia às 02h
    start_date=pendulum.datetime(2026, 12, 1, tz="America/Sao_Paulo"),
    catchup=False,                       # não roda os dias passados
    max_active_runs=1,                   # nunca duas cargas ao mesmo tempo
    params={"lote": Param(None, type=["null", "string"])},
    tags=["ps-impacta"],
)
def etl_diario():

    @task(retries=1)
    def buscar():
        lote = get_current_context()["params"]["lote"]
        if not lote:  # sem lote informado: faz uma busca nova no BigQuery
            agora = pendulum.now("America/Sao_Paulo").format("YYYY-MM-DD_HHmm")
            lote = f"{CODIGO}/data/coletas/{agora}"
            rodar("-m insercao.insercao", lote)
        rodar("-m insercao.baixar_mdcr", lote)  # só baixa o que ainda não está no lote
        rodar("-m insercao.oficial", lote)       # reserva: converte o que veio dos sites oficiais (nada se veio do GCP)
        rodar("-m automacao.validar_insercao", lote)
        return lote

    @task
    def bronze(lote):
        rodar("etl/bronze/bronze.py", lote)

    @task
    def prata():
        rodar("etl/prata/prata.py")

    @task
    def ouro():
        rodar("etl/ouro/ouro.py")

    @task
    def conciliar():
        rodar("etl/ouro/conciliar.py")

    @task
    def marts():
        rodar("etl/ouro/marts.py")

    @task
    def conferir():
        rodar("etl/ouro/conferir.py")

    @task
    def painel():  # só depois da conferência: atualiza app/dados, que o Dash lê
        rodar("-m automacao.painel")

    bronze(buscar()) >> prata() >> ouro() >> conciliar() >> marts() >> conferir() >> painel()


etl_diario()
