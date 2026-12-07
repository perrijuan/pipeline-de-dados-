# Power BI · PS Impacta (analytics)

Relatório no visual do Dash, só analítico: sem IA, sem notícias e sem textos longos.

Páginas: **Espacial**, **Temporal**, **Recortes** e **Cobertura e CPI**. Todas têm a linha do tempo (intervalo de anos) e os filtros de finalidade, porte, instituição e definição sincronizados.

## Atualizar

```bash
# 1. views Parquet a partir da camada ouro do painel (app/dados)
python powerbi/scripts/exportar_dados.py app/dados powerbi/dados
# 2. (re)gerar o projeto PBIP; o 2º argumento é a pasta dos Parquet vista pelo Windows
python powerbi/scripts/gerar_pbip.py powerbi C:/ps-impacta/powerbi/dados
```

Abra `PS Impacta.pbip` no Power BI Desktop e clique em **Atualizar**. No GitHub o parâmetro vem com `C:\ps-impacta\powerbi\dados\`: troque o parâmetro `PastaDados` (Transformar dados > Parâmetros) pela pasta onde estão os `.parquet`.

## Views (powerbi/dados, ~450 KB)

| View | Grão |
|---|---|
| `vw_municipio_ano` | município × ano, exposto das 4 definições em colunas |
| `dim_municipio`, `dim_ano`, `dim_definicao` | dimensões (centroide, UF, período, definição) |
| `vw_finalidade`, `vw_porte`, `vw_instituicao` | recortes por definição × ano × categoria |
| `vw_prodes_h3` | desmate Prodes por célula H3 (res. 3) e ano |
| `vw_conc_*` | conciliação ouro × MDCR (ano, fonte, UF, exposição) |
| `ref_cpi_*` | referências do CPI |

Mapas: gráficos de dispersão (lon/lat) sobre `mapa_fundo.png`, sem serviço de mapas on-line. Valores nominais; medida descritiva, não causal.
