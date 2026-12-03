# Coleta (camada bronze): web scraping e GCP

Lógica de coleta dos dados do projeto, com **duas fontes** que o case aceita como igualmente válidas.
O código está em [`../../coleta/`](../../coleta/).

| Fonte | De onde | Como | Precisa de |
|---|---|---|---|
| `original` | Banco Central, INPE e IBGE | Download por HTTP. Bibliotecas com fallback: httpx → scrapy → playwright → urllib | nada |
| `bigquery` | Base dos Dados no GCP (BigQuery) | SQL filtrado por ano 2013–2023, com teto de GB e *dry run* | login GCP e projeto |

Os dois caminhos gravam na estrutura de bronze (`dados/bronze/`, `dados/bronze_bq/`). Se um site estiver fora do ar, a outra fonte cobre.

Documentos:
- [01_coletor_hibrido_gcp_e_origem.md](01_coletor_hibrido_gcp_e_origem.md): desenho, tabelas do BigQuery e passo a passo do gcloud no Fedora.
- [../relatorios/06_pesquisa_ferramentas_webscraping.pdf](../relatorios/06_pesquisa_ferramentas_webscraping.pdf): pesquisa que originou a escolha das bibliotecas.

**Nunca subir** credenciais do GCP (`application_default_credentials.json`) nem os dados baixados (o `.gitignore` já ignora `dados/`).

> Estado: o código foi testado pelo ml engineer no WSL Fedora na fonte original. Um download completo estava em andamento. A fonte BigQuery depende da credencial GCP do usuário e não foi confirmada aqui.
