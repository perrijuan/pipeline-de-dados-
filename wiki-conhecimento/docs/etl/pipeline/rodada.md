# Rodada completa: um comando, da coleta ao Power BI

`automacao/rodada.py` roda os códigos em ordem e guarda as credenciais. Ele para no primeiro erro e diz em qual passo parou.

```mermaid
flowchart LR
  C[Credenciais<br/>.env + gcloud] --> I[1 Inserção<br/>Sicor, Prodes, IBGE]
  I --> M[2 MDCR] --> V[3 Validar] --> B[4 Bronze]
  B --> P[5 Prata] --> O[6 Ouro] --> K[7 Conciliar]
  K --> MT[8 Marts] --> CF[9 Conferir] --> D[10 Dash<br/>app/dados] --> PB[11 Power BI<br/>powerbi/dados]
```

O passo 10 (`automacao/painel.py`) só roda se a conferência passar. Ele copia da ouro as tabelas do Dash e monta `mapa_municipio` e `concentracao` com o mesmo SQL da rota Databricks. A DAG do Airflow também termina nesse passo.

## Passo a passo

1. Prepare o ambiente uma vez: `make install`.
2. Rode a rodada: `make rodada`. Para usar um lote já baixado, sem consultar o BigQuery: `make rodada LOTE=data/insercao`.
3. Na primeira vez, o script pede o projeto do Google Cloud e o Python do painel (o que tem geopandas; Enter usa o mesmo Python). Se faltar o login do Google, ele abre o `gcloud auth application-default login`. As respostas ficam em `.env`, que não vai para o Git, e não são pedidas de novo.
4. Acompanhe a barra: inserção → MDCR → validar → bronze → prata → ouro → conciliar → marts → conferir → Dash → Power BI.
5. Se algum passo falhar, a rodada para com "Parou em: <passo>". Corrija e rode de novo.
6. Se faltar geopandas, o passo do Power BI é pulado com aviso. Instale com `pip install -r app/requirements.lock`.

## Airflow ou Databricks

| | Airflow | Databricks |
|---|---|---|
| Onde roda | Docker na máquina (`make airflow-up`) | Nuvem (job `ps impacta - etl diario`) |
| Saída | `data/ouro`, lida pelo Dash e pelo Power BI | Unity Catalog, precisa baixar |
| Custo | zero | Free Edition, com cota |
| Agenda | 02h, com a máquina ligada | 02h, na nuvem |

**Recomendação:** Airflow para o case. O Databricks fica como alternativa de escala e já bateu os mesmos números (R$ 192,6 bi e 76,19%).
