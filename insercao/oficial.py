"""Inserção pelo método normal: arquivos brutos dos sites oficiais (Banco Central, INPE, IBGE), sem GCP.
Fallback: tenta httpx -> playwright -> urllib; se todas falharem (site fora do ar), espera e repete."""
import importlib.util, time, urllib.request
from pathlib import Path

UA = {"User-Agent": "ps-impacta-insercao"}
BC = "https://www.bcb.gov.br/htms/sicor"
DB = BC + "/DadosBrutos"
IBGE = "https://geoftp.ibge.gov.br/organizacao_do_territorio/estrutura_territorial/amazonia_legal/2024/"

GRUPOS = {  # grupo: {arquivo na inserção: url}
    "sicor": {f"sicor/operacao_{a}.gz": f"{DB}/SICOR_OPERACAO_BASICA_ESTADO_{a}.gz" for a in range(2013, 2024)},
    "complemento": {"sicor/complemento.gz": f"{DB}/SICOR_COMPLEMENTO_OPERACAO_BASICA.gz"},
    "codigos": {**{f"sicor/{t}.csv": f"{BC}/{t}.csv" for t in ("Empreendimento", "CategoriaEmitente", "Programa",
                   "InstrumentoCredito", "FonteRecursos", "FonteRecursosPublicos")},
                "sicor/SICOR_LISTA_IFS.csv": f"{DB}/SICOR_LISTA_IFS.csv"},
    "liberacao": {"sicor/SICOR_LIBERACAO_RECURSOS.gz": f"{DB}/SICOR_LIBERACAO_RECURSOS.gz",
                  "sicor/SICOR_DESCLASSIFICACAO.gz": f"{DB}/sicor_desclassificacao.gz"},
    "publico": {f"sicor/SICOR_{t}.gz": f"{DB}/SICOR_{t}.gz" for t in ("MUTUARIOS", "PROPRIEDADES", "LISTA_COOPERADOS")},
    "saldos": {f"sicor/saldos/SICOR_SALDOS_{p}.gz": f"{DB}/SICOR_SALDOS_{p}.gz"
               for p in ("2013_01", "2013_02", "2014_01", "2014_02", *map(str, range(2015, 2024)))},
    "glebas": {f"sicor/glebas/SICOR_GLEBAS_WKT_{a}.gz": f"{DB}/sicor_glebas_wkt_{a}.gz" for a in range(2013, 2024)},
    "prodes": {"prodes/prodes_municipal.txt": "http://www.dpi.inpe.br/prodesdigital/tabelatxt.php"
                                              "?ano=2023&estado=&ordem=MUNICIPIO&type=tabela&output=txt&"},
    "ibge": {"ibge/municipios.json": "https://servicodados.ibge.gov.br/api/v1/localidades/municipios",
             "ibge/amazonia_legal.xls": IBGE + "Municipios_da_Amazonia_Legal_2024.xls"},
    "proagro": {f"proagro/SICOR_{t}.gz": f"{DB}/SICOR_{t}.gz" for t in ("COP_BASICO", "COMPLEMENTO_COP", "RCP_BASICO",
                "COMPLEMENTO_RCP", "RCP_GLEBAS_2015_2020", "RCP_GLEBAS_2021", "PARCELAS_PROAGRO", "SUMULA_JULGAMENTO")},
}

def com_httpx(url, destino):
    import httpx
    with httpx.stream("GET", url, headers=UA, timeout=300, follow_redirects=True) as r, open(destino, "wb") as f:
        r.raise_for_status()
        for bloco in r.iter_bytes(1 << 20): f.write(bloco)

def com_playwright(url, destino):  # só o cliente HTTP do playwright, sem abrir navegador
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        r = p.request.new_context(extra_http_headers=UA).get(url, timeout=600_000)
        if not r.ok: raise IOError(f"HTTP {r.status}")
        Path(destino).write_bytes(r.body())

def com_urllib(url, destino):  # biblioteca padrão: sempre disponível
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r, open(destino, "wb") as f:
        for bloco in iter(lambda: r.read(1 << 20), b""): f.write(bloco)

BIBLIOTECAS = {"httpx": com_httpx, "playwright": com_playwright, "urllib": com_urllib}
instalada = lambda nome: nome == "urllib" or importlib.util.find_spec(nome) is not None

def baixar_uma_vez(url, destino):
    """Tenta cada biblioteca instalada; grava num .part e só troca pelo final se veio algo. Devolve a que funcionou."""
    tmp, erros = destino.with_name(destino.name + ".part"), []
    destino.parent.mkdir(parents=True, exist_ok=True)
    for nome, f in BIBLIOTECAS.items():
        if not instalada(nome): continue
        try:
            f(url, tmp)
            if tmp.stat().st_size == 0: raise IOError("arquivo vazio")
            tmp.replace(destino); return nome
        except Exception as e:
            erros.append(f"{nome}: {e}"); tmp.unlink(missing_ok=True)
    raise IOError(" | ".join(erros))

def baixar(url, destino, tentativas=3, espera=30):
    for rodada in range(1, tentativas + 1):
        try: return baixar_uma_vez(url, destino)
        except IOError:
            if rodada == tentativas: raise
            time.sleep(espera * rodada)  # 30 s, depois 60 s

def tamanho_no_site(url):
    """Bytes no site. None = fora do ar; 0 = o site não informa."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA, method="HEAD"), timeout=60) as r:
            return int(r.headers.get("Content-Length") or 0)
    except Exception:
        return None

def completo(destino, url):
    """Já existe e tem o tamanho do site (quando o site informa)?"""
    if not destino.exists() or destino.stat().st_size == 0: return False
    site = tamanho_no_site(url)
    return not site or destino.stat().st_size == site
