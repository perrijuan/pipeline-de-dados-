# Painel no Databricks (cópia)

Cópia do painel Dash de `app/` (branch `main`), pronta para o **Databricks Apps**. Não substitui o painel do Plotly Cloud.

- `app.yaml`: comando de início (`python app.py`, porta 8000).
- `dados/`: Parquet e CSV vindos do **Databricks** (tabelas `ouro_*` do job "ps impacta - etl diario"). O painel só lê.
- Para atualizar o código, copie de novo `app/` da `main` para esta pasta (sem mexer em `dados/`).

## De onde vêm os dados

```
Colab -> volume insercao -> job Databricks: 0_validar > 1_bronze > 2_prata > 3_ouro > 3b_conciliar > 4_conferir > 5_exportar
5_exportar -> volume painel (um Parquet por tabela)
python -m automacao.painel_databricks -> build/databricks/dados -> contrato de dados -> databricks/dashboard/dados
```

- Na máquina (perfil `impacta` do CLI): `python -m automacao.painel_databricks` (usa a última exportação) ou `--rodar` (roda o job inteiro antes).
- No GitHub: workflow `Dados (Databricks)` (`.github/workflows/dados-databricks.yml`), com os segredos `DATABRICKS_HOST` e `DATABRICKS_TOKEN`. Ele commita na `dataview-databricks` só se o contrato passar.
- `prodes_h3.parquet` e `municipios.geojson` são fixos (vêm de `app/dados`).

Publicar (CLI, perfil `impacta`):

```
databricks apps create ps-impacta-painel -p impacta
databricks sync databricks/dashboard "/Workspace/Users/<seu-email>/ps-impacta-painel" -p impacta
databricks apps deploy ps-impacta-painel --source-code-path "/Workspace/Users/<seu-email>/ps-impacta-painel" -p impacta
```

Nenhuma credencial fica no repositório.
