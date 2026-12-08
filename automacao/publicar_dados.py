"""Guarda os dados do painel (Parquet) na branch data-view, em dados/, com um manifesto.

Uso (na raiz, depois da rodada, que já atualizou app/dados):
  python -m automacao.publicar_dados             # confere, commita e envia para a data-view
  python -m automacao.publicar_dados --simular   # confere e mostra o que mudaria, sem enviar

A branch data-view só recebe commits novos (sem force-push). Se os dados não mudaram, não faz nada.
O envio aciona o workflow "Painel" (GitHub Actions) para publicar a versão nova do painel.
"""
import argparse
import datetime
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

import pyarrow.parquet as pq
from tqdm import tqdm  # regra do pipeline: barra de progresso com tempo

from automacao.montar_painel import conferir, sha256

RAIZ = pathlib.Path(__file__).resolve().parents[1]
os.chdir(RAIZ)
FONTE = pathlib.Path(os.getenv("PS_OURO_DADOS", "app/dados"))
BRANCH = "data-view"
TRAILER = "Co-authored-by: OpenBot <335604065+openbotgit[bot]@users.noreply.github.com>"


def git(*args, cwd=None, check=True):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if check and r.returncode:
        sys.exit(f"git {' '.join(args)} falhou: {r.stderr.strip()}")
    return r


def manifesto(pasta: pathlib.Path, commit_main: str) -> dict:
    arquivos = {}
    for f in sorted(p for p in pasta.rglob("*") if p.is_file() and p.name != "MANIFESTO.json"):
        info = {"bytes": f.stat().st_size, "sha256": sha256(f)}
        if f.suffix == ".parquet":
            info["linhas"] = pq.ParquetFile(f).metadata.num_rows
        arquivos[f.relative_to(pasta).as_posix()] = info
    return {"gerado_em": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "commit_codigo": commit_main, "arquivos": arquivos}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--simular", action="store_true", help="não envia nada ao GitHub")
    a = ap.parse_args()

    erros = conferir(FONTE)
    if erros:
        for e in erros:
            tqdm.write(f"ERRO {e}")
        sys.exit("Dados reprovados: nada foi enviado para a data-view")

    commit_main = git("rev-parse", "--short", "HEAD").stdout.strip()
    with tempfile.TemporaryDirectory(prefix="data-view-") as tmp:
        arvore = pathlib.Path(tmp) / "wt"
        passos = ["buscar a data-view", "copiar os dados", "commitar", "enviar"]
        barra = tqdm(total=len(passos), desc="Publicando dados", unit="passo")
        git("fetch", "origin", BRANCH)
        git("worktree", "add", "--detach", str(arvore), f"origin/{BRANCH}")
        try:
            barra.update(); tqdm.write("→ data-view buscada")
            destino = arvore / "dados"
            if destino.exists():
                shutil.rmtree(destino)
            shutil.copytree(FONTE, destino)
            (destino / "MANIFESTO.json").write_text(
                json.dumps(manifesto(destino, commit_main), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            barra.update(); tqdm.write("→ dados copiados")
            git("add", "-f", "dados", cwd=arvore)  # -f: o .gitignore da data-view ignora dados/
            # o manifesto muda a cada rodada; só vale commitar se algum arquivo de dados mudou
            mudou = [l for l in git("diff", "--cached", "--name-only", cwd=arvore).stdout.splitlines()
                     if not l.endswith("MANIFESTO.json")]
            if not mudou:
                barra.close()
                tqdm.write("Nenhum dado mudou: nada a enviar.")
                return
            hoje = datetime.date.today().isoformat()
            msg = f"dados: rodada de {hoje} (código {commit_main}, {len(mudou)} arquivo(s))\n\n{TRAILER}"
            git("commit", "-m", msg, cwd=arvore)
            barra.update(); tqdm.write(f"→ commit: {len(mudou)} arquivo(s) alterado(s)")
            if a.simular:
                barra.close()
                tqdm.write("Simulação: nada foi enviado.")
                return
            if git("push", "origin", f"HEAD:{BRANCH}", cwd=arvore, check=False).returncode:
                # alguém enviou antes: refaz em cima da versão nova (nunca force-push)
                git("fetch", "origin", BRANCH)
                git("rebase", f"origin/{BRANCH}", cwd=arvore)
                git("push", "origin", f"HEAD:{BRANCH}", cwd=arvore)
            barra.update(); tqdm.write("→ enviado")
            barra.close()
            # o workflow vive na main: o push na data-view não o aciona, então pedimos a execução
            if shutil.which("gh") and not subprocess.run(
                    ["gh", "workflow", "run", "painel.yml", "--ref", "main"], capture_output=True).returncode:
                tqdm.write(f"Dados na branch {BRANCH}. Workflow Painel acionado: ele publica a versão nova.")
            else:
                tqdm.write(f"Dados na branch {BRANCH}. Acione o workflow Painel na aba Actions (Run workflow).")
        finally:
            git("worktree", "remove", "--force", str(arvore), check=False)


if __name__ == "__main__":
    main()
