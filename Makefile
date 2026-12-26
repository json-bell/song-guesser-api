ENV ?= dev
VENV_BIN := .venv/bin
PYTHON := $(VENV_BIN)/python

.PHONY: venv install install-precommit start test format lint check freeze \
	init-db seed-words seed-songs embed-words seed reset-db

# ------------------------
# Environment
# ------------------------

venv: ## Create virtual environment
	python3 -m venv .venv
	$(PYTHON) -m pip install --upgrade pip wheel

install: ## Install dependencies
	$(VENV_BIN)/pip install -r requirements.txt

install-precommit: ## Install pre-commit hooks
	$(VENV_BIN)/pre-commit install

download-model:
	$(PYTHON) scripts/download_model.py 

download-songs:
	${PYTHON} -m scripts.download_all_songs

# ------------------------
# Database
# ------------------------

init-db:
	$(PYTHON) -m scripts.init_db

seed-words: ## Step 1: the most common words (loads the model)
	$(PYTHON) -m scripts.seed_words

seed-songs: ## Step 2: songs and their tokens, adding missing words (no model)
	$(PYTHON) -m scripts.seed_songs

embed-words: ## Step 3: vectors for words without one (loads the model)
	$(PYTHON) -m scripts.embed_words

seed: seed-words seed-songs embed-words ## All three steps, in order

reset-db:
	psql $(DATABASE_URL) -c "DROP DATABASE IF EXISTS swiftle WITH (FORCE);"
	createdb swiftle
	make init-db
	make seed

# ------------------------
# Run & test
# ------------------------

start: ## Start FastAPI server
	$(VENV_BIN)/uvicorn app.main:app --reload

test: ## Run tests
	$(PYTHON) -m pytest

# ------------------------
# Code quality
# ------------------------

format: ## Format code with ruff
	$(VENV_BIN)/ruff format

lint: ## Run linting
	$(VENV_BIN)/flake8 app tests
	$(VENV_BIN)/mypy app tests --ignore-missing-imports

check: ## Run pre-commit checks
	$(VENV_BIN)/pre-commit run --all-files

# ------------------------
# Utilities
# ------------------------

freeze: ## Freeze requirements
	$(VENV_BIN)/pip freeze > requirements.txt
