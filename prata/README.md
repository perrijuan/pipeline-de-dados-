# Camada prata

Lê a bronze (Parquet da Base dos Dados), limpa, tipa e grava três tabelas em `data/prata/` (fora do Git). DuckDB para o SQL, Polars para o perfil de nulos.

| Tabela | Grão (chave) | O que a prata faz |
|---|---|---|
| `municipio` | `id_municipio` | só a Amazônia Legal (773 municípios) |
| `desmatamento` | `id_municipio`, `ano` | soma os biomas e depois calcula o incremento anual com `LAG` |
| `credito` | `id_referencia_bacen`, `numero_ordem`, `ano` | 2013–2023, sem o instrumento 99 (Proagro), município do complemento, valor em `DECIMAL`, texto vazio vira `NULL` |

```bash
export PS_IMPACTA_BRONZE=".../Coleta bronze/datalake/bronze"
python prata/prata.py      # sai com código 1 se alguma checagem falhar
jupyter lab "prata/2 - prata.ipynb"   # mesmo roteiro, tabela por tabela
pytest prata/              # idempotência, nulos e checagens
```

**Checagens** (`check.py`): chave única e colunas obrigatórias sem `NULL` em cada tabela, e `valor >= 0`.

**Grão** (`check.py`): cada tabela tem um grão só. `um_valor_por_chave` garante 1 município por parcela no complemento antes da junção; `juncao_sem_multiplicar` garante que `credito` tem as mesmas linhas da operação e que `desmatamento` tem uma linha por município × ano do Prodes.

**Nulos permitidos**, que a prata mantém e mostra no final:
- `credito.id_municipio`: parcela sem município no complemento (25,3% das linhas). A linha fica, não é descartada.
- `desmatamento.incremento_km2`: o primeiro ano de cada município não tem ano anterior.

**Idempotência**: cada tabela é sobrescrita (`COPY ... TO`, nunca append) e ordenada. O teste roda a prata duas vezes e compara linhas e a soma dos hashes de cada tabela.

**Estudo do grão:** [`granularidade/`](granularidade/README.md), um notebook por fonte.
