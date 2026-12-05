# PS Impacta · Crédito rural e desmatamento na Amazônia Legal

Análise descritiva da exposição do crédito rural (Sicor/BCB) ao desmatamento recente (Prodes/INPE) nos municípios da Amazônia Legal, de 2013 a 2023. Trilha de Engenharia de Dados.

## Pipeline

```text
insercao ──► bronze (Delta) ──► prata (Parquet, contrato, quarentena) ──► ouro (Parquet + Iceberg, 13 tabelas)
```

| Etapa | Pasta | O que faz |
|---|---|---|
| Inserção | `insercao/` | baixa as fontes (site do BCB e Base dos Dados no BigQuery) |
| Bronze | `bronze/` | copia a inserção para tabelas Delta, sem limpar nada |
| Prata | `prata/` | limpa, tipa e confere o contrato; linhas rejeitadas vão para quarentena |
| Ouro | `ouro/` | gera as tabelas de exposição, recortes e sensibilidade |
| Automação | `automacao/` | valida a inserção |

## Automação e cronograma

![Do dado bruto ao painel: fluxo da automação](wiki-data/docs/diagramas/automacao-previa.png)

Diagramas interativos feitos com o [Archify](https://github.com/tt-a1i/archify). O GitHub não abre HTML na página: baixe o arquivo e abra no navegador (funciona offline).

- [Fluxo da automação](wiki-data/docs/diagramas/automacao.html): fontes → buscar → bronze → prata → ouro → conferir → painel, com o Airflow das 02h.
- [Cronograma dia a dia](wiki-data/docs/diagramas/cronograma.html): D1 a D8, fechamento em 08/12 e envio previsto em 09/12 até 12h de Brasília (data a confirmar pelo e-mail da trilha).

O Airflow foi testado só com dados já baixados. A coleta completa pela rede e a atualização do painel público ainda não foram validadas.

## Como rodar

Fedora ou Linux, Python 3.12 a 3.15, Git e GNU Make:

```bash
git clone https://github.com/perrijuan/pipeline-de-dados-.git
cd pipeline-de-dados-
make install     # cria .venv e instala requirements.txt
make run         # insercao → bronze → prata → ouro → conferência
make test        # pytest em testes/
```

A inserção precisa de rede e, para o BigQuery, de login no Google Cloud (nunca versione credenciais). Os dados ficam em `data/` e **não vão para o Git**. Os caminhos podem ser trocados por `PS_IMPACTA_INSERCAO`, `PS_IMPACTA_DELTA`, `PS_IMPACTA_PRATA` e `PS_IMPACTA_OURO`.

Cada etapa também roda sozinha: `make insercao`, `make bronze`, `make prata`, `make ouro`.

## Pastas

| Pasta | Conteúdo |
|---|---|
| `insercao/ bronze/ prata/ ouro/` | uma pasta por etapa do pipeline |
| `automacao/` | validação da inserção |
| `notebooks/` | 14 notebooks, um por conjunto de dados, para estudar o grão e as chaves |
| `testes/` | pytest sobre os dados reais ([como rodar](testes/README.md)) |
| `data/` | dados locais, fora do Git |
| `wiki-data/` | **toda a documentação**: pipeline, Docker, Airflow, relatórios, coleta, estudos |

## Documentação

Comece pelo [wiki-data/README.md](wiki-data/README.md). Atalhos:

- [Boas práticas de estrutura de pipeline](wiki-data/docs/boas-praticas-estrutura-pipeline.md)
- [Documentação do pipeline](wiki-data/docs/etl/pipeline/README.md)
- [Testes](wiki-data/docs/etl/pipeline/testes.md)
- [Guia visual do Airflow](wiki-data/docs/etl/pipeline/airflow-guia-visual.md)
- [Diagramas da automação e cronograma](wiki-data/docs/diagramas/)
- [Relatórios](wiki-data/docs/relatorios/)
- [Uso de IA](USO_DE_IA.md)

## Regras do repositório

- Código fora de `wiki-data/`, documentação dentro.
- Nenhum dado, credencial ou arquivo sintético de teste sobe ao Git (veja `.gitignore`).
- Todo script do pipeline tem barra de progresso `tqdm`, com mensagens por `tqdm.write`.
- Mudança por branch e `merge --no-ff`; nunca `push --force` na `main`.
