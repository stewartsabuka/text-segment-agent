# Load .env into Make targets
ifneq (,$(wildcard .env))
include .env
export
endif

PY := python3
VENV := .venv
PIP := $(VENV)/bin/pip
PYBIN := $(VENV)/bin/python
RUFF := $(VENV)/bin/ruff
BLACK := $(VENV)/bin/black
PYTEST := $(VENV)/bin/pytest

.PHONY: venv install compose-up compose-down run-worker lint fmt test clean

venv:
	$(PY) -m venv $(VENV)

install: venv
	$(PIP) install -U pip
	$(PIP) install -e .
	# Optional dev tools
	$(PIP) install ruff black pytest

compose-up:
	docker compose up -d

compose-down:
	docker compose down -v || true

run-worker:
	$(PYBIN) agents/worker.py

lint:
	$(RUFF) check . || true

fmt:
	$(BLACK) .
	$(RUFF) format .

test:
	$(PYTEST) -q

clean:
	rm -rf $(VENV)
	find . -name "__pycache__" -type d -exec rm -rf {} +
