> **Atualização de 04/12/2026:** `etl/ouro/`, `automacao/`, `Makefile` e `requirements.txt` já estão na [`data-etl-elt`](https://github.com/perrijuan/ps-impacta-trilha-engenharia/tree/data-etl-elt) (commit 118c08a). O que resta é juntar as branches na `main` e organizar `notebooks/` e `docs/`, que ficam com quem faz o merge. Os testes ficam em `testes/` ([testes.md](testes.md)): `make test` cobre inserção, bronze, prata e ouro.

# Integração da camada ouro | PS Impacta

A camada ouro já calcula as seis respostas e entra **depois da prata** do ETL. O pacote traz os arquivos para incorporar à raiz da `main` depois que o código da branch `data-etl-elt` estiver lá. Os resultados de referência estão em [Resultados](../../relatorios/08_resultados_ouro.md) e o contrato da base em [Dicionário da ouro](ouro.md).

| Etapa | Entrada | Saída padrão |
|---|---|---|
| Inserção | Sicor, Prodes, IBGE e domínios do BCB | `data/insercao/`, arquivos de origem |
| Bronze | Arquivos da inserção | `data/bronze/`, tabelas Delta Lake com histórico de cargas |
| Prata | Tabelas Delta Lake | `data/prata/`, Parquets tipados, com cobertura e quarentena |
| Ouro | Oito Parquets da prata e IPCA mensal | `data/ouro/`, base analítica, exposição, cobertura, recortes, sensibilidade e comparação com CPI |
| Painel | Parquets da ouro e malha municipal | Visualização interativa com mapa, a integrar |

Na prata, a parcela já tem município e ciclo Prodes, quando identificáveis. A ouro aplica o filtro do universo, calcula a exposição usando o ciclo de referência, conta contratos distintos e produz indicadores. Para o painel, `recortes.parquet` serve à visão geral e aos recortes por categoria, `cobertura.parquet` mostra quem pôde entrar, `sensibilidade.parquet` mostra o efeito de mudar o corte e `comparacao_cpi.parquet` traz a comparação. Para o mapa, agrupe `exposicao.parquet` por município, ano e definição e junte à malha pelo código IBGE. A camada ouro não depende dos notebooks e os notebooks podem explorar seus Parquets.

## Como organizar a main

| Destino | Origem |
|---|---|
| `insercao/`, `etl/bronze/`, `etl/prata/` | `data-etl-elt`, com os testes de cada etapa |
| `etl/ouro/` e `automacao/` | Pacote local, com o código analítico, a checagem de entrada e as consultas |
| `notebooks/por-conjunto/` | 14 notebooks de `analise-de-dados`, com seu ambiente |
| `notebooks/granularidade/` | 5 notebooks movidos para a wiki (hoje `wiki-conhecimento/`), com links atualizados em `docs/` |
| `notebooks/analise-por-conjunto/` | 6 estudos exploratórios locais, se selecionados para a entrega. Inclua `comum.py` e revise caminhos e saídas antes de versionar. |
| `docs/`, `coleta/` | Documentação da wiki, estudos, decisões e resultados. A coleta bruta fica em disco. |
| `app/` | Interface quando estiver pronta. |
| `local/`, `data/` gerado | Auditoria bronze × prata, ambientes e dados de execução ficam locais. A auditoria tem pedido explícito para ficar fora do Git. |

Use o `Makefile` do pacote para substituir as chamadas da demonstração antiga na `main`. Confira os pins no `requirements.txt` do pacote ao resolver o merge. Una o conteúdo de `gitignore-adicoes.txt` às regras existentes da `.gitignore`, preservando as exclusões de credenciais. Mantenha no README da raiz um link a este guia e ao dicionário. Conserve `USO_DE_IA.md` e `apresentacao.pdf` na raiz quando estiverem prontos. Corrija as referências a `prata/granularidade/` nos índices de notebooks depois de colocar os arquivos no destino escolhido.

## Rodar a automação no Fedora

Com Python 3.15, `make`, `gcloud` autenticado e um projeto BigQuery configurado, rode na raiz:

```bash
make install
make run
```

Para um ambiente temporário, passe `VENV=/tmp/ps-impacta-integracao-venv` aos dois comandos. `make run` encadeia inserção, validação de arquivos de entrada, bronze, prata e ouro, com parada na primeira etapa que falhar. As etapas mantêm as barras tqdm. Se a prata pronta estiver disponível, use `make ouro`. Para exportar a figura, use `make grafico`. As checagens da ouro ficam em `make conferir-ouro`, executado à parte conforme combinado. `make test` roda os testes de `testes/` (inserção, bronze, prata e ouro).

A bronze atual consome 24 Parquets da Base dos Dados (Sicor anual, Prodes e IBGE) e cinco CSVs de domínio do BCB. A inserção pode recorrer a arquivos oficiais brutos, mas a transformação desses arquivos em entradas equivalentes ainda precisa ser implementada. Por isso `make validar-insercao` lista os arquivos incompatíveis, ausentes ou vazios antes de rodar a bronze. A inserção reaproveita os arquivos existentes, o que inclui o arquivo oficial de reserva quando ele foi baixado. Para tentar uma coleta nova preservando os arquivos da execução original, use outro diretório via `PS_IMPACTA_INSERCAO`. O restante do fluxo aceita `PS_IMPACTA_DELTA`, `PS_IMPACTA_PRATA` e `PS_IMPACTA_OURO`.

O workflow de exemplo na wiki é um esqueleto. Este pacote deixa a automação local pronta para revisão. A execução em GitHub Actions dependerá de configurar o acesso ao BigQuery ou entregar os arquivos de entrada ao executor, e de definir como o painel receberá os Parquets novos.

## Atualizações para o PDF de planejamento

- A base município–ano, o dicionário, os recortes, o IPCA e o confronto com a CPI já foram produzidos localmente. Use os nomes de arquivo do dicionário.
- Regra principal A-área, **76,2%** do valor analisável. Regra alternativa A, **92,2%**. Os aproximadamente **32%** em 2023 no PDF são o valor com município em qualquer uma das nove UFs. O universo da ouro exige município na Amazônia Legal e é **30,5%** do valor de 2023 nas nove UFs.
- A semelhança na origem dos dados de localização não iguala os universos. A CPI exige CAR (ou gleba, para a medida respectiva), cobre o país e usa operações de agosto de 2019 a julho de 2024 na análise principal. A extração ocorreu em outubro de 2024. O contraste entre percentuais combina diferenças de período, cobertura, unidade, definição e agregação. [Metodologia da CPI/PUC-Rio](https://www.climatepolicyinitiative.org/pt-br/publication/car-a-car-as-instituicoes-financeiras-e-o-credito-para-propriedades-com-desmatamento/#metodologia)
