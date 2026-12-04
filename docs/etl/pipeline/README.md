> Documentação da branch [`data-etl-elt`](https://github.com/perrijuan/pipeline-de-dados-/tree/data-etl-elt), movida para a wiki. Na `data-etl-elt` ficam só as pastas com código (`insercao/`, `bronze/`, `prata/`); os caminhos e comandos abaixo valem dentro dessa branch.

# data-etl-elt — Pipeline de dados

Branch do **código do pipeline**: Sicor (BCB) + Prodes (INPE) + IBGE → base município × ano da Amazônia Legal, 2013–2023.
Planejamento, relatórios e calendário ficam em `planejamento`. Papéis dos agentes e propostas de automação ficam no [IDEAS.md da `main`](https://github.com/perrijuan/pipeline-de-dados-/blob/main/IDEAS.md).

## Fluxo

```
extract  → data/raw        baixar Sicor (operação + complemento municipal), Prodes e lista IBGE; registrar data da extração
transform→ data/interim    ligar operação ao município (REF_BACEN + NU_ORDEM), somar biomas do Prodes, alinhar ano
load     → data/processed  base município-ano, pronta para exposição, recortes e painel
```

## Estrutura

| Pasta | Função |
|---|---|
| `src/extract/` | Download reproduzível das fontes |
| `src/transform/` | Limpeza, chaves, junções e regras de exposição |
| `src/load/` | Geração da base final e das tabelas do painel |
| `tests/` | Testes de duplicidade, cobertura e validação de totais (BCB/MDCR) |
| `data/` | Dados locais. **Não vão para o Git** (ver `.gitignore`) |

## Coleta bronze

`http_bronze.py` coleta dos sites oficiais e `bronze_gcp.py` consulta a Base dos Dados no BigQuery. As dependências ficam em `requirements.txt`. Siga os [comandos da coleta bronze](README_ETL.md#coleta-bronze).

## A documentar neste branch

- Universo de crédito escolhido e justificativa.
- Chaves de junção (código IBGE de 7 dígitos), duplicidades e perdas de cobertura.
- Alinhamento do ano Prodes (agosto a julho) com o ano civil do crédito.
- Dicionário de dados e ambiente declarado (`requirements` ou equivalente).

> Estado (02/12): extração e transformação de Sicor e Prodes escritas. Como rodar, decisões e pendências: [docs/etl/README_ETL.md](README_ETL.md). Mapeamento dos 6 itens do enunciado: [docs/etl/MAPEAMENTO_DEMANDA.md](MAPEAMENTO_DEMANDA.md).

## Camada prata

[`prata/`](prata.md): bronze → prata em DuckDB + Polars, com checagens e testes (`pytest prata/`).

## Camadas

[inserção](insercao.md) (GCP com fallback para os sites oficiais) → [bronze em Delta Lake](bronze.md) → [prata](prata.md) → ouro
