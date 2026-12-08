# Rodada completa: um comando, da coleta ao Power BI

`automacao/rodada.py` roda os códigos em ordem e guarda as credenciais. Ele para no primeiro erro e diz em qual passo parou.

```mermaid
flowchart LR
  C[Credenciais<br/>.env + gcloud] --> I[1 Inserção<br/>Sicor, Prodes, IBGE]
  I --> M[2 MDCR] --> OF[3 Oficial<br/>converte os sites] --> V[4 Validar] --> B[5 Bronze]
  B --> P[6 Prata] --> O[7 Ouro] --> K[8 Conciliar]
  K --> MT[9 Marts] --> CF[10 Conferir] --> D[11 Dash<br/>app/dados] --> PB[12 Power BI<br/>powerbi/dados]
```

O passo 11 (`automacao/painel.py`) só roda se a conferência passar. Ele lê da ouro as tabelas do Dash e grava a estrela do painel (`automacao/estrela.py`: 4 dimensões e 5 fatos), a mesma da rota Databricks. A DAG do Airflow também termina nesse passo.

## Passo a passo

1. Prepare o ambiente uma vez: `make install`.
2. Rode a rodada: `make rodada`. Para usar um lote já baixado, sem consultar o BigQuery: `make rodada LOTE=data/insercao`. Sem conta no Google Cloud: `make rodada OFICIAL=1` (não pede projeto nem login; baixa dos sites do BCB, INPE e IBGE, ver [fallback.md](fallback.md)).
3. Na primeira vez, o script pede o projeto do Google Cloud e o Python do painel (o que tem geopandas; Enter usa o mesmo Python). Se faltar o login do Google, ele abre o `gcloud auth application-default login`. As respostas ficam em `.env`, que não vai para o Git, e não são pedidas de novo.
4. Acompanhe a barra: inserção → MDCR → oficial → validar → bronze → prata → ouro → conciliar → marts → conferir → Dash → Power BI.
5. Se algum passo falhar, a rodada para com "Parou em: <passo>". Corrija e rode de novo.
6. Se faltar geopandas, o passo do Power BI é pulado com aviso. Instale com `pip install -r app/requirements.lock`.

O passo `oficial` (`insercao/oficial.py`) é a reserva: converte para o formato do GCP o que a inserção baixou dos sites. Quando tudo veio do GCP, ele só avisa que não há nada a converter.

Cada passo também roda sozinho com `make` (`make insercao`, `make oficial`, `make bronze`…): ver a tabela em [diagramas/projeto.md](../../diagramas/projeto.md#4-cada-etapa-separada).

## Airflow ou Databricks

| | Airflow | Databricks |
|---|---|---|
| Onde roda | Docker na máquina (`make airflow-up`) | Nuvem (job `ps impacta - etl diario`) |
| Saída | `data/ouro`, lida pelo Dash e pelo Power BI | Unity Catalog, precisa baixar |
| Custo | zero | Free Edition, com cota |
| Agenda | 02h, com a máquina ligada | 02h, na nuvem |

**Recomendação:** Airflow para o case. O Databricks fica como alternativa de escala e já bateu os mesmos números (R$ 192,6 bi e 76,19%).
