# Reserva sem Google Cloud

Quando o BigQuery (Base dos Dados) não funciona (sem login, sem projeto ou sem cota), o pipeline baixa os arquivos dos sites oficiais e os converte para as mesmas colunas do GCP. Da bronze em diante, nada muda.

```mermaid
flowchart TB
  S([item da inserção]) --> E{já existe no lote?}
  E -- sim --> J[pula]
  E -- não --> G{OFICIAL=1 ou<br/>item só existe no site?}
  G -- não --> Q[BigQuery] -- ok --> BQ[(bigquery/)]
  Q -- falhou --> W
  G -- sim --> W[site oficial<br/>httpx, depois urllib] --> OR[(original/)]
  OR --> C[insercao/oficial.py] --> OF[(oficial/)]
  BQ --> V{validar_insercao:<br/>bigquery/ ou oficial/?}
  OF --> V
  V -- falta --> X[para e diz o que falta]
  V -- ok --> B[etl/bronze lê as duas pastas]
```

## Como rodar

| Situação | Comando |
|---|---|
| tudo, sem GCP | `make rodada OFICIAL=1` |
| passo a passo | `make insercao OFICIAL=1 && make mdcr && make oficial && make validar-insercao && make bronze prata ouro conciliar marts conferir-ouro` |
| arquivos dos sites já baixados | `make oficial` (converte só o que falta em `bigquery/`; `--refazer` refaz) |
| Airflow | o passo `oficial` roda dentro de `buscar`, depois da MDCR |
| Databricks | rode `make oficial` no computador e envie o lote com a pasta `oficial/`; `1_bronze` lê `bigquery/` e `oficial/` |

## O que a conversão faz

| Item | Arquivo oficial | Saída em `oficial/` | Regra |
|---|---|---|---|
| Sicor operação | `original/sicor/operacao_<ano>.gz` (BCB, Brasil todo) | `sicor/operacao/<ano>.parquet` | filtra as 9 UFs e o ano de emissão; renomeia para as colunas da Base dos Dados; datas `dd/mm/aaaa` viram DATE |
| Sicor complemento | `original/sicor/complemento.gz` (todos os anos) | `sicor/complemento/<ano>.parquet` | filtra municípios das 9 UFs pelo prefixo IBGE; o ano vem da operação (o arquivo não tem ano) |
| Prodes | `original/prodes/prodes_municipal.txt` (INPE) | `prodes/municipio_bioma.parquet` | `desmatado` de cada ano = desmatamento até 2000 + incrementos até o ano, 2009–2023 |
| IBGE | API de municípios + planilha da Amazônia Legal 2024 | `ibge/municipio.parquet` | marca `amazonia_legal` pela lista oficial do IBGE |

As tabelas de códigos do BCB e a MDCR já vêm só dos sites e não passam pela conversão.

## Diferenças em relação ao GCP

- `id_municipio_bcb` fica vazio no IBGE (o pipeline não usa).
- Prodes: `vegetacao_natural` e `nao_vegetacao_natural` ficam vazios; a fonte é o INPE, não a cópia da Base dos Dados.
- Amazônia Legal pela lista IBGE 2024: 773 municípios (GCP: 772).
- Sicor: os arquivos do BCB são mais novos que a cópia do GCP, então há algumas centenas de parcelas a mais.

## Teste completo (07/12/2026)

Rodado numa pasta separada (`/home/luar/teste-sem-gcp`), sem tocar nos dados reais, com os arquivos oficiais já baixados.

| Etapa | Tempo | Resultado |
|---|---|---|
| conversão (`make oficial`) | 1min28s | operação por ano, complemento, Prodes e IBGE |
| validar | — | todos os itens em `bigquery/` ou `oficial/` |
| bronze | 46s | operação 2.514.563, complemento 2.052.714, Prodes 14.115, IBGE 809 linhas |
| prata | 15s | contrato ok; 1.879.144 parcelas na Amazônia Legal |
| ouro + conferir | 35s | 773 municípios, seis checagens sem falha |

| Medida | Sem GCP | GCP |
|---|---|---|
| Universo | R$ 192,76 bi | R$ 192,60 bi |
| Exposição, regra A | 92,18% | 92,18% |
