# PS Impacta · Crédito rural e desmatamento na Amazônia Legal

## Início rápido

No Fedora ou Linux, com Python 3.12–3.15, Git e GNU Make, clone o repositório e execute:

```bash
git clone --branch main https://github.com/perrijuan/pipeline-de-dados-.git
cd pipeline-de-dados-
make install
make run
make test
```

A instalação usa a internet. Com o ambiente instalado, `make run` roda em menos de 60 segundos, sem rede ou credenciais. A [amostra sintética](data/input/sample.json) gera quatro operações elegíveis de cinco registros de entrada. Em `data/output/gold/exposicao.csv`, a linha `total` de 2023 mostra 300.000 centavos expostos nas duas janelas, sobre 700.000 centavos classificáveis na janela de um ano e 400.000 na de três anos. Esses valores servem para conferir a execução.

Para rodar outro lote com o mesmo esquema, use `.venv/bin/impacta --entrada caminho.json --saida data/output`. A descrição das entradas e saídas fica no [dicionário](docs/design.md#contrato-de-dados).

## O que foi implementado

Dois coletores independentes baixam os arquivos oficiais por HTTP ou os Parquets da Base dos Dados pelo BigQuery. A demonstração usa um recorte sintético de Sicor, Prodes e IBGE em um contrato JSON normalizado e gera `bronze/entrada.json`, `silver/operacoes.csv`, `gold/municipio_ano.csv` e `gold/exposicao.csv`. O código de demonstração, os testes e a documentação ficam em `src/pipeline/`, `tests/` e `docs/`.

Os coletores são opcionais. Instale e confira as interfaces conforme a fonte:

```bash
.venv/bin/python -m pip install -e '.[http,gcp]'
.venv/bin/impacta-http --help
.venv/bin/impacta-gcp --help
```

O HTTP grava em `datalake/bronze/original/` e o BigQuery em `datalake/bronze/bigquery/`. O coletor BigQuery usa o projeto e o login configurados no ambiente. O modo `--check --so prodes` simula somente a consulta do Prodes. Para rodar sem `--check`, confira a cota e informe o projeto localmente com `--projeto` se necessário.

## Decisões de implementação

- A amostra é sintética, versionada e pequena. A cópia bronze preserva os bytes de entrada.
- Pandas deixa as junções fáceis de inspecionar e roda localmente. A decisão e os critérios de escala estão no [ADR](docs/adr-001-pandas.md).
- O identificador municipal tem sete dígitos. O IBGE define o recorte e as operações sem município correspondente ficam fora da demonstração.
- A chave de operação evita contagem dupla. Registros idênticos são deduplicados e conflitos de chave interrompem o processamento.
- O valor contratado fica em centavos inteiros. Os arquivos de consumo apresentam o denominador e a cobertura de cada janela.
- As janelas de um e três anos usam apenas os anos Prodes anteriores à contratação. Uma observação ausente deixa a classificação em branco.

## Próximos passos

- Implementar os adaptadores dos leiautes oficiais e da Base dos Dados para o contrato de entrada.
- Medir a cobertura municipal e fechar o universo de crédito do recorte real.
- Validar chaves históricas, classificações de instituição e totais do Sicor contra a MDCR em recorte comparável.
- Particionar o processamento por ano e guardar contagens, totais e versões por lote.
- Ligar as tabelas validadas e a malha do IBGE ao mapa do painel.

O planejamento e a pesquisa de apoio ficam nos [relatórios](docs/relatorios/). O uso de IA fica registrado em [USO_DE_IA.md](USO_DE_IA.md). Os papéis dos agentes do canal e as propostas de automação estão em [IDEAS.md](IDEAS.md).

## Como operar em produção

Executar um lote versionado por fonte e ano ao chegar uma nova edição, com reprocessamento das partições impactadas pela janela de três anos. Registrar origem, versão, checksum, contagens e totais em um manifesto por lote. A publicação consulta um ponteiro para o último lote validado, atualizado somente depois de conferir as chaves, a cobertura e a reconciliação. A proposta de armazenamento, alertas e recuperação está no [desenho técnico](docs/design.md).

Estrutura e roteiro de revisão adaptados do [guia DataDriven](https://datadriven.io/data-engineer-interview-prep/take-home-assignment).
