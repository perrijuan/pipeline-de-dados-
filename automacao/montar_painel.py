"""Confere os dados do painel, monta o pacote publicável e (opcional) publica no Plotly Cloud.

Uso (na raiz do repositório):
  python -m automacao.montar_painel                          # confere app/dados e monta build/painel
  python -m automacao.montar_painel --dados _dados/dados     # dados vindos da branch data-view
  python -m automacao.montar_painel --publicar               # monta e publica no Plotly Cloud

O pacote tem o código de app/ (sem testes) e os dados em Parquet. Só monta se a conferência passar.
A publicação usa a CLI `plotly` (pip install "dash[cloud]"): local, com `plotly user login`;
no GitHub Actions, com a variável PLOTLY_API_KEY (plano Pro ou superior).
"""
import argparse
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys

import pyarrow.compute as pc
import pyarrow.parquet as pq
from tqdm import tqdm  # regra do pipeline: barra de progresso com tempo

RAIZ = pathlib.Path(__file__).resolve().parents[1]
os.chdir(RAIZ)

# tabela -> colunas que o painel lê (conferência mínima do formato)
PARQUETS = {  # ouro do painel em esquema estrela (automacao/estrela.py)
    "dim_municipio": ["id_municipio", "nome_municipio", "sigla_uf"],
    "dim_ano": ["ano", "periodo"],
    "dim_definicao": ["definicao", "janela_anos", "limiar", "principal"],
    "dim_categoria": ["id_categoria", "dimensao", "categoria"],
    "fato_municipio_ano": ["id_municipio", "ano", "definicao", "valor_nominal", "valor_exposto"],
    "fato_recortes": ["definicao", "ano", "id_categoria", "valor_nominal", "valor_exposto"],
    "fato_cobertura": ["ano", "id_categoria", "cobertura_pct"],
    "fato_sensibilidade": ["definicao", "limiar", "exposto_pct"],
    "fato_comparacao_cpi": ["definicao", "exposto_real_pct"],
    "prodes_h3": ["res", "h3_cell", "ano_prodes", "desmate_km2"],
}
CONCILIACAO = ["ano", "exposicao", "fonte", "uf_ano"]
NOME_PADRAO = "ps-impacta-dashboard"
IGNORAR = shutil.ignore_patterns("__pycache__", "*.pyc", "tests", "dados", "mock_ouro", "requirements.lock", ".env*")


def sha256(caminho: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def conferir(dados: pathlib.Path) -> list[str]:
    """Devolve a lista de problemas; vazia quando os dados estão prontos para publicar."""
    erros = []
    itens = [f"{n}.parquet" for n in PARQUETS] + [f"conciliacao/{n}.csv" for n in CONCILIACAO] + ["municipios.geojson"]
    for item in tqdm(itens, desc="Conferindo dados", unit="arquivo"):
        caminho = dados / item
        if not caminho.is_file() or caminho.stat().st_size == 0:
            erros.append(f"falta ou está vazio: {item}")
            continue
        if item.endswith(".parquet"):
            nome = item[:-8]
            try:
                tabela = pq.read_table(caminho)
            except Exception as e:  # arquivo corrompido ou lido pela metade
                erros.append(f"{item}: não abre ({e})")
                continue
            if tabela.num_rows == 0:
                erros.append(f"{item}: sem linhas")
            faltam = [c for c in PARQUETS[nome] if c not in tabela.column_names]
            if faltam:
                erros.append(f"{item}: faltam colunas {faltam}")
            if nome == "fato_municipio_ano" and "ano" in tabela.column_names and tabela.num_rows:
                anos = tabela["ano"].drop_null()
                if (pc.min(anos).as_py(), pc.max(anos).as_py()) != (2013, 2023):
                    erros.append(f"{item}: anos fora de 2013 a 2023")
        elif item.endswith(".geojson"):
            geo = json.loads(caminho.read_text(encoding="utf-8"))
            if not geo.get("features"):
                erros.append(f"{item}: sem municípios")
    manifesto = dados / "MANIFESTO.json"
    if manifesto.is_file():
        for rel, info in json.loads(manifesto.read_text(encoding="utf-8"))["arquivos"].items():
            caminho = dados / rel
            if caminho.is_file() and sha256(caminho) != info["sha256"]:
                erros.append(f"{rel}: diferente do manifesto (arquivo alterado depois da publicação dos dados)")
    return erros


def montar(dados: pathlib.Path, saida: pathlib.Path, codigo: pathlib.Path = pathlib.Path("app")) -> None:
    if saida.exists():
        shutil.rmtree(saida)
    passos = [
        ("código do painel", lambda: shutil.copytree(codigo, saida, ignore=IGNORAR)),
        ("dados em Parquet", lambda: shutil.copytree(dados, saida / "dados", ignore=shutil.ignore_patterns("MANIFESTO.json"))),
        ("requirements.txt", lambda: (saida / "requirements.txt").stat()),  # vem na cópia do código; falha se sumir
    ]
    for nome, fazer in tqdm(passos, desc="Montando pacote", unit="passo"):
        fazer()
        tqdm.write(f"→ {nome}")
    tamanho = sum(f.stat().st_size for f in saida.rglob("*") if f.is_file()) / 2**20
    tqdm.write(f"Pacote em {saida} ({tamanho:.1f} MiB; limite da CLI: 200 MiB)")


def publicar(saida: pathlib.Path, nome: str, toml_repo: pathlib.Path = RAIZ / "app" / "plotly-cloud.toml") -> None:
    if not shutil.which("plotly"):
        sys.exit('CLI plotly não encontrada: pip install "dash[cloud]"')
    cmd = ["plotly", "app", "publish", "--entrypoint-module", "app:app", "--project-path", str(saida)]
    if toml_repo.is_file():
        shutil.copy(toml_repo, saida / "plotly-cloud.toml")  # o toml diz qual app atualizar
    elif os.environ.get("CI"):
        # sem o toml, cada rodada criaria um app novo: a primeira publicação é feita no computador
        sys.exit("falta app/plotly-cloud.toml: publique uma vez no computador (make painel-nuvem) e versione o arquivo")
    else:
        cmd += ["--name", nome]
    tqdm.write("→ publicando no Plotly Cloud")
    if subprocess.run(cmd).returncode:
        sys.exit("Falha ao publicar no Plotly Cloud")
    if (saida / "plotly-cloud.toml").is_file() and not toml_repo.is_file():
        shutil.copy(saida / "plotly-cloud.toml", toml_repo)
        tqdm.write(f"Criado {toml_repo}: versione este arquivo para o Actions atualizar o mesmo app")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dados", default="app/dados", help="pasta com os Parquet (padrão: app/dados)")
    p.add_argument("--saida", default="build/painel", help="pasta do pacote (padrão: build/painel)")
    p.add_argument("--nome", default=NOME_PADRAO, help="nome do app no Plotly Cloud, na primeira publicação")
    p.add_argument("--publicar", action="store_true", help="publica no Plotly Cloud depois de montar")
    # rota alternativa (Databricks): --codigo databricks/dashboard --toml databricks/dashboard/plotly-cloud.toml
    p.add_argument("--codigo", default="app", help="pasta do código do painel (padrão: app)")
    p.add_argument("--toml", default=str(RAIZ / "app" / "plotly-cloud.toml"), help="qual app do Plotly Cloud atualizar")
    a = p.parse_args()

    dados, saida = pathlib.Path(a.dados), pathlib.Path(a.saida)
    erros = conferir(dados)
    if erros:
        for e in erros:
            tqdm.write(f"ERRO {e}")
        sys.exit(f"Dados reprovados ({len(erros)} problema(s)): nada foi montado nem publicado")
    tqdm.write("Dados aprovados.")
    montar(dados, saida, pathlib.Path(a.codigo))
    if a.publicar:
        publicar(saida, a.nome, pathlib.Path(a.toml))


if __name__ == "__main__":
    main()
