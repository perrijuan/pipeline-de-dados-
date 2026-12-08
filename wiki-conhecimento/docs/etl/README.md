# ETL: arquivos de apoio dos notebooks

Contexto da parte de ETL do fluxo Sicor → Prodes → IBGE → base município-ano. Estes arquivos davam apoio aos notebooks, que ficam na branch `analise-de-dados` (`notebooks/`).

| Arquivo | Conteúdo |
|---|---|
| [resumo-wiki.md](resumo-wiki.md) | Resultados do pipeline oficial (cobertura, perfil do crédito, exposição ao desmatamento) com as ressalvas sobre a CPI e a MDCR. Gerado por `executar_notebooks.py` |
| [contexto-wiki.md](contexto-wiki.md) | Contexto das análises DuckDB (cobertura do Sicor, exposição, auditoria BCB × Base dos Dados, concentração municipal), para a wiki e os bots |
| [executar_notebooks.md](executar_notebooks.md) | Código (em formato de documento) que reexecuta os notebooks 01–03 da branch `analise-de-dados` e regrava `resumo-wiki.md` |

## Documentação do pipeline (branch `data-etl-elt`)

O código fica na branch `data-etl-elt`; a documentação dele está em [pipeline/](pipeline/README.md):

| Arquivo | Conteúdo |
|---|---|
| [pipeline/README.md](pipeline/README.md) | Visão geral do fluxo, das camadas e do `make run` (atualizado em 04/12) |
| [pipeline/insercao.md](pipeline/insercao.md) | Inserção: GCP primeiro, site oficial de reserva |
| [pipeline/bronze.md](pipeline/bronze.md) | Bronze em Delta Lake |
| [pipeline/prata.md](pipeline/prata.md) | Prata: contrato, quarentena, checagens e dicionário de dados |
| [pipeline/ouro.md](pipeline/ouro.md) | Ouro: dicionário das tabelas e como reproduzir os números |
| [pipeline/integracao_etl_ouro.md](pipeline/integracao_etl_ouro.md) | Como a ouro se liga ao ETL, a automação (`Makefile`) e a organização da `main` |
| [pipeline/testes.md](pipeline/testes.md) | Testes (pytest) da inserção, bronze, prata e ouro |
| [pipeline/docker.md](pipeline/docker.md) | Docker: o contêiner que roda o Airflow |
| [pipeline/airflow.md](pipeline/airflow.md) | Airflow: a job diária das 02h que busca os dados e recarrega o ETL |
| [pipeline/airflow-guia-visual.md](pipeline/airflow-guia-visual.md) | Guia visual do Docker e do Airflow: telas com marcações e execuções reais |
| [pipeline/prata-granularidade.md](pipeline/prata-granularidade.md) | Estudo do grão de cada fonte |
| [pipeline/README_ETL.md](pipeline/README_ETL.md), [pipeline/FONTES_COBERTURA_DECISOES.md](pipeline/FONTES_COBERTURA_DECISOES.md), [pipeline/MAPEAMENTO_DEMANDA.md](pipeline/MAPEAMENTO_DEMANDA.md) | Como rodar, fontes e cobertura, mapeamento dos itens do enunciado |

## Reexecutar

Salve o bloco de código de `executar_notebooks.md` como `executar_notebooks.py`. Precisa do ambiente `notebooks/requirements.txt` (na branch `analise-de-dados`) e das saídas locais do pipeline (`auditoria.json`, `municipio_ano.csv`, `credito_recortes.csv`, `exposicao.csv`, fora do Git).

```bash
IMPACTA_OUTPUT=/caminho/para/saidas IMPACTA_NOTEBOOKS=/caminho/para/notebooks python executar_notebooks.py
```

Valores nominais; leitura descritiva. Os totais são conciliados com a MDCR (Banco Central) em `etl/ouro/conciliar.py`; veja a seção 7 do [relatório da ouro](../relatorios/08_resultados_ouro.md).
