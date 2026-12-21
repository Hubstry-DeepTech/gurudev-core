# Makefile para gurudev-core (GuruDev® — Linguagem Ontológica de Programação)

.DEFAULT_GOAL := help
.PHONY: help install install-dev setup test cov test-coverage lint format build clean smoke-wheel

PYTHON ?= python3
PIP ?= $(PYTHON) -m pip
PYTEST ?= $(PYTHON) -m pytest
COVERAGE ?= $(PYTHON) -m coverage
BLACK ?= black
FLAKE8 ?= flake8

help: ## Mostra esta ajuda com os alvos disponíveis
	@echo "gurudev-core — Alvos disponíveis:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-16s %s\n", $$1, $$2}'

install: ## Instala o pacote gurudev-core em modo editável
	$(PIP) install -e .

install-dev: ## Instala o pacote e dependências de desenvolvimento (.[dev])
	$(PIP) install -e ".[dev]"

setup: install-dev ## Alias de install-dev (referenciado em CONTRIBUTING.md)

test: ## Executa a suíte completa de testes (tests/, assistente/, benchmarks/)
	$(PYTEST) tests/ assistente/ benchmarks/ -v --tb=short

cov: ## Executa a suíte com relatório de cobertura (gurudev e alexandria)
	$(COVERAGE) run --source=gurudev,alexandria -m pytest tests/ assistente/ benchmarks/ -q --tb=short
	$(COVERAGE) report -m

test-coverage: cov ## Alias de cov (referenciado em CONTRIBUTING.md)

lint: ## Verifica formatação (black --check) e estilo (flake8) como no CI
	$(BLACK) --check gurudev/ alexandria/
	$(FLAKE8) gurudev/ alexandria/ tests/

format: ## Formata o código-fonte com black
	$(BLACK) gurudev/ alexandria/

build: ## Gera sdist e wheel em dist/
	$(PYTHON) -m build

smoke-wheel: build ## Instala o wheel em venv limpo fora do repo e valida CLI + imports
	@set -eu; \
	TMPDIR_SMOKE=$$(mktemp -d); \
	trap 'chmod -R u+w "$$TMPDIR_SMOKE" 2>/dev/null || true; rm -rf "$$TMPDIR_SMOKE"' EXIT; \
	WHEEL=$$(ls -t dist/gurudev_core-*.whl | head -n 1); \
	EXEMPLO="$$(pwd)/examples/hello.guru"; \
	$(PYTHON) -m venv "$$TMPDIR_SMOKE/venv"; \
	"$$TMPDIR_SMOKE/venv/bin/pip" install --quiet "$$WHEEL"; \
	mkdir -p "$$TMPDIR_SMOKE/ro"; \
	chmod 555 "$$TMPDIR_SMOKE/ro"; \
	(cd "$$TMPDIR_SMOKE/ro" && \
		"$$TMPDIR_SMOKE/venv/bin/python" -c "import gurudev; print('gurudev:', gurudev.__version__)" && \
		! "$$TMPDIR_SMOKE/venv/bin/python" -c "import src" 2>/dev/null && \
		"$$TMPDIR_SMOKE/venv/bin/python" -c "from alexandria import LanguageAnalyzer; langs = LanguageAnalyzer().list_languages(); assert len(langs) >= 23, len(langs); print('alexandria:', len(langs))" && \
		"$$TMPDIR_SMOKE/venv/bin/gurudev" --version && \
		"$$TMPDIR_SMOKE/venv/bin/gurudev" run "$$EXEMPLO" >/dev/null)

clean: ## Remove artefatos temporários de build, cache, testes e tabelas PLY
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	rm -rf build/ dist/ htmlcov/ .coverage parsetab.py parser.out gurudev/parsetab.py gurudev/parser.out