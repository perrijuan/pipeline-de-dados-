# Boas práticas de estrutura de um pipeline de dados

Pesquisa para a centralização na `main`. Cada prática traz a fonte e a situação do nosso repositório (✓ atende, ◐ atende em parte, ✗ falta).

> **Limite da pesquisa:** as fontes abaixo foram lidas pelos resumos da busca na web, não página a página. Confira o texto original antes de citar em relatório.

## 1. Camadas (arquitetura medalhão)

| Prática | Fonte | Nosso repositório |
|---|---|---|
| Bronze guarda o dado bruto, como veio, de modo que dê para reconstruir as camadas seguintes | [Databricks: medallion architecture](https://www.databricks.com/glossary/medallion-architecture) | ✓ `etl/bronze/bronze.py` copia a inserção para Delta sem limpar nada |
| Prata é construída **a partir da bronze**, não direto da fonte | Databricks | ✓ `etl/prata/prata.py` lê só a bronze |
| Ouro é por assunto de negócio, pronta para análise | Databricks | ✓ `etl/ouro/` gera 13 tabelas (Parquet e Iceberg) |
| A medalhão é recomendação, não obrigação: adapte ao caso | Databricks | ✓ temos uma etapa extra, a `insercao/`, antes da bronze |

## 2. Dado bruto imutável e fora do Git

| Prática | Fonte | Nosso repositório |
|---|---|---|
| O dado bruto nunca é sobrescrito nem editado à mão | [Cookiecutter Data Science](https://cookiecutter-data-science.drivendata.org/) | ◐ a bronze usa Delta com versões, e a inserção grava em `data/insercao/` |
| Dados grandes ficam fora do Git | Cookiecutter Data Science | ✓ `.gitignore` cobre `data/`, Parquet, Delta e credenciais |
| Todo passo de transformação é um script, não uma ação manual | Cookiecutter Data Science | ✓ `make run` roda insercao → bronze → prata → ouro → conferência |

## 3. Orquestração (Airflow)

| Prática | Fonte | Nosso repositório |
|---|---|---|
| Tarefas idempotentes e atômicas: rodar de novo dá o mesmo resultado | [Astronomer: DAG best practices](https://www.astronomer.io/docs/learn/dag-best-practices) | ✓ a ouro grava numa pasta temporária e só então troca os arquivos |
| Evitar `datetime.today()` dentro da tarefa | Astronomer | ◐ conferir no DAG (ainda fora da `main`) |
| Pouco código no nível de topo do arquivo do DAG | Astronomer | ◐ conferir no DAG (ainda fora da `main`) |
| Tentativas (`retries`) em `default_args` | Astronomer | ◐ conferir no DAG `impacta_etl_diario` (ainda fora da `main`) |

O código do Airflow e do Docker ainda não está na `main` (veja a seção 7).

## 4. Qualidade e contratos de dados

| Prática | Fonte | Nosso repositório |
|---|---|---|
| Contrato descreve o **esquema**; teste descreve os **dados**; teste unitário descreve a **lógica**; frescor descreve o **prazo** | [dbt: data tests e contracts](https://docs.getdbt.com/docs/build/data-tests) | ✓ contrato em `etl/prata/check.py` e `etl/ouro/ouro.py` (`CONTRATO`), testes em `testes/` |
| Portão de qualidade entre camadas: se falhar, a camada seguinte não roda | dbt, Databricks | ✓ `make run` termina em erro se a checagem falhar (código 1) |
| Registro com falha vai para quarentena, não some | boa prática de dados | ✓ a prata separa linhas rejeitadas |
| Teste de frescor (a fonte atualizou no prazo?) | dbt | ✗ não existe |

## 5. Estrutura de pastas

Estrutura adotada na `main`:

```text
.
├── README.md             porta de entrada (rodar e testar)
├── Makefile              make install | run | test | ouro ...
├── requirements.txt      versões fixas
├── insercao/ bronze/ prata/ ouro/   uma pasta por etapa, um script por etapa
├── automacao/            validação da inserção
├── notebooks/            um notebook por conjunto de dados (estudo do grão)
├── testes/               pytest sobre dados reais
├── data/                 dados locais (fora do Git)
└── wiki-conhecimento/ TODA a documentação e a base de conhecimento (esta pasta)
```

Regras:

1. Código executável fora de `wiki-conhecimento/`. Documento dentro de `wiki-conhecimento/`.
2. Uma pasta por etapa do pipeline, com nome igual ao da camada.
3. Todo script do pipeline tem barra de progresso `tqdm`, com mensagens por `tqdm.write`.
4. Caminhos de dados vêm de variável de ambiente (`PS_IMPACTA_INSERCAO`, `PS_IMPACTA_DELTA`, `PS_IMPACTA_PRATA`, `PS_IMPACTA_OURO`), com padrão em `data/`.
5. Dados sintéticos de teste nunca sobem ao GitHub (`testes/sinteticos/` está no `.gitignore`).

## 6. Fluxo de trabalho no Git

- Uma branch por assunto, junção por `merge --no-ff` para manter o histórico.
- Nunca `push --force` na `main`.
- Antes de mudança grande, criar uma tag de segurança. Para esta centralização: `antes-da-centralizacao`.
- Antes de enviar, `git fetch` e conferir se a `main` mudou.

## 7. O que falta (próximos passos)

1. Subir Docker e Airflow (existem só no clone local do Data Analyst) e a documentação já escrita em `wiki-conhecimento/docs/etl/pipeline/`.
2. Criar um CI simples (instalar, rodar `pytest`). O antigo `blank.yml` estava vazio e foi removido.
3. Teste de frescor da inserção.
4. Escolher a `main` como branch padrão do repositório (hoje é `wiki-data`).
5. Publicar o painel (`data-view`), hoje só um esqueleto.

## Fontes

- Databricks, [What is the medallion lakehouse architecture](https://www.databricks.com/glossary/medallion-architecture)
- Cookiecutter Data Science, [documentação](https://cookiecutter-data-science.drivendata.org/)
- Astronomer, [DAG writing best practices](https://www.astronomer.io/docs/learn/dag-best-practices)
- dbt, [Data tests](https://docs.getdbt.com/docs/build/data-tests) e [Model contracts](https://docs.getdbt.com/docs/mesh/govern/model-contracts)
