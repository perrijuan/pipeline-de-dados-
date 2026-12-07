# Rodada automática: local, Airflow ou Databricks

`automacao/rodada.py` roda o pipeline inteiro por uma das três vias e ajuda a escolher qual usar.

```bash
make escolher                                   # diagnóstico e recomendação; não roda nada
make rodada                                     # roda pelo modo recomendado
make rodada ARGS="--modo local --lote data/insercao --powerbi"
make rodada ARGS="--modo local --de ouro"       # recomeça de uma etapa
make rodada ARGS="--modo airflow --lote $PWD/data/insercao --powerbi"
make rodada ARGS="--modo databricks --enviar data/insercao"
make rodada ARGS="--simular"                    # só mostra os comandos
```

| Modo | O que faz | Saída |
|---|---|---|
| `local` | Mesmas etapas e ordem da DAG, no `.venv`: inserção (sem `--lote`), MDCR, validação, bronze, prata, ouro, conciliação, marts e conferência | `data/ouro` |
| `airflow` | Dispara a DAG `impacta_etl_diario` no contêiner (`make airflow-up` antes) e espera o fim | `data/ouro` |
| `databricks` | Envia o lote ao Volume (`--enviar`, opcional) e roda o job `ps impacta - etl diario` pelo CLI, perfil `impacta` | Unity Catalog, `workspace.ps_impacta` |

Com `--powerbi`, os modos local e Airflow terminam gerando `powerbi/dados` a partir da ouro. Esse passo usa as bibliotecas do painel: defina `PS_IMPACTA_PY_PAINEL` com um Python que tenha `requirements.txt` e `app/requirements.lock` instalados.

## Como o script escolhe

`make escolher` confere o lote local, a ouro local, a credencial do Google, o Docker, o Airflow no ar, o CLI do Databricks e o job. A regra de escolha é esta:

1. **Airflow**, se estiver no ar. Ele agenda às 02h, guarda o histórico, permite reexecutar só a tarefa que falhou e entrega em `data/ouro`, de onde leem o Dash e o Power BI.
2. **Local**, se houver lote ou credencial, mas o Airflow não estiver no ar. As etapas são as mesmas, sem agenda.
3. **Databricks**, se a máquina não tiver dados nem credencial. A ouro fica no Unity Catalog, e o Dash e o Power BI precisam baixá-la.

| Critério | Airflow (Docker) | Databricks (job) |
|---|---|---|
| Onde fica a ouro | `data/ouro` local (Parquet) | Unity Catalog (Delta) |
| Dash e Power BI | leem direto | precisam baixar as tabelas |
| Motor | DuckDB + Polars (o testado) | PySpark (rota alternativa) |
| Agenda | 02h, com a máquina ligada | 02h, na nuvem |
| Custo | zero | Free Edition, com cota |
| Quem acompanha | quem tem acesso à máquina | qualquer analista do workspace |
| Indicado para | a entrega do case | mostrar escala e uso em equipe |

**Recomendação para o case:** usar o Airflow como rota oficial. O Databricks fica como alternativa documentada, porque já bateu os mesmos números (R$ 192,6 bi e 76,19%), mas entrega fora de `data/ouro`.

## Teste de 07/12/2026 (Fedora, dados reais)

- `escolher` recomendou `local`, porque o Docker estava parado. Encontrou o perfil `impacta` válido e o job do Databricks.
- `rodar --modo local --de ouro --powerbi`: a ouro, a conciliação, os marts e a conferência passaram em 49 s, com 76,19%. O Power BI gerou 15 arquivos, 1,2 MB.
- Os modos `airflow` e `databricks` foram testados com `--simular`: os comandos foram montados com o ID do job, sem disparar nada.
