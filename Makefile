PYTHON ?= python3
VENV ?= .venv
PY = $(VENV)/bin/python

.PHONY: install run test
install:
	$(PYTHON) -m venv $(VENV)
	$(PY) -m pip install -e '.[test]'

run:
	$(PY) -m pipeline.cli

test:
	$(PY) -m pytest -q
