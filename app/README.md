# data-view — Painel interativo (Plotly Dash + GeoPandas + H3)

Branch da camada de visualização do case **Impacta Finanças Sustentáveis (PS Estagiário de Pesquisa e Tecnologia — trilha Engenharia)**.

## O que está no painel (`app/`)

- **Aba 1 (Mapa Municipal e Grade H3)**: dois mapas separados lado a lado — Mapa 1 com o crédito rural por município (Sicor, unidade principal) e Mapa 2 com a grade H3 da Uber para desmatamento do Prodes (não crédito, pois o Sicor não tem coordenada) — ao lado da leitura analítica auditável por regra e do módulo experimental de IA recolhido por padrão.
- **Aba 2 (Evolução Espaço-Temporal)**: comparação 2013–2017 contra 2018–2023 na mesma escala, destacando municípios que entraram, saíram ou permaneceram expostos.
- **Aba 3 (Composição e Série Anual)**: série 2013–2023 nas três definições de exposição (`> 0,1% da área`, `> 1 km² no ano` e sensibilidade `> 0,5% da área`) e gráficos de finalidade, porte e instituição separando taxa interna de participação no total exposto.
- **Aba 4 (Confronto CPI)**: comparação restrita ao agregado 2020–2023 com as 5 diferenças metodológicas frente aos 17% (desmate recente) e 36% (acumulado desde 2009) da CPI.
- **Aba 5 (Nota de Leitura)**: regras, cobertura de referência na ouro real (43,8% em R$ frente à MDCR e 43,3% das parcelas do Sicor), robustez na MDCR completa (73,8% vs 76,2% na ouro) e aviso de medida descritiva (não causal).

## Estado dos dados

O aplicativo usa os dados reais empacotados em `app/dados/` por padrão. Use `PS_MOCK=1` para a demonstração sintética ou `PS_OURO_DADOS=/caminho/para/os/dados` para apontar a outro conjunto de arquivos no mesmo formato.

A chave `GEMINI_API_KEY` é opcional (sem ela, o bloco experimental de IA usa fallback determinístico).

## Rodar localmente

```bash
pip install -r app/requirements.txt
python app/app.py
# Acesse http://localhost:8050
```

## Gerar link público (deploy)

- **Plotly Cloud** (https://cloud.plotly.com/): conecte este repositório na branch `data-view`, aponte o entrypoint para `app/app.py` e as dependências para `app/requirements.txt`.
- **Render** (https://render.com/): importe este repositório na branch `data-view` usando o Blueprint `render.yaml` na raiz (`gunicorn --chdir app app:server --bind 0.0.0.0:$PORT`).

## Uso de IA

Veja [`app/USO_DE_IA.md`](app/USO_DE_IA.md) para detalhes sobre o bloco experimental de RAG (desligado por padrão, separado da leitura auditável e sem chaves versionadas).

## Novidades do painel (data-view)
- **5 abas na ordem do case**: 1. Quanto e onde? · 2. Sobre qual crédito? · 3. Quando e quem financia? · 4. A fronteira mudou? · 5. Como se compara e o que significa?
- **Modo escuro**: chave "Modo escuro" no cabeçalho.
- **Gerar Power BI** baixa um ZIP com o projeto editável em `powerbi/`, os Parquet e os CSVs do recorte. Extraia o ZIP e abra `PS Impacta.pbip` no Desktop. O `LEIA-ME.md` explica como indicar a pasta dos dados. O projeto traz o período, a definição e as categorias escolhidos no Dash como seleção inicial. No modo de demonstração, a exportação traz apenas os CSVs sintéticos.
- **Filtros** de finalidade, porte e instituição são aplicados separadamente aos recortes analíticos e à tabela `vw_recortes.csv`. A ouro real oferece essas aberturas em tabelas agregadas, por isso a fato municipal usa ano e definição.
