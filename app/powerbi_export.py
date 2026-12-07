"""Exporta o recorte do painel como schema estrela + views para o Power BI (sem IA e sem notícias)."""
import io, zipfile
import pandas as pd
import dados as d

LEIA = """# PS Impacta · pacote Power BI

Recorte: anos {a0} a {a1}, definição `{df}`. Mesmo template do painel, sem IA e sem notícias.

## Schema estrela
```
dim_municipio (id_municipio, nome_municipio, sigla_uf)
dim_tempo     (ano, periodo)              fato_credito_municipio_ano
dim_definicao (definicao, descricao)  ->  (id_municipio, ano, definicao, contratos, valor_nominal,
                                           valor_exposto, valor_nao_exposto, valor_sem_dado,
                                           valor_fora_do_bioma, cobertura_prodes_pct, status)
```
Relacionamentos 1:N de cada dimensão para a fato, filtro em direção única.

## Views (prontas, mesmo cálculo do painel)
- `vw_municipio.csv`: exposição por município no recorte.
- `vw_ano.csv`: série anual de crédito e % exposto nas quatro regras.
- `vw_uf.csv`: exposição por UF.

## Como abrir
Power BI Desktop > Obter dados > Pasta > selecione esta pasta > Combinar não, carregue cada CSV.
Em Modelo, ligue `id_municipio`, `ano` e `definicao` às dimensões. Medida sugerida:
`% exposto = DIVIDE(SUM(fato_credito_municipio_ano[valor_exposto]), SUM(fato_credito_municipio_ano[valor_nominal]))`
"""

def gerar_zip(anos, fin, porte, inst, definicao) -> bytes:
    anos = anos or [2013, 2023]
    df = d.filtrar(anos, fin or [], porte or [], inst or []).copy()
    cols = [c for c in ["id_municipio", "ano", "definicao", "contratos", "valor_nominal", "valor_exposto",
            "valor_nao_exposto", "valor_sem_dado", "valor_fora_do_bioma", "cobertura_prodes_pct", "status"] if c in df.columns]
    tabelas = {
        "fato_credito_municipio_ano": df[cols],
        "dim_municipio": df[[c for c in ["id_municipio", "nome_municipio", "sigla_uf"] if c in df.columns]].drop_duplicates("id_municipio"),
        "dim_tempo": pd.DataFrame({"ano": sorted(df["ano"].unique())}).assign(periodo=lambda t: t["ano"].map(lambda a: "2013-2017" if a <= 2017 else "2018-2023")),
        "dim_definicao": pd.DataFrame({"definicao": list(d.DEFINICOES)}).assign(descricao=lambda t: t["definicao"].map(lambda k: str(d.DEFINICOES[k]) if isinstance(d.DEFINICOES, dict) else k)),
        "vw_municipio": d.por_municipio(df, definicao),
        "vw_ano": d.por_ano(df),
    }
    m = tabelas["vw_municipio"]
    if "sigla_uf" in m.columns:
        num = [c for c in m.columns if c.startswith("valor") or c in ("credito", "exposto")]
        tabelas["vw_uf"] = m.groupby("sigla_uf")[num].sum(numeric_only=True).reset_index()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for n, t in tabelas.items():
            z.writestr(f"{n}.csv", t.to_csv(index=False))
        z.writestr("LEIA-ME.md", LEIA.format(a0=anos[0], a1=anos[1], df=definicao))
    return buf.getvalue()
