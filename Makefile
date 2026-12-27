ENV ?= dev
VENV_BIN := .venv/bin
PYTHON := $(VENV_BIN)/python

.PHONY: venv install install-precommit start test format lint check freeze \
	init-db seed-words seed-songs embed-words seed reset-db dump-db restore-db

# ------------------------
# Environment
# ------------------------

venv: ## Create virtual environment
	python3 -m venv .venv
	$(PYTHON) -m pip install --upgrade pip wheel

install: ## Install everything for local work (production uses requirements.txt)
	$(VENV_BIN)/pip install -r requirements-dev.txt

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

# The database URL the app uses (.env, or .env.test with ENV=test). Lines using it start with
# @ so make doesn't echo the password.
APP_DATABASE_URL = $(shell ENV=$(ENV) $(PYTHON) -c "from app.infra.settings import settings; print(settings.database_url)")
DUMP_FILE := dumps/swiftle.dump
RESTORE_LIST := dumps/restore.list

dump-db: ## Dump the seeded local database to dumps/swiftle.dump (for Neon or recovery)
	@mkdir -p dumps
	@echo "Dumping to $(DUMP_FILE)..."
	@pg_dump --format=custom --no-owner --no-acl --file=$(DUMP_FILE) "$(APP_DATABASE_URL)"
	@ls -lh $(DUMP_FILE)

restore-db: ## Replace TARGET_URL's tables with dumps/swiftle.dump (e.g. Neon)
	@test -n "$(TARGET_URL)" || (echo "Usage: make restore-db TARGET_URL=postgresql://..." && exit 1)
	@test "$(TARGET_URL)" != "$(APP_DATABASE_URL)" || (echo "Refusing: TARGET_URL is this app's own database" && exit 1)
	@echo "Restoring $(DUMP_FILE)..."
	@# On a host like Neon an admin role can own the vector extension, so the dump can't
	@# replace it: make sure it exists, then restore everything else.
	@psql -q "$(TARGET_URL)" -c "CREATE EXTENSION IF NOT EXISTS vector"
	@pg_restore --list $(DUMP_FILE) | grep -v EXTENSION > $(RESTORE_LIST)
	@pg_restore --use-list=$(RESTORE_LIST) --no-owner --no-acl --clean --if-exists --single-transaction --exit-on-error \
		--dbname="$(TARGET_URL)" $(DUMP_FILE)
	@echo "Done."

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

freeze: ## Pin the installed versions
	$(VENV_BIN)/pip freeze > constraints.txt
