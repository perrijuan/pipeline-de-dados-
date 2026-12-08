# Referências: pipeline de dados automatizado e agentes com filtragem

Leituras que sustentam as escolhas do pipeline do PS Impacta (camadas, orquestração, checagens) e o uso de agentes na pesquisa e na interpretação. Links conferidos em 07/12/2026.

## Arquitetura em camadas e formatos de tabela

| Referência | Ideia principal | Onde aparece no projeto |
|---|---|---|
| Databricks. [What is the medallion lakehouse architecture?](https://docs.databricks.com/aws/en/lakehouse/medallion) | Dados passam por bronze (bruto), prata (limpo e conformado) e ouro (pronto para análise), com qualidade crescente a cada camada. | `etl/bronze/`, `etl/prata/`, `etl/ouro/` e a rota em `databricks/` |
| Armbrust et al. (2020). [Delta Lake: High-Performance ACID Table Storage over Cloud Object Stores](https://www.vldb.org/pvldb/vol13/p3411-armbrust.pdf). PVLDB 13(12). | Transações ACID e histórico de versões sobre arquivos em nuvem tornam cargas repetíveis e auditáveis. | Bronze em Delta |
| Armbrust, Ghodsi, Xin e Zaharia (2021). [Lakehouse: A New Generation of Open Platforms that Unify Data Warehousing and Advanced Analytics](https://www.cidrdb.org/cidr2021/papers/cidr2021_paper17.pdf). CIDR. | Um mesmo armazenamento aberto atende análise SQL e ciência de dados, sem cópias divergentes. | Desenho geral bronze, prata, ouro |
| Apache Iceberg. [Table spec](https://iceberg.apache.org/spec/) | Formato de tabela com snapshots e evolução de esquema, que permite ler uma versão anterior da ouro. | Ouro publicada em Iceberg (`etl/ouro/iceberg.py`) |
| DuckDB. [Why DuckDB](https://duckdb.org/why_duckdb) | Banco analítico embutido, sem servidor, adequado para volumes que cabem em uma máquina. | Notebooks e auditoria local ([pesquisa DuckDB × PySpark](../relatorios/05_pesquisa_duckdb_vs_pyspark.md)) |

## Orquestração e automação

| Referência | Ideia principal | Onde aparece no projeto |
|---|---|---|
| Apache Airflow. [Best Practices](https://airflow.apache.org/docs/apache-airflow/stable/best-practices.html) | Tarefas idempotentes, sem estado local, com testes da DAG antes de rodar em produção. | DAG diária das 02h ([airflow.md](../etl/pipeline/airflow.md)) |
| Databricks. [Lakeflow Jobs](https://docs.databricks.com/aws/en/jobs/) | Jobs agendados encadeiam notebooks e scripts com retentativas e histórico de execuções. | Job `ps impacta - etl diario` em `databricks/` |
| Reis e Housley (2022). [Fundamentals of Data Engineering](https://www.oreilly.com/library/view/fundamentals-of-data-engineering/9781098108298/). O'Reilly. | Ciclo de vida do dado (geração, ingestão, transformação, entrega) e as correntes de fundo: segurança, gestão de dados, DataOps, orquestração. | Organização do repositório e da documentação |
| Kleppmann (2017). [Designing Data-Intensive Applications](https://dataintensive.net/). O'Reilly. | Processamento em lote como função determinística das entradas, o que permite reprocessar do zero. | `make run` refaz da inserção até a ouro |

## Qualidade e validação automática

| Referência | Ideia principal | Onde aparece no projeto |
|---|---|---|
| Breck et al. (2019). [Data Validation for Machine Learning](https://proceedings.mlsys.org/paper_files/paper/2019/hash/928f1160e52192e3e0017fb63ab65391-Abstract.html). MLSys. | Validar esquema e distribuição a cada carga barra dados ruins antes de chegarem ao uso final. | Contrato e quarentena da prata, seis checagens da ouro |
| Sculley et al. (2015). [Hidden Technical Debt in Machine Learning Systems](https://papers.nips.cc/paper/2015/hash/86df7dcfd896fcaf2674f757a2463eba-Abstract.html). NeurIPS. | Dependências de dados sem checagem viram dívida técnica que quebra o sistema em silêncio. | Testes em `testes/` e checagens que param a execução |
| Great Expectations. [Documentação](https://docs.greatexpectations.io/docs/) | Expectativas declarativas (nulos, unicidade, faixas) rodando como passo do pipeline. | Modelo para `etl/prata/check.py` e `etl/ouro/checagens.sql` |

## Agentes, pesquisa e interpretação com filtragem

| Referência | Ideia principal | Onde aparece no projeto |
|---|---|---|
| Anthropic (2024). [Building effective agents](https://www.anthropic.com/research/building-effective-agents) | Preferir fluxos simples e especialistas com papéis claros; adicionar autonomia só quando ela melhora o resultado. | Divisão dos agentes por papel |
| OpenAI. [A practical guide to building AI agents](https://openai.com/business/guides-and-resources/a-practical-guide-to-building-ai-agents) | Instruções e ferramentas por papel, com barreiras (guardrails) e revisão humana em ações sensíveis. | Revisor aprova antes de push; candidato decide publicação |
| Yao et al. (2022). [ReAct: Synergizing Reasoning and Acting in Language Models](https://arxiv.org/abs/2210.03629) | Alternar raciocínio e consulta a ferramentas reduz respostas inventadas. | Agentes de pesquisa consultam a fonte antes de afirmar |
| Lewis et al. (2020). [Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks](https://arxiv.org/abs/2005.11401) | A resposta é gerada a partir de documentos recuperados, que podem ser citados. | RAG previsto sobre a ouro, o dicionário e a metodologia |
| Asai et al. (2023). [Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection](https://arxiv.org/abs/2310.11511) | O modelo decide quando buscar e critica a própria resposta contra os trechos recuperados. | Filtro de resposta: só fica o que tem trecho de apoio |
| NIST (2024). [AI 600-1: Generative AI Profile](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf) | Riscos de IA generativa (confabulação, proveniência) e controles como rastreio de fonte e revisão humana. | Marca **não verificado** e registro em [USO_DE_IA.md](../../../USO_DE_IA.md) |
