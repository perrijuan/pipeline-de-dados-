> Documentação da branch [`data-etl-elt`](https://github.com/perrijuan/ps-impacta-trilha-engenharia/tree/data-etl-elt), mantida nesta wiki. Na `data-etl-elt` ficam só as pastas com código; os caminhos e comandos abaixo valem dentro dessa branch. Atualizado em 04/12/2026.

# Pipeline de dados: inserção → bronze → prata → ouro

Sicor (BCB) + Prodes (INPE) + IBGE → crédito rural e desmatamento recente por município, Amazônia Legal, 2013–2023. Cada camada tem uma pasta de código na `data-etl-elt`, um relatório nesta pasta e uma saída em `data/` (fora do Git).

```
insercao/  → data/insercao   arquivos como chegaram (GCP primeiro, site oficial de reserva; oficial.py converte os do site)
bronze/    → data/bronze     cópia em Delta Lake, versionada por lote
prata/     → data/prata      9 tabelas tipadas, contrato, quarentena e checagens
ouro/      → data/ouro       base município-ano, exposição, cobertura, recortes e comparação com a CPI (lê só a prata)
```

| Camada | Código na `data-etl-elt` | Relatório | O que entrega |
|---|---|---|---|
| Inserção | `insercao/insercao.py` | [insercao.md](insercao.md) | 29 itens: operação e complemento do Sicor (2013–2023), Prodes (desde 2009), IBGE e tabelas de códigos do BCB |
| Reserva sem GCP | `insercao/oficial.py` | [fallback.md](fallback.md) | converte os arquivos dos sites oficiais para o formato do GCP; `make rodada OFICIAL=1` roda tudo sem Google Cloud |
| Bronze | `etl/bronze/bronze.py` | [bronze.md](bronze.md) | 9 tabelas Delta, sem limpar nada |
| Prata | `etl/prata/prata.py`, `etl/prata/check.py` | [prata.md](prata.md) | 9 tabelas, quarentena, reconciliação bronze = prata + quarentena |
| Ouro | `etl/ouro/ouro.py`, `ouro.sql`, `conferir.py`, `grafico.py` | [ouro.md](ouro.md) e [resultados](../../relatorios/08_resultados_ouro.md) | as seis respostas do case |
| Data marts | `etl/ouro/marts.sql`, `etl/ouro/marts.py` | [marts.md](marts.md) | views em estrela: `dim` + marts `exposicao`, `cobertura` e `referencia`, com testes de conciliação |
| Automação | `Makefile`, `automacao/validar_insercao.py`, `requirements.txt` | [integracao_etl_ouro.md](integracao_etl_ouro.md) | `make run` encadeia as quatro camadas |
| Testes | `testes/` (pytest) | [testes.md](testes.md) | testes de inserção, bronze, prata e ouro sobre as camadas reais (25 testes; sem dado de exemplo no GitHub) |
| Rodada | `automacao/rodada.py` | [rodada.md](rodada.md) | `make rodada` roda tudo em ordem até o Power BI e guarda as credenciais em `.env`; diagrama, passo a passo e Airflow × Databricks |
| Docker | `Dockerfile`, `compose.yaml` | [docker.md](docker.md) | contêiner do Airflow, credencial só leitura, porta local |
| Airflow | `dags/etl_diario.py` | [airflow.md](airflow.md) | DAG diária às 02h, com execução real e telas do painel |
| Guia visual | (sem código) | [airflow-guia-visual.md](airflow-guia-visual.md) | Docker e Airflow em imagens: telas com marcações numeradas e execuções reais |
| Diagramas | (sem código) | [diagramas/projeto.md](../../diagramas/projeto.md) | seis diagramas: visão geral, pastas, rodada × Airflow × Databricks, etapas separadas, reserva sem GCP e filtros |
| Guia visual Databricks | `databricks/` | [databricks-guia-visual.md](databricks-guia-visual.md) | o job no navegador, sem CLI: Run now, seis tarefas, conferência e catálogo, com a execução real de 07/12 |

## Como rodar (Fedora)

```bash
make install            # cria o .venv e instala o requirements.txt
make run                # inserção -> validar-insercao -> bronze -> prata -> ouro
make test               # pytest testes/: inserção, bronze, prata e ouro (camadas reais; pula a que não foi gerada; ~1 min 20 s)
make conferir-ouro      # as seis checagens da ouro, para execução manual
make grafico            # figura de exposição e cobertura
```

Toda camada mostra uma barra de progresso `tqdm` com o tempo gasto e a estimativa. A inserção usa `gcloud auth login` e um projeto do BigQuery; sem eles, `make insercao OFICIAL=1` e `make oficial` fazem o mesmo pelos sites oficiais ([fallback.md](fallback.md)). A coleta completa leva horas. Os dados ficam em `data/` e `local/` não vai para o Git.

## Regras comuns
- **Idempotência:** cada camada sobrescreve a sua saída (nunca append); rodar duas vezes dá o mesmo resultado.
- **Grão primeiro:** cada tabela declara o que uma linha representa; tabelas de grãos diferentes só se encontram na ouro.
- **Nada some em silêncio:** a prata põe em `_quarentena/` o que quebra uma regra dura, com o motivo.
- **Ambiente declarado:** `requirements.txt` com versões fixas, testadas no Fedora.

## Outros documentos
[README_ETL.md](README_ETL.md) (como rodar a coleta antiga e decisões), [FONTES_COBERTURA_DECISOES.md](FONTES_COBERTURA_DECISOES.md), [MAPEAMENTO_DEMANDA.md](MAPEAMENTO_DEMANDA.md) (os 6 itens do enunciado) e [prata-granularidade.md](prata-granularidade.md) (estudo do grão de cada fonte).
