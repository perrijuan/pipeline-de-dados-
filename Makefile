PYTHON ?= python3
VENV ?= .venv
PY = "$(VENV)/bin/python"

.PHONY: install run insercao mdcr validar-insercao bronze prata ouro conciliar marts grafico test conferir-ouro escolher rodada

install:
	$(PYTHON) -m venv "$(VENV)"
	$(PY) -m pip install -r requirements.txt

run:  ## a mesma ordem da DAG das 02h
	$(MAKE) insercao
	$(MAKE) mdcr
	$(MAKE) bronze
	$(MAKE) prata
	$(MAKE) ouro
	$(MAKE) conciliar
	$(MAKE) marts
	$(MAKE) conferir-ouro

insercao:
	$(PY) insercao/insercao.py

mdcr:
	$(PY) -m insercao.baixar_mdcr

conciliar:
	$(PY) ouro/conciliar.py

marts:  ## views para risco, território e políticas públicas (data/ouro/marts.duckdb e marts/*.parquet)
	$(PY) ouro/marts.py

validar-insercao:
	$(PY) -m automacao.validar_insercao

bronze: validar-insercao
	$(PY) bronze/bronze.py

prata:
	$(PY) prata/prata.py

ouro:
	$(PY) ouro/ouro.py

grafico:
	$(PY) ouro/grafico.py

test:
	$(PY) -m pytest -q testes/

conferir-ouro:
	$(PY) ouro/conferir.py

escolher:  ## diz se a rodada deve ir por local, Airflow ou Databricks
	$(PY) -m automacao.rodada escolher

rodada:    ## rodada completa pelo modo recomendado; ex.: make rodada ARGS="--modo local --lote data/insercao --powerbi"
	$(PY) -m automacao.rodada rodar $(ARGS)

# ---------------- Airflow (ETL diário às 02h, em Docker) ----------------
# Credencial do Google: a do `gcloud auth application-default login`.
ADC_FILE ?= $(firstword $(wildcard $(HOME)/.config/gcloud/application_default_credentials.json $(HOME)/.config/gcloud/legacy_credentials/*/adc.json))
GOOGLE_CLOUD_PROJECT ?= $(shell gcloud config get-value project 2>/dev/null)
AIRFLOW_UID ?= $(shell id -u)
PS_IMPACTA_REPO ?= $(CURDIR)
export ADC_FILE GOOGLE_CLOUD_PROJECT AIRFLOW_UID PS_IMPACTA_REPO

.PHONY: airflow-up airflow-check airflow-teste airflow-senha airflow-stop

airflow-up:      ## constrói a imagem e sobe o Airflow
	mkdir -p data/coletas
	docker compose up -d --build

airflow-check:   ## lista a DAG e erros de importação
	docker compose exec airflow airflow dags list-import-errors
	docker compose exec airflow airflow dags list

airflow-teste:   ## roda a DAG inteira agora com data/insercao (sem custo no BigQuery)
	docker compose exec airflow airflow dags test impacta_etl_diario -c '{"lote": "$(CURDIR)/data/insercao"}'

airflow-senha:   ## senha do usuário admin do painel
	docker compose exec airflow cat /opt/airflow/simple_auth_manager_passwords.json.generated; echo

airflow-stop:    ## para o Airflow
	docker compose stop
