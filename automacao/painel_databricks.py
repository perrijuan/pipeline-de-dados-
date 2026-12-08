"""Caminho alternativo: dados do painel vindos do Databricks (job "ps impacta - etl diario").

Uso (na raiz; credencial pelo perfil do CLI ou DATABRICKS_HOST/DATABRICKS_TOKEN no ambiente):
  python -m automacao.painel_databricks            # baixa o volume painel, monta, confere e atualiza a cópia
  python -m automacao.painel_databricks --rodar    # antes roda o job inteiro (0_validar ... 5_exportar)

Passos: (job) -> baixa /Volumes/<catálogo>/<schema>/painel -> monta build/databricks/dados
(estrela do painel com automacao/estrela.py, a mesma da rota principal; conciliação em CSV com DuckDB)
-> contrato de dados (validar_painel) -> só se passar,
copia para o destino (padrão: databricks/dashboard/dados, a cópia do painel). prodes_h3 e o GeoJSON são fixos.
"""
import argparse
import os
import pathlib
import shutil
import subprocess
import sys

import duckdb
from tqdm import tqdm  # regra do pipeline: barra de progresso com tempo

RAIZ = pathlib.Path(__file__).resolve().parents[1]
os.chdir(RAIZ)
sys.path.insert(0, str(RAIZ / "databricks"))
from config import CATALOGO, SCHEMA  # noqa: E402  (mesmo catálogo/schema dos notebooks)
sys.path.insert(0, str(RAIZ))
from automacao import estrela  # noqa: E402  (mesma estrela da rota principal)

JOB = os.getenv("DATABRICKS_JOB_ID") or "595236979209161"  # "ps impacta - etl diario"
VOLUME = f"dbfs:/Volumes/{CATALOGO}/{SCHEMA}/painel"
TABELAS = ["cobertura", "recortes", "sensibilidade", "comparacao_cpi", "definicao", "mapa_municipio", "concentracao"]
CONCILIACAO = ["ano", "exposicao", "fonte", "uf_ano"]
# o Spark não guarda ordem: a mesma de etl/ouro/conciliar.py, para o CSV sair idêntico ao da rota local
ORDEM = {"ano": "ano NULLS LAST", "exposicao": "base, ano NULLS LAST",
         "fonte": "mdcr_amazonia_legal DESC", "uf_ano": "ano, sigla_uf"}
FIXOS = ["prodes_h3.parquet", "municipios.geojson"]  # não saem do Databricks; vêm de app/dados
ORIGEM_FIXOS = RAIZ / "app" / "dados"


def cli(*args, timeout=None):
    cmd = ["databricks", *args]
    if os.getenv("DATABRICKS_CONFIG_PROFILE") is None and not os.getenv("DATABRICKS_HOST"):
        cmd += ["-p", "impacta"]  # perfil local; no Actions vêm DATABRICKS_HOST e DATABRICKS_TOKEN
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if r.returncode:
        sys.exit(f"databricks {' '.join(args)} falhou: {(r.stderr or r.stdout).strip()[-800:]}")
    return r.stdout


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rodar", action="store_true", help="roda o job do Databricks antes de baixar")
    ap.add_argument("--destino", type=pathlib.Path, default=pathlib.Path(os.getenv("PS_DATABRICKS_DADOS", "databricks/dashboard/dados")))
    ap.add_argument("--relatorio", type=pathlib.Path, default=pathlib.Path("build/databricks/contrato_dados.json"))
    a = ap.parse_args()

    baixados = RAIZ / "build" / "databricks" / "volume"
    montado = RAIZ / "build" / "databricks" / "dados"
    for p in (baixados, montado / "conciliacao"):
        p.mkdir(parents=True, exist_ok=True)

    if a.rodar:
        tqdm.write(f"→ rodando o job {JOB} (espera terminar; leva alguns minutos)")
        cli("jobs", "run-now", JOB, "--timeout", "120m", timeout=2 * 60 * 60 + 60)
        tqdm.write("→ job terminou com sucesso")

    nomes = TABELAS + [f"conciliacao_{t}" for t in CONCILIACAO]
    for nome in tqdm(nomes, desc="Baixando do volume", unit="arquivo"):
        cli("fs", "cp", f"{VOLUME}/{nome}.parquet", str(baixados / f"{nome}.parquet"), "--overwrite")

    with duckdb.connect() as con:
        for nome in tqdm(CONCILIACAO + FIXOS, desc="Montando dados", unit="arquivo"):
            if nome in FIXOS:
                shutil.copyfile(ORIGEM_FIXOS / nome, montado / nome)
            else:
                origem = (baixados / f"conciliacao_{nome}.parquet").as_posix()
                con.execute(f"COPY (SELECT * FROM '{origem}' ORDER BY {ORDEM[nome]}) TO '{(montado / 'conciliacao' / f'{nome}.csv').as_posix()}' (HEADER)")
        # as tabelas planas do volume viram a estrela do painel (confere chaves e somas antes de gravar)
        estrela.abrir_planas(con, baixados)
        estrela.gravar(con, montado)

    tqdm.write("→ contrato de dados (o mesmo da data-view)")
    if subprocess.run([sys.executable, "-m", "automacao.validar_painel", "--pasta", str(montado),
                       "--relatorio", str(a.relatorio)]).returncode:
        tqdm.write(f"Dados do Databricks reprovados: {a.destino} não foi alterado. Veja {a.relatorio}.")
        return 1

    a.destino.mkdir(parents=True, exist_ok=True)
    arquivos = [p for p in montado.rglob("*") if p.is_file()]
    for p in tqdm(arquivos, desc="Atualizando a cópia do painel", unit="arquivo"):
        alvo = a.destino / p.relative_to(montado)
        alvo.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, alvo)
    tqdm.write(f"{len(arquivos)} arquivos do Databricks em {a.destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
