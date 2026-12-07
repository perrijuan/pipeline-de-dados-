"""Notícias externas para o painel (barra do dia e contexto do município).

Fonte: RSS público do Google Notícias (sem chave de API). Cada item traz título, veículo, data e link.
As notícias são informação externa NÃO AUDITADA: nunca entram nos números nem na leitura auditável.
Sem rede, as funções devolvem lista vazia e o painel segue funcionando.
"""
from __future__ import annotations

import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

RSS_BASE = "https://news.google.com/rss/search"
TTL_SEGUNDOS = 30 * 60
_CACHE: dict[str, tuple[float, list[dict]]] = {}

UF_NOME = {
    "AC": "Acre", "AM": "Amazonas", "AP": "Amapá", "MA": "Maranhão", "MT": "Mato Grosso",
    "PA": "Pará", "RO": "Rondônia", "RR": "Roraima", "TO": "Tocantins",
}


def _buscar(consulta: str, limite: int) -> list[dict]:
    agora = time.time()
    if consulta in _CACHE and agora - _CACHE[consulta][0] < TTL_SEGUNDOS:
        return _CACHE[consulta][1][:limite]
    url = RSS_BASE + "?" + urllib.parse.urlencode({"q": consulta, "hl": "pt-BR", "gl": "BR", "ceid": "BR:pt-419"})
    itens: list[dict] = []
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (painel-ps-impacta)"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            raiz = ET.fromstring(resp.read())
        for it in raiz.iter("item"):
            titulo = (it.findtext("title") or "").strip()
            fonte = (it.findtext("source") or "").strip()
            if fonte and titulo.endswith(" - " + fonte):
                titulo = titulo[: -len(" - " + fonte)]
            try:
                dt = parsedate_to_datetime(it.findtext("pubDate") or "")
                data = dt.strftime("%d/%m/%Y")
                ordem = dt.timestamp()
            except Exception:
                data, ordem = "", 0.0
            itens.append({"titulo": titulo, "fonte": fonte, "data": data, "link": (it.findtext("link") or "").strip(), "_ordem": ordem})
        itens.sort(key=lambda x: x["_ordem"], reverse=True)
    except Exception:
        itens = []
    if itens:
        _CACHE[consulta] = (agora, itens)
    return itens[:limite]


def noticias_do_dia(limite: int = 12) -> list[dict]:
    """Manchetes de crédito rural das últimas 24h (cai para 7 dias se o dia estiver vazio)."""
    itens = _buscar('"crédito rural" OR "Plano Safra" when:1d', limite)
    if len(itens) < 4:
        itens = _buscar('"crédito rural" OR "Plano Safra" when:7d', limite)
    return itens


def noticias_do_municipio(nome: str, uf: str, limite: int = 5) -> tuple[list[dict], str]:
    """Notícias recentes do município (ou da UF, quando o nome é sintético do mock). Devolve (itens, escopo)."""
    uf_nome = UF_NOME.get(uf, uf)
    tema = '("crédito rural" OR desmatamento OR agropecuária)'
    if nome and not nome.startswith("Município "):
        itens = _buscar(f'"{nome}" {uf_nome} {tema} when:30d', limite)
        if itens:
            return itens, f"{nome} ({uf})"
    return _buscar(f'"{uf_nome}" {tema} when:7d', limite), f"{uf_nome} (UF)"
