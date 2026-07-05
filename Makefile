ENV ?= dev
PYTHON := .venv/bin/python

.PHONY: venv install install-precommit start test lint check freeze

# ------------------------
# Environment
# ------------------------

venv: ## Create virtual environment
	python3 -m venv .venv
	$(PYTHON) -m pip install --upgrade pip wheel

install: ## Install dependencies
	.venv/bin/pip install -r requirements.txt

install-precommit: ## Install pre-commit hooks
	pre-commit install

download-model:
	$(PYTHON) scripts/download_model.py 

download-songs:
	${PYTHON} -m scripts.download_all_songs

# ------------------------
# Run & test
# ------------------------

start: ## Start FastAPI server
	uvicorn app.main:app --reload

test: ## Run tests
	python -m pytest

# ------------------------
# Code quality
# ------------------------

lint: ## Run linting
	flake8 app tests
	mypy app tests --ignore-missing-imports

check: ## Run pre-commit checks
	pre-commit run --all-files

# ------------------------
# Utilities
# ------------------------

freeze: ## Freeze requirements
	pip freeze > requirements.txt