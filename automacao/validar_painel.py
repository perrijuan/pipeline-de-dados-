"""Contrato de dados dos Parquet do painel (app/dados) antes de publicar na branch data-view.

Uso:
    python -m automacao.validar_painel                          # valida app/dados
    python -m automacao.validar_painel --pasta _dados/dados     # dados vindos da data-view (Actions)
    python -m automacao.validar_painel --relatorio build/contrato_dados.json

Complementa automacao/montar_painel.conferir (formato: arquivo, colunas, anos) com regras de
integridade. O MANIFESTO.json da data-view continua sendo gerado por automacao/publicar_dados.py.

Falha (código 1) quando alguma regra de integridade quebra: arquivo ausente, coluna faltando,
chave duplicada, fato sem par na dimensão (a ouro do painel é uma estrela), percentual fora de
0–100, soma das partes diferente do total, ano fora de 2013–2023 ou totais que não batem entre tabelas. Diferença frente aos números já publicados
(referência) vira AVISO, porque o Sicor é revisado e uma rodada nova pode mudar o total.

O relatório (opcional) registra, para cada arquivo, linhas, colunas e sha256, mais os
totais-chave e o resultado de cada regra; no Actions ele vai para o artefato e para o resumo.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import pathlib
import subprocess
import sys

import pandas as pd
from tqdm import tqdm  # regra do pipeline: barra de progresso com tempo

RAIZ = pathlib.Path(__file__).resolve().parents[1]
ANOS = set(range(2013, 2024))
MAX_MUNICIPIOS = 773  # lista IBGE da Amazônia Legal usada no projeto (772 com crédito)
TOL_REL = 1e-6  # tolerância relativa para somas (valores vêm em Decimal com centavos)

# Referência publicada (relatório validado e Power BI). Só gera aviso.
REFERENCIA = {
    "universo_bi": 192.60,
    "exposto_pct_principal": 76.19,
}

# Ouro do painel em esquema estrela (automacao/estrela.py): dimensões + fatos.
CONTRATO = {
    "dim_municipio": {"colunas": ["id_municipio", "nome_municipio", "sigla_uf"],
                      "chave": ["id_municipio"], "pct": [], "valores": []},
    "dim_ano": {"colunas": ["ano", "periodo", "janela_cpi"], "chave": ["ano"], "pct": [], "valores": []},
    "dim_definicao": {
        "colunas": ["definicao", "janela_anos", "unidade", "bioma", "limiar", "recente", "principal"],
        "chave": ["definicao"], "pct": [], "valores": [],
    },
    "dim_categoria": {"colunas": ["id_categoria", "dimensao", "categoria"],
                      "chave": ["id_categoria"], "pct": [], "valores": []},
    "fato_municipio_ano": {
        "colunas": ["id_municipio", "ano", "definicao", "contratos", "valor_nominal", "valor_exposto",
                    "valor_nao_exposto", "valor_sem_dado", "valor_fora_do_bioma", "exposto_pct",
                    "cobertura_prodes_pct", "status"],
        "chave": ["id_municipio", "ano", "definicao"],
        "pct": ["exposto_pct", "cobertura_prodes_pct"],
        "valores": ["valor_nominal", "valor_exposto", "valor_nao_exposto", "valor_sem_dado",
                    "valor_fora_do_bioma"],
    },
    "fato_recortes": {
        "colunas": ["definicao", "ano", "id_categoria", "parcelas", "valor_nominal", "valor_exposto",
                    "exposto_pct", "cobertura_pct"],
        "chave": ["definicao", "ano", "id_categoria"],
        "pct": ["exposto_pct", "sem_dado_pct", "fora_do_bioma_pct",
                "exposto_entre_classificaveis_pct", "cobertura_pct"],
        "valores": ["valor_nominal", "valor_exposto", "valor_nao_exposto", "valor_sem_dado",
                    "valor_fora_do_bioma"],
    },
    "fato_cobertura": {
        "colunas": ["ano", "id_categoria", "valor_9_ufs", "valor_no_universo", "valor_sem_municipio",
                    "cobertura_pct"],
        "chave": ["ano", "id_categoria"],
        "pct": ["cobertura_pct", "sem_municipio_pct"],
        "valores": ["valor_9_ufs", "valor_no_universo", "valor_sem_municipio"],
    },
    "fato_sensibilidade": {
        "colunas": ["definicao", "unidade", "limiar", "valor_nominal", "valor_exposto", "exposto_pct"],
        "chave": ["definicao", "unidade", "limiar"],
        "pct": ["exposto_pct"],
        "valores": ["valor_nominal", "valor_exposto"],
    },
    "fato_comparacao_cpi": {
        "colunas": ["definicao", "valor_real_jul2024", "valor_exposto_real_jul2024",
                    "exposto_real_pct", "exposto_nominal_pct"],
        "chave": ["definicao"],
        "pct": ["exposto_real_pct", "exposto_nominal_pct", "cobertura_real_pct"],
        "valores": ["valor_real_jul2024", "valor_exposto_real_jul2024"],
    },
    "prodes_h3": {
        "colunas": ["res", "h3_cell", "ano_prodes", "desmate_km2", "area_celula_km2", "lat", "lon"],
        "chave": ["res", "h3_cell", "ano_prodes"],
        "pct": [],
        "valores": ["desmate_km2", "area_celula_km2"],
    },
}

# fato -> [(coluna, dimensão)]: estrela, cada fato liga direto às dimensões
LIGACOES = {
    "fato_municipio_ano": [("id_municipio", "dim_municipio"), ("ano", "dim_ano"), ("definicao", "dim_definicao")],
    "fato_recortes": [("definicao", "dim_definicao"), ("ano", "dim_ano"), ("id_categoria", "dim_categoria")],
    "fato_cobertura": [("ano", "dim_ano"), ("id_categoria", "dim_categoria")],
    "fato_sensibilidade": [("definicao", "dim_definicao")],
    "fato_comparacao_cpi": [("definicao", "dim_definicao")],
}


class Relatorio:
    def __init__(self):
        self.erros: list[str] = []
        self.avisos: list[str] = []
        self.totais: dict = {}

    def erro(self, msg):
        self.erros.append(msg)
        tqdm.write(f"  ERRO  {msg}")

    def aviso(self, msg):
        self.avisos.append(msg)
        tqdm.write(f"  AVISO {msg}")


def num(s: pd.Series) -> pd.Series:
    """Decimal/objeto -> float, sem perder nulos."""
    return pd.to_numeric(s.astype("object"), errors="coerce").astype("float64")


def perto(a: float, b: float, tol: float = TOL_REL) -> bool:
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def sha256(caminho: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def regras_genericas(nome: str, df: pd.DataFrame, regra: dict, r: Relatorio):
    faltando = [c for c in regra["colunas"] if c not in df.columns]
    if faltando:
        r.erro(f"{nome}: colunas ausentes {faltando}")
        return
    if df.empty:
        r.erro(f"{nome}: tabela vazia")
        return
    chave = [c for c in regra["chave"] if c in df.columns]
    dup = int(df.duplicated(chave, keep=False).sum())
    if dup:
        r.erro(f"{nome}: {dup} linhas com chave duplicada {chave}")
    for c in regra["pct"]:
        if c in df.columns:
            v = num(df[c]).dropna()
            fora = int(((v < -1e-9) | (v > 100 + 1e-9)).sum())
            if fora:
                r.erro(f"{nome}.{c}: {fora} valores fora de 0–100")
    for c in regra["valores"]:
        if c in df.columns:
            neg = int((num(df[c]) < -0.005).sum())
            if neg:
                r.erro(f"{nome}.{c}: {neg} valores negativos")
    if "ano" in df.columns:
        anos = set(num(df["ano"]).dropna().astype(int))
        extra = sorted(anos - ANOS)
        if extra:
            r.erro(f"{nome}: anos fora de 2013–2023 {extra}")


def regras_estrela(t: dict, r: Relatorio):
    """Chave estrangeira: todo valor de ligação do fato existe na dimensão (sem órfão)."""
    for fato, ligs in LIGACOES.items():
        for col, dim in ligs:
            orfaos = int((~t[fato][col].isin(t[dim][col])).sum())
            if orfaos:
                r.erro(f"{fato}.{col}: {orfaos} linhas sem par em {dim}")


def regras_mapa(t: dict, r: Relatorio, ctx: dict):
    ids = t["dim_municipio"]["id_municipio"].astype(str)
    if not ids.str.fullmatch(r"\d{7}").all():
        r.erro("dim_municipio: id_municipio fora do padrão IBGE de 7 dígitos")
    n_mun = ids.nunique()
    if n_mun > MAX_MUNICIPIOS:
        r.erro(f"dim_municipio: {n_mun} municípios, acima de {MAX_MUNICIPIOS}")
    ctx["municipios"] = int(n_mun)

    df = t["fato_municipio_ano"]
    v = {c: num(df[c]) for c in CONTRATO["fato_municipio_ano"]["valores"]}
    partes = v["valor_exposto"] + v["valor_nao_exposto"] + v["valor_sem_dado"] + v["valor_fora_do_bioma"]
    quebra = int(((partes - v["valor_nominal"]).abs() > 0.02).sum())
    if quebra:
        r.erro(f"fato_municipio_ano: {quebra} linhas em que exposto+não exposto+sem dado+fora do bioma ≠ crédito")
    if int((v["valor_exposto"] > v["valor_nominal"] + 0.02).sum()):
        r.erro("fato_municipio_ano: valor exposto maior que o crédito")
    # valor sem dado do Prodes: medido e reportado (não é desmatamento zero)
    ctx["valor_sem_dado_total"] = float(v["valor_sem_dado"].sum())


def regras_cruzadas(t: dict, r: Relatorio, ctx: dict):
    d = t["dim_definicao"]
    principal = d.loc[d["principal"].astype(bool), "definicao"].tolist()
    if len(principal) != 1:
        r.erro(f"dim_definicao: esperava 1 regra principal, há {len(principal)}")
        return
    if int(d["recente"].astype(bool).sum()) < 2:
        r.erro("dim_definicao: o case pede ao menos duas regras de exposição comparáveis")
    p = principal[0]
    ctx["regra_principal"] = p
    ctx["regras"] = d["definicao"].tolist()

    m = t["fato_municipio_ano"]  # total = soma dos anos (a estrela não guarda linha de total)
    por_regra = m.assign(n=num(m["valor_nominal"]), e=num(m["valor_exposto"])).groupby("definicao")[["n", "e"]].sum()
    if not por_regra["n"].round(0).nunique() == 1:
        r.erro("fato_municipio_ano: o universo de crédito muda entre regras (deveria ser o mesmo denominador)")
    universo = float(por_regra["n"].iloc[0])
    ctx["universo_reais"] = round(universo, 2)
    ctx["exposto_pct_por_regra"] = {k: round(100 * row.e / row.n, 2) for k, row in por_regra.iterrows()}

    s = t["fato_sensibilidade"]
    s_univ = num(s["valor_nominal"]).unique()
    if not all(perto(x, universo, 1e-4) for x in s_univ):
        r.erro(f"fato_sensibilidade: universo {s_univ.max():,.2f} ≠ fato município-ano {universo:,.2f}")
    for (regra, unid), g in s.assign(l=num(s["limiar"]), x=num(s["exposto_pct"])).groupby(["definicao", "unidade"]):
        g = g.sort_values("l")
        if (g["x"].diff().dropna() > 1e-6).any():
            r.erro(f"fato_sensibilidade {regra}/{unid}: exposição sobe com limiar maior")

    cob = t["fato_cobertura"]
    if int((num(cob["valor_no_universo"]) > num(cob["valor_9_ufs"]) + 0.02).sum()):
        r.erro("fato_cobertura: valor no universo maior que o total das 9 UFs")

    # Referência publicada: só aviso
    if not perto(universo / 1e9, REFERENCIA["universo_bi"], 5e-4):
        r.aviso(f"universo R$ {universo/1e9:,.2f} bi difere da referência R$ {REFERENCIA['universo_bi']} bi")
    pp = ctx["exposto_pct_por_regra"].get(p)
    if pp is not None and abs(pp - REFERENCIA["exposto_pct_principal"]) > 0.05:
        r.aviso(f"exposição da regra principal {pp}% difere da referência {REFERENCIA['exposto_pct_principal']}%")


def commit_atual() -> str | None:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=RAIZ, text=True,
                                       stderr=subprocess.DEVNULL).strip()
    except Exception:
        return os.getenv("GITHUB_SHA")


def validar(pasta: pathlib.Path, relatorio: pathlib.Path | None = None) -> Relatorio:
    r = Relatorio()
    tabelas: dict[str, pd.DataFrame] = {}
    arquivos = {}
    for nome in tqdm(CONTRATO, desc="validando parquet", unit="tabela"):
        caminho = pasta / f"{nome}.parquet"
        if not caminho.exists():
            r.erro(f"{nome}.parquet ausente em {pasta}")
            continue
        df = pd.read_parquet(caminho)
        tabelas[nome] = df
        arquivos[caminho.name] = {"linhas": int(len(df)), "colunas": list(df.columns),
                                  "bytes": caminho.stat().st_size, "sha256": sha256(caminho)}
        regras_genericas(nome, df, CONTRATO[nome], r)

    ctx: dict = {}
    if not r.erros:
        regras_estrela(tabelas, r)
        regras_mapa(tabelas, r, ctx)
        regras_cruzadas(tabelas, r, ctx)

    total_mib = sum(a["bytes"] for a in arquivos.values()) / 2**20
    ctx["tamanho_parquet_mib"] = round(total_mib, 2)
    if total_mib > 70:  # Plotly Cloud aceita até 80 MiB pelo site e 200 MiB pela CLI
        r.aviso(f"Parquet somam {total_mib:.1f} MiB, perto do limite de 80 MiB do Plotly Cloud")

    r.totais = ctx
    if relatorio:
        doc = {
            "gerado_em": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "commit_codigo": commit_atual(),
            "execucao_actions": os.getenv("GITHUB_RUN_ID"),
            "aprovado": not r.erros,
            "erros": r.erros,
            "avisos": r.avisos,
            "totais": ctx,
            "arquivos": arquivos,
        }
        relatorio.parent.mkdir(parents=True, exist_ok=True)
        relatorio.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
        tqdm.write(f"relatório gravado em {relatorio}")
    return r


def resumo_markdown(r: Relatorio) -> str:
    t = getattr(r, "totais", {})
    linhas = ["### Contrato de dados do painel",
              f"- Resultado: {'aprovado' if not r.erros else 'REPROVADO'} "
              f"({len(r.erros)} erro(s), {len(r.avisos)} aviso(s))"]
    if "universo_reais" in t:
        linhas.append(f"- Universo: R$ {t['universo_reais'] / 1e9:,.2f} bi em {t.get('municipios')} municípios")
        regras = ", ".join(f"{k} {v:.1f}%" for k, v in t.get("exposto_pct_por_regra", {}).items())
        linhas.append(f"- Exposição por regra: {regras} (principal: {t.get('regra_principal')})")
    linhas += [f"- ERRO: {e}" for e in r.erros] + [f"- Aviso: {a}" for a in r.avisos]
    return "\n".join(linhas) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pasta", default=os.getenv("PS_OURO_DADOS", str(RAIZ / "app" / "dados")))
    ap.add_argument("--relatorio", type=pathlib.Path, help="grava o relatório JSON neste caminho")
    a = ap.parse_args(argv)
    r = validar(pathlib.Path(a.pasta), relatorio=a.relatorio)
    tqdm.write(f"resultado: {len(r.erros)} erro(s), {len(r.avisos)} aviso(s)")
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(resumo_markdown(r))
    return 1 if r.erros else 0


if __name__ == "__main__":
    sys.exit(main())
