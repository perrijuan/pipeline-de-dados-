PYTHON ?= python3
VENV ?= .venv
PY = "$(VENV)/bin/python"

.PHONY: install run insercao oficial mdcr validar-insercao bronze prata ouro conciliar marts grafico test conferir-ouro rodada publicar-dados painel painel-nuvem

install:
	$(PYTHON) -m venv "$(VENV)"
	$(PY) -m pip install -r requirements.txt

run:  ## a mesma ordem da DAG das 02h
	$(MAKE) insercao
	$(MAKE) mdcr
	$(MAKE) oficial
	$(MAKE) bronze
	$(MAKE) prata
	$(MAKE) ouro
	$(MAKE) conciliar
	$(MAKE) marts
	$(MAKE) conferir-ouro

insercao:  ## GCP primeiro, site oficial de reserva. Sem GCP: make insercao OFICIAL=1
	$(PY) insercao/insercao.py $(if $(OFICIAL),--oficial)

oficial:  ## reserva sem GCP: converte os arquivos dos sites oficiais para o formato da bronze (nada a fazer se veio do GCP)
	$(PY) -m insercao.oficial

mdcr:
	$(PY) -m insercao.baixar_mdcr

conciliar:
	$(PY) etl/ouro/conciliar.py

marts:  ## views para risco, território e políticas públicas (data/ouro/marts.duckdb e marts/*.parquet)
	$(PY) etl/ouro/marts.py

validar-insercao:
	$(PY) -m automacao.validar_insercao

bronze: validar-insercao
	$(PY) etl/bronze/bronze.py

prata:
	$(PY) etl/prata/prata.py

ouro:
	$(PY) etl/ouro/ouro.py

grafico:
	$(PY) etl/ouro/grafico.py

test:
	$(PY) -m pytest -q testes/

conferir-ouro:
	$(PY) etl/ouro/conferir.py

rodada:  ## roda tudo em ordem até o Power BI; credenciais em .env. Ex.: make rodada LOTE=data/insercao | sem GCP: make rodada OFICIAL=1
	$(PY) -m automacao.rodada $(if $(OFICIAL),--oficial) $(if $(PUBLICAR),--publicar) $(LOTE)

publicar-dados:  ## envia app/dados (Parquet) para a branch data-view e aciona o workflow Painel. Teste: make publicar-dados SIMULAR=1
	$(PY) -m automacao.publicar_dados $(if $(SIMULAR),--simular)

painel:  ## confere os dados e monta o pacote do painel em build/painel
	$(PY) -m automacao.montar_painel

painel-nuvem:  ## monta e publica no Plotly Cloud (antes, uma vez: plotly user login)
	$(PY) -m automacao.montar_painel --publicar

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
