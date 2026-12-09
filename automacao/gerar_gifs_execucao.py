"""Gera 3 GIFs animados das formas de executar o pipeline (local, GitHub Actions, Databricks).

Uso: python automacao/gerar_gifs_execucao.py wiki-conhecimento/docs/diagramas
"""
import sys, glob
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from tqdm import tqdm

OUT = Path(sys.argv[1])
W, H = 1000, 430
BG, CARD, MUTED, TXT = (13, 27, 42), (27, 45, 66), (120, 140, 160), (235, 240, 245)
OK = (46, 160, 90)

def fonte(tam, negrito=False):
    nomes = ["DejaVuSans-Bold.ttf" if negrito else "DejaVuSans.ttf"]
    for n in nomes:
        achados = glob.glob(f"/usr/share/fonts/**/{n}", recursive=True)
        if achados:
            return ImageFont.truetype(achados[0], tam)
    return ImageFont.load_default()

F_TIT, F_SUB, F_BOX, F_SMALL, F_MONO = fonte(26, True), fonte(15), fonte(15, True), fonte(12), fonte(15)

ROTAS = {
    "execucao-local.gif": ("Local: contêiner Docker + Airflow", "sua máquina · make airflow-up (Airflow em 127.0.0.1:8080) ou make rodada sem contêiner", (0, 150, 200), [
        ("Docker", "Airflow sobe", "$ make airflow-up"),
        ("Coleta", "BCB · INPE · IBGE", "baixa Sicor, Prodes e malha municipal dos sites oficiais"),
        ("Bronze", "DuckDB", "dados brutos gravados sem alteração"),
        ("Prata", "limpeza", "tipos, chaves município-ano, sem duplicidades"),
        ("Ouro", "estrela", "4 dimensões + 5 fatos, contrato de dados"),
        ("Painel", "localhost:8050", "Dash local com mapa, série e recortes"),
    ]),
    "execucao-github-actions.gif": ("GitHub Actions: nuvem do GitHub", "workflow Dados · todo dia 03h (Brasília), push na main ou botão Run workflow", (110, 84, 200), [
        ("Gatilho", "03h / push / botão", "cron 0 6 * * * (UTC)"),
        ("Runner", "make rodada", "make rodada OFICIAL=1 (~35 min, sem Databricks)"),
        ("Ouro", "estrela", "bronze → prata → ouro com DuckDB no runner"),
        ("Contrato", "validação", "chaves, somas e FKs conferidas antes de gravar"),
        ("data-view", "commit Parquet", "dados prontos + MANIFESTO.json na branch data-view"),
        ("Painel", "Plotly Cloud", "workflow Painel monta o pacote do painel principal"),
    ]),
    "execucao-databricks.gif": ("Databricks: job agendado + GitHub", "job ps impacta - etl diario às 02h · workflow Dados (Databricks) às 03h30", (230, 90, 50), [
        ("Job 02h", "Databricks", "job ps impacta - etl diario (quartz 0 0 2 * * ?)"),
        ("Notebooks", "bronze → prata", "tabelas Delta no Databricks"),
        ("Ouro", "estrela", "exportada para o volume painel"),
        ("Workflow", "03h30", "Dados (Databricks) baixa o volume painel"),
        ("Contrato", "commit", "mesma validação, grava na branch dataview-databricks"),
        ("Painel", "Plotly Cloud", "painel extra da rota Databricks"),
    ]),
}

def quadro(tit, sub, cor, passos, ativo, frac):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 6], fill=cor)
    d.text((30, 24), tit, font=F_TIT, fill=TXT)
    d.text((30, 62), sub, font=F_SUB, fill=MUTED)
    n, bw, gap, y0 = len(passos), 138, 22, 130
    x0 = (W - (n * bw + (n - 1) * gap)) // 2
    for i, (nome, det, _) in enumerate(passos):
        x = x0 + i * (bw + gap)
        feito, atual = i < ativo, i == ativo
        fill = OK if feito else (cor if atual else CARD)
        borda = TXT if atual else fill
        d.rounded_rectangle([x, y0, x + bw, y0 + 110], 14, fill=fill, outline=borda, width=3 if atual else 1)
        d.text((x + bw / 2, y0 + 22), f"{i + 1}", font=F_SMALL, fill=TXT, anchor="mm")
        d.text((x + bw / 2, y0 + 50), nome, font=F_BOX, fill=TXT, anchor="mm")
        d.text((x + bw / 2, y0 + 78), det, font=F_SMALL, fill=TXT if (feito or atual) else MUTED, anchor="mm")
        if feito:
            d.text((x + bw - 16, y0 + 16), "✓", font=F_BOX, fill=TXT, anchor="mm")
        if i < n - 1:
            ax = x + bw + 3
            d.line([ax, y0 + 55, ax + gap - 6, y0 + 55], fill=OK if feito else MUTED, width=3)
            d.polygon([(ax + gap - 6, y0 + 49), (ax + gap - 6, y0 + 61), (ax + gap, y0 + 55)], fill=OK if feito else MUTED)
    # legenda do passo atual
    leg = passos[min(ativo, n - 1)][2] if ativo < n else "rodada concluída: dados prontos para o painel"
    d.rounded_rectangle([30, 280, W - 30, 330], 10, fill=CARD)
    d.text((48, 305), "› " + leg, font=F_MONO, fill=TXT, anchor="lm")
    # barra estilo tqdm
    tot = frac
    d.rounded_rectangle([30, 352, W - 130, 374], 8, fill=CARD)
    if tot > 0:
        d.rounded_rectangle([30, 352, 30 + int((W - 160) * tot), 374], 8, fill=OK if ativo >= n else cor)
    d.text((W - 115, 363), f"{int(tot * 100):3d}%", font=F_BOX, fill=TXT, anchor="lm")
    d.text((30, 400), "PS Impacta · trilha Engenharia · crédito rural x desmatamento na Amazônia Legal (2013–2023)", font=F_SMALL, fill=MUTED)
    return im

OUT.mkdir(parents=True, exist_ok=True)
POR_PASSO = 8
for nome, (tit, sub, cor, passos) in tqdm(ROTAS.items(), desc="gifs", unit="gif"):
    n = len(passos)
    frames, dur = [], []
    total = n * POR_PASSO
    for i in range(n):
        for k in range(POR_PASSO):
            frames.append(quadro(tit, sub, cor, passos, i, (i * POR_PASSO + k + 1) / total))
            dur.append(130)
    frames.append(quadro(tit, sub, cor, passos, n, 1.0)); dur.append(2500)
    pal = [f.convert("P", palette=Image.ADAPTIVE, colors=64) for f in frames]
    destino = OUT / nome
    pal[0].save(destino, save_all=True, append_images=pal[1:], duration=dur, loop=0, optimize=True)
    tqdm.write(f"{destino} {destino.stat().st_size // 1024} KB, {len(frames)} quadros")
