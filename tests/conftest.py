import os

# Must run before anything imports app.infra.settings, so tests read .env.test rather
# than the dev database in .env. DB fixtures live in tests/features/conftest.py.
os.environ["ENV"] = "test"
