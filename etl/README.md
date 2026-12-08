# etl/

As três camadas do pipeline, depois da inserção (`insercao/`). Cada pasta lê a saída da anterior.

| Pasta | Lê | Grava | Comando |
|---|---|---|---|
| `bronze/` | `data/insercao/` (`bigquery/`, `oficial/`, `original/`) | `data/bronze/` (Delta, versão por lote) | `make bronze` |
| `prata/` | `data/bronze/` | `data/prata/` + `_quarentena/` | `make prata` |
| `ouro/` | `data/prata/` | `data/ouro/` (Parquet + Iceberg), conciliação e marts | `make ouro conciliar marts conferir-ouro` |

```mermaid
flowchart LR
  I[insercao/] --> B[etl/bronze] --> P[etl/prata] --> O[etl/ouro] --> K[conciliar] --> M[marts]
```

Rode sempre da raiz do repositório (`make ...` ou `python etl/<camada>/<script>.py`). Os caminhos dos dados mudam com `PS_IMPACTA_DELTA`, `PS_IMPACTA_PRATA` e `PS_IMPACTA_OURO`. Detalhes de cada camada: [wiki-conhecimento/docs/etl/pipeline/](../wiki-conhecimento/docs/etl/pipeline/README.md).
