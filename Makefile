.PHONY: install cli backend frontend build test lint format mypy data sync serve-all clean env env-prod docs zip

PY ?= python3
PIP ?= pip3

install: ## Installe les dépendances backend/CLI + frontend
	$(PIP) install -e ./cli
	cd backend && $(PIP) install -r requirements.txt
	cd frontend && npm ci

cli: ## Lance le CLI a PYTHONPATH=cli (exemples : make cli ARGS="compta-jour data/exemple.csv")
	PYTHONPATH=cli $(PY) -m carrechan_cli $(ARGS)

data: ## Génère les données d'exemple (niveau clean par défaut — seed 42)
	PYTHONPATH=cli $(PY) -m carrechan_cli gen --file data/exemple.csv --days 7 --seed 42 --level clean

data-ragged: ## Données irrégulières (test parser)
	PYTHONPATH=cli $(PY) -m carrechan_cli gen --file data/ragged.csv --days 7 --seed 42 --level ragged --delimiter ";"

data-messy: ## Données sales (test parseur robuste)
	PYTHONPATH=cli $(PY) -m carrechan_cli gen --file data/messy.csv --days 7 --seed 42 --level messy

data-alimentaire: ## Données complètes « entreprises alimentaires » (catalogue alimentaire)
	PYTHONPATH=cli $(PY) -m carrechan_cli gen --file data/entreprises_alimentaires.csv --days 120 --seed 42 --level clean --catalogue alimentaire --rows-per-day 40
	PYTHONPATH=cli $(PY) -m carrechan_cli gen --file data/entreprises_alimentaires_ragged.csv --days 30 --seed 7 --level ragged --delimiter ";" --catalogue alimentaire --rows-per-day 36
	PYTHONPATH=cli $(PY) -m carrechan_cli gen --file data/entreprises_alimentaires_messy.csv --days 30 --seed 7 --level messy --catalogue alimentaire --rows-per-day 36

env: ## Génère un .env local (gitignored)
	bash tools/generate-env.sh

env-prod: ## Génère un .env production (debug off, cors off)
	DJANGO_ENV=production bash tools/generate-env.sh

docs: ## HTML autonome du CDC + compte rendu
	$(PY) tools/md2html.py CAHIER_DES_CHARGES.md > CAHIER_DES_CHARGES.html
	$(PY) tools/md2html.py COMPTE_RENDU.md > COMPTE_RENDU.html

test: ## Tests unitaires CLI
	cd cli && $(PY) -m unittest discover tests -v

lint: ## Ruff (Python) + ESLint + Prettier (web)
	ruff check cli/
	cd frontend && npm run lint && npm run format:check

format: ## Auto-formatage (Ruff + Prettier)
	ruff format cli/
	cd frontend && npm run format

mypy: ## Vérification statique du CLI
	cd cli && $(PY) -m mypy carrechan_cli

migrate: ## Migre la base SQLite (idempotent)
	cd backend && $(PY) manage.py migrate

backend: ## Démarre le backend Django (port 8000)
	cd backend && $(PY) manage.py runserver 0.0.0.0:8000

frontend: ## Démarre le frontend Vite (port 5173, proxy /api → :8000)
	cd frontend && npm run dev

serve-all: ## Lance backend et frontend (2 terminaux) — voir README
	@echo "Ouvrez 2 terminaux : make backend  ET  make frontend"

build: ## Build de production du frontend (dist/)
	cd frontend && npm run build

sync: ## Sync data/exemple.csv → backend local (crée/auth, puis met à jour)
	PYTHONPATH=cli $(PY) -m carrechan_cli sync data/exemple.csv --backend http://127.0.0.1:8000

zip: ## ZIP final (projet git-tracked, git archive — sans artefacts, logs, .env, .git)
	rm -f carrechan-v1.0.0.zip
	git archive --format=zip --prefix=carrechan/ HEAD -o carrechan-v1.0.0.zip
	@echo "ZIP créé : $$(du -h carrechan-v1.0.0.zip | cut -f1) carrechan-v1.0.0.zip"

clean: ## Vide output/ (artefacts des runs) et logs
	rm -rf output/logs output/factures output/rapports

help: ## Affiche cette aide
	@grep -E '^[a-zA-Z_-]+:.*?##' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

default: help
