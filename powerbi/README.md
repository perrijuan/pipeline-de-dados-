# Power BI · PS Impacta

Abra `PS Impacta.pbip` no Power BI Desktop. Vá a **Transformar dados → Gerenciar parâmetros → PastaDados** e aponte para o caminho absoluto de `powerbi/dados`, com a barra final. Clique em **Fechar e aplicar** e depois em **Atualizar**. A cópia de referência dos Parquet já vem no Git.

## Gerar com dados atualizados

Execute a partir da raiz no ambiente Python do projeto, após a geração da ouro e das marts.

```bash
python -m pip install -r requirements.txt -r app/requirements.lock
make marts
python powerbi/scripts/exportar_dados.py data/ouro app/dados powerbi/dados
```

Edite o projeto no Power BI Desktop ou, para regenerar o relatório e o modelo a partir do código, execute:

```bash
python powerbi/scripts/gerar_pbip.py powerbi 'C:\PS-Impacta\powerbi\dados'
```

Substitua o caminho pelo caminho visto pelo Windows. O gerador recria as definições do relatório e do modelo. O Power BI importa os Parquet e atualiza quando você solicita a carga.

## Dados e filtros

- **Espacial e Temporal.** `exposicao.fato_municipio_ano` alimenta 8.139 pares município-ano no arquivo de referência. O exportador soma os ciclos Prodes dentro de cada ano e grava as cinco definições em colunas. As dimensões vêm de `dim.*`. O GeoJSON dos municípios e a grade de desmatamento H3 vêm de `app/dados`.
- **Recortes.** `exposicao.recortes` alimenta três gráficos com totais próprios. Os filtros de finalidade, porte e instituição atuam em seu respectivo gráfico. O cartão de contratos distintos usa a contagem anual da ouro e acompanha o intervalo de anos.
- **Cobertura e CPI.** As views `cobertura.uf_ano` e `cobertura.fonte` alimentam os totais; a série de exposição sobre a MDCR vem de `data/ouro/conciliacao/exposicao.csv`. Os resultados municipais usados na comparação têm janela fixa de 2020 a 2023. A publicação da CPI cobre 2020 a 2024.
- **Linha do tempo.** O intervalo de anos está sincronizado nas páginas e filtra as tabelas anuais. Os comparativos de períodos fixos e o gráfico agregado por fonte têm o período indicado no título.

Os valores são nominais. A exposição é territorial. O mapa usa coordenadas e uma imagem de fundo local. Os Parquet importados somam cerca de 510 KB.
