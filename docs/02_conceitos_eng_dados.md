# 02 · Conceitos de engenharia de dados (com o case)

Cada módulo: **conceito → no case → exemplo → exercício → você domina quando…**
Exemplos com número (`ex N`) são as consultas do `consultas.py` (Apêndice F do guia completo).

## Módulo 1 · Ingestão (de onde vêm os dados)
- **Conceito:** coletar sem perder rastreabilidade. Dois caminhos: HTTP (arquivos do BCB/INPE/IBGE) e BigQuery (Base dos Dados).
- **No case:** `Coleta bronze/http_bronze.py` baixa os `.gz`; `bronze_gcp.py` consulta o BigQuery. O `_manifesto.csv` registra origem, bytes e `sha256`.
- **Boas práticas:** download com retomada, checagem de tamanho/hash, log, **nunca** versionar dados nem credenciais.
- **BigQuery:** custo = bytes lidos. Sempre filtre por ano, rode `dry_run`, use `maximum_bytes_billed` (o coletor já faz). Veja o Apêndice H do guia completo (`bigquery.sql`).
- **Exercício:** abra `_manifesto.csv` e confira o `sha256` de um arquivo (`sha256sum`). Se mudar um byte, o que acontece com o manifesto?
- **Domina quando:** explica por que o manifesto permite auditar a coleta e como evitaria estourar a cota do BigQuery.

## Módulo 2 · Formatos de arquivo
| Formato | No case | Cuidado |
|---------|---------|---------|
| CSV/TXT `;` em `.gz` | Sicor original | `encoding='latin-1'`, tudo como texto (`all_varchar`) para não perder zeros à esquerda |
| CSV `,` | Prodes INPE (`prodes_municipal.txt`) | colunas `incrementoAAAA` já são incrementos |
| Parquet | Base dos Dados em `bigquery/` | colunar: leia só as colunas necessárias; tipos já definidos |
| XLS / ZIP | lista Amazônia Legal, malha | planilhas têm cabeçalhos extras; ZIP é geoespacial |
- **Exercício (ex 1):** `DESCRIBE` num Parquet. Quais colunas são `VARCHAR` mas parecem número? (códigos!)
- **Domina quando:** explica por que Parquet é mais rápido que CSV e por que códigos devem ser texto.

## Módulo 3 · Camadas, idempotência e reprodutibilidade
- **Conceito:** bronze (bruto) → silver (limpo) → gold (analítico). **Idempotência:** rodar duas vezes dá o mesmo resultado, sem duplicar.
- **No case:** `make install`, `make run`, `make test` no repositório; ambiente declarado em `pyproject.toml`; saída em `data/output/` fora do Git.
- **Exercício:** rode o pipeline duas vezes e compare os arquivos (`sha256sum`). Devem ser idênticos.
- **Domina quando:** um colega clona o repositório, roda `make run` e chega aos mesmos números sem falar com você.

## Módulo 4 · Chaves, granularidade e JOINs (o coração do case)
- **Conceito:** a *granularidade* é o que uma linha representa. Um JOIN só é seguro se você conhece a cardinalidade (1:1, 1:N).
- **No case:** operação (parcela) → complemento (operação) → município → Prodes (município × bioma × ano). Chave do crédito: **(`id_referencia_bacen`, `numero_ordem`, `ano_emissao`)**.
- **Exemplos:** `ex 2` (unicidade) e `ex 3` (antes × depois do JOIN: valores devem ser iguais).
- **Exercício:** conte contratos com `count(DISTINCT id_referencia_bacen)` e parcelas com `count(*)`. Por que diferem? (Um contrato tem várias parcelas.)
- **Domina quando:** antes de qualquer JOIN, você escreve a cardinalidade esperada e *testa*.

## Módulo 5 · Qualidade e validação de dados
Checklist mínimo (todos têm exemplo no código):
1. **Unicidade da chave** (ex 2). 2. **Totais antes/depois** de cada JOIN (ex 3). 3. **Cobertura** (quanto fica sem município; ex 4). 4. **Reconciliação** com a fonte original (ex 8). 5. **Faixas** (valores ≥ 0, ano 2013–2023). 6. **Nulos** distintos de zero.
- **Exercício:** rode ex 8 e interprete as diferenças por UF. Qual a maior? (AM −0,26%, cobre R$ 0,38 bi, pouco relevante em valor.)
- **Domina quando:** documenta *toda* perda de dados com número (linhas e R$), não só “removi duplicatas”.

## Módulo 6 · Séries temporais e janelas
- **Conceito:** função de janela (`LAG`, `SUM(...) OVER`) para derivar incremento a partir de acumulado e acumular três anos.
- **No case:** `desmatado` (Base dos Dados) é **acumulado**; incremento = `desmatado − LAG(desmatado)` por (município, bioma). Confira com a coluna `incrementoAAAA` do INPE (ex 5: bate em todos os anos de 2011 a 2023 no município testado; teste outros).
- **Calendário:** Prodes é ano agosto–julho; crédito é por data de emissão. Defina a regra (ex.: crédito do ano *t* ↔ desmatamento do ano Prodes *t−1*) e escreva-a.
- **Exercício:** crie a janela de 2 anos (`ROWS BETWEEN 1 PRECEDING AND CURRENT ROW`).

## Módulo 7 · Orquestração, testes e documentação
- **Testes:** com pytest, teste funções puras (ex.: a função que calcula exposição) com mini-dados fabricados, incluindo casos de borda (município sem Prodes, limiar exato).
- **Automação (trilha engenharia):** o painel deve ser regenerado por um comando (`make update`) do download ao painel. Pense em agendamento (cron/GitHub Actions).
- **Documentação:** dicionário de dados (`05_dicionario_chaves.md`), decisões (ADR), `USO_DE_IA.md`, README com as 5 seções do guia do take-home.
- **Exercício:** escreva um ADR de meia página: “por que DuckDB + Parquet em vez de pandas direto”.

## Módulo 8 · Python × R (use o que preferir)
| Tarefa | Python | R |
|--------|--------|---|
| Conectar | `duckdb.connect()` | `DBI::dbConnect(duckdb::duckdb())` |
| Consulta | `con.sql(q).df()` | `DBI::dbGetQuery(con, q)` |
| Gráfico | `matplotlib`/`plotly` | `ggplot2` ou R base |
| Painel | Streamlit / Dash | Shiny |
O SQL é o mesmo nos dois: aprenda SQL uma vez, troque só a “casca”.

## Módulo 9 · Segurança e ética de dados
- Credenciais do GCP **nunca** no repositório (`.gitignore`, variáveis de ambiente).
- Dados do Sicor incluem cooperados/mutuários: use apenas agregados no repositório público.
- Registre o uso de IA em `USO_DE_IA.md` e valide você mesmo os números (você será arguido).
