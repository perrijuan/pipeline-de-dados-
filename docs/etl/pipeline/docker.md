# Docker — o contêiner que roda o Airflow

O Docker só existe para rodar o Airflow (a DAG das 02h). O pipeline em si continua rodando
direto do clone, com `make run`, sem Docker. A DAG está em [airflow.md](airflow.md).

## Em 30 segundos

```bash
cd ~/pipeline-de-dados-
gcloud auth application-default login   # uma vez: credencial do BigQuery
make airflow-up                          # constrói a imagem e sobe o contêiner
make airflow-check                       # DAG carregada, sem erro de import
make airflow-senha                       # senha do usuário admin do painel
# painel: http://localhost:8080
make airflow-stop                        # para (make airflow-start volta)
```

Use sempre o `make`. Ele define as variáveis que o `compose.yaml` exige. Um
`docker compose ...` solto falha com "defina o projeto". Para olhar o contêiner sem o make,
use `docker ps`.

## O que tem na imagem (`Dockerfile`)

```dockerfile
FROM apache/airflow:3.4.0-python3.12
USER airflow
COPY requirements.txt /tmp/requirements.txt
RUN python -m venv /home/airflow/etl-venv && /home/airflow/etl-venv/bin/pip install --no-cache-dir -r /tmp/requirements.txt
```

| Peça | Para quê |
|---|---|
| `apache/airflow:3.4.0-python3.12` | Imagem oficial: agendador, API e painel web |
| `/home/airflow/etl-venv` | Ambiente separado com o `requirements.txt` do ETL (DuckDB, Polars, Delta, PyIceberg). Assim as bibliotecas do ETL não brigam com as do Airflow |
| Código do ETL | **Não** fica na imagem. A DAG roda o código do clone montado. O que estiver no clone é o que roda |

Se o `requirements.txt` mudar, rode `make airflow-up` de novo: o `--build` refaz a imagem.

## Como o contêiner é montado (`compose.yaml`)

```mermaid
flowchart LR
  subgraph host[Fedora / WSL]
    clone[~/pipeline-de-dados-<br/>código + data/]
    dags[./dags]
    adc[credencial ADC<br/>gcloud]
  end
  subgraph c[contêiner airflow standalone]
    af[Airflow 3.4<br/>agendador + painel]
    venv[etl-venv<br/>Python do ETL]
  end
  dags -- somente leitura --> af
  clone -- mesmo caminho, leitura e escrita --> venv
  adc -- somente leitura --> venv
  af -- 127.0.0.1:8080 --> navegador
```

| Item | Valor | Por quê |
|---|---|---|
| `command` | `standalone` | Um contêiner só, com agendador, API e painel. Suficiente para uma carga por dia |
| `user` | `${AIRFLOW_UID}:0` (seu usuário) | Lê a credencial e grava em `data/` com o seu dono, sem arquivo de root |
| `ports` | `127.0.0.1:8080:8080` | Painel só na sua máquina, não na rede |
| `./dags` | `/opt/airflow/dags`, somente leitura | O Airflow lê a DAG e não pode alterá-la |
| clone | mesmo caminho dentro e fora | O catálogo Iceberg guarda caminhos absolutos. Com o mesmo caminho, eles valem nos dois lados |
| credencial | `/run/credentials/google.json`, somente leitura | O BigQuery usa o ADC do `gcloud`. Nenhuma chave entra na imagem ou no Git |
| `airflow_state` | volume | Banco e logs do Airflow; sobrevivem a `stop`/`start` |
| `restart` | `unless-stopped` | Volta sozinho se o Docker reiniciar |
| `LOAD_EXAMPLES` | `false` | Painel só com a nossa DAG |

## Variáveis que o Makefile define

| Variável | De onde vem |
|---|---|
| `GOOGLE_CLOUD_PROJECT` | `gcloud config get-value project` |
| `ADC_FILE` | `~/.config/gcloud/application_default_credentials.json` |
| `PS_IMPACTA_REPO` | a pasta do clone (onde o `make` roda) |
| `AIRFLOW_UID` | `id -u` |

Qualquer uma pode ser trocada na linha de comando, por exemplo
`make airflow-up GOOGLE_CLOUD_PROJECT=outro-projeto`.

## Execução real

Contêiner no ar e imagem construída (04/12/2026):

![docker ps e docker images](img/airflow/01_docker_ps.png)

A imagem tem 4,51 GB no disco: a do Airflow mais o venv do ETL.

## Problemas comuns

| Sintoma | Causa | Saída |
|---|---|---|
| `defina o projeto` / `defina o caminho do ADC` | `docker compose` rodado fora do `make`, ou sem `gcloud` configurado | Use `make airflow-...`; rode `gcloud auth application-default login` |
| Porta 8080 ocupada | Outro serviço na porta | Pare o outro serviço ou troque a porta no `compose.yaml` |
| `Permission denied` em `data/` | Pasta criada por root antes | `sudo chown -R $USER data` |
| Mudou o `requirements.txt` e nada mudou | Imagem antiga | `make airflow-up` (refaz com `--build`) |
