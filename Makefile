ENV ?= dev
PYTHON := .venv/bin/python

.PHONY: venv install install-precommit start test format lint check freeze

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
# Database
# ------------------------

init-db:
	$(PYTHON) -m scripts.init_db

seed:
	$(PYTHON) -m scripts.import_all_songs

reset-db:
	psql $(DATABASE_URL) -c "DROP DATABASE IF EXISTS swiftle WITH (FORCE);"
	createdb swiftle
	make init-db
	make seed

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

format: ## Format code with ruff
	ruff format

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
