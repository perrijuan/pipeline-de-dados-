#!/usr/bin/env python3
"""Gera apresentacao.pdf a partir das saídas ouro/publicadas do painel.

Uso:
    python automacao/gerar_apresentacao.py

O script não recalcula o pipeline; ele lê os artefatos já publicados em app/dados.
Dependências Python: duckdb, pandas, matplotlib e reportlab.
"""

from pathlib import Path
import csv
import os
import sys

import duckdb
import matplotlib.pyplot as plt
import matplotlib as mpl
import pandas as pd
from reportlab.lib.colors import HexColor, Color
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
DADOS = ROOT / "app" / "dados"
ASSETS = ROOT / "assets" / "apresentacao"
OUT = ROOT / "apresentacao.pdf"
ASSETS.mkdir(parents=True, exist_ok=True)

W, H = 1152, 648
BG = HexColor("#F7FAF8")
INK = HexColor("#0D3731")
GREEN = HexColor("#1E7A57")
GREEN2 = HexColor("#43A884")
TEAL = HexColor("#167D8A")
GOLD = HexColor("#D6A43A")
RED = HexColor("#B85C50")
MUTED = HexColor("#56736B")
LIGHT = HexColor("#E5F0EB")
WHITE = HexColor("#FFFFFF")
GRID = HexColor("#C8D8D1")

FONT_DIRS = [
    Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts",
    Path(sys.prefix) / "Lib" / "site-packages" / "matplotlib" / "mpl-data" / "fonts" / "ttf",
]

def font_path(name):
    for d in FONT_DIRS:
        p = d / name
        if p.exists():
            return p
    mpl_font = Path(mpl.__file__).parent / "mpl-data" / "fonts" / "ttf" / name
    if mpl_font.exists():
        return mpl_font
    raise FileNotFoundError(name)

try:
    pdfmetrics.registerFont(TTFont("Deck", str(font_path("DejaVuSans.ttf"))))
    pdfmetrics.registerFont(TTFont("Deck-Bold", str(font_path("DejaVuSans-Bold.ttf"))))
    pdfmetrics.registerFont(TTFont("Deck-Oblique", str(font_path("DejaVuSans-Oblique.ttf"))))
except FileNotFoundError:
    pdfmetrics.registerFont(TTFont("Deck", str(font_path("arial.ttf"))))
    pdfmetrics.registerFont(TTFont("Deck-Bold", str(font_path("arialbd.ttf"))))
    pdfmetrics.registerFont(TTFont("Deck-Oblique", str(font_path("ariali.ttf"))))

mpl.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#C8D8D1",
    "axes.labelcolor": "#0D3731",
    "xtick.color": "#56736B",
    "ytick.color": "#56736B",
    "axes.titlecolor": "#0D3731",
})

con = duckdb.connect()
principal = con.sql(
    f"select definicao from read_parquet('{DADOS.as_posix()}/dim_definicao.parquet') where principal=true"
).fetchall()[0][0]


def qdf(sql):
    return con.sql(sql).df()

serie = qdf(f"""
select ano, valor_nominal/1e9 valor, valor_exposto/1e9 exposto, exposto_pct
from read_parquet('{DADOS.as_posix()}/recortes.parquet')
where definicao='{principal}' and dimensao='total' and ano is not null order by ano
""")

sens = qdf(f"""
select limiar, exposto_pct from read_parquet('{DADOS.as_posix()}/sensibilidade.parquet')
where definicao='{principal}' order by limiar
""")

recortes = qdf(f"""
select dimensao, categoria, valor_nominal/1e9 valor, valor_exposto/1e9 exposto, exposto_pct
from read_parquet('{DADOS.as_posix()}/recortes.parquet')
where definicao='{principal}' and ano is null and dimensao<>'total'
""")

uf = qdf(f"""
select d.sigla_uf, sum(f.valor_nominal)/1e9 valor, sum(f.valor_exposto)/1e9 exposto,
       100*sum(f.valor_exposto)/sum(f.valor_nominal) pct,
       100*sum(f.valor_exposto)/(select sum(valor_exposto) from read_parquet('{DADOS.as_posix()}/fato_municipio_ano.parquet') where definicao='{principal}') share_exp
from read_parquet('{DADOS.as_posix()}/fato_municipio_ano.parquet') f
join read_parquet('{DADOS.as_posix()}/dim_municipio.parquet') d using(id_municipio)
where definicao='{principal}' group by d.sigla_uf order by exposto desc
""")

conc = qdf(f"""
select posicao,nome_municipio,sigla_uf,valor_exposto/1e9 exposto,acumulado_pct
from read_parquet('{DADOS.as_posix()}/concentracao.parquet')
where definicao='{principal}' and posicao<=10 order by posicao
""")

comp = qdf(f"select * from read_parquet('{DADOS.as_posix()}/comparacao_cpi.parquet')")

with open(DADOS / "conciliacao" / "ano.csv", newline="", encoding="utf-8") as f:
    cobertura = pd.DataFrame(list(csv.DictReader(f)))
cobertura = cobertura[cobertura["ano"] != ""].copy()
cobertura["ano"] = cobertura["ano"].astype(int)
for col in ["mdcr_amazonia_legal", "ouro", "cobertura_ouro_pct"]:
    cobertura[col] = cobertura[col].astype(float)


def savefig(fig, name):
    path = ASSETS / name
    fig.savefig(path, dpi=180, bbox_inches="tight", facecolor="#F7FAF8")
    plt.close(fig)
    return path


def make_charts():
    # Série anual: valores + taxa
    fig, ax = plt.subplots(figsize=(8.6, 4.1))
    ax.bar(serie.ano, serie.valor, color="#C8E3D6", width=.72, label="Crédito analisável")
    ax.bar(serie.ano, serie.exposto, color="#1E7A57", width=.42, label="Crédito exposto")
    ax.set_ylabel("R$ bilhões nominais")
    ax.set_xticks(serie.ano)
    ax.grid(axis="y", color="#D8E4DE", linewidth=.7, alpha=.8)
    ax.spines[["top", "right"]].set_visible(False)
    ax2 = ax.twinx()
    ax2.plot(serie.ano, serie.exposto_pct, color="#D6A43A", marker="o", linewidth=2.4, label="Exposição")
    ax2.set_ylim(65, 82)
    ax2.set_ylabel("exposição (%)")
    ax2.spines[["top"]].set_visible(False)
    ax.legend(loc="upper left", frameon=False, ncols=2, fontsize=9)
    ax2.legend(loc="upper right", frameon=False, fontsize=9)
    savefig(fig, "serie_anual.png")

    # Sensibilidade
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    ax.plot(sens.limiar, sens.exposto_pct, marker="o", color="#1E7A57", linewidth=3)
    ax.fill_between(sens.limiar.astype(float), sens.exposto_pct, 0, color="#1E7A57", alpha=.12)
    ax.axvline(1, color="#D6A43A", linestyle="--", linewidth=1.8)
    ax.text(1.12, 88, "regra principal\n1 km² / 1.000 km²", fontsize=9, color="#0D3731")
    for x, y in zip(sens.limiar, sens.exposto_pct):
        ax.text(x, y + 2.2, f"{y:.0f}%", ha="center", fontsize=9, color="#0D3731")
    ax.set_xscale("log")
    ax.set_xticks([0.5, 1, 2, 5, 10])
    ax.get_xaxis().set_major_formatter(mpl.ticker.FuncFormatter(lambda x, pos: f"{x:g}"))
    ax.set_ylim(0, 100)
    ax.set_xlabel("limiar (escala log)")
    ax.set_ylabel("exposição (%)")
    ax.grid(color="#D8E4DE", linewidth=.7, alpha=.9)
    ax.spines[["top", "right"]].set_visible(False)
    savefig(fig, "sensibilidade.png")

    # Cobertura
    fig, ax = plt.subplots(figsize=(7.6, 3.7))
    ax.plot(cobertura.ano, cobertura.cobertura_ouro_pct, color="#1E7A57", linewidth=3, marker="o")
    ax.fill_between(cobertura.ano, cobertura.cobertura_ouro_pct, 0, color="#1E7A57", alpha=.10)
    ax.set_xticks(cobertura.ano)
    ax.set_ylim(0, 70)
    ax.set_ylabel("cobertura da ouro frente à MDCR (%)")
    ax.grid(axis="y", color="#D8E4DE", linewidth=.7)
    ax.spines[["top", "right"]].set_visible(False)
    ax.annotate("62,1%", (2013, 62.12), xytext=(2013.1, 66), fontsize=10, color="#0D3731")
    ax.annotate("31,1%", (2023, 31.10), xytext=(2022.65, 37), fontsize=10, color="#0D3731")
    savefig(fig, "cobertura.png")

    # Recortes: três painéis
    dims = [("finalidade", "Finalidade"), ("porte", "Porte"), ("instituição", "Instituição")]
    fig, axes = plt.subplots(1, 3, figsize=(11.2, 4.1))
    for ax, (dim, titulo) in zip(axes, dims):
        d = recortes[recortes.dimensao == dim].copy()
        if dim == "finalidade":
            order = ["Investimento", "Custeio", "Comercialização", "Industrialização"]
        elif dim == "porte":
            order = ["grande", "medio", "pequeno", "outro"]
        else:
            order = ["publico", "cooperativa", "privado", "financeira"]
        d["ord"] = d.categoria.map({x: i for i, x in enumerate(order)}).fillna(99)
        d = d.sort_values("ord", ascending=False)
        labels = {
            "publico": "público", "privado": "privado", "medio": "médio", "outro": "outro",
            "Comercializa??o": "Comercialização", "Industrializa??o": "Industrialização"
        }
        cats = [labels.get(x, x) for x in d.categoria]
        ax.barh(cats, d.exposto_pct, color=["#1E7A57" if i == len(d)-1 else "#43A884" for i in range(len(d))])
        ax.set_xlim(0, 100)
        ax.set_title(titulo, fontsize=12, fontweight="bold", loc="left")
        ax.grid(axis="x", color="#D8E4DE", linewidth=.7)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="y", labelsize=9)
        for i, v in enumerate(d.exposto_pct):
            ax.text(v + 1.2, i, f"{v:.1f}%", va="center", fontsize=9, color="#0D3731")
    fig.tight_layout(w_pad=2.2)
    savefig(fig, "recortes.png")

    # UF: taxa e participação no exposto
    fig, ax = plt.subplots(figsize=(7.4, 4.3))
    d = uf.sort_values("exposto")
    labels = d.sigla_uf
    ax.barh(labels, d.share_exp, color="#1E7A57", height=.62)
    ax.set_xlabel("participação no valor exposto (%)")
    ax.grid(axis="x", color="#D8E4DE", linewidth=.7)
    ax.spines[["top", "right", "left"]].set_visible(False)
    for i, (v, pct) in enumerate(zip(d.share_exp, d.pct)):
        ax.text(v + .8, i, f"{v:.1f}% | taxa {pct:.0f}%", va="center", fontsize=9, color="#0D3731")
    savefig(fig, "uf.png")


def sw(text, font, size):
    return pdfmetrics.stringWidth(text, font, size)


def wrap(text, font, size, width):
    words = str(text).split()
    lines, cur = [], ""
    for w in words:
        test = w if not cur else cur + " " + w
        if sw(test, font, size) <= width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_text(c, text, x, y_top, width, size=13, font="Deck", color=INK, leading=None, max_lines=None):
    leading = leading or size * 1.32
    lines = wrap(text, font, size, width)
    if max_lines:
        lines = lines[:max_lines]
    c.setFillColor(color)
    c.setFont(font, size)
    y = y_top - size
    for line in lines:
        c.drawString(x, y, line)
        y -= leading
    return y + leading - size


def bullets(c, items, x, y_top, width, size=13, color=INK, bullet_color=GREEN, leading=None, gap=5):
    y = y_top
    for item in items:
        c.setFillColor(bullet_color)
        c.circle(x + 4, y - size * .62, 2.7, fill=1, stroke=0)
        y = draw_text(c, item, x + 14, y, width - 14, size=size, color=color, leading=leading)
        y -= gap
    return y


def rect(c, x, y, w, h, fill=WHITE, stroke=GRID, radius=12, width=.8):
    c.setFillColor(fill)
    c.setStrokeColor(stroke)
    c.setLineWidth(width)
    c.roundRect(x, y, w, h, radius, fill=1, stroke=1)


def metric_card(c, x, y, w, h, label, value, note, accent=GREEN):
    rect(c, x, y, w, h, WHITE, GRID, 13)
    c.setFillColor(accent)
    c.roundRect(x, y + h - 8, w, 8, 4, fill=1, stroke=0)
    c.setFillColor(MUTED)
    c.setFont("Deck-Bold", 10)
    c.drawString(x + 16, y + h - 28, label.upper())
    c.setFillColor(accent)
    c.setFont("Deck-Bold", 28)
    c.drawString(x + 16, y + h - 62, value)
    draw_text(c, note, x + 16, y + h - 70, w - 32, size=10.2, color=MUTED, leading=12.5, max_lines=3)


def start(c, num, kicker, title, subtitle=None):
    c.setFillColor(BG)
    c.rect(0, 0, W, H, fill=1, stroke=0)
    c.setFillColor(GREEN)
    c.rect(0, H - 7, W, 7, fill=1, stroke=0)
    c.setFillColor(MUTED)
    c.setFont("Deck-Bold", 9.5)
    c.drawString(54, H - 34, kicker.upper())
    c.setFillColor(INK)
    c.setFont("Deck-Bold", 27)
    c.drawString(54, H - 68, title)
    if subtitle:
        draw_text(c, subtitle, 54, H - 78, 1038, size=11.5, color=MUTED, leading=14, max_lines=2)
    c.setFillColor(MUTED)
    c.setFont("Deck", 8.5)
    c.drawRightString(W - 42, 22, f"{num:02d} / 15")


def source(c, text):
    c.setFillColor(MUTED)
    c.setFont("Deck-Oblique", 8.2)
    c.drawString(54, 22, text[:190])


def image(c, path, x, y, w, h, border=True):
    img = ImageReader(str(path))
    c.drawImage(img, x, y, width=w, height=h, preserveAspectRatio=True, anchor="c")
    if border:
        c.setStrokeColor(GRID)
        c.setLineWidth(.7)
        c.rect(x, y, w, h, fill=0, stroke=1)


def table(c, rows, x, y_top, widths, row_h=28, font_size=10.2, header=True, aligns=None):
    y = y_top
    for r_i, row in enumerate(rows):
        yy = y - row_h
        if r_i == 0 and header:
            c.setFillColor(INK)
            c.rect(x, yy, sum(widths), row_h, fill=1, stroke=0)
            fill = WHITE
            font = "Deck-Bold"
        else:
            c.setFillColor(WHITE if r_i % 2 else HexColor("#F0F6F3"))
            c.rect(x, yy, sum(widths), row_h, fill=1, stroke=0)
            fill = INK
            font = "Deck"
        xx = x
        for j, (txt, ww) in enumerate(zip(row, widths)):
            c.setFillColor(fill)
            c.setFont(font, font_size)
            val = str(txt)
            align = aligns[j] if aligns else "left"
            if align == "right":
                c.drawRightString(xx + ww - 8, yy + row_h / 2 - font_size * .35, val)
            else:
                c.drawString(xx + 8, yy + row_h / 2 - font_size * .35, val)
            xx += ww
        c.setStrokeColor(GRID)
        c.setLineWidth(.5)
        c.line(x, yy, x + sum(widths), yy)
        y = yy
    return y


def link_button(c, x, y, w, h, label, url):
    rect(c, x, y, w, h, GREEN, GREEN, 12, width=0)
    c.setFillColor(WHITE)
    c.setFont("Deck-Bold", 11)
    c.drawCentredString(x + w / 2, y + h / 2 - 4, label)
    c.linkURL(url, (x, y, x + w, y + h), relative=0)


def build_pdf():
    c = canvas.Canvas(str(OUT), pagesize=(W, H))
    c.setTitle("Crédito rural e desmatamento recente na Amazônia Legal")
    c.setAuthor("Juan Perri — Case PS Impacta")

    # 1 — capa
    start(c, 1, "Case final · trilha engenharia", "Crédito rural e desmatamento recente na Amazônia Legal")
    c.setFillColor(INK)
    c.setFont("Deck-Bold", 38)
    c.drawString(54, 460, "76,2%")
    c.setFont("Deck-Bold", 21)
    c.drawString(260, 460, "do crédito analisável foi para municípios com desmatamento recente")
    draw_text(c,
        "Qual parcela do crédito rural contratado na Amazônia Legal entre 2013 e 2023 foi para municípios com desmatamento recente — e como essa exposição varia por finalidade, porte do produtor e instituição financeira?",
        54, 430, 960, size=16, color=MUTED, leading=21)
    rect(c, 54, 158, 1044, 150, WHITE, GRID, 18)
    c.setFillColor(GREEN)
    c.setFont("Deck-Bold", 16)
    c.drawString(82, 278, "Resposta auditável, não causal")
    bullets(c, [
        "R$ 146,8 bilhões expostos de R$ 192,6 bilhões com município observado no complemento público do Sicor.",
        "Exposição municipal = pelo menos 1 km² suprimido por 1.000 km² no último ciclo Prodes encerrado antes do crédito.",
        "O painel e o pipeline permitem filtrar ano, finalidade, porte, instituição e definição de exposição.",
    ], 82, 250, 980, size=12.6)
    c.setFillColor(MUTED)
    c.setFont("Deck", 10)
    c.drawString(54, 94, "Juan Perri · Processo seletivo Impacta · dados oficiais Sicor/BCB, Prodes/INPE, IBGE e MDCR")
    source(c, "Resultados nominais em reais, 2013–2023. Leitura descritiva: exposição municipal não significa causalidade nem ilegalidade.")
    c.showPage()

    # 2 — resposta executiva
    start(c, 2, "Resposta central", "O resultado em quatro números")
    cards = [
        ("Exposição", "76,19%", "R$ 146,75 bi de crédito contratado em municípios acima do limiar principal."),
        ("Universo analisável", "R$ 192,60 bi", "1,88 milhão de parcelas; 1,39 milhão de contratos distintos; 772 municípios com crédito."),
        ("Cobertura", "43,78%", "Da MDCR dentro da Amazônia Legal. O complemento municipal não cobre todo o crédito rural."),
        ("Robustez MDCR", "73,80%", "A mesma regra na referência completa fica 2,4 p.p. abaixo da ouro."),
    ]
    for i, x in enumerate([54, 318, 582, 846]):
        metric_card(c, x, 360, 240, 154, *cards[i], accent=[GREEN, TEAL, GOLD, GREEN2][i])
    rect(c, 54, 122, 1044, 190, WHITE, GRID, 18)
    c.setFillColor(INK)
    c.setFont("Deck-Bold", 17)
    c.drawString(82, 282, "Leitura correta")
    bullets(c, [
        "A medida responde onde o crédito coincidiu territorialmente com supressão recente de vegetação.",
        "Ela não mede desmatamento no imóvel financiado, não separa desmate legal de ilegal e não estima efeito causal do crédito.",
        "O valor 76,19% é o resultado da regra principal; a sensibilidade mostra que não existe um único percentual “natural” de exposição municipal.",
    ], 82, 254, 980, size=13.2, gap=8)
    source(c, "Valores nominais. Universo: complemento público do Sicor com município identificado, Amazônia Legal, 2013–2023.")
    c.showPage()

    # 3 — fontes e desenho analítico
    start(c, 3, "Desenho da análise", "Quatro fontes oficiais, uma chave comum",
          "O grão final é município–ano. O crédito entra pela operação; o desmatamento entra pelo último ciclo Prodes fechado antes da emissão.")
    boxes = [
        (54, 410, 250, 112, "Sicor/BCB", "operações, parcelas e complemento municipal", GREEN),
        (318, 410, 250, 112, "Prodes/INPE", "supressão anual de vegetação nativa por município", TEAL),
        (582, 410, 250, 112, "IBGE", "recorte fixo dos 773 municípios da Amazônia Legal", GOLD),
        (846, 410, 252, 112, "MDCR/BCB", "referência agregada para cobertura e robustez", GREEN2),
    ]
    for x, y, w, h, tit, txt, col in boxes:
        rect(c, x, y, w, h, WHITE, GRID, 14)
        c.setFillColor(col)
        c.setFont("Deck-Bold", 14)
        c.drawString(x + 18, y + h - 30, tit)
        draw_text(c, txt, x + 18, y + h - 42, w - 36, size=11.2, color=MUTED, leading=14, max_lines=4)
    # fluxo
    c.setStrokeColor(GREEN)
    c.setLineWidth(2)
    c.setFillColor(GREEN)
    steps = [
        (92, 302, "operação Sicor"),
        (308, 302, "município IBGE"),
        (524, 302, "ano civil → ciclo Prodes anterior"),
        (808, 302, "município–ano ouro"),
    ]
    centers = []
    for x, y, txt in steps:
        w = 168 if x != 524 else 216
        rect(c, x, y, w, 52, LIGHT, GREEN, 18, width=1.2)
        c.setFillColor(INK)
        c.setFont("Deck-Bold", 10.5)
        c.drawCentredString(x + w/2, y + 20, txt)
        centers.append((x + w, y + 26, x + w + 28, y + 26))
    for x1, y1, x2, y2 in centers[:3]:
        c.line(x1 + 8, y1, x2 - 4, y2)
        c.line(x2 - 4, y2, x2 - 11, y2 + 5)
        c.line(x2 - 4, y2, x2 - 11, y2 - 5)
    bullets(c, [
        "A base de crédito usa o código IBGE do município, não o endereço do imóvel nem o CAR.",
        "A agregação soma desmatamento dos biomas Prodes no município e calcula incrementos por bioma antes da soma.",
        "MDCR não é insumo da exposição; é a régua externa de cobertura e validação.",
    ], 70, 236, 1010, size=12.7, gap=7)
    source(c, "BCB/Sicor; INPE/Prodes; IBGE Amazônia Legal edição 2024; BCB/MDCR. Código: insercao/, etl/bronze/, etl/prata/, etl/ouro/.")
    c.showPage()

    # 4 — universo e cobertura
    start(c, 4, "Universo observável", "Por que o denominador não é todo o crédito rural?",
          "O BCB só publica o complemento municipal para crédito rural público: operações seguradas pelo Proagro ou com fontes públicas. O projeto mede essa perda em vez de escondê-la.")
    image(c, ASSETS / "cobertura.png", 54, 168, 610, 310, border=False)
    rect(c, 690, 168, 408, 310, WHITE, GRID, 15)
    c.setFillColor(INK)
    c.setFont("Deck-Bold", 15)
    c.drawString(716, 448, "O que entra bem — e o que falta")
    bullets(c, [
        "Fundos públicos e fontes equalizadas entram quase integralmente: poupança rural equalizada 99,99%, FNO 100%, FCO 100%, BNDES/FINAME 99,55%.",
        "Recursos de mercado quase não têm município: LCA direcionada 0,05%, MCR 6.2 0,53%, recursos livres 0,02%.",
        "Por isso a cobertura total cai de 62,12% em 2013 para 31,10% em 2023.",
        "Conclusão: os resultados valem para o universo observável, não para todo o crédito rural.",
    ], 716, 420, 356, size=11.3, gap=7)
    source(c, "Conciliação ouro × MDCR na Amazônia Legal. BCB define crédito rural público como Proagro ou fontes públicas para a seção de microdados complementares.")
    c.showPage()

    # 5 — definição de exposição
    start(c, 5, "Regra de exposição", "O último ciclo Prodes fechado antes do crédito",
          "A regra é temporalmente conservadora: desmatamento posterior à contratação nunca classifica a operação como exposta.")
    rect(c, 54, 390, 1044, 104, LIGHT, GREEN, 16, width=1.2)
    c.setFillColor(INK)
    c.setFont("Deck-Bold", 18)
    c.drawString(82, 455, "Exposto quando: supressão no ciclo anterior ÷ área municipal × 1.000 ≥ 1")
    draw_text(c,
        "A intensidade é medida em km² por 1.000 km². O objetivo é reduzir o viés de tamanho entre municípios grandes e pequenos.",
        82, 432, 990, size=12.3, color=MUTED)
    # timeline
    c.setFillColor(INK)
    c.setFont("Deck-Bold", 14)
    c.drawString(54, 352, "Calendário usado")
    timeline_y = 288
    c.setStrokeColor(GRID)
    c.setLineWidth(5)
    c.line(95, timeline_y, 1055, timeline_y)
    marks = [(110, "jan", 2013), (350, "jul", 2013), (592, "ago", 2013), (830, "dez", 2013), (1040, "jul", 2014)]
    for x, lab, yr in marks:
        c.setFillColor(GREEN)
        c.circle(x, timeline_y, 7, fill=1, stroke=0)
        c.setFillColor(INK)
        c.setFont("Deck-Bold", 10)
        c.drawCentredString(x, timeline_y - 27, lab)
        c.setFont("Deck", 9)
        c.drawCentredString(x, timeline_y - 42, str(yr))
    c.setFillColor(MUTED)
    c.setFont("Deck", 11)
    c.drawCentredString(230, timeline_y + 28, "ciclo Prodes 2013 em andamento")
    c.drawCentredString(713, timeline_y + 28, "ciclo Prodes 2014 em andamento")
    c.setFillColor(INK)
    c.setFont("Deck-Bold", 11)
    c.drawCentredString(230, timeline_y - 70, "usa ciclo 2012")
    c.drawCentredString(713, timeline_y - 70, "usa ciclo 2013")
    rows = [
        ["Definição", "Janela", "Unidade/limiar", "Uso"],
        ["A-área", "último ciclo", "≥1 km² / 1.000 km²", "principal"],
        ["A", "último ciclo", "≥1 km² absoluto", "alternativa"],
        ["B", "3 ciclos", "≥1 km² somado", "janela longa"],
        ["A-Amz", "último ciclo", "≥1 km², só bioma Amazônia", "restrição ambiental"],
    ]
    table(c, rows, 54, 178, [130, 160, 370, 180], row_h=28, font_size=10.2, aligns=["left","left","left","left"])
    source(c, "Prodes trabalha em ciclos agosto–julho. Janeiro–julho de Y usa Y−1; agosto–dezembro de Y usa Y como último ciclo fechado.")
    c.showPage()

    # 6 — resultado e sensibilidade
    start(c, 6, "Resultado e sensibilidade", "76,2% é a regra principal — não um número único")
    rect(c, 54, 382, 342, 126, INK, INK, 16, width=0)
    c.setFillColor(WHITE)
    c.setFont("Deck-Bold", 42)
    c.drawString(82, 446, "76,19%")
    c.setFont("Deck", 12)
    c.drawString(82, 420, "R$ 146,75 bi / R$ 192,60 bi")
    c.drawString(82, 400, "nominais, 2013–2023")
    image(c, ASSETS / "sensibilidade.png", 422, 250, 676, 258, border=False)
    rows = [
        ["Alternativa", "exposição"],
        ["A: ≥1 km² no último ciclo", "92,18%"],
        ["B: ≥1 km² em 3 ciclos", "97,05%"],
        ["A-Amz: ≥1 km² só Amazônia", "54,94%"],
    ]
    table(c, rows, 54, 310, [270, 90], row_h=30, font_size=10.5, aligns=["left","right"])
    bullets(c, [
        "Limiar mais estrito de 5 km²/1.000 km² reduz a exposição a 28,19%.",
        "A janela de três ciclos satura quase todo o universo municipal.",
        "A apresentação sempre deve citar regra, universo e período junto do percentual.",
    ], 56, 185, 340, size=11.4, gap=6)
    source(c, "Sensibilidade calculada no ouro. Valores nominais. A-Amz reduz o resultado porque municípios amazônicos também incluem Cerrado e outros biomas.")
    c.showPage()

    # 7 — evolução
    start(c, 7, "Evolução temporal", "A taxa ficou alta e estável; o valor contratado cresceu",
          "A exposição anual variou entre 72,22% e 78,48%, sem tendência proporcional ao crescimento nominal do crédito analisável.")
    image(c, ASSETS / "serie_anual.png", 54, 166, 730, 350, border=False)
    rect(c, 812, 166, 286, 350, WHITE, GRID, 16)
    c.setFillColor(INK)
    c.setFont("Deck-Bold", 15)
    c.drawString(838, 486, "Leituras")
    bullets(c, [
        "Mínimo: 72,22% em 2018.",
        "Máximo: 78,48% em 2022.",
        "2023: R$ 27,30 bi analisáveis; R$ 21,23 bi expostos; taxa de 77,78%.",
        "O total analisável cresce, mas a série municipal não evidencia deslocamento sistemático para municípios sem desmate recente.",
    ], 838, 458, 234, size=11.4, gap=8)
    source(c, "Barras: valor nominal analisável e exposto. Linha: participação exposta pela regra A-área.")
    c.showPage()

    # 8 — recortes
    start(c, 8, "Recortes exigidos", "Diferenças existem, mas são moderadas na agregação municipal",
          "Taxas por finalidade, porte e tipo de instituição; o painel permite cruzar esses filtros dinamicamente.")
    image(c, ASSETS / "recortes.png", 54, 194, 1044, 316, border=False)
    rect(c, 54, 76, 1044, 94, WHITE, GRID, 15)
    bullets(c, [
        "Investimento responde por R$ 110,38 bi (57,31% do valor analisável) e custeio por R$ 77,19 bi (40,08%); as taxas são 74,31% e 79,03%.",
        "A exposição é parecida entre grande (75,54%), médio (77,65%) e pequeno (75,71%) produtor.",
        "Bancos públicos concentram 76,41% do valor analisável e têm 77,71% de exposição; composição regional e de carteira pode explicar diferenças.",
    ], 78, 148, 990, size=11.2, gap=3)
    source(c, "Taxas calculadas sobre o valor nominal. Industrialização aparece alta (93,99%), mas representa apenas 0,09% do valor analisável.")
    c.showPage()

    # 9 — território
    start(c, 9, "Dimensão territorial", "A exposição é dispersa, mas o valor se concentra em poucas UFs")
    image(c, ASSETS / "uf.png", 54, 176, 590, 334, border=False)
    rows = [["#", "município", "UF", "R$ exposto"]]
    for _, r in conc.head(10).iterrows():
        rows.append([int(r.posicao), r.nome_municipio.replace("�", "ã"), r.sigla_uf, f"{r.exposto:.2f} bi"])
    table(c, rows, 680, 508, [38, 230, 52, 92], row_h=24, font_size=9.2, aligns=["right","left","left","right"])
    rect(c, 680, 134, 412, 98, LIGHT, GREEN, 15, width=1.1)
    c.setFillColor(INK)
    c.setFont("Deck-Bold", 13)
    c.drawString(704, 202, "Concentração")
    draw_text(c,
        "Os 5 maiores municípios concentram 7,10% do valor exposto; os 10 maiores, 12,03%; os 15 maiores, 16,14%. Mato Grosso responde por 40,78% do total exposto.",
        704, 190, 370, size=11.2, color=MUTED, leading=14)
    source(c, "611 dos 773 municípios tiveram algum valor exposto; 772 tiveram crédito na base. Ranking agregado 2013–2023 pela regra principal.")
    c.showPage()

    # 10 — CPI
    start(c, 10, "Confronto com CPI/PUC-Rio", "77,9% municipal não é comparável a 36% no imóvel",
          "Os objetos de medição são diferentes: município versus CAR/gleba, universo observável versus crédito subsidiado com CAR, e regra temporal oposta.")
    # cards
    metric_card(c, 54, 414, 250, 102, "Projeto 2020–2023", "77,9%", "município, último ciclo anterior ao crédito, valores reais jul/2024", GREEN)
    metric_card(c, 320, 414, 250, 102, "CPI desde 2009", "36%", "imóvel CAR; desmate antes ou depois do crédito", GOLD)
    metric_card(c, 586, 414, 250, 102, "CPI recente", "17%", "imóvel CAR com desmate 2020–2023", TEAL)
    metric_card(c, 852, 414, 246, 102, "CPI gleba", "7%", "glebas financiadas + alertas MapBiomas", GREEN2)
    rows = [
        ["Dimensão", "Projeto", "CPI/PUC-Rio"],
        ["unidade", "município", "imóvel CAR ou gleba"],
        ["universo", "município no complemento público, AL", "crédito subsidiado no Brasil com CAR"],
        ["tempo", "só ciclo anterior à emissão", "qualquer desmate 2009–2023"],
        ["limiar", "1 km² / 1.000 km²", "interseção >1 hectare"],
        ["denominador", "R$ 192,6 bi observáveis", "R$ 567,7 bi com CAR"],
    ]
    table(c, rows, 54, 382, [150, 420, 420], row_h=30, font_size=9.6)
    rect(c, 54, 86, 1044, 70, LIGHT, GREEN, 14, width=1)
    draw_text(c,
        "Interpretação: o percentual municipal satura porque basta haver desmatamento suficiente em qualquer parte do município. A CPI mede sobreposição espacial no imóvel. O projeto não está corrigindo nem refutando a CPI; está medindo outra exposição.",
        82, 142, 990, size=11.5, color=INK, leading=14, max_lines=4)
    source(c, "CPI/PUC-Rio, CAR a CAR (2024). O confronto do projeto usa crédito 2020–2023 e valores deflacionados a julho/2024.")
    c.showPage()

    # 11 — literatura e regulação
    start(c, 11, "Interpretação econômica", "A literatura impede transformar exposição em causalidade")
    cols = [
        (54, "Efeito ambíguo", "Angelsen & Kaimowitz: crédito pode expandir a fronteira ou intensificar produção. O sinal depende de restrição de crédito, tecnologia e mercado."),
        (426, "Crédito pode importar", "Assunção et al. (2020): a Resolução 3.545/2008 reduziu o desmatamento em cerca de 60% no contrafactual, sobretudo na pecuária e em médios/grandes produtores."),
        (798, "Contexto importa", "Ruggiero et al. e Faria et al. encontram efeitos heterogêneos por bioma, finalidade, fronteira agrícola e fonte de recurso."),
    ]
    for x, tit, txt in cols:
        rect(c, x, 348, 300, 166, WHITE, GRID, 16)
        c.setFillColor(GREEN)
        c.setFont("Deck-Bold", 14)
        c.drawString(x + 20, 482, tit)
        draw_text(c, txt, x + 20, 466, 260, size=11.1, color=MUTED, leading=14, max_lines=8)
    rect(c, 54, 142, 1044, 166, WHITE, GRID, 16)
    c.setFillColor(INK)
    c.setFont("Deck-Bold", 15)
    c.drawString(82, 278, "Implicação para este case")
    bullets(c, [
        "A análise é uma linha de base territorial anterior à Resolução CMN 5.193/2024, que passa a exigir consulta ao Prodes a partir de 02/01/2026 para supressão após 31/07/2019.",
        "A exposição ajuda a priorizar auditoria e monitoramento; não comprova financiamento de desmatamento nem ilegalidade.",
        "A pergunta causal exigiria imóvel/gleba, contrafactual, regras de elegibilidade e identificação econômica — outro desenho de pesquisa.",
    ], 82, 250, 982, size=12.1, gap=7)
    source(c, "Assunção et al. 2020; Assunção & Rocha 2019; Ruggiero/Pereda/Pfaff 2026; Faria et al. 2025; CMN 3.545/2008 e 5.193/2024.")
    c.showPage()

    # 12 — painel
    start(c, 12, "Produto de engenharia", "Painel público, interativo e alimentado por dados versionados")
    dash = ROOT / "assets" / "dashboard_principal.png"
    if dash.exists():
        image(c, dash, 360, 152, 738, 386, border=True)
    else:
        rect(c, 360, 152, 738, 386, WHITE, GRID, 16)
        draw_text(c, "Screenshot do painel não encontrado. Execute a captura antes de gerar a apresentação.", 390, 500, 650, size=13)
    rect(c, 54, 152, 282, 386, WHITE, GRID, 16)
    c.setFillColor(INK)
    c.setFont("Deck-Bold", 15)
    c.drawString(80, 508, "O que demonstrar ao vivo")
    bullets(c, [
        "Perguntas 1–5 organizam a narrativa analítica.",
        "Filtros por ano, finalidade, porte, instituição e definição de exposição.",
        "Dois mapas: crédito municipal Sicor e grade H3 do Prodes — sem misturar crédito com desmate no mesmo grão.",
        "Ranking municipal, leitura auditável, notícias externas e exportações CSV/GeoJSON/Power BI.",
        "Duas rotas de atualização: GitHub Actions e Databricks.",
    ], 80, 480, 230, size=10.7, gap=6)
    link_button(c, 80, 196, 230, 38, "Abrir painel principal", "https://1e749734-f8cf-49fe-bdbc-ad0adf9467a8.plotly.app")
    link_button(c, 80, 152, 230, 34, "Rota Databricks", "https://55a02199-1295-4b54-8dd8-14b48331e5f2.plotly.app")
    source(c, "Dashboard Plotly publicado. Captura da rota GitHub Actions em dezembro/2026; links são clicáveis no PDF.")
    c.showPage()

    # 13 — pipeline
    start(c, 13, "Engenharia e reprodutibilidade", "Da fonte bruta ao painel, com contratos e conciliação")
    stages = [
        ("fontes", "BCB/Sicor\nProdes\nIBGE/MDCR"),
        ("bronze", "Delta raw\nlote + linhagem"),
        ("prata", "tipagem\nchaves\nquarentena"),
        ("ouro", "exposição\nrecortes\nsensibilidade"),
        ("validação", "6 checks\nMDCR"),
        ("publicação", "estrela\npainéis\nPower BI"),
    ]
    x0, y0, bw, bh, gap = 54, 386, 154, 96, 18
    for i, (tit, txt) in enumerate(stages):
        x = x0 + i * (bw + gap)
        rect(c, x, y0, bw, bh, WHITE, GREEN if i in [0,5] else GRID, 15)
        c.setFillColor(GREEN)
        c.setFont("Deck-Bold", 13)
        c.drawCentredString(x + bw/2, y0 + bh - 24, tit.upper())
        lines = txt.split("\n")
        c.setFillColor(INK)
        c.setFont("Deck", 10.2)
        for k, line in enumerate(lines):
            c.drawCentredString(x + bw/2, y0 + bh - 48 - k*16, line)
        if i < len(stages)-1:
            c.setStrokeColor(GREEN)
            c.setLineWidth(1.6)
            c.line(x + bw + 2, y0 + bh/2, x + bw + gap - 3, y0 + bh/2)
            c.line(x + bw + gap - 3, y0 + bh/2, x + bw + gap - 9, y0 + bh/2 + 5)
            c.line(x + bw + gap - 3, y0 + bh/2, x + bw + gap - 9, y0 + bh/2 - 5)
    rect(c, 54, 142, 1044, 206, WHITE, GRID, 16)
    c.setFillColor(INK)
    c.setFont("Deck-Bold", 15)
    c.drawString(82, 318, "Auditabilidade implementada")
    bullets(c, [
        "Dados brutos imutáveis na bronze; linhas inválidas vão para quarentena com motivo e lote, sem descarte silencioso.",
        "A ouro exporta fatos/dimensões, sensibilidade, concentração, comparação CPI e conciliação em Parquet/CSV.",
        "A cobertura e a exposição da ouro são comparadas à MDCR; divergências ficam materializadas em app/dados/conciliacao.",
        "A branch data-view é atualizada por automação; o manifesto registra data, commit de origem, linhas, bytes e SHA-256 dos artefatos.",
        "A documentação cobre decisões, fontes, dicionário, testes, uso de IA e limitações.",
    ], 82, 290, 982, size=11.6, gap=6)
    source(c, "Manifesto data-view de 09/12/2026 gerado a partir do commit ea9c6cd. Pipeline descrito em README, ETAPAS e wiki-conhecimento.")
    c.showPage()

    # 14 — limitações
    start(c, 14, "Limitações", "O que o resultado não permite afirmar",
          "Estas ressalvas são parte do resultado, não uma nota de rodapé opcional.")
    left = [
        ("Não causal", "exposição municipal não mede efeito do crédito sobre desmatamento."),
        ("Não identifica quem desmatou", "produtores sem desmate entram no numerador se o município passar do limiar."),
        ("Não cobre todo o crédito", "cobertura cai para 31,10% em 2023; recursos livres e parte da LCA/MCR ficam fora."),
        ("Sem número único", "76,19%, 92,18%, 97,05% ou 28,19% dependem da regra escolhida."),
    ]
    right = [
        ("Não separa legal/ilegal", "Prodes detecta supressão, não autorização ou crime ambiental."),
        ("Escala grosseira", "município não é imóvel; janelas cumulativas saturam a classificação."),
        ("Aproximações temporais e territoriais", "ciclo agosto–julho, fronteira fixa IBGE 2024 e área municipal como denominador."),
        ("CPI não é benchmark direto", "universo, escala, limiar, período e tratamento temporal diferem."),
    ]
    for col_x, items in [(54,left),(584,right)]:
        y = 500
        for tit, txt in items:
            rect(c, col_x, y-86, 514, 76, WHITE, GRID, 13)
            c.setFillColor(RED)
            c.setFont("Deck-Bold", 12.5)
            c.drawString(col_x + 18, y-38, tit)
            draw_text(c, txt, col_x + 18, y-47, 476, size=10.7, color=MUTED, leading=13, max_lines=2)
            y -= 91
    rect(c, 54, 76, 1044, 54, INK, INK, 14, width=0)
    c.setFillColor(WHITE)
    c.setFont("Deck-Bold", 13.5)
    c.drawCentredString(W/2, 96, "O projeto mostra onde o crédito chegou e onde houve desmatamento — não por que o desmatamento aconteceu.")
    c.showPage()

    # 15 — conclusão
    start(c, 15, "Conclusão", "Resposta final para a banca")
    rect(c, 54, 406, 1044, 106, INK, INK, 18, width=0)
    c.setFillColor(WHITE)
    c.setFont("Deck-Bold", 17)
    c.drawString(82, 472, "76,19% do crédito observável foi para municípios com desmatamento recente (2013–2023)")
    draw_text(c,
        "Pela regra principal, isso equivale a R$ 146,8 bilhões nominais de R$ 192,6 bilhões. A taxa é robusta frente à MDCR (73,80%), mas depende do universo observável e da definição de exposição.",
        82, 450, 990, size=12.1, color=HexColor("#E7F2ED"), leading=15)
    items = [
        ("1", "Resposta", "Exposição municipal alta e estável; variações moderadas por finalidade, porte e instituição."),
        ("2", "Método", "Regra temporal conservadora, sensibilidade explícita e conciliação externa contra a MDCR."),
        ("3", "Interpretação", "Medida descritiva de priorização territorial — não causal, não por imóvel e não prova de ilegalidade."),
    ]
    for i, (n, tit, txt) in enumerate(items):
        x = 54 + i*360
        rect(c, x, 210, 324, 156, WHITE, GRID, 16)
        c.setFillColor(GREEN)
        c.circle(x+34, 326, 18, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont("Deck-Bold", 16)
        c.drawCentredString(x+34, 320, n)
        c.setFillColor(INK)
        c.setFont("Deck-Bold", 14)
        c.drawString(x+62, 336, tit)
        draw_text(c, txt, x+22, 302, 280, size=11.4, color=MUTED, leading=14, max_lines=5)
    rect(c, 54, 92, 1044, 82, LIGHT, GREEN, 15, width=1)
    c.setFillColor(INK)
    c.setFont("Deck-Bold", 12.5)
    c.drawString(82, 144, "Materiais auditáveis")
    c.setFont("Deck", 11)
    c.drawString(82, 120, "Repositório: github.com/perrijuan/ps-impacta-trilha-engenharia")
    c.drawString(82, 102, "Pesquisa profunda: wiki-conhecimento/docs/relatorios/09_pesquisa_profunda_case.md")
    c.linkURL("https://github.com/perrijuan/ps-impacta-trilha-engenharia", (82, 108, 480, 128), relative=0)
    source(c, "Fim. Painéis e repositório possuem links clicáveis neste PDF.")
    c.showPage()

    c.save()


def main():
    make_charts()
    build_pdf()
    print(f"PDF gerado em {OUT}")


if __name__ == "__main__":
    main()
