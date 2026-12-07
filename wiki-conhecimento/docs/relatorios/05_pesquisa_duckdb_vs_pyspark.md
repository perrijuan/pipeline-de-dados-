# Pesquisa: DuckDB ou PySpark para os notebooks e o pipeline

Data: 02/12/2026. Pergunta do usuário: usar PySpark ou DuckDB para gerar os notebooks (branch `analise-de-dados`)?

**Conclusão: DuckDB.** Duas fontes independentes chegaram à mesma recomendação (ml engineer, com teste local; internet - search, com benchmarks públicos).

## Contexto

- Volume do case: cerca de 2,13 milhões de operações do Sicor por ano no Brasil e cerca de 245 mil por ano na Amazônia Legal. Em 11 anos são uns 2,7 milhões de linhas da região, e o download total fica em cerca de 1,1 GB compactado.
- Base final: cerca de 5.570 municípios × 11 anos.
- O enunciado pede que qualquer pessoa rode o projeto do zero, e a arguição pede alterar código ao vivo.

## Teste local (ml engineer, Sicor 2023)

- O DuckDB leu o arquivo compactado inteiro (2,13 milhões de operações, 65 MB), filtrou a Amazônia Legal e somou por estado em **5,5 segundos**, com uma consulta SQL e sem configuração.
- Os totais bateram com os do pipeline em Python: MT R$ 46,6 bi, TO R$ 11,6 bi, MA R$ 10,9 bi, PA R$ 9,6 bi.
- PySpark não estava instalado e a máquina não tem Java, que o Spark exige.

## Comparação

| Critério | DuckDB | PySpark |
|---|---|---|
| Instalação | `pip install duckdb` | Java + Spark, ou conta no Databricks |
| Escala para o volume do case | Sobra capacidade | Feito para dados centenas de vezes maiores |
| Lê `.csv.gz` e Parquet direto | ✓ | ✓ |
| Avaliador roda do zero no próprio computador | ✓ | — |
| Alterar código ao vivo na arguição | SQL simples | Mais código e mais tempo para iniciar |
| Mesmo ambiente do painel em Streamlit | ✓ | — |

Benchmarks públicos citados pela pesquisa na internet (**não conferidos por nós**): DuckDB de 4× a 12× mais rápido que PySpark em uma só máquina; PySpark tem cerca de 5 s de inicialização de sessão.

## Como aplicar

- Notebooks da branch `analise-de-dados` leem a base final do pipeline com DuckDB (por exemplo, `select ... from 'data/processed/base.parquet'`) e passam para pandas só na hora dos gráficos.
- O ml engineer pretende usar DuckDB também no pipeline, no lugar das somas em Python puro. O `requirements.txt` ganha só `duckdb` e `pandas`.
- Sugestão de notebooks:
  - `01_exploracao_sicor.ipynb`: Sicor e cobertura do município.
  - `02_exploracao_prodes.ipynb`: desmatamento por município e ano.
  - `03_base_municipio_ano.ipynb`: junção, agregação e dicionário.
  - `04_exposicao.ipynb`: exposição nas duas definições e comparação com a CPI.

## Quando PySpark faria sentido

Só se o volume crescer muito além do case, ou se houver um cluster Spark pronto, ou se o objetivo for demonstrar Spark como competência. Nesse caso, deixar no README uma nota de que a mesma lógica passaria para PySpark.

## Relacionado: R e Databricks

- O Databricks suporta R via `sparklyr` em cluster clássico. O `SparkR` está descontinuado desde o Databricks Runtime 16.0. No modo serverless, R em notebooks não é suportado, segundo a página de limitações do Databricks (não confirmado qual é o caso do usuário).
- R continua útil na análise e nos gráficos (por exemplo, `geobr`), lendo o mesmo Parquet, mas aumenta o ambiente a declarar.
- Fontes: [Databricks para desenvolvedores R](https://docs.databricks.com/aws/en/sparkr), [migração do SparkR para o sparklyr](https://docs.databricks.com/aws/en/sparkr/sparkr-migration), [limitações do serverless](https://learn.microsoft.com/en-us/azure/Databricks/compute/serverless/limitations).

## Não verificado

- Os benchmarks da tabela acima não foram reproduzidos aqui.
- Não se sabe se o código atual da `data-etl-elt` já exporta Parquet nem se há testes automatizados.
- Não foi medido o PySpark nesta máquina.
