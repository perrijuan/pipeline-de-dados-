# Painel no Databricks (cópia)

Cópia do painel Dash de `app/` (branch `main`), pronta para o **Databricks Apps**. Não substitui o painel do Plotly Cloud.

- `app.yaml`: comando de início (`python app.py`, porta 8000).
- `dados/`: os mesmos Parquet de `app/dados`. O painel só lê.
- Para atualizar a cópia, copie de novo `app/` da `main` para esta pasta.

Publicar (CLI, perfil `impacta`):

```
databricks apps create ps-impacta-painel -p impacta
databricks sync databricks/dashboard "/Workspace/Users/<seu-email>/ps-impacta-painel" -p impacta
databricks apps deploy ps-impacta-painel --source-code-path "/Workspace/Users/<seu-email>/ps-impacta-painel" -p impacta
```

Nenhuma credencial fica no repositório.
