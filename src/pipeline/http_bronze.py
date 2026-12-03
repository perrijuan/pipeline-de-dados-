"""Camada bronze do PS Impacta: arquivos brutos do Banco Central, INPE e IBGE (HTTP).
Só sites oficiais: não usa GCP.

Bibliotecas em ordem de tentativa (se uma falhar, vai para a próxima):
  httpx -> scrapy -> playwright -> urllib (padrão do Python)

Uso:
  python3 http_bronze.py                         # menu com [✓]
  python3 http_bronze.py --tudo                  # tudo, sem menu
  python3 http_bronze.py --grupo prodes          # só esse grupo (pode repetir)
  python3 http_bronze.py --check                 # confere bibliotecas e links
  python3 http_bronze.py --destino ~/ps-impacta/bronze
"""
import argparse
import importlib.util
import subprocess
import sys
import urllib.request
from pathlib import Path

from tqdm import tqdm  # barra com tempo, velocidade e quanto falta

# ================= arquivos originais =================

UA = {"User-Agent": "ps-impacta-bronze"}
BC = "https://www.bcb.gov.br/htms/sicor"
IBGE = "https://geoftp.ibge.gov.br/organizacao_do_territorio/estrutura_territorial/amazonia_legal/2024/"
PRODES = "http://www.dpi.inpe.br/prodesdigital/tabelatxt.php?ano=2023&estado=&ordem=MUNICIPIO&type=tabela&output=txt&"

# chave: (descrição, {arquivo local: url}). Todos vêm marcados no menu.
GRUPOS = {
    "sicor": ("Sicor operações 2013-2023 (~600 MB)",
              {f"sicor/operacao_{a}.gz": f"{BC}/DadosBrutos/SICOR_OPERACAO_BASICA_ESTADO_{a}.gz"
               for a in range(2013, 2024)}),
    "complemento": ("Sicor complemento com município (~450 MB)",
                    {"sicor/complemento.gz": f"{BC}/DadosBrutos/SICOR_COMPLEMENTO_OPERACAO_BASICA.gz"}),
    "codigos": ("Sicor tabelas de códigos e instituições (<1 MB)",
                {**{f"sicor/{t}.csv": f"{BC}/{t}.csv" for t in
                    ("Empreendimento", "CategoriaEmitente", "Programa", "InstrumentoCredito", "FonteRecursos")},
                 "sicor/FonteRecursosPublicos.csv": f"{BC}/FonteRecursosPublicos.csv",
                 "sicor/SICOR_LISTA_IFS.csv": f"{BC}/DadosBrutos/SICOR_LISTA_IFS.csv"}),
    "liberacao": ("Sicor liberação de recursos e desclassificadas (~265 MB)",
                  {"sicor/SICOR_LIBERACAO_RECURSOS.gz": f"{BC}/DadosBrutos/SICOR_LIBERACAO_RECURSOS.gz",
                   "sicor/SICOR_DESCLASSIFICACAO.gz": f"{BC}/DadosBrutos/sicor_desclassificacao.gz"}),
    "publico": ("Sicor recurso público: mutuário, propriedade, cooperado (~725 MB)",
                {f"sicor/SICOR_{t}.gz": f"{BC}/DadosBrutos/SICOR_{t}.gz"
                 for t in ("MUTUARIOS", "PROPRIEDADES", "LISTA_COOPERADOS")}),
    "saldos": ("Sicor saldos 2013-2023 (~0,5 GB por ano)",
               {f"sicor/saldos/SICOR_SALDOS_{p}.gz": f"{BC}/DadosBrutos/SICOR_SALDOS_{p}.gz"
                for p in ("2013_01", "2013_02", "2014_01", "2014_02", *map(str, range(2015, 2024)))}),
    "glebas": ("Sicor recurso público glebas WKT 2013-2023 (~0,3 GB por ano)",
               {f"sicor/glebas/SICOR_GLEBAS_WKT_{a}.gz": f"{BC}/DadosBrutos/sicor_glebas_wkt_{a}.gz"
                for a in range(2013, 2024)}),
    "prodes": ("Prodes municipal (~1 MB)", {"prodes/prodes_municipal.txt": PRODES}),
    "ibge": ("IBGE municípios e Amazônia Legal (~3 MB)",
             {"ibge/municipios.json": "https://servicodados.ibge.gov.br/api/v1/localidades/municipios",
              "ibge/amazonia_legal.xls": IBGE + "Municipios_da_Amazonia_Legal_2024.xls"}),
    "mapa": ("IBGE malha para o mapa (~59 MB)",
             {"ibge/malha_amazonia_legal.zip": IBGE + "Mun_Amazonia_Legal_2024_shp.zip"}),
    "proagro": ("Proagro, contexto à parte (~0,9 GB)",
                {f"proagro/SICOR_{t}.gz": f"{BC}/DadosBrutos/SICOR_{t}.gz" for t in
                 ("COP_BASICO", "COMPLEMENTO_COP", "RCP_BASICO", "COMPLEMENTO_RCP",
                  "RCP_GLEBAS_2015_2020", "RCP_GLEBAS_2021", "PARCELAS_PROAGRO", "SUMULA_JULGAMENTO")}),
}


def gravar(blocos, destino, total):
    """Grava os blocos no destino com barra de progresso."""
    nome = Path(destino).name.removesuffix(".part")
    with tqdm(total=total or None, unit="B", unit_scale=True, desc=nome, leave=False) as barra, \
            open(destino, "wb") as f:
        for bloco in blocos:
            f.write(bloco)
            barra.update(len(bloco))


def com_httpx(url, destino):
    import httpx
    with httpx.stream("GET", url, headers=UA, timeout=300, follow_redirects=True) as r:
        r.raise_for_status()
        gravar(r.iter_bytes(1 << 20), destino, int(r.headers.get("content-length", 0)))


def com_scrapy(url, destino):
    # Scrapy só inicia uma vez por processo: roda num processo separado.
    subprocess.run([sys.executable, __file__, "--_scrapy", url, str(destino)], check=True)


def _scrapy_worker(url, destino):
    import scrapy
    from scrapy.crawler import CrawlerProcess

    class Baixa(scrapy.Spider):
        name, start_urls = "bronze", [url]

        def parse(self, response):
            Path(destino).write_bytes(response.body)

    p = CrawlerProcess({"LOG_LEVEL": "ERROR", "USER_AGENT": UA["User-Agent"],
                        "DOWNLOAD_MAXSIZE": 0, "DOWNLOAD_WARNSIZE": 0, "DOWNLOAD_TIMEOUT": 600})
    p.crawl(Baixa)
    p.start()  # se nada for gravado, baixar() percebe e tenta a próxima biblioteca


def com_playwright(url, destino):
    from playwright.sync_api import sync_playwright  # só o cliente HTTP, sem navegador
    with sync_playwright() as p:
        r = p.request.new_context(extra_http_headers=UA).get(url, timeout=600_000)
        if not r.ok:
            raise IOError(f"HTTP {r.status}")
        Path(destino).write_bytes(r.body())


def com_urllib(url, destino):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r:
        gravar(iter(lambda: r.read(1 << 20), b""), destino, int(r.headers.get("Content-Length") or 0))


BIBLIOTECAS = [("httpx", com_httpx), ("scrapy", com_scrapy),
               ("playwright", com_playwright), ("urllib", com_urllib)]


def instalada(nome):
    return nome == "urllib" or importlib.util.find_spec(nome) is not None


def baixar(url, destino, tentativas=3):
    """Tenta cada biblioteca; se todas falharem (site fora do ar), espera e repete a rodada."""
    import time
    for rodada in range(1, tentativas + 1):
        try:
            return baixar_uma_vez(url, destino)
        except IOError:
            if rodada == tentativas:
                raise
            time.sleep(30 * rodada)  # 30 s, depois 60 s


def baixar_uma_vez(url, destino):
    """Tenta cada biblioteca instalada até uma funcionar; devolve o nome dela."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_name(destino.name + ".part")
    erros = []
    for nome, f in BIBLIOTECAS:
        if not instalada(nome):
            continue
        try:
            f(url, tmp)
            if tmp.stat().st_size == 0:
                raise IOError("arquivo vazio")
            tmp.replace(destino)
            return nome
        except Exception as e:
            erros.append(f"{nome}: {e}")
            tmp.unlink(missing_ok=True)
    raise IOError(" | ".join(erros))


def tamanho_no_site(url):
    """Tamanho do arquivo no site, em bytes. None = site fora do ar; 0 = site não informa."""
    try:
        req = urllib.request.Request(url, headers=UA, method="HEAD")
        with urllib.request.urlopen(req, timeout=60) as r:
            return int(r.headers.get("Content-Length") or 0)
    except Exception:
        return None


def completo(destino, url):
    """O arquivo local existe e tem o mesmo tamanho do site (se o site informar)?"""
    if not destino.exists() or destino.stat().st_size == 0:
        return False
    site = tamanho_no_site(url)
    return not site or destino.stat().st_size == site


# ================= manifesto do data lake =================

def registrar(base, nome, origem, como):
    """Anota cada arquivo coletado em _manifesto.csv: o que é, de onde veio, quando, tamanho e SHA-256."""
    import csv, hashlib, datetime
    arq = base / nome
    sha = hashlib.sha256()
    with open(arq, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            sha.update(bloco)
    manifesto = base / "_manifesto.csv"
    novo = not manifesto.exists()
    with open(manifesto, "a", newline="") as f:
        w = csv.writer(f)
        if novo:
            w.writerow(["arquivo", "origem", "coletado_por", "coletado_em", "bytes", "sha256"])
        w.writerow([nome, origem, como, datetime.datetime.now().isoformat(timespec="seconds"),
                    arq.stat().st_size, sha.hexdigest()])


# ================= interface =================

def ok(b):
    return "[✓]" if b else "[ ]"


def escolher(grupos):
    chaves = list(grupos)
    marcado = {k: True for k in chaves}
    while True:
        print("\nO que baixar? (número liga/desliga, t = todos/nenhum, Enter começa, q sai)")
        for i, k in enumerate(chaves, 1):
            print(f"  {i}. {ok(marcado[k])} {grupos[k][0]}")
        r = input("> ").strip().lower()
        if r == "":
            return [k for k in chaves if marcado[k]]
        if r == "q":
            sys.exit(0)
        if r == "t":
            todos = not all(marcado.values())
            marcado = {k: todos for k in chaves}
        for x in r.replace(",", " ").split():
            if x.isdigit() and 1 <= int(x) <= len(chaves):
                k = chaves[int(x) - 1]
                marcado[k] = not marcado[k]


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "--_scrapy":
        return _scrapy_worker(sys.argv[2], sys.argv[3])
    a = argparse.ArgumentParser()
    a.add_argument("--tudo", action="store_true")
    a.add_argument("--grupo", action="append", choices=sorted(GRUPOS))
    a.add_argument("--check", action="store_true", help="confere links e se os arquivos locais estão completos")
    a.add_argument("--forcar", action="store_true", help="baixa de novo mesmo o que já existe")
    a.add_argument("--destino", type=Path)
    a = a.parse_args()

    destino_base = a.destino or Path("datalake/bronze/original")
    grupos = a.grupo or (list(GRUPOS) if a.tudo or a.check else escolher(GRUPOS))
    itens = {nome: url for k in grupos for nome, url in GRUPOS[k][1].items()}

    if a.check:
        print("Bibliotecas (ordem de tentativa):")
        for nome, _ in BIBLIOTECAS:
            print(f"  {ok(instalada(nome))} {nome}")
        print("Arquivos (link no ar | tamanho local / no site):")
        for nome, url in itens.items():
            f = destino_base / nome
            site = tamanho_no_site(url)
            local = f.stat().st_size if f.exists() else 0
            estado = "falta baixar" if not local else ("completo" if not site or local == site else "INCOMPLETO")
            print(f"  {ok(site is not None)} {nome}  {local/1e6:.1f} / {(site or 0)/1e6:.1f} MB  {estado}")
        return

    resultado = []
    for nome, url in tqdm(itens.items(), desc="Total", unit="arq"):
        destino = destino_base / nome
        try:
            if not a.forcar and completo(destino, url):
                info = f"já estava completo, {destino.stat().st_size/1e6:.0f} MB"
            else:
                destino.unlink(missing_ok=True)  # incompleto ou --forcar: baixa do zero
                info = baixar(url, destino)
                registrar(destino_base, nome, url, info)
            resultado.append((True, nome, info))
        except Exception as e:
            resultado.append((False, nome, str(e)))

    print("\nResultado:")
    for feito, nome, info in resultado:
        print(f"  {ok(feito)} {nome}  ({info})")
    sys.exit(0 if all(r[0] for r in resultado) else 1)


if __name__ == "__main__":
    main()
