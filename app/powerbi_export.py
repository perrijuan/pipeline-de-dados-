"""Exportação do recorte como modelo estrela para o Power BI."""
import io
import zipfile
from decimal import Decimal

import pandas as pd

import dados as d


CHAVE = ["id_municipio", "ano", "definicao"]
VALORES = [
    "valor_nominal",
    "valor_exposto",
    "valor_nao_exposto",
    "valor_sem_dado",
    "valor_fora_do_bioma",
]
FATO = [*CHAVE, "contratos", *VALORES, "cobertura_prodes_pct", "status"]
MUNICIPIO = ["id_municipio", "nome_municipio", "sigla_uf"]
DIMENSOES = {
    "finalidade": "finalidade",
    "porte": "porte",
    "tipo_instituicao": "instituição",
}


def _fato_real(df, definicao):
    mapa = d._real.mapa_municipio()
    regras = mapa.loc[mapa["definicao"].eq(d._real.MAPA_DEF[definicao])]
    chaves = ["id_municipio", "ano"]
    return regras.merge(df[chaves], on=chaves, validate="one_to_one").assign(definicao=definicao)


def _valores_mock(df, definicao):
    centavo = Decimal("0.01")
    return df.assign(
        valor_nominal=df["valor_nominal"].map(lambda v: Decimal(str(v)).quantize(centavo)),
        valor_exposto=d.vexp(df, definicao).map(lambda v: Decimal(str(v)).quantize(centavo)),
    )


def _fato_mock(df, definicao):
    fato = (
        _valores_mock(df, definicao)
        .groupby(["id_municipio", "ano"], as_index=False)[
            ["contratos", "valor_nominal", "valor_exposto"]
        ]
        .sum()
    )
    exposto, total = fato["valor_exposto"], fato["valor_nominal"]
    return fato.assign(
        definicao=definicao,
        valor_nao_exposto=total - exposto,
        valor_sem_dado=0,
        valor_fora_do_bioma=0,
        cobertura_prodes_pct=100.0,
        status="misto",
    ).assign(
        status=lambda t: t["status"].mask(exposto.eq(total), "exposto")
        .mask(exposto.eq(0), "nao_exposto")
        .mask(total.eq(0), "sem_credito")
    ).merge(df[MUNICIPIO].drop_duplicates(), on="id_municipio", validate="many_to_one")


def _taxa(tabela):
    total = tabela["valor_nominal"].astype(float)
    return tabela["valor_exposto"].astype(float).div(total.where(total.ne(0))).mul(100)


def _visao(fato, chaves):
    tabela = fato.groupby(chaves, as_index=False)[["contratos", *VALORES]].sum()
    return tabela.assign(taxa_exp_pct=_taxa(tabela))


def _recortes_real(anos, filtros, definicao):
    r = d._real.recortes()
    r = r.loc[
        r["ano"].between(*anos)
        & r["definicao"].eq(d._real.MAPA_DEF[definicao])
        & r["dimensao"].isin(DIMENSOES.values())
    ]
    selecionados = []
    for coluna, dimensao in DIMENSOES.items():
        linhas = r.loc[r["dimensao"].eq(dimensao)]
        if filtros[coluna]:
            linhas = linhas.loc[linhas["categoria"].isin(filtros[coluna])]
        selecionados.append(linhas)
    return pd.concat(selecionados).assign(definicao=definicao)


def _recortes_mock(df, definicao):
    selecionados = []
    for coluna, dimensao in DIMENSOES.items():
        agrupado = (
            _valores_mock(df, definicao)
            .groupby(["ano", coluna], as_index=False)
            .agg(
                parcelas=("parcelas", "sum"),
                valor_nominal=("valor_nominal", "sum"),
                valor_exposto=("valor_exposto", "sum"),
            )
            .rename(columns={coluna: "categoria"})
        )
        selecionados.append(agrupado.assign(dimensao=dimensao))
    r = pd.concat(selecionados).assign(definicao=definicao)
    return r.assign(
        valor_nao_exposto=r["valor_nominal"] - r["valor_exposto"],
        valor_sem_dado=0,
        valor_fora_do_bioma=0,
    )


def _guia(anos, filtros, definicao):
    categorias = " · ".join(
        f"{dimensao}: {', '.join(filtros[coluna]) or 'todas'}"
        for coluna, dimensao in DIMENSOES.items()
    )
    return f"""# PS Impacta · pacote Power BI

Dados: {"demonstração sintética (mock)" if d.USANDO_MOCK else "camada ouro real"}.
Período: {anos[0]} a {anos[1]}. Definição: {d.DEFINICOES[definicao]["nome"]} (`{definicao}`).
Categorias selecionadas: {categorias}.

## Importar e relacionar

1. Extraia o ZIP. No Power BI Desktop, importe cada CSV necessário por **Obter dados > Texto/CSV**.
   Os arquivos usam UTF-8, vírgula como delimitador e ponto decimal.
   Use a localidade **Inglês (Estados Unidos)** para converter os tipos numéricos se necessário.
2. Defina `id_municipio` e `definicao` como texto, `ano`, `contratos` e `parcelas` como números inteiros,
   e os valores monetários como decimais fixos. As colunas com sufixo `_pct` já estão na escala de 0 a 100.
3. Crie relações 1:N em direção única, das dimensões para `fato_credito_municipio_ano`:
   `dim_municipio[id_municipio]`, `dim_tempo[ano]` e `dim_definicao[definicao]`.
4. Crie a medida abaixo e formate-a como porcentagem:

   ```dax
   % exposto =
       DIVIDE(
           SUM(fato_credito_municipio_ano[valor_exposto]),
           SUM(fato_credito_municipio_ano[valor_nominal])
       )
   ```

## Tabelas de apoio e filtros

- `vw_municipio.csv`, `vw_ano.csv` e `vw_uf.csv` resumem a fato pela regra selecionada.
  A taxa é soma do valor exposto dividida pela soma do valor nominal. Use essas tabelas como resumos independentes.
- `vw_recortes.csv` traz as aberturas por ano, dimensão e categoria. Aplique sempre um filtro em `dimensao`
  nesses visuais, pois finalidade, porte e instituição são três aberturas do mesmo crédito.
  Relacione a tabela apenas às dimensões de tempo e definição.
- Na ouro real, os filtros de finalidade, porte e instituição são aplicados individualmente aos respectivos
  recortes de `vw_recortes.csv`. A fato municipal e seus resumos usam ano e definição porque a ouro
  disponibiliza as aberturas agregadas, sem chave municipal ou cruzamento entre as três dimensões.
  Na demonstração sintética, os filtros de categoria também podem ser cruzados na fato.
- A medida usa todo o valor nominal do recorte como denominador. As colunas da fato preservam os valores
  sem dado e fora do bioma separadamente. A soma de contratos por município e ano pode contar o mesmo
  contrato em mais de um município.
"""


def gerar_zip(anos, fin, porte, inst, definicao) -> bytes:
    anos = anos or [d.ANOS[0], d.ANOS[-1]]
    filtros = {"finalidade": fin or [], "porte": porte or [], "tipo_instituicao": inst or []}
    base = d.filtrar(anos, fin, porte, inst)
    linhas = _fato_mock(base, definicao) if d.USANDO_MOCK else _fato_real(base, definicao)
    fato = linhas[FATO].sort_values(CHAVE)
    recortes = (
        _recortes_mock(base, definicao) if d.USANDO_MOCK else _recortes_real(anos, filtros, definicao)
    )
    recortes["taxa_exp_pct"] = _taxa(recortes)
    tempo = pd.DataFrame({"ano": range(anos[0], anos[1] + 1)})
    tempo["periodo"] = tempo["ano"].map(lambda ano: "2013-2017" if ano <= 2017 else "2018-2023")
    tabelas = {
        "fato_credito_municipio_ano": fato,
        "dim_municipio": linhas[MUNICIPIO].drop_duplicates().sort_values("id_municipio"),
        "dim_tempo": tempo,
        "dim_definicao": pd.DataFrame(
            {"definicao": [definicao], "descricao": [d.DEFINICOES[definicao]["regra"]]}
        ),
        "vw_municipio": _visao(linhas, [*MUNICIPIO, "definicao"]),
        "vw_ano": _visao(linhas, ["ano", "definicao"]),
        "vw_uf": _visao(linhas, ["sigla_uf", "definicao"]),
        "vw_recortes": recortes[
            ["ano", "definicao", "dimensao", "categoria", "parcelas", *VALORES, "taxa_exp_pct"]
        ],
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as pacote:
        for nome, tabela in tabelas.items():
            pacote.writestr(f"{nome}.csv", tabela.to_csv(index=False).encode("utf-8-sig"))
        pacote.writestr("LEIA-ME.md", _guia(anos, filtros, definicao))
    return buf.getvalue()
