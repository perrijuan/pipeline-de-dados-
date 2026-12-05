PYTHON ?= python3
VENV ?= .venv
PY = "$(VENV)/bin/python"

.PHONY: install run insercao validar-insercao bronze prata ouro grafico test conferir-ouro

install:
	$(PYTHON) -m venv "$(VENV)"
	$(PY) -m pip install -r requirements.txt

run:
	$(MAKE) insercao
	$(MAKE) bronze
	$(MAKE) prata
	$(MAKE) ouro
	$(MAKE) conferir-ouro

insercao:
	$(PY) insercao/insercao.py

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
