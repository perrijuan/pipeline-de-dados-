# PS Impacta · camada bronze

> **Código em formato de documento.** Nesta branch os scripts ficam como Markdown: [`baixar_bronze.md`](baixar_bronze.md) e [`bronze_gcp.md`](bronze_gcp.md). Para executar, salve o bloco de código de cada um como `.py` com o mesmo nome; os comandos abaixo usam esses nomes.

Um script (`baixar_bronze.py`) coleta Sicor 2013–2023, Prodes, IBGE, Estban e Proagro por **duas fontes**,
que o case aceita como igualmente válidas:

| `--fonte` | De onde | Formato | Precisa de |
|---|---|---|---|
| `original` (padrão) | Banco Central, INPE e IBGE, por HTTP | arquivos brutos (`datalake/bronze/original/`) | nada |
| `bigquery` | Base dos Dados no BigQuery, por SQL | Parquet (`datalake/bronze/bigquery/`) | login GCP + projeto |

Na fonte BigQuery, toda consulta filtra por ano (coluna de partição `ano_emissao` no Sicor) e pela
Amazônia Legal quando a tabela permite (`sigla_uf` na operação, `id_municipio` no complemento, Prodes e Estban).
Cada consulta tem teto de GB (`--limite-gb`, padrão 20): acima disso o BigQuery recusa e não cobra.
`--check` faz um *dry run* e mostra quantos GB cada consulta leria, sem custo. A malha do mapa não está na
Base dos Dados e vem sempre da fonte original.

```bash
gcloud auth application-default login && gcloud config set project SEU_PROJETO
pip install google-cloud-bigquery pandas pyarrow db-dtypes tqdm
python3 baixar_bronze.py --fonte bigquery --check     # GB estimados por consulta
python3 baixar_bronze.py --fonte bigquery             # menu com [✓]
```

### `bronze_gcp.py` (versão simples, só BigQuery)

```bash
.venv/bin/python bronze_gcp.py --check        # teto de GB por consulta, sem custo
.venv/bin/python bronze_gcp.py --so prodes    # só tabelas cujo caminho contém "prodes"
.venv/bin/python bronze_gcp.py                # tudo, em datalake/bronze/bigquery (Parquet)
```
Usa a credencial padrão do Google ou, se ela não existir, o login do `gcloud auth login`.
São 183 consultas (Sicor ano a ano, Prodes, Estban e municípios). Rodar de novo pula o que já existe.

## Data lake

```
datalake/
  bronze/
    original/    dados como vêm do Banco Central, INPE e IBGE (fonte 1)
    bigquery/    dados da Base dos Dados, já filtrados por ano e Amazônia Legal (fonte 2)
  silver/        limpo, tipado e padronizado (próxima etapa)
  gold/          base município-ano da Amazônia Legal para o painel (próxima etapa)
```
Cada pasta bronze tem um `_manifesto.csv` com arquivo, origem (URL ou SQL), biblioteca usada, data da coleta,
tamanho e SHA-256. Com duas entradas, o lake não depende de um site estar no ar: se o Banco Central
cair, a camada silver pode ser montada pela fonte BigQuery, e o contrário também vale. As duas também servem para validar uma à outra.

## Fonte original
Bibliotecas, com fallback nesta ordem: **httpx → scrapy → playwright → urllib** (padrão do Python).
Se uma falhar ou não estiver instalada, tenta a próxima. Nenhuma é obrigatória.

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install tqdm                         # obrigatório: barra com tempo e velocidade
pip install httpx scrapy playwright      # opcional

python3 baixar_bronze.py --check         # confere bibliotecas e links
python3 baixar_bronze.py                 # menu com [✓] para escolher o que baixar
python3 baixar_bronze.py --grupo proagro # só um grupo (sicor, complemento, codigos, liberacao, publico, saldos, glebas, prodes, ibge, mapa, proagro)
python3 baixar_bronze.py --grupo proagro --check  # confere só esses links
python3 baixar_bronze.py --tudo          # todos os grupos, inclusive Proagro
python3 baixar_bronze.py --destino ~/ps-impacta/bronze
```

No fim mostra um check por arquivo e qual biblioteca baixou. Rodar de novo pula o que já existe.
Para adicionar outra biblioteca: crie uma função `(url, destino)` e inclua em `BIBLIOTECAS`.

## Proagro

Grupo de contexto, marcado no menu como os demais (desmarque se não quiser). Em `datalake/bronze/original/proagro/` ficam os oito
arquivos brutos do Banco Central: COP e seu complemento, RCP e seu complemento,
glebas do RCP (2015–2020 e 2021 em diante), parcelas e súmulas de julgamento.
Em `datalake/bronze/original/sicor/` ficam as tabelas de apoio `SICOR_LISTA_IFS.csv` (instituições
financeiras) e `FonteRecursos.csv` (fontes de recurso).

O Proagro serve de contexto para a aplicação. Os arquivos brutos têm cobertura
nacional e devem ser filtrados para o recorte do projeto (Amazônia Legal,
2013–2023) antes do uso no painel. A coleta não junta esses registros à base
município–ano nem os usa no cálculo de exposição.

[Fonte oficial do Banco Central](https://www.bcb.gov.br/estabilidadefinanceira/tabelas-credito-rural-proagro)
