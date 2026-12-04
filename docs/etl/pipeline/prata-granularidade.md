> Os 5 notebooks descritos aqui estão em [`granularidade/`](granularidade/), nesta wiki. Foram movidos da branch `data-etl-elt` (`prata/granularidade/`), que agora guarda só o código.

# Granularidade de cada conjunto de dados

Um notebook por fonte, **sem juntar com as outras**, para estudar o grão antes de definir a prata. DuckDB + Polars, lendo a bronze (`PS_IMPACTA_BRONZE`).

| Notebook | Fonte | Grão encontrado |
|---|---|---|
| `01_sicor_operacao` | Sicor, operação | parcela (`id_referencia_bacen` + `numero_ordem`); contrato tem várias parcelas |
| `02_sicor_complemento` | Sicor, complemento público | parcela; 1 município por parcela; cobre 81% → 63,5% das parcelas (2013 → 2023) |
| `03_prodes` | Prodes | município × bioma × ano, área acumulada |
| `04_ibge_municipio` | IBGE | município (773 na Amazônia Legal) |
| `05_bcb_tabelas_apoio` | BCB: finalidade, porte, instituição | 1 linha por código |

Cada notebook mostra: colunas, tipos e % de nulos; chaves candidatas (linhas × distintas); a relação que importa para a prata; e uma conclusão com o que a prata precisa tratar.
