# data-view — Camada de visualização (painel com mapa)

Branch do **painel público com mapa** da trilha de Engenharia. Consome a base município × ano gerada na branch `data-etl-elt` e mostra a exposição do crédito rural ao desmatamento recente na Amazônia Legal.
Planejamento fica em `planejamento` e o código do pipeline em `data-etl-elt`. Os papéis dos agentes e as propostas de automação ficam no [IDEAS.md da `main`](https://github.com/perrijuan/pipeline-de-dados-/blob/main/IDEAS.md).

## O que o painel deve mostrar

- Mapa por município com a exposição, nas **duas definições** de desmatamento recente, para comparar.
- Série anual 2013–2023 da parcela do crédito exposta.
- Recortes por finalidade, porte e tipo de instituição.
- Referência da CPI (36%) ao lado do resultado, com as diferenças explicadas.
- Nota de leitura: a exposição é **descritiva**, não causal.

## Estrutura

| Pasta | Função |
|---|---|
| `app/` | Código do painel |
| `assets/` | Imagens, estilos, malha geográfica leve |
| `data/sample/` | Pequena amostra para desenvolver sem depender do pipeline completo |

## Contrato com o pipeline

O painel lê apenas a base final (município-ano) e as tabelas de recorte geradas em `data-etl-elt`. Nenhuma regra de cálculo fica aqui: a conta é feita no pipeline e o painel só exibe.

## Em aberto

- Ferramenta do painel e do mapa (decisão do dia 06/12 no calendário).
- Onde publicar e o link público: decisão do usuário.

> Estado: apenas o esqueleto. Nenhum painel foi construído ainda.
