"""Camada de inserção: os dados como chegaram, antes da bronze Delta.
Tenta o GCP (Base dos Dados) primeiro; o que falhar cai no método normal (download dos sites oficiais).
  python insercao/insercao.py                    # auto: GCP com fallback para o oficial
  python insercao/insercao.py --modo oficial     # só sites oficiais (sem conta Google)
  python insercao/insercao.py --modo gcp         # só GCP, sem fallback
  python insercao/insercao.py --so prodes        # só o que tem "prodes" no nome
  python insercao/insercao.py --check            # estima GB no GCP e confere links, sem baixar
Saída: PS_IMPACTA_INSERCAO (padrão data/insercao), com bigquery/ (GCP) e original/ (sites), e _manifesto.csv."""
import argparse, csv, datetime, hashlib, os, sys
from pathlib import Path
from tqdm import tqdm
sys.path.insert(0, str(Path(__file__).parent))
import oficial

FALLBACK = {  # começo do arquivo do GCP: grupo do site oficial com o mesmo dado
    "sicor/operacao/": "sicor", "sicor/recurso_publico_complemento_operacao/": "complemento",
    "sicor/saldo/": "saldos", "sicor/liberacao/": "liberacao", "sicor/operacoes_desclassificadas/": "liberacao",
    "sicor/recurso_publico_mutuario/": "publico", "sicor/recurso_publico_propriedade/": "publico",
    "sicor/recurso_publico_cooperado/": "publico", "sicor/recurso_publico_gleba/": "glebas", "sicor/proagro": "proagro",
    "sicor/empreendimento": "codigos", "sicor/fonte_recurso": "codigos", "sicor/instituicao_financeira": "codigos",
    "prodes/": "prodes", "ibge/": "ibge",
    "estban/": None, "sicor/dicionario": None,  # só existem no GCP: sem fallback
}
grupo_oficial = lambda nome: next((g for p, g in FALLBACK.items() if nome.startswith(p)), None)

def conectar_gcp(projeto):  # import tardio: o modo oficial roda sem as bibliotecas do Google
    import gcp
    return gcp, gcp.conectar(projeto)

def registrar(base, nome, origem, metodo):
    """Uma linha por arquivo coletado: de onde veio, como, quando, tamanho e SHA-256 (linhagem para a bronze)."""
    arq, sha = base / nome, hashlib.sha256()
    with open(arq, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""): sha.update(bloco)
    manifesto = base / "_manifesto.csv"
    novo = not manifesto.exists()
    with open(manifesto, "a", newline="") as f:
        w = csv.writer(f)
        if novo: w.writerow(["arquivo", "origem", "metodo", "coletado_em", "bytes", "sha256"])
        w.writerow([nome, origem, metodo, datetime.datetime.now().isoformat(timespec="seconds"), arq.stat().st_size, sha.hexdigest()])

def coletar(destino=None, modo="auto", so="", projeto=None, limite_gb=50, forcar=False):
    destino = Path(destino or os.environ.get("PS_IMPACTA_INSERCAO", "data/insercao"))
    log, grupos = {}, {"codigos"}  # os CSVs de códigos do BCB (usados na bronze) só vêm do site oficial
    if modo == "oficial":
        grupos |= {g for g in oficial.GRUPOS if so in g}
    else:
        try:
            gcp, bq = conectar_gcp(projeto)
            consultas = {n: s for n, s in gcp.CONSULTAS.items() if so in n}
        except Exception as e:  # sem biblioteca, sem login ou sem projeto: tudo cai no oficial
            print(f"GCP indisponível ({str(e)[:120]}); usando o método normal")
            bq, consultas = None, {n: None for n in FALLBACK if so in n}
        for nome, sql in tqdm(consultas.items(), desc="GCP", unit="tabela"):
            arq = destino / "bigquery" / nome
            if arq.exists() and not forcar: log[nome] = "já existia"; continue
            try:
                if bq is None: raise RuntimeError("sem GCP")
                gcp.salvar(bq, sql, arq, limite_gb); registrar(destino / "bigquery", nome, sql, "gcp")
                log[nome] = "gcp"
            except Exception as e:
                g = None if modo == "gcp" else grupo_oficial(nome)
                if g: grupos.add(g)
                log[nome] = f"GCP falhou -> oficial:{g}" if g else f"FALHOU: {(str(e).splitlines() or [type(e).__name__])[0][:150]}"
    base = destino / "original"
    itens = {n: u for g in sorted(grupos) for n, u in oficial.GRUPOS[g].items()}
    for nome, url in tqdm(itens.items(), desc="oficial", unit="arq"):
        arq = base / nome
        try:
            if not forcar and oficial.completo(arq, url): log[nome] = "já existia"; continue
            log[nome] = "oficial/" + oficial.baixar(url, arq); registrar(base, nome, url, log[nome])
        except Exception as e:
            log[nome] = f"FALHOU: {str(e)[:150]}"
    for nome, msg in log.items(): print(f"{'[ ]' if msg.startswith('FALHOU') else '[✓]'} {nome}: {msg}")
    return destino, log

def checar(so="", projeto=None, limite_gb=50):
    """Sem baixar: quantos GB cada consulta leria no GCP e se cada link oficial está no ar."""
    try:
        gcp, bq = conectar_gcp(projeto)
        gb = {n: gcp.estimar_gb(bq, s) for n, s in gcp.CONSULTAS.items() if so in n}
        for n, v in gb.items(): print(f"{'[!]' if v > limite_gb else '[✓]'} gcp {n}: até {v:.2f} GB")
        print(f"GCP total (teto): {sum(gb.values()):.1f} GB (cota gratuita: 1 TB/mês)")
    except Exception as e:
        print(f"[ ] GCP indisponível: {str(e)[:150]}")
    for g, itens in oficial.GRUPOS.items():
        if so in g or any(so in n for n in itens):
            for n, u in itens.items(): print(f"{'[ ]' if oficial.tamanho_no_site(u) is None else '[✓]'} oficial {n}")

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--modo", choices=["auto", "gcp", "oficial"], default="auto")
    a.add_argument("--so", default="", help="filtra pelo nome (ex.: prodes, operacao)")
    a.add_argument("--projeto", help="projeto GCP que paga a consulta (padrão: o do gcloud)")
    a.add_argument("--limite-gb", type=float, default=50, help="teto de GB por consulta no GCP")
    a.add_argument("--forcar", action="store_true", help="coleta de novo o que já existe")
    a.add_argument("--check", action="store_true", help="só estima e confere, sem baixar")
    a.add_argument("--destino")
    a = a.parse_args()
    if a.check: checar(a.so, a.projeto, a.limite_gb); sys.exit()
    _, log = coletar(a.destino, a.modo, a.so, a.projeto, a.limite_gb, a.forcar)
    sys.exit(any(m.startswith("FALHOU") for m in log.values()))  # código 1 se algo não veio por nenhum caminho
