"""RAG auditável sobre a tabela filtrada do painel PS Impacta.

Suporta dois provedores sem expor chaves no repositório:
1. API do Gemini quando `GEMINI_API_KEY` está definida no ambiente.
2. Proxy local do Hermes/OpenCode (`http://127.0.0.1:8650/v1`) com o modelo
   `hermes-zen-nemotron-3.5-lightning-free` (Nvidia Nemotron free), lendo
   `HERMES_MODEL_API_KEY` do ambiente ou de `~/.hermes/.env`.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

import dados as d

GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
HERMES_BASE_URL = os.environ.get("HERMES_BASE_URL", "http://127.0.0.1:8650/v1").rstrip("/")
HERMES_MODEL = os.environ.get("HERMES_RAG_MODEL", "hermes-zen-nemotron-3.5-lightning-free")

SYSTEM_PROMPT = (
    "Você é um analista sênior de finanças sustentáveis da Impacta escrevendo para economistas e profissionais de banco agrário. "
    "Gere um mini-relatório executivo em português (4 a 6 frases curtas e diretas) usando EXCLUSIVAMENTE os números presentes no JSON de contexto. "
    "Nunca invente números, sempre distinga taxa de exposição dentro da categoria de participação no total exposto, "
    "nunca trate a medida como causalidade e nunca diga que a CPI é diretamente comparável. "
    "Se o JSON trouxer noticias_externas_nao_auditadas, feche com um parágrafo 'Contexto recente (notícias, não auditado):' citando no máximo três itens com veículo e data, "
    "sem tirar números delas, sem relacioná-las aos números do painel como causa e sem inventar notícias."
)


def _carregar_chave_hermes() -> str:
    chave = os.environ.get("HERMES_MODEL_API_KEY", "").strip()
    if chave:
        return chave
    env_path = Path.home() / ".hermes" / ".env"
    if env_path.exists():
        for linha in env_path.read_text(encoding="utf-8").splitlines():
            if linha.startswith("HERMES_MODEL_API_KEY="):
                return linha.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def montar_contexto_rag(mun_row, df, definicao: str, comp_resumo: dict | None = None) -> str:
    """Extrai os fatos exatos da tabela filtrada para grounded RAG."""
    total_credito = float(df["valor_nominal"].sum())
    total_exposto = float(d.vexp(df, definicao).sum())
    taxa_geral = (total_exposto / total_credito * 100.0) if total_credito else 0.0

    t_fin = d.por_dimensao(df, "finalidade", definicao)
    t_porte = d.por_dimensao(df, "porte", definicao)
    t_inst = d.por_dimensao(df, "tipo_instituicao", definicao)

    payload = {
        "ambiente": "dados mock no esquema da camada ouro" if d.USANDO_MOCK else "camada ouro",
        "definicao_ativa": d.DEFINICOES[definicao],
        "cobertura_referencia_ouro_real": "43,3% das parcelas do Sicor (43,8% em R$ frente à MDCR na Amazônia Legal)",
        "valores_nominais": True,
        "recorte_agregado": {
            "credito_total": d.brl(total_credito),
            "credito_exposto": d.brl(total_exposto),
            "taxa_exposta": d.pct(taxa_geral),
            "municipios": int(df["id_municipio"].nunique()),
        },
        "municipio_selecionado": {
            "nome": f"{mun_row['nome_municipio']} ({mun_row['sigla_uf']})",
            "credito_exposto": d.brl(mun_row["exposto"]),
            "credito_total_municipio": d.brl(mun_row["valor_nominal"]),
            "taxa_exposta_municipio": d.pct(mun_row["taxa_exp_mun_pct"]),
            "participacao_no_total_exposto": d.pct(mun_row["participacao_exp_pct"]),
        } if mun_row is not None else None,
        "finalidade": t_fin[["categoria", "taxa_exp_pct", "participacao_exp_pct"]].round(1).to_dict("records"),
        "porte": t_porte[["categoria", "taxa_exp_pct", "participacao_exp_pct"]].round(1).to_dict("records"),
        "instituicao": t_inst[["categoria", "taxa_exp_pct", "participacao_exp_pct"]].round(1).to_dict("records"),
        "cpi_referencia": {
            "recente_2020_2023": "17% (imóveis com desmate recente)",
            "acumulado_desde_2009": "36% (crédito subsidiado)",
            "aviso": "Não diretamente comparável (universo, unidade imóvel vs município, período, definição e agregação diferem)",
        },
        "deslocamento_2013_2017_vs_2019_2023": ({"taxa_2013_2017": d.pct(comp_resumo["taxa_p1"]), "taxa_2019_2023": d.pct(comp_resumo["taxa_p2"]), "exposto_2013_2017": d.brl(comp_resumo["exp_p1"]), "exposto_2019_2023": d.brl(comp_resumo["exp_p2"]), "entraram": comp_resumo["n_entrou"], "sairam": comp_resumo["n_saiu"], "permaneceram": comp_resumo["n_perm"]} if comp_resumo else None),
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def _consultar_hermes_nemotron(pergunta: str, contexto_json: str, api_key: str) -> tuple[str, str]:
    user_prompt = f"Pergunta do analista: {pergunta}\n\nDados filtrados do painel (JSON):\n{contexto_json}"
    modelos_tentativa = [HERMES_MODEL, "hermes-zen-nemotron-3.5-super-vl-free", "openrouter/nvidia/nemotron-3.5-lightning:free"]
    ultimo_erro = ""
    for modelo in modelos_tentativa:
        body = json.dumps(
            {
                "model": modelo,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.1,
                "max_tokens": 900,
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            f"{HERMES_BASE_URL}/chat/completions",
            data=body,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=35) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            msg = data["choices"][0]["message"]
            text = (msg.get("content") or "").strip()
            if text:
                return text, f"Hermes RAG ({modelo})"
        except Exception as exc:
            ultimo_erro = f"{modelo}: {exc}"
    return f"Não foi possível consultar o Nvidia Nemotron via Hermes ({ultimo_erro}).", "Erro Hermes RAG"


def consultar_gemini_rag(pergunta: str, contexto_json: str) -> tuple[str, str]:
    """Envia a pergunta + contexto grounded para Gemini (se configurado) ou Hermes Nvidia Nemotron free."""
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if gemini_key:
        user_prompt = f"Pergunta do analista: {pergunta}\n\nDados filtrados do painel (JSON):\n{contexto_json}"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={gemini_key}"
        body = json.dumps(
            {
                "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                "generationConfig": {"temperature": 0.1, "maxOutputTokens": 700},
            }
        ).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            return text, f"Gemini RAG ({GEMINI_MODEL})"
        except Exception as exc:
            return f"Erro ao consultar a API do Gemini ({exc}).", "Erro Gemini"

    hermes_key = _carregar_chave_hermes()
    if hermes_key:
        return _consultar_hermes_nemotron(pergunta, contexto_json, hermes_key)

    return (
        "Defina GEMINI_API_KEY ou HERMES_MODEL_API_KEY no seu ambiente local para gerar o mini-relatório com IA.",
        "Sem chave de API",
    )
