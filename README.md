# analise-de-dados — Notebooks de análise

Branch dos **notebooks** de análise do projeto: estimar a parcela do crédito rural em municípios com desmatamento recente na Amazônia Legal (2013–2023). A medida é **descritiva**, não causal.
O código do pipeline fica em `data-etl-elt`; o painel em `data-view`; planejamento em `planejamento`; prompts e automações em `agent-ai-and-eng-ai`. Mapa completo no README da `main`.

## Estrutura

| Pasta | Função |
|---|---|
| `notebooks/` | Notebooks (`.ipynb`), numerados na ordem de leitura, ex.: `01_exploracao.ipynb` |
| `data/sample/` | Pequenas amostras para os notebooks rodarem sem o pipeline completo |

## Convenções

- Um assunto por notebook, com o objetivo e a conclusão na primeira célula.
- Ler a base município-ano gerada em `data-etl-elt`; não refazer a limpeza aqui.
- Salvar o notebook com as saídas conferidas e dizer a fonte e a data dos dados.
- Não subir dados brutos nem grandes (ver `.gitignore`). Sem senhas ou tokens.

## A fazer

- Duas definições de exposição, comparadas na mesma base.
- Evolução anual e recortes por finalidade, porte e tipo de instituição.
- Comparação com os 36% da CPI, explicando as diferenças.

> Estado: só o esqueleto. Nenhum notebook foi criado ainda.
